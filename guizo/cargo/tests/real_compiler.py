#!/usr/bin/env python3
# Taken from stack/cargo-rattle/tests/real_compiler.py of Open Rattle
# (https://github.com/openrattleorg/rattle)
# at commit a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.
# Modified by the Guizo project: `cargo rattle` is `cargo guizo` here; it takes an installation of
# Guizo, and makes no package.
#
# Copyright 2026 Open Rattle contributors
# SPDX-License-Identifier: Apache-2.0

"""real_compiler.py INSTALLATION [MODULE...]: the tests of this folder that need the real compiler.

The tests of cargo-guizo mostly use a stand-in for the compiler. A few classes build and run real
programs, and are skipped unless $RATTLE_COMPILER names a compiler. This names the installation of Guizo
in the folder INSTALLATION, and runs those classes of each MODULE. A test that is skipped here fails the
run, and so does a module that has none: the point is that they ran.

.github/workflows/cargo.yml runs it with the published compiler.
"""

import importlib
import os
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLASSES = ("WithTheRealCompiler", "RealCompiler")
# Every test module here that has one of these classes.
MODULES = sorted(path.stem for path in HERE.glob("test_*.py")
                 if re.search(r"^class (%s)\(" % "|".join(CLASSES), path.read_text(encoding="utf-8"), re.MULTILINE))


def load(names):
    """The tests of the classes in CLASSES of each module; a module without one is an error."""
    suite = unittest.TestSuite()
    for name in names:
        module = importlib.import_module(name)
        found = [getattr(module, c) for c in CLASSES if hasattr(module, c)]
        if not found:
            sys.exit("%s has no test that needs the real compiler" % name)
        for case in found:
            suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(case))
    return suite


def ran_all(result):
    return result.wasSuccessful() and result.testsRun > 0 and not result.skipped


def main(argv):
    if not argv:
        sys.exit("usage: real_compiler.py INSTALLATION [MODULE...]")
    os.environ["RATTLE_COMPILER"] = str(Path(argv[0]).resolve())  # the modules read it when they are imported
    sys.path.insert(0, str(HERE))
    result = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(load(argv[1:] or MODULES))
    for test, why in result.skipped:
        print("SKIPPED, which is a failure here: %s (%s)" % (test, why))
    print("real compiler: %d run, %d failed, %d skipped" % (
        result.testsRun, len(result.failures) + len(result.errors), len(result.skipped)))
    return 0 if ran_all(result) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
