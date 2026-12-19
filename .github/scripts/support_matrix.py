"""Render the support grid from site/support.json into the site and the README.

One data file, two readers: the web page gets HTML tables, README.md gets
Markdown tables, each between support markers. With --check it only
reports drift, so CI fails when someone edits one copy by hand.

Usage: support_matrix.py [--check]
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site/support.json"
ISSUES = "https://github.com/open-rattles/rattle/issues/"
START, END = "<!-- support:start -->", "<!-- support:end -->"
TARGETS = {"site/index.html": "html", "README.md": "md"}


def cell_text(legend, cell, fmt):
    status, note, issue = cell
    icon = legend[status][0]
    text = f"{icon} {note}".strip() if note else icon
    if fmt == "html":
        text = html.escape(text)
        return f'<a href="{ISSUES}{issue}">{text}</a>' if issue else text
    return f"[{text}]({ISSUES}{issue})" if issue else text


def legend_line(legend, fmt):
    parts = [f"{icon} {words}" for icon, words in legend.values()]
    text = " · ".join(parts)
    return f'<p class="legend">{html.escape(text)}</p>' if fmt == "html" else text


def render(data, fmt):
    legend = data["legend"]
    out = [START]
    if fmt == "md":
        out.append("")
    out.append(legend_line(legend, fmt))
    for grid in data["grids"]:
        width = len(grid["columns"])
        for row in grid["rows"]:
            if len(row["cells"]) != width:
                raise ValueError(f"{grid['id']}: '{row['capability']}' has {len(row['cells'])} cells, not {width}")
            for status, _, _ in row["cells"]:
                if status not in legend:
                    raise ValueError(f"{grid['id']}: unknown status {status!r}")
        if fmt == "html":
            out.append(f"<h3>{html.escape(grid['title'])}</h3>")
            out.append('<div class="scroll"><table class="support">')
            heads = "".join(f"<th>{html.escape(c)}</th>" for c in grid["columns"])
            out.append(f"<thead><tr><th></th>{heads}</tr></thead><tbody>")
            for row in grid["rows"]:
                cells = "".join(f'<td class="s-{c[0]}">{cell_text(legend, c, fmt)}</td>' for c in row["cells"])
                out.append(f"<tr><th>{html.escape(row['capability'])}</th>{cells}</tr>")
            out.append("</tbody></table></div>")
        else:
            out += ["", f"**{grid['title']}**", ""]
            out.append("| | " + " | ".join(grid["columns"]) + " |")
            out.append("|---" * (width + 1) + "|")
            for row in grid["rows"]:
                cells = " | ".join(cell_text(legend, c, fmt) for c in row["cells"])
                out.append(f"| **{row['capability']}** | {cells} |")
    if fmt == "md":
        out.append("")
    out.append(END)
    return "\n".join(out)


def splice(text, block):
    a, b = text.index(START), text.index(END) + len(END)
    return text[:a] + block + text[b:]


def main(argv):
    check = "--check" in argv
    data = json.loads(DATA.read_text(encoding="utf-8"))
    stale = []
    for rel, fmt in TARGETS.items():
        path = ROOT / rel
        old = path.read_text(encoding="utf-8")
        new = splice(old, render(data, fmt))
        if new != old:
            stale.append(rel)
            if not check:
                path.write_text(new, encoding="utf-8")
    if check:
        for rel in stale:
            print(f"::error file={rel}::support grid differs from site/support.json; run .github/scripts/support_matrix.py")
        return 1 if stale else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
