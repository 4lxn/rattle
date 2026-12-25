# Copyright 2026 Caio Figueirôa
# SPDX-License-Identifier: Apache-2.0

"""What the published compiler is made of, as a file that tools read: a bill of materials in CycloneDX 1.6.

Nothing is found out here. `rattle/bootstrap/notices.sh` of the base already names every crate that is linked into the
compiler, with its version and license, because the license of each has to go with it, and it stops at one that it can't
read. This puts that list in the shape that scanners of vulnerabilities take, and adds the checksums of AnTT's
Cargo.lock, the parts that are no crate, and the compiler's own checksum.
"""

from __future__ import annotations

import re
import tomllib
import uuid
from pathlib import Path

SOURCE = "https://github.com/cfigueiroa/guizo"
CRATE = re.compile(r"^\| ([A-Za-z0-9_-]+) \| (\d+\.\d+\.\d+\S*) \| ([^|]+) \|$", re.M)
MUSL = re.compile(r"differs from that of (\d+(?:\.\d+)+), which is linked")
RUST = re.compile(r"rustc (\S+) \((\w+) ")


class Unknown(Exception):
    """A file does not have the shape that this module knows."""


def _one(pattern: re.Pattern[str], text: str, what: str) -> re.Match[str]:
    found = pattern.search(text)
    if found is None:
        raise Unknown(f"{what} is not where it was")
    return found


def crates(notices: str, lock: dict) -> list[dict]:
    """The crates of the table of notices/README.md. One of Rust's own library has no checksum in AnTT's Cargo.lock."""
    sums = {(it["name"], it["version"]): it["checksum"] for it in lock["package"] if "checksum" in it}
    out = []
    for name, version, license in CRATE.findall(notices):
        address = f"pkg:cargo/{name}@{version}"
        crate = {
            "type": "library", "bom-ref": address, "name": name, "version": version,
            # (an old way to write a choice, which is no expression of SPDX)
            "licenses": [{"expression": re.sub(r"\s*/\s*", " OR ", license.strip())}], "purl": address,
        }
        if (name, version) in sums:
            crate["hashes"] = [{"alg": "SHA-256", "content": sums[name, version]}]
        out.append(crate)
    if not any("hashes" in it for it in out):
        raise Unknown("no crate of notices/README.md is in Cargo.lock")
    return out


def bill(info: dict[str, str], notices: str, lock: dict) -> dict:
    """The bill of the compiler that BUILD-INFO describes. The same files give the same bill."""
    rust = _one(RUST, info["rust"], "the version of Rust in BUILD-INFO")
    base = info["based_on"].rsplit(" ", 1)[1]
    parts = [
        {"type": "application", "bom-ref": "rattle", "name": "Rattle, with AnTT", "version": base,
         "licenses": [{"expression": "Apache-2.0"}], "purl": f"pkg:github/anthropics/rattle@{base}",
         "description": "The base. guizo/registry/policy.toml of the commit lists each file of it that Guizo changed"},
        {"type": "library", "bom-ref": "rust-std", "name": "The standard library of Rust", "version": f"{rust[1]} ({rust[2]})",
         "licenses": [{"expression": "MIT OR Apache-2.0"}], "purl": f"pkg:github/rust-lang/rust@{rust[2]}"},
        {"type": "library", "bom-ref": "musl", "name": "musl", "version": _one(MUSL, notices, "the version of musl in notices/README.md")[1],
         "licenses": [{"expression": "MIT"}], "description": "The copy that the toolchain of Rust brings"},
        {"type": "library", "bom-ref": "libunwind", "name": "LLVM libunwind",
         "licenses": [{"expression": "Apache-2.0 WITH LLVM-exception"}],
         "description": "The copy that the toolchain of Rust brings. Its version is not recorded"},
    ]
    components = parts + crates(notices, lock)
    serial = uuid.uuid5(uuid.NAMESPACE_URL, f"{SOURCE}/{info['version']}/{info['commit']}/{info['compiler_sha256']}")
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": f"urn:uuid:{serial}",
        "version": 1,
        "metadata": {
            "timestamp": info["packed"],
            "component": {
                "type": "application", "bom-ref": "guizo", "name": "guizo", "version": info["version"],
                "licenses": [{"expression": "Apache-2.0"}], "purl": f"pkg:github/cfigueiroa/guizo@{info['version']}",
                "hashes": [{"alg": "SHA-256", "content": info["compiler_sha256"]}],
                "description": "The compiler, bin/rattle in the archive. The checksum is that of this file",
            },
            "properties": [{"name": f"guizo:{name}", "value": info[name]} for name in ("commit", "compiler_built_by", "packed_by")],
        },
        "components": components,
        # Which crate asks for which is not recorded here: all of them are in the one file.
        "dependencies": [{"ref": "guizo", "dependsOn": [it["bom-ref"] for it in components]}],
    }


def of(home: Path, lock: Path) -> dict:
    """The bill of an unpacked toolchain, with AnTT's Cargo.lock of the same commit."""
    lines = (home / "BUILD-INFO").read_text(encoding="utf-8").splitlines()
    return bill(dict(line.split(": ", 1) for line in lines), (home / "notices/README.md").read_text(encoding="utf-8"),
                tomllib.loads(lock.read_text(encoding="utf-8")))
