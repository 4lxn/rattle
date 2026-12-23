// Copyright 2026 Yacine Alloul
// Copyright 2026 Caio Figueirôa
// SPDX-License-Identifier: Apache-2.0
//
// From tools/licenses.mjs of rattle-tab (https://github.com/yacinealloul/rattle-tab, commit
// f4e40b5d5bb717b08b466a4e8f861cec04992873, Apache-2.0). Modified by the Guizo project: it writes a list
// that the generator of the site reads, not a page.

// Gathers the licenses and the notices that go with the module: those of Rattle, those of the projects
// that AnTT ports or follows (antt/third_party), those of the crates that the module links, and the file
// of notices that the Rust toolchain has for the standard library.
// Usage: node licenses.mjs SOURCES_WITH_THE_PATCH OUTPUT_FOLDER

import { execFileSync } from "node:child_process";
import { access, cp, mkdir, readdir, writeFile } from "node:fs/promises";
import { join } from "node:path";

const [source, output] = process.argv.slice(2);
const isNotice = (name) => /^(LICEN[CS]E|COPYING|COPYRIGHT|NOTICE|UNLICENSE)/i.test(name);
const listed = [];

const keep = async (from, path, label) => {
  await mkdir(join(output, path, ".."), { recursive: true });
  await cp(from, join(output, path));
  listed.push({ path, label });
};

await keep(join(source, "LICENSE"), "rattle/LICENSE.txt", "Rattle and AnTT: Apache License 2.0");
await keep(join(source, "NOTICE"), "rattle/NOTICE.txt", "Rattle: notice");
await keep(join(source, "antt/NOTICE.md"), "rattle/antt-NOTICE.txt", "AnTT: notices of third parties");

const thirdParty = join(source, "antt/third_party");
for (const project of (await readdir(thirdParty)).sort()) {
  for (const name of (await readdir(join(thirdParty, project))).filter(isNotice).sort()) {
    await keep(join(thirdParty, project, name), `third_party/${project}/${name}.txt`, `${project}: ${name}`);
  }
}

// The crates that the module links: what antt-web depends on, for the target of the module.
const metadata = JSON.parse(
  execFileSync("cargo", ["metadata", "--format-version", "1", "--filter-platform", "wasm32-wasip1"], {
    cwd: join(source, "antt"),
    maxBuffer: 256 << 20,
  }),
);
const packages = new Map(metadata.packages.map((it) => [it.id, it]));
const nodes = new Map(metadata.resolve.nodes.map((it) => [it.id, it]));
const reached = new Set([metadata.packages.find((it) => it.name === "antt-web").id]);
for (const id of reached) for (const dependency of nodes.get(id).dependencies) reached.add(dependency);
const crates = [...reached].map((id) => packages.get(id)).filter((it) => it.source !== null);
crates.sort((a, b) => (a.name < b.name ? -1 : 1));
for (const crate of crates) {
  const folder = join(crate.manifest_path, "..");
  for (const name of (await readdir(folder)).filter(isNotice).sort()) {
    await keep(join(folder, name), `crates/${crate.name}-${crate.version}/${name}.txt`, `${crate.name} ${crate.version} (${crate.license}): ${name}`);
  }
}

// The standard library and the crates that it is built from, which the module links too.
const sysroot = execFileSync("rustc", ["--print", "sysroot"], { cwd: join(source, "antt"), encoding: "utf8" }).trim();
const library = join(sysroot, "share/doc/rust/COPYRIGHT-library.html");
const carried = await access(library).then(() => true, () => false);
if (carried) await keep(library, "rust/COPYRIGHT-library.html", "The standard library of Rust and the crates it is built from");

await writeFile(join(output, "index.json"), `${JSON.stringify({ schema: 1, standard_library: carried, listed }, null, 1)}\n`);
console.log(`${listed.length} files of licenses and notices, of ${crates.length} crates among others`);
