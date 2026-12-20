"""Every rule in the floor documents names a check that exists.

SECURITY.yaml, PRIVACY.yaml, ARCHITECTURE.yaml, CICD.yaml, LINT-RULES.yaml
and OPERATIONS.yaml each hold `enforcement:` (rule key -> refs) and `body:`
(rule key -> the rule in words). A rule with no ref, a ref with no rule, or a
ref that does not resolve (same forms as MISTAKES.yaml: test:PATH::NAME,
gate:PATH, lint:PATH, workflow:PATH, RT-/OPT- id) fails. Each of the 16 documents in REQUIRED must exist and name
itself in a `document:` line.

    python3 .github/scripts/floor_docs.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mistakes import resolve  # noqa: E402

DOCS = ("SECURITY.yaml", "PRIVACY.yaml", "ARCHITECTURE.yaml", "CICD.yaml", "LINT-RULES.yaml", "OPERATIONS.yaml")

# The YAML documents every checkout holds; each opens with `document: NAME`.
REQUIRED = ("FOLDER", "ARCHITECTURE", "README", "DOCUMENTATION", "TODO", "AUDIT", "AUDIT-LOCK",
            "MISTAKES", "FIXLOG", "LINT-RULES", "OPERATIONS", "CICD", "SECURITY", "PRIVACY",
            "RELEASE_NOTES", "HIGHER-MODEL-OPINION")


def parse(text):
    """Return (enforcement, body): key -> refs, and the set of body keys."""
    enforcement, body, section, key = {}, set(), None, None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        top = re.match(r"^([A-Za-z_]+):", line)
        if top:
            section = top.group(1)
            continue
        m = re.match(r"^  ([A-Za-z0-9_.-]+):", line)
        if m:
            key = m.group(1)
            if section == "enforcement":
                enforcement[key] = []
            elif section == "body":
                body.add(key)
            continue
        ref = re.match(r"^  - (.+)$", line)
        if ref and section == "enforcement" and key is not None:
            enforcement[key].append(ref.group(1).strip().strip("'\""))
    return enforcement, body


def check(root, required=REQUIRED):
    problems = []
    for name in required:
        path = root / f"{name}.yaml"
        if not path.is_file():
            problems.append(f"{name}.yaml: missing, and every checkout holds it")
        elif not re.search(rf"^document: {re.escape(name)}$", path.read_text(encoding="utf-8"), re.M):
            problems.append(f"{name}.yaml: has no 'document: {name}' line")
    for name in DOCS:
        path = root / name
        if not path.is_file():
            continue
        enforcement, body = parse(path.read_text(encoding="utf-8"))
        for k in sorted(body - set(enforcement)):
            problems.append(f"{name}: {k}: a rule with no check, so nothing keeps it true")
        for k in sorted(set(enforcement) - body):
            problems.append(f"{name}: {k}: checks with no rule in body")
        for k, refs in enforcement.items():
            if not refs:
                problems.append(f"{name}: {k}: no refs")
            for r in refs:
                p = resolve(r, root)
                if p:
                    problems.append(f"{name}: {k}: {p}")
    return problems


def main():
    root = Path(__file__).resolve().parents[2]
    problems = check(root)
    for p in problems:
        print(p, file=sys.stderr)
    if not problems:
        print("floor docs: every rule names a check that exists")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
