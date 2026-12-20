"""Format statement lines in canonical Quoll view blocks.

Usage: python3 -I fmt.py <package dir>

Only standard and opaque views in canonical plain-ATX sections are changed.
Adaptive statement columns and extreme-name placement come from alignment.py.
Compliant line breaks, item text and order, openers, blank lines, line endings,
opaque heading spelling and all text outside those views stay as written. A
required change retains the established greedy 100-column wrapping for the
affected statement. A file still carrying retired notation is reported and left
unchanged.
"""
from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from alignment import Item, StatementRun, WIDTH, analyze_view, chunks, content  # noqa: E402
from quollcheck import (  # noqa: E402
    _front_keys,
    _parse_view,
    _view_blocks,
    require_current_package_edition,
    self_implemented_paths,
)


def _ending(line: str) -> str:
    return line[len(content(line)) :]


def _view_spans(lines: list[str]) -> list[tuple[int, int]]:
    """Return content bounds for views, with ATX heading and fence boundaries."""
    return [(start, end) for _section, start, end in _view_blocks(lines)]


def _wrap(statement: str, prefix: str) -> list[str]:
    continuation = " " * len(prefix)
    available = WIDTH - len(prefix)
    wrapped: list[str] = []
    current = ""
    for chunk in chunks(statement):
        if not current:
            current = chunk
        elif len(current) + 1 + len(chunk) <= available:
            current += " " + chunk
        else:
            wrapped.append(current)
            current = chunk
    if current:
        wrapped.append(current)
    return [prefix + wrapped[0], *(continuation + line for line in wrapped[1:])]


def _format_run(lines: list[str], run: StatementRun, prefix: str) -> None:
    replacement = _wrap(run.text, prefix)
    endings = [_ending(lines[index]) for index in run.indices]
    final_ending = endings[-1]
    first_ending = endings[0]
    replacement = [
        line + (final_ending if index == len(replacement) - 1 else first_ending)
        for index, line in enumerate(replacement)
    ]
    lines[run.indices[0] : run.indices[-1] + 1] = replacement


def _inline_prefix(item: Item) -> str:
    return (
        " " * item.indent
        + item.name
        + " " * (item.expected_start - item.indent - len(item.name))
    )


def _continuation_prefix(item: Item) -> str:
    return " " * item.expected_start


def _overflow(lines: list[str], run: StatementRun) -> bool:
    return any(len(content(lines[index])) > WIDTH for index in run.indices)


def _columns_changed(lines: list[str], item: Item) -> bool:
    return (
        item.inline != item.expected_inline
        or item.actual_start != item.expected_start
        or any(
            len(content(lines[index])) - len(content(lines[index]).lstrip(" "))
            != item.expected_start
            for index in item.continuation_indices
        )
    )


def _format_item(lines: list[str], item: Item) -> None:
    if not item.has_statement:
        return
    changed_columns = _columns_changed(lines, item)
    selected = item.runs if changed_columns else [
        run for run in item.runs if _overflow(lines, run)
    ]
    if not selected:
        return

    first_index = item.lines[0]
    first_ending = _ending(lines[first_index])
    first_run = item.runs[0]

    if item.inline and not item.expected_inline:
        # Later runs retain their positions while the inline first run splits
        # into a name-only line and continuations at the selected fallback.
        for run in reversed(selected):
            if run is not first_run:
                _format_run(lines, run, _continuation_prefix(item))
        if first_run not in selected or first_run.indices[0] != first_index:
            return
        wrapped = _wrap(first_run.text, _continuation_prefix(item))
        final_ending = _ending(lines[first_run.indices[-1]])
        replacement = [" " * item.indent + item.name + first_ending]
        replacement.extend(
            line + (final_ending if index == len(wrapped) - 1 else first_ending)
            for index, line in enumerate(wrapped)
        )
        lines[first_index : first_run.indices[-1] + 1] = replacement
        return

    if not item.inline and item.expected_inline:
        # Normalize a fitting statement onto the name line. Blank and tab-leading
        # nonconstruct lines before the old statement remain untouched.
        for run in reversed(selected):
            if run is not first_run:
                _format_run(lines, run, _continuation_prefix(item))
        if first_run not in selected:
            return
        del lines[first_run.indices[0] : first_run.indices[-1] + 1]
        replacement = _wrap(first_run.text, _inline_prefix(item))
        lines[first_index:first_index + 1] = [
            line + first_ending for line in replacement
        ]
        return

    for run in reversed(selected):
        prefix = (
            _inline_prefix(item)
            if item.inline and run.indices[0] == first_index
            else _continuation_prefix(item)
        )
        _format_run(lines, run, prefix)


def format_text(text: str) -> str:
    lines = text.splitlines(keepends=True)
    for start, end in reversed(_view_spans(lines)):
        scopes = analyze_view(lines, start, end)
        for scope in reversed(scopes):
            for item in reversed(scope.items):
                _format_item(lines, item)
    return "".join(lines)


def retired_notation(
    text: str, kind: str, self_implemented: bool = False
) -> tuple[list[tuple[int, str]], bool]:
    """Return a source file's retired opener lines and whether it holds the retired key.

    ``self_implemented`` tells whether a header declares self implementation by
    ``implements``, which retires a ``defines:`` in its Structure as the retired
    key does.
    """

    lines = text.splitlines(keepends=True)
    front = _front_keys(text)
    default_defines = (
        kind == "body" or front.get("implementation") == "self" or self_implemented
    )
    openers: list[tuple[int, str]] = []
    for view, start, end in _view_blocks(lines):
        _parse_view(lines, start, end, view=view, default_defines=default_defines, retired=openers)
    return openers, "implementation" in front


def main(arguments: list[str]) -> int:
    if len(arguments) != 1:
        print("usage: fmt.py <package dir>", file=sys.stderr)
        return 2
    root = Path(arguments[0])
    if not root.is_dir():
        print(f"fmt.py: not a directory: {root}", file=sys.stderr)
        return 2
    try:
        require_current_package_edition(root)
    except ValueError as error:
        print(f"fmt.py: {error}", file=sys.stderr)
        return 2

    changed = 0
    retired = 0
    self_implemented = self_implemented_paths(root)
    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if not path.name.endswith((".h.md", ".body.md")):
            continue
        kind = "body" if path.name.endswith(".body.md") else "header"
        original = path.read_bytes().decode("utf-8")
        openers, retired_key = retired_notation(original, kind, relative.as_posix() in self_implemented)
        if openers or retired_key:
            retired += 1
            carried = [
                f"{len(openers)} retired opener line{'s' if len(openers) != 1 else ''}" if openers else "",
                "retired key implementation" if retired_key else "",
            ]
            print(f"{relative}: retired notation; left unchanged ({'; '.join(part for part in carried if part)})")
            continue
        formatted = format_text(original)
        if formatted != original:
            path.write_bytes(formatted.encode("utf-8"))
            changed += 1
            print(relative)
    print(f"formatted: {changed}")
    if retired:
        print(f"retired notation left unchanged: {retired}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
