"""Check the view blocks of a 0.8.0 package's files.

Usage: python3 -I check_blocks.py <package dir>
Standard and opaque views share section and first-fence boundaries. Opaque items
receive no standard responsibility from this structural check. A line holding
only an opener opens a group: `defines:`, `requires:` or `open:`, or,
in a body or public header, `implements [interface]:`. Nothing stacks: one opener
stands over a group. The retired openers `implements:`, `ensures:` and
`impl [interface]:`, and `defines:` in a body or in an interface that declares self
implementation, are reported and still read as what they will become, so a retired
line reads as no opener and never stacks; a retired pair opener stacked with a
marker reads as the marker alone. Items are the least indented lines outside a
group and the lines one step more indented inside one, a group ending at the first
line indented as its opener is. The checker reports retired and malformed openers
and grouping, missing statements, and statement or continuation columns that differ
from the shared adaptive alignment contract. It never rewrites source.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from alignment import alignment_findings, analyze_view  # noqa: E402
from quollcheck import (  # noqa: E402
    _front_keys,
    _view_blocks,
    require_current_package_edition,
    self_implemented_paths,
)

DIRECTIONS = {"defines:", "requires:", "open:"}
RETIRED_DIRECTIONS = {"implements:", "ensures:"}
IMPL = re.compile(r"^implements \[[^\]]+\]:$")
RETIRED_IMPL = re.compile(r"^impl \[[^\]]+\]:$")
root = Path()
bad = 0


def report(path, no, what):
    global bad
    print(f"{path.relative_to(root)}:{no}: {what}")
    bad += 1


def is_opener(text):
    return (
        text in DIRECTIONS
        or text in RETIRED_DIRECTIONS
        or bool(IMPL.match(text))
        or bool(RETIRED_IMPL.match(text))
    )


def is_retired(text, default_defines):
    return (
        text in RETIRED_DIRECTIONS
        or bool(RETIRED_IMPL.match(text))
        or (default_defines and text == "defines:")
    )


def opener_kind(text, default_defines, marker_alone=False):
    """Return what an opener line contributes: a pair, a marker, or nothing.

    ``marker_alone`` is set for a run in which a retired pair opener stands with a
    marker: that retired pair contributes nothing, as the parser reads it.
    """

    if IMPL.match(text):
        return "pair"
    if RETIRED_IMPL.match(text):
        return "nothing" if marker_alone else "pair"
    if text in DIRECTIONS and not is_retired(text, default_defines):
        return "direction"
    return "nothing"


def run_kinds(run, default_defines):
    """Return each opener line's contribution over one group."""

    marker_alone = (
        any(text in DIRECTIONS for text in run)
        and any(RETIRED_IMPL.match(text) for text in run)
        and not any(IMPL.match(text) for text in run)
    )
    return [opener_kind(text, default_defines, marker_alone) for text in run]


def check_block(path, heading, block, default_defines=False):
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
            kinds = run_kinds(run, default_defines)
            if kinds[-1] == "pair" and not (
                path.name.endswith(".body.md")
                or (path.name.endswith(".h.md") and not path.name.endswith(".private.h.md"))
            ):
                report(path, n, "a pair opener outside a body or public header")
            if sum(kind != "nothing" for kind in kinds) > 1:
                report(path, n, "two openers over a group")
            if is_retired(text, default_defines):
                report(path, n, f"a retired opener: {text}")
            group, after_run = None, True
            continue
        is_item = False
        if indent == least:
            run, group, is_item = [], None, True
        elif group is None and after_run:
            group, is_item = indent, True
        elif group is not None and indent == group:
            is_item = True
        after_run = False
        if is_item:
            rest = l[indent:]
            m = re.search(r"  +", rest)
            if not m:
                item = by_opening.get(n)
                if item is None or item.inline or not item.has_statement:
                    report(path, n, f"no two spaces after the name: {rest[:40]!r}")
            elif re.match(
                r"(?:defines|requires|open|implements|ensures):|(?:implements|impl) \[[^\]]+\]:",
                rest[m.end():],
            ):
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
    self_implemented = self_implemented_paths(root)
    for path in sorted(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        front = _front_keys(text)
        default_defines = (
            path.name.endswith(".body.md")
            or front.get("implementation") == "self"
            or path.relative_to(root).as_posix() in self_implemented
        )
        for heading, start, end in _view_blocks(lines):
            block = [(index + 1, lines[index]) for index in range(start, end)]
            if block:
                check_block(path, heading, block, default_defines)
    print("problems:", bad)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
