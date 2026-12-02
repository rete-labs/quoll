"""Check the view blocks of a 0.7.0 package's files.

Usage: python3 -I check_blocks.py <package dir>
A line holding only an opener opens a group: `ensures:`, `requires:` or `open:`, or,
in a body or public header, `impl [interface]:`. Opener lines stack at one indentation, at most one
`impl` line and one other, the `impl` line first. Items are the least indented
lines outside a group and the lines one step more indented inside one, a group
ending at the first line indented as its openers are. The checker reports malformed
openers and grouping, missing statements, and statement or continuation columns
that differ from the shared adaptive alignment contract. It never rewrites source.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from alignment import alignment_findings, analyze_view  # noqa: E402
from quollcheck import _view_blocks, require_current_package_edition  # noqa: E402

DIRECTIONS = {"ensures:", "requires:", "open:"}
IMPL = re.compile(r"^impl \[[^\]]+\]:$")
root = Path()
bad = 0


def report(path, no, what):
    global bad
    print(f"{path.relative_to(root)}:{no}: {what}")
    bad += 1


def is_opener(text):
    return text in DIRECTIONS or bool(IMPL.match(text))


def check_block(path, heading, block):
    physical_items = [
        item
        for scope in analyze_view([line for _number, line in block], 0, len(block))
        for item in scope.items
    ]
    by_opening = {block[item.lines[0]][0]: item for item in physical_items}
    body = [
        (n, l)
        for n, l in block
        if l.strip() and not l.lstrip(" ").startswith("\t")
    ]
    if not body:
        return
    least = min(len(l) - len(l.lstrip(" ")) for _, l in body)
    run, group, after_run = [], None, False
    for n, l in body:
        indent, text = len(l) - len(l.lstrip(" ")), l.strip()
        if indent == least and is_opener(text):
            if not after_run:
                run = []
            run.append(text)
            kinds = ["impl" if IMPL.match(t) else "direction" for t in run]
            if kinds[-1] == "impl" and not (
                path.name.endswith(".body.md")
                or (path.name.endswith(".h.md") and not path.name.endswith(".private.h.md"))
            ):
                report(path, n, "an impl line outside a body or public header")
            if kinds.count("impl") > 1 or kinds.count("direction") > 1:
                report(path, n, "two openers of one kind over a group")
            if kinds[-1] == "impl" and "direction" in kinds[:-1]:
                report(path, n, "an impl line under another opener")
            group, after_run = None, True
            continue
        is_item = False
        if indent == least:
            run, group, is_item = [], None, True
            if heading == "Rules":
                report(path, n, "a rule outside any group")
        elif group is None and after_run:
            group, is_item = indent, True
        elif group is not None and indent == group:
            is_item = True
        after_run = False
        if is_item:
            if heading == "Rules" and run and not any(t in DIRECTIONS for t in run):
                report(path, n, "a rule whose group has no direction")
            rest = l[indent:]
            m = re.search(r"  +", rest)
            if not m:
                item = by_opening.get(n)
                if item is None or item.inline or not item.has_statement:
                    report(path, n, f"no two spaces after the name: {rest[:40]!r}")
            elif rest[m.end():].split(" ", 1)[0] in DIRECTIONS:
                report(path, n, "an opener left at the start of a statement")

    for item in physical_items:
        for index, diagnostic in alignment_findings(item, block[0][0]):
            report(path, block[index][0], diagnostic)


def main(arguments):
    global root, bad
    if len(arguments) != 1:
        print("usage: check_blocks.py <package dir>", file=sys.stderr)
        return 2
    root = Path(arguments[0])
    if not root.is_dir():
        print(f"check_blocks.py: not a directory: {root}", file=sys.stderr)
        return 2
    try:
        require_current_package_edition(root)
    except ValueError as error:
        print(f"check_blocks.py: {error}", file=sys.stderr)
        return 2
    bad = 0
    for path in sorted(root.rglob("*.md")):
        lines = path.read_text(encoding="utf-8").split("\n")
        for heading, start, end in _view_blocks(lines):
            block = [(index + 1, lines[index]) for index in range(start, end)]
            if block:
                check_block(path, heading, block)
    print("problems:", bad)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
