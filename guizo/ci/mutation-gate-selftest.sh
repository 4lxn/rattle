#!/usr/bin/env bash
# Copyright 2026 xWuWux
# SPDX-License-Identifier: Apache-2.0

# Self-test for mutation-gate.sh. Builds tiny synthetic repositories with stand-in shell,
# diag, and Python unittest targets and verifies that the gate passes only on genuinely killed
# mutants and rejects survivors, wrong exit codes, missing expected text, unit crashes, skips,
# wrong test counts, red baselines, stale/duplicate/overlapping search fragments, path escapes,
# symlinks, non-executable diag targets, unit typos, and lingering timeout grandchildren.
#
# Usage: mutation-gate-selftest.sh [PATH_TO_GATE]
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
gate=$(realpath "${1:-$here/mutation-gate.sh}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

HEADER=$'id\tkind\tfile\tbefore\tafter\ttarget\texpect\tdescription'

make_repo() {
  local name=$1
  mkdir -p "$work/$name/guizo/ci" "$work/$name/guizo/tools/guizo_tools" "$work/$name/guizo/tools/tests"
  cat > "$work/$name/guizo/ci/sample.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
check_ok() {
  echo "expected-shell-failure" >&2
  return 1
}
if [ "${MODE:-ok}" = "bad" ]; then
  check_ok
fi
EOF
  chmod +x "$work/$name/guizo/ci/sample.sh"
  cat > "$work/$name/guizo/ci/sample-selftest.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out=$(MODE=bad bash "$here/sample.sh" 2>&1) && {
  echo "error: sample-check accepted bad input" >&2
  exit 1
}
case $out in
  *expected-shell-failure*) ;;
  *)
    echo "error: wrong failure text" >&2
    exit 1
    ;;
esac
echo "selftest: ok"
EOF
  chmod +x "$work/$name/guizo/ci/sample-selftest.sh"

  cat > "$work/$name/guizo/ci/sample-diag.sh" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
if grep -q 'return 0' "$here/sample.sh"; then
  echo "diag-obligation-broken" >&2
  exit 1
fi
exit 0
EOF
  chmod +x "$work/$name/guizo/ci/sample-diag.sh"

  : > "$work/$name/guizo/tools/guizo_tools/__init__.py"
  cat > "$work/$name/guizo/tools/guizo_tools/calc.py" <<'EOF'
def is_valid(x: int) -> bool:
    return x > 0
EOF
  cat > "$work/$name/guizo/tools/tests/test_calc.py" <<'EOF'
import unittest
from guizo_tools import calc

class CalcTest(unittest.TestCase):
    def test_zero_rejected(self):
        self.assertFalse(calc.is_valid(0), "zero-must-fail")

    def test_one_accepted(self):
        self.assertTrue(calc.is_valid(1))
EOF
}

write_table() {
  local path=$1
  shift
  {
    printf '%s\n' "$HEADER"
    printf '%s\n' "$@"
  } > "$path"
}

expect_gate() {
  local want=$1
  local label=$2
  shift 2
  local got=pass
  "$gate" "$@" > "$work/last.out" 2> "$work/last.err" || got=fail
  if [ "$got" != "$want" ]; then
    echo "error: [$label] expected $want, got $got" >&2
    cat "$work/last.out" >&2
    cat "$work/last.err" >&2
    exit 1
  fi
  echo "ok: $label ($want)"
}

# 1. Good shell + unit + diag mutants pass both --check and full run, leaving source byte-exact.
make_repo good
cp "$work/good/guizo/tools/guizo_tools/calc.py" "$work/calc.orig"
write_table "$work/good.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tsample-check accepted bad input\tdrop return 1' \
  $'dg1\tdiag\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-diag.sh\tdiag-obligation-broken\tdiag kill' \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= 0\ttests.test_calc.CalcTest.test_zero_rejected\tzero-must-fail\trelax > to >='
expect_gate pass "check-good" --check --repo-root "$work/good" "$work/good.tsv"
expect_gate pass "run-good" --repo-root "$work/good" "$work/good.tsv"
cmp -s "$work/calc.orig" "$work/good/guizo/tools/guizo_tools/calc.py" || {
  echo "error: gate mutated original working tree" >&2
  exit 1
}
echo "ok: original tree byte-exact"

# 2. Surviving shell mutant fails.
make_repo sh_survive
cat > "$work/sh_survive/guizo/ci/sample-selftest.sh" <<'EOF'
#!/usr/bin/env bash
exit 0
EOF
write_table "$work/sh_survive.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tnever\tsurvivor'
expect_gate fail "shell-survived" --repo-root "$work/sh_survive" "$work/sh_survive.tsv"

# 3. Shell exits 2 instead of 1 -> error, fails.
make_repo sh_rc2
cat > "$work/sh_rc2/guizo/ci/sample.sh" <<'EOF'
FLAG=ok
EOF
cat > "$work/sh_rc2/guizo/ci/sample-selftest.sh" <<'EOF'
#!/usr/bin/env bash
here=$(cd "$(dirname "$0")" && pwd)
if grep -q 'FLAG=bad' "$here/sample.sh"; then
  echo "boom" >&2
  exit 2
fi
exit 0
EOF
write_table "$work/sh_rc2.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\tFLAG=ok\tFLAG=bad\tguizo/ci/sample-selftest.sh\tboom\twrong-exit'
expect_gate fail "shell-wrong-exit" --repo-root "$work/sh_rc2" "$work/sh_rc2.tsv"

# 4. Shell exits 1 but misses expect substring -> error, fails.
make_repo sh_wrong_msg
write_table "$work/sh_wrong_msg.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tnot-present-text\twrong-msg'
expect_gate fail "shell-wrong-expect" --repo-root "$work/sh_wrong_msg" "$work/sh_wrong_msg.tsv"

# 5. Unit mutant crashes (errors=1) instead of assertion failure -> error, fails.
make_repo py_crash
write_table "$work/py_crash.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\traise RuntimeError("boom")\ttests.test_calc.CalcTest.test_zero_rejected\tzero-must-fail\tcrash-not-kill'
expect_gate fail "unit-crash-not-killed" --repo-root "$work/py_crash" "$work/py_crash.tsv"

# 6. Unit mutant survives -> fails.
make_repo py_survive
write_table "$work/py_survive.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x > -1\ttests.test_calc.CalcTest.test_one_accepted\tzero-must-fail\tsurvivor'
expect_gate fail "unit-survived" --repo-root "$work/py_survive" "$work/py_survive.tsv"

# 7. Unit baseline selects 2 tests instead of 1 -> fails --check.
write_table "$work/py_multi.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= 0\ttests.test_calc.CalcTest\tzero-must-fail\tmulti-tests'
expect_gate fail "unit-multi-tests" --check --repo-root "$work/good" "$work/py_multi.tsv"

# 8. Unit target typo -> fails --check.
write_table "$work/py_typo.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= 0\ttests.test_calc.CalcTest.test_missing\tzero-must-fail\tunit-typo'
expect_gate fail "unit-target-typo" --check --repo-root "$work/good" "$work/py_typo.tsv"

# 9. Unit baseline skips -> fails.
make_repo py_skip
cat > "$work/py_skip/guizo/tools/tests/test_calc.py" <<'EOF'
import unittest
from guizo_tools import calc

class CalcTest(unittest.TestCase):
    @unittest.skip("skip-check")
    def test_zero_rejected(self):
        self.assertFalse(calc.is_valid(0))
EOF
write_table "$work/py_skip.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= 0\ttests.test_calc.CalcTest.test_zero_rejected\tzero-must-fail\tskip-baseline'
expect_gate fail "unit-skip-baseline" --repo-root "$work/py_skip" "$work/py_skip.tsv"

# 10. Docstring/output containing "skipped=" must NOT be misclassified as skipped.
make_repo py_skip_text
cat > "$work/py_skip_text/guizo/tools/tests/test_calc.py" <<'EOF'
import unittest
from guizo_tools import calc

class CalcTest(unittest.TestCase):
    def test_skipped_literal(self):
        """Checks skipped=0 formatting."""
        self.assertFalse(calc.is_valid(0), "skipped=0-check")
EOF
write_table "$work/py_skip_text.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= 0\ttests.test_calc.CalcTest.test_skipped_literal\tskipped=0-check\tdocstring-not-skip'
expect_gate pass "unit-skipped-text-not-false-positive" --repo-root "$work/py_skip_text" "$work/py_skip_text.tsv"

# 11. subTest multi-failure (FAILED (failures=2)) counts as killed.
make_repo py_subtest
cat > "$work/py_subtest/guizo/tools/tests/test_calc.py" <<'EOF'
import unittest
from guizo_tools import calc

class CalcTest(unittest.TestCase):
    def test_subtests(self):
        for val in (0, -1):
            with self.subTest(val=val):
                self.assertFalse(calc.is_valid(val), "subtest-failed")
EOF
write_table "$work/py_subtest.tsv" \
  $'py1\tunit\tguizo/tools/guizo_tools/calc.py\treturn x > 0\treturn x >= -1\ttests.test_calc.CalcTest.test_subtests\tsubtest-failed\tsubtest-multi-fail'
expect_gate pass "unit-subtest-multi-failure" --repo-root "$work/py_subtest" "$work/py_subtest.tsv"

# 12. Red baseline before mutation -> fails.
make_repo sh_red_base
cat > "$work/sh_red_base/guizo/ci/sample-selftest.sh" <<'EOF'
#!/usr/bin/env bash
exit 1
EOF
write_table "$work/sh_red_base.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tanything\tred-baseline'
expect_gate fail "shell-red-baseline" --repo-root "$work/sh_red_base" "$work/sh_red_base.tsv"

# 13. Stale find (0 occurrences) -> fails --check.
write_table "$work/stale.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\tdoes_not_exist\treturn 0\tguizo/ci/sample-selftest.sh\tsample-check\tstale'
expect_gate fail "stale-find" --check --repo-root "$work/good" "$work/stale.tsv"

# 14. Duplicate / overlapping find -> fails --check.
make_repo dup
printf 'aaa\n' > "$work/dup/guizo/ci/overlap.txt"
write_table "$work/dup.tsv" \
  $'sh1\tshell\tguizo/ci/overlap.txt\taa\tbb\tguizo/ci/sample-selftest.sh\tsample-check\toverlap'
expect_gate fail "overlapping-find" --check --repo-root "$work/dup" "$work/dup.tsv"

# 15. Missing file, empty expect, no-op mutation -> fail --check.
write_table "$work/nofile.tsv" \
  $'sh1\tshell\tguizo/ci/missing.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tsample-check\tno-file'
expect_gate fail "missing-file" --check --repo-root "$work/good" "$work/nofile.tsv"

write_table "$work/noexpect.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\t\tno-expect'
expect_gate fail "missing-expect" --check --repo-root "$work/good" "$work/noexpect.tsv"

write_table "$work/noop.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 1\tguizo/ci/sample-selftest.sh\tsample-check\tnoop'
expect_gate fail "noop-mutation" --check --repo-root "$work/good" "$work/noop.tsv"

# 16. Non-executable diag target -> fails --check.
make_repo diag_noexec
chmod -x "$work/diag_noexec/guizo/ci/sample-diag.sh"
write_table "$work/diag_noexec.tsv" \
  $'dg1\tdiag\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-diag.sh\tdiag-obligation-broken\tno-exec'
expect_gate fail "diag-non-executable" --check --repo-root "$work/diag_noexec" "$work/diag_noexec.tsv"

# 17. Path traversal, absolute path, and symlink escape -> fail --check.
printf 'FLAG=ok\n' > "$work/outside.txt"
write_table "$work/abs.tsv" \
  "sh1"$'\t'"shell"$'\t'"$work/outside.txt"$'\t'"FLAG=ok"$'\t'"FLAG=bad"$'\t'"guizo/ci/sample-selftest.sh"$'\t'"x"$'\t'"abs"
expect_gate fail "path-absolute-rejected" --check --repo-root "$work/good" "$work/abs.tsv"

write_table "$work/dotdot.tsv" \
  $'sh1\tshell\t../outside.txt\tFLAG=ok\tFLAG=bad\tguizo/ci/sample-selftest.sh\tx\tdotdot'
expect_gate fail "path-dotdot-rejected" --check --repo-root "$work/good" "$work/dotdot.tsv"

make_repo sym
ln -s "$work/outside.txt" "$work/sym/guizo/ci/link.txt"
write_table "$work/sym.tsv" \
  $'sh1\tshell\tguizo/ci/link.txt\tFLAG=ok\tFLAG=bad\tguizo/ci/sample-selftest.sh\tx\tsymlink'
expect_gate fail "path-symlink-rejected" --check --repo-root "$work/sym" "$work/sym.tsv"

# 18. Real file line number reported when comments/blank lines precede a bad row.
cat > "$work/linenum.tsv" <<EOF
# comment 1

# comment 3
$HEADER
bad1	shell	guizo/ci/sample.sh	return 1	return 0	guizo/ci/sample-selftest.sh		empty-expect
EOF
expect_gate fail "real-line-number" --check --repo-root "$work/good" "$work/linenum.tsv"
grep -q 'line 5' "$work/last.err" || {
  echo "error: expected 'line 5' in stderr, got:" >&2
  cat "$work/last.err" >&2
  exit 1
}
echo "ok: real-line-number reports line 5"

# 19. Process-group timeout kills grandchild process.
make_repo pg_timeout
cat > "$work/pg_timeout/guizo/ci/sample-selftest.sh" <<EOF
#!/usr/bin/env bash
( sleep 2; echo alive > "$work/grandchild.marker" ) >/dev/null 2>&1 &
sleep 10
EOF
write_table "$work/pg_timeout.tsv" \
  $'sh1\tshell\tguizo/ci/sample.sh\treturn 1\treturn 0\tguizo/ci/sample-selftest.sh\tnever\ttimeout'
expect_gate fail "timeout-kills-grandchild" --timeout 1 --repo-root "$work/pg_timeout" "$work/pg_timeout.tsv"
sleep 2.2
if [ -e "$work/grandchild.marker" ]; then
  echo "error: grandchild process survived timeout" >&2
  exit 1
fi
echo "ok: grandchild process killed on timeout"

echo "selftest: ok (19 checks)"
