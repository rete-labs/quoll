"""Shared canonical statement alignment for the formatter and block checker."""
from __future__ import annotations

from dataclasses import dataclass, field
import re

from quollcheck import _opener

WIDTH = 100
MAX_SPREAD = 6
MIN_SEPARATION = 4


def content(line: str) -> str:
    return line.rstrip("\r\n")


def _indent(line: str) -> int:
    raw = content(line)
    return len(raw) - len(raw.lstrip(" "))


def _nonconstruct(line: str) -> bool:
    raw = content(line)
    return not raw.strip() or raw.lstrip(" ").startswith("\t")


@dataclass
class StatementRun:
    indices: list[int]
    text: str


@dataclass
class Item:
    indent: int
    name: str
    inline: bool
    lines: list[int] = field(default_factory=list)
    required_start: int = 0
    class_start: int = 0
    expected_start: int = 0
    expected_inline: bool = True
    actual_start: int = 0
    start_index: int = 0
    statement_indices: list[int] = field(default_factory=list)
    continuation_indices: list[int] = field(default_factory=list)
    continuation_starts: dict[int, int] = field(default_factory=dict)
    runs: list[StatementRun] = field(default_factory=list)

    @property
    def has_statement(self) -> bool:
        return any(run.text for run in self.runs)


@dataclass
class Scope:
    items: list[Item] = field(default_factory=list)
    class_columns: tuple[int, ...] = ()


@dataclass(frozen=True)
class ClassSelection:
    columns: tuple[int, ...]
    sizes: tuple[int, ...]


def select_classes(required_starts: list[int] | tuple[int, ...]) -> ClassSelection:
    """Choose the exact optimal contiguous partition of sorted required starts."""
    starts = sorted(required_starts)
    count = len(starts)
    if not count:
        return ClassSelection((), ())
    prefix = [0]
    for start in starts:
        prefix.append(prefix[-1] + start)

    # A suffix metric includes the separation from the class immediately before
    # it, except at the beginning of the scope. Only numeric objectives live in
    # the table; the size-sequence tie-break is reconstructed below.
    best: list[tuple[int, int, int] | None] = [None] * (count + 1)
    best[count] = (0, 0, 0)

    def candidate(begin: int, end: int) -> tuple[int, int, int]:
        following = best[end]
        assert following is not None
        classes = 1 + following[0]
        separation = following[1]
        if begin:
            separation += max(
                0, MIN_SEPARATION - (starts[end - 1] - starts[begin - 1])
            )
        padding = (
            (end - begin) * starts[end - 1]
            - (prefix[end] - prefix[begin])
            + following[2]
        )
        return classes, separation, padding

    for begin in range(count - 1, -1, -1):
        for end in range(begin + 1, count + 1):
            if starts[end - 1] - starts[begin] > MAX_SPREAD:
                break
            option = candidate(begin, end)
            if best[begin] is None or option < best[begin]:
                best[begin] = option

    columns: list[int] = []
    sizes: list[int] = []
    begin = 0
    while begin < count:
        for end in range(begin + 1, count + 1):
            if starts[end - 1] - starts[begin] > MAX_SPREAD:
                break
            if candidate(begin, end) == best[begin]:
                columns.append(starts[end - 1])
                sizes.append(end - begin)
                begin = end
                break
        else:  # pragma: no cover - the table always admits singleton classes.
            raise AssertionError("alignment partition reconstruction failed")
    return ClassSelection(tuple(columns), tuple(sizes))


def _item_opening(raw: str, indent: int) -> tuple[str, bool, int]:
    separator = re.search(r" {2,}", raw[indent:])
    if separator is None:
        return raw.strip(), False, 0
    return (
        raw[indent : indent + separator.start()].strip(),
        True,
        indent + separator.end(),
    )


def _physical_scopes(lines: list[str], start: int, end: int) -> list[Scope]:
    candidates = [
        _indent(lines[index])
        for index in range(start, end)
        if not _nonconstruct(lines[index])
    ]
    if not candidates:
        return []
    base = min(candidates)
    scopes: list[Scope] = []
    scope: Scope | None = None
    current: Item | None = None
    item_indent = base
    grouped = False
    pending_group = False

    for index in range(start, end):
        raw = content(lines[index])
        if _nonconstruct(raw):
            if current is not None:
                current.lines.append(index)
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        opening = _opener(raw[indent:])

        if indent == base and opening:
            if not grouped or not pending_group:
                scope = Scope()
                scopes.append(scope)
            grouped = True
            pending_group = True
            current = None
            continue

        if grouped and indent == base:
            grouped = False
            pending_group = False
            item_indent = base
            current = None
            scope = Scope()
            scopes.append(scope)

        if scope is None:
            scope = Scope()
            scopes.append(scope)

        if pending_group:
            if indent <= base:
                current = None
                continue
            item_indent = indent
            pending_group = False

        if indent == item_indent:
            name, inline, actual_start = _item_opening(raw, indent)
            current = Item(
                indent=indent,
                name=name,
                inline=inline,
                lines=[index],
                required_start=indent + len(name) + 2,
                actual_start=actual_start,
                start_index=index,
            )
            items = scope.items
            items.append(current)
        elif current is not None and indent > item_indent:
            current.lines.append(index)
        else:
            current = None
    return [scope for scope in scopes if scope.items]


def _backtick_run_end(text: str, start: int) -> int:
    end = start + 1
    while end < len(text) and text[end] == "`":
        end += 1
    return end


def _code_span_end(text: str, start: int) -> int | None:
    run_end = _backtick_run_end(text, start)
    marker = text[start:run_end]
    search = run_end
    while (closing := text.find(marker, search)) != -1:
        after = closing + len(marker)
        if text[closing - 1] != "`" and (after == len(text) or text[after] != "`"):
            return after
        search = closing
        while search < len(text) and text[search] == "`":
            search += 1
    return None


def _bracket_end(text: str, start: int) -> int | None:
    depth = 0
    index = start
    while index < len(text):
        if text[index] == "\\":
            index += 2
            continue
        if text[index] == "`":
            run_end = _backtick_run_end(text, index)
            index = _code_span_end(text, index) or run_end
            continue
        if text[index] == "[":
            depth += 1
        elif text[index] == "]":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return None


def _inline_link_end(text: str, opening: int) -> int | None:
    depth = 0
    angle = False
    quote: str | None = None
    index = opening
    while index < len(text):
        character = text[index]
        if character == "\\":
            index += 2
            continue
        if quote is not None:
            if character == quote:
                quote = None
        elif angle:
            if character == ">":
                angle = False
        elif character == "<":
            angle = True
        elif character in {'"', "'"} and index > opening and text[index - 1].isspace():
            quote = character
        elif character == "(":
            depth += 1
        elif character == ")":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return None


def chunks(statement: str) -> list[str]:
    """Split at single spaces outside code spans and bracketed constructs."""
    result = []
    start = 0
    index = 0
    while index < len(statement):
        if statement[index] == "`":
            run_end = _backtick_run_end(statement, index)
            index = _code_span_end(statement, index) or run_end
            continue
        if statement[index] == "[":
            closing = _bracket_end(statement, index)
            if closing is not None:
                index = closing
                if index < len(statement) and statement[index] == "(":
                    index = _inline_link_end(statement, index) or index
                continue
        if (
            statement[index] == " "
            and (index == 0 or statement[index - 1] != " ")
            and (index + 1 == len(statement) or statement[index + 1] != " ")
        ):
            result.append(statement[start:index])
            start = index + 1
        index += 1
    result.append(statement[start:])
    return result


def _read_statement(lines: list[str], item: Item) -> None:
    fragments: dict[int, str] = {}
    for index in item.lines:
        raw = content(lines[index])
        if _nonconstruct(raw):
            continue
        if index == item.lines[0]:
            if item.inline:
                fragments[index] = raw[item.actual_start :].strip()
            continue
        fragments[index] = raw.strip()

    # A separator alone does not put a statement inline. An empty opening
    # fragment is actual name-alone placement and starts at its first
    # nonblank continuation, just like an item with no separator.
    if item.inline and not fragments.get(item.lines[0], ""):
        item.inline = False
        fragments.pop(item.lines[0], None)

    item.statement_indices = list(fragments)
    if not item.inline and item.statement_indices:
        item.start_index = item.statement_indices[0]
        item.actual_start = _indent(lines[item.start_index])
    item.continuation_indices = [
        index for index in item.statement_indices if index != item.start_index
    ]
    item.continuation_starts = {
        index: _indent(lines[index]) for index in item.continuation_indices
    }

    indices = item.lines if item.inline else item.lines[1:]
    run: list[int] = []
    for index in indices:
        if index not in fragments:
            if run:
                text = " ".join(fragment for at in run if (fragment := fragments[at]))
                if text:
                    item.runs.append(StatementRun(run, text))
                run = []
            continue
        run.append(index)
    if run:
        text = " ".join(fragment for at in run if (fragment := fragments[at]))
        if text:
            item.runs.append(StatementRun(run, text))


def analyze_view(lines: list[str], start: int, end: int) -> list[Scope]:
    """Parse physical items and compute every expected statement column."""
    scopes = _physical_scopes(lines, start, end)
    for scope in scopes:
        ordered = sorted(scope.items, key=lambda item: item.required_start)
        selection = select_classes([item.required_start for item in ordered])
        scope.class_columns = selection.columns
        offset = 0
        for column, size in zip(selection.columns, selection.sizes):
            for item in ordered[offset : offset + size]:
                item.class_start = column
            offset += size

        for item in scope.items:
            _read_statement(lines, item)
            if not item.has_statement:
                continue
            first_chunk = chunks(item.runs[0].text)[0]
            item.expected_inline = item.class_start + len(first_chunk) <= WIDTH
            if item.expected_inline:
                item.expected_start = item.class_start
            else:
                item.expected_start = next(
                    (
                        column
                        for column in scope.class_columns
                        if column + len(first_chunk) <= WIDTH
                    ),
                    item.indent + 2,
                )
    return scopes


def alignment_findings(item: Item, first_line: int = 1) -> list[tuple[int, str]]:
    """Return physical-line offsets and exact alignment diagnostics for one item."""
    if not item.has_statement:
        return []
    findings: list[tuple[int, str]] = []
    if item.inline != item.expected_inline:
        actual = "inline" if item.inline else "name-alone"
        expected = "inline" if item.expected_inline else "name-alone"
        expected_line = first_line + item.lines[0] + (0 if item.expected_inline else 1)
        findings.append(
            (
                item.start_index,
                f"statement starts {actual} at column {item.actual_start}; "
                f"expected {expected} at line {expected_line} column {item.expected_start}",
            )
        )
    elif item.actual_start != item.expected_start:
        findings.append(
            (
                item.start_index,
                f"statement starts at column {item.actual_start}; "
                f"expected {item.expected_start}",
            )
        )
    for index in item.continuation_indices:
        actual = item.continuation_starts[index]
        if actual != item.expected_start:
            findings.append(
                (
                    index,
                    f"continuation starts at column {actual}; "
                    f"expected {item.expected_start}",
                )
            )
    return findings
