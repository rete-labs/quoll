"""Structured and semantic checks for current Quoll 0.8.0 packages.

Baselines are same-edition trees used only for diff and decision-lifetime checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tomllib
from typing import Iterable, Iterator, NamedTuple


CURRENT_EDITION = "0.8.0"
LANGUAGE_PACKAGE_ID = "pkg:quoll/quoll-lang.org/quoll/language"
EDITION_FINDING_RULES = {"manifest.edition", "workspace.edition"}
EDITION_PRELUDE = {
    "workspace": "semantics.graph.workspace",
    "package": "semantics.graph.package",
    "module": "semantics.design.module",
    "interface": "semantics.design.interface",
    "item": "semantics.design.item",
    "decision": "semantics.decisions.decision",
    "uses": "semantics.design.uses",
}


@dataclass(frozen=True, order=True)
class Finding:
    """One diagnostic; its ordering and equality intentionally ignore line."""

    rule: str
    severity: str
    path: str
    subject: str
    detail: str
    line: int = field(default=0, compare=False)
    package_id: str = ""

    def __post_init__(self) -> None:
        if self.severity not in {"error", "review"}:
            raise ValueError("finding severity must be 'error' or 'review'")

    @property
    def key(self) -> tuple[str, str, str, str, str, str]:
        return (
            self.rule,
            self.severity,
            self.path,
            self.subject,
            self.detail,
            self.package_id,
        )

    @property
    def sort_key(self) -> tuple[str, str, str, str, str, str]:
        return self.key

    def __str__(self) -> str:
        location = self.path or "<package>"
        if self.package_id:
            location = f"{self.package_id}::{location}"
        if self.line:
            location += f":{self.line}"
        subject = f" {self.subject}" if self.subject else ""
        return f"{location}: {self.severity} {self.rule}{subject}: {self.detail}"


@dataclass
class Item:
    """One view item: its effective responsibility marker and its pair target.

    ``direction`` is the marker the notation gives the item: ``defines``,
    ``requires``, ``open``, or ``None`` for an unmarked item, which is
    implementation-required in every view. ``opener`` keeps a ``defines:`` that
    is read as the default because the file kind, view or self implementation
    does not admit it. A retired ``implements:`` or ``ensures:`` line and a
    retired pair opener leave no trace in either field. ``retired_pair`` marks
    an item whose retired pair opener was stacked with a marker and so read as
    nothing: the group reads as the marker alone, and the item is not held to
    the pairing an unpaired body item owes.
    """

    name: str
    statements: str = ""
    direction: str | None = None
    impl: str | None = None
    line: int = 0
    end_line: int = 0
    view: str = ""
    opener: str | None = None
    retired_pair: bool = False

    @property
    def statement(self) -> str:
        return self.statements

    @property
    def implements(self) -> str | None:
        return self.impl


@dataclass
class Decision:
    id: str
    title: str = ""
    fields: dict[str, str] = field(default_factory=dict)
    line: int = 0
    end_line: int = 0
    active: bool = True
    successor: str | None = None
    text: str = ""

    @property
    def superseded_by(self) -> str | None:
        return self.successor


@dataclass
class SourceFile:
    path: str
    kind: str
    text: str = ""
    module: str = ""
    front: dict = field(default_factory=dict)
    items: list[Item] = field(default_factory=list)
    decisions: list[Decision] = field(default_factory=list)
    content: str = ""
    metadata: dict | None = None

    @property
    def references(self) -> list[str]:
        return extract_refs(self.content or self.text)

    @property
    def target_map(self) -> dict | None:
        return self.metadata if self.kind == "target map" else None


@dataclass
class Module:
    path: str
    name: str
    files: list[SourceFile] = field(default_factory=list)
    package_id: str = ""
    location: str = ""

    @property
    def physical_path(self) -> str:
        """Return the mapped package-relative directory, not semantic identity."""

        return self.location
    def _first(self, *kinds: str) -> SourceFile | None:
        return next((source for source in self.files if source.kind in kinds), None)

    @property
    def header(self) -> SourceFile | None:
        return self._first("header")

    @property
    def private_header(self) -> SourceFile | None:
        return self._first("private header")

    @property
    def body(self) -> SourceFile | None:
        return self._first("body")

    @property
    def decisions(self) -> SourceFile | None:
        return self._first("decisions")

    @property
    def target_map(self) -> SourceFile | None:
        return self._first("target map")

    @property
    def sources(self) -> list[SourceFile]:
        return self.files


@dataclass(frozen=True)
class Selector:
    raw: str
    id: str
    version: str
    kind: str
    major: int
    minor: int | None = None
    patch: int | None = None
    prerelease: tuple[str, ...] = ()
    build: tuple[str, ...] = ()
    timestamp: str | None = None
    revision: str | None = None

    @property
    def unversioned_id(self) -> str:
        return self.id

    @property
    def exact(self) -> bool:
        return self.kind != "partial"

    @property
    def partial(self) -> bool:
        return self.kind == "partial"

    @property
    def development(self) -> bool:
        return self.kind == "development"

    @property
    def release(self) -> bool:
        return self.kind in {"stable", "prerelease"}

    @property
    def series(self) -> tuple[str, int]:
        return (self.id, self.major)

    def __str__(self) -> str:
        return self.raw


@dataclass(frozen=True)
class ProviderOperation:
    """One caller-supplied contract reference or actual artifact capability use."""

    interface: str
    capability: str


@dataclass
class Package:
    root: Path
    name: str
    id: str = ""
    edition: str = ""
    description: str = ""
    dependencies: list[Selector] = field(default_factory=list)
    modules: list[Module] = field(default_factory=list)
    manifest: dict | None = None
    membership: dict | None = None
    workspace: dict | None = None
    lock: dict | None = None
    workspace_members: list[Package] = field(default_factory=list, repr=False)
    related_decisions: list[tuple[Module, SourceFile]] = field(default_factory=list, repr=False)
    provider_operations: list[ProviderOperation] = field(default_factory=list)
    provider_selections: dict[str, str] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)
    baseline: bool = False
    _parse_findings: list[Finding] = field(default_factory=list, repr=False)

    @property
    def files(self) -> list[SourceFile]:
        return [source for module in self.modules for source in module.files]

    @property
    def module_map(self) -> dict[str, Module]:
        return {module.path: module for module in self.modules}


@dataclass(frozen=True)
class NativeAttachment:
    """One representation join on an item or active decision, never a semantic use."""

    raw: str
    locator: str
    realization: str | None
    projection: str | None
    path: str
    line: int
    owner: str
    enclosing: str | None = None

    @property
    def selection(self) -> str | None:
        """Return the uniform target role; an absent context remains unresolved."""

        selected = self.projection or {
            "header": "interface",
            "private header": "interface",
            "body": "body",
        }.get(self.enclosing)
        return {"interface": "contract", "body": "implementation"}.get(selected)


@dataclass(frozen=True)
class NativeOccurrence:
    """One opaque native occurrence awaiting a selected profile adapter."""

    raw: str
    locator: str
    realization: str | None
    projection: str | None
    path: str = ""
    line: int = 0


@dataclass(frozen=True)
class StructuralLocator:
    """A resolved structural identity and selection, with no sight implication."""

    raw: str
    package_id: str
    module_path: str
    kind: str
    interface_name: str | None = None
    item_name: str | None = None
    selection: str = "whole"


@dataclass(frozen=True)
class FileRecord:
    path: str
    data: bytes
    mode: int = 0o100644
    kind: str = "file"

    @property
    def raw(self) -> bytes:
        return self.data

    @property
    def content(self) -> bytes:
        return self.data


@dataclass(frozen=True)
class Locator:
    raw: str
    repository: str
    package_path: str
    request: str


_NUMBER = r"0|[1-9][0-9]*"
_SEMVER_RE = re.compile(
    rf"^v(?P<major>{_NUMBER})\.(?P<minor>{_NUMBER})\.(?P<patch>{_NUMBER})"
    r"(?:-(?P<pre>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+(?P<build>[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$"
)
_PARTIAL_RE = re.compile(rf"^v(?P<major>{_NUMBER})(?:\.(?P<minor>{_NUMBER}))?$")
_NO_BASE_RE = re.compile(
    rf"^v0\.0\.0-(?P<timestamp>[0-9]{{14}})-(?P<revision>[0-9a-f]{{12}})$"
)
_PRERELEASE_BASE_RE = re.compile(
    rf"^v(?P<major>{_NUMBER})\.(?P<minor>{_NUMBER})\.(?P<patch>{_NUMBER})"
    r"-pre\.0\.(?P<timestamp>[0-9]{14})-(?P<revision>[0-9a-f]{12})$"
)
_RELEASE_BASE_RE = re.compile(
    rf"^v(?P<major>{_NUMBER})\.(?P<minor>{_NUMBER})\.(?P<patch>{_NUMBER})"
    r"-0\.(?P<timestamp>[0-9]{14})-(?P<revision>[0-9a-f]{12})$"
)
_PACKAGE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


def _validate_package_id(value: str) -> str:
    if not isinstance(value, str) or not value.startswith("pkg:quoll/"):
        raise ValueError("package ID must be an unversioned pkg:quoll PURL")
    if any(character in value for character in "@?#\\"):
        raise ValueError("package ID contains an invalid PURL character")
    segments = value[len("pkg:quoll/") :].split("/")
    if len(segments) < 2 or any(not segment for segment in segments):
        raise ValueError("package ID needs a trust domain and a package name")
    if any(segment in {".", ".."} for segment in segments):
        raise ValueError("package ID contains a noncanonical path segment")
    if not _PACKAGE_NAME_RE.fullmatch(segments[-1]):
        raise ValueError("package name must be lowercase and PURL-compatible")
    return value


def _valid_prerelease(parts: tuple[str, ...]) -> bool:
    return all(
        not part.isdigit() or part == "0" or not part.startswith("0")
        for part in parts
    )


def _development_selector(
    raw: str, package_id: str, version: str, match: re.Match[str]
) -> Selector:
    timestamp = match.group("timestamp")
    try:
        datetime.strptime(timestamp, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ValueError("development selector has an invalid UTC timestamp") from error
    groups = match.groupdict()
    major = int(groups.get("major") or 0)
    minor = int(groups["minor"]) if groups.get("minor") is not None else 0
    patch = int(groups["patch"]) if groups.get("patch") is not None else 0
    return Selector(
        raw=raw,
        id=package_id,
        version=version,
        kind="development",
        major=major,
        minor=minor,
        patch=patch,
        prerelease=tuple(version.split("-", 1)[1].split(".")),
        timestamp=timestamp,
        revision=match.group("revision"),
    )


def parse_selector(value: str) -> Selector:
    """Parse an exact, development, or partial Quoll package selector."""

    if not isinstance(value, str) or "@" not in value:
        raise ValueError("selector must contain a package ID and @version")
    package_id, version = value.rsplit("@", 1)
    _validate_package_id(package_id)

    for pattern in (_NO_BASE_RE, _PRERELEASE_BASE_RE, _RELEASE_BASE_RE):
        match = pattern.fullmatch(version)
        if match:
            return _development_selector(value, package_id, version, match)

    # Any member of a pseudo-version family must not fall back to an ordinary
    # prerelease when its timestamp or revision has the wrong shape or length.
    core = rf"v(?:{_NUMBER})\.(?:{_NUMBER})\.(?:{_NUMBER})"
    pseudo_shaped = (
        re.match(r"^v0\.0\.0-[^-]*-", version)
        or re.match(rf"^{core}-pre\.0\.[^-]*-", version)
        or re.match(rf"^{core}-0\.[^-]*-", version)
    )
    if pseudo_shaped:
        raise ValueError("malformed canonical development pseudo-version")

    partial = _PARTIAL_RE.fullmatch(version)
    if partial:
        minor = partial.group("minor")
        return Selector(
            raw=value,
            id=package_id,
            version=version,
            kind="partial",
            major=int(partial.group("major")),
            minor=int(minor) if minor is not None else None,
        )

    exact = _SEMVER_RE.fullmatch(version)
    if not exact:
        raise ValueError("selector version is not an exact or partial semantic version")
    prerelease = tuple((exact.group("pre") or "").split(".")) if exact.group("pre") else ()
    if not _valid_prerelease(prerelease):
        raise ValueError("numeric prerelease identifiers must not have leading zeroes")
    return Selector(
        raw=value,
        id=package_id,
        version=version,
        kind="prerelease" if prerelease else "stable",
        major=int(exact.group("major")),
        minor=int(exact.group("minor")),
        patch=int(exact.group("patch")),
        prerelease=prerelease,
        build=tuple((exact.group("build") or "").split(".")) if exact.group("build") else (),
    )


def _toml_line(error: tomllib.TOMLDecodeError) -> int:
    match = re.search(r"\bat line ([0-9]+)", str(error))
    return int(match.group(1)) if match else 0


def _read_toml(package: Package, filename: str) -> dict | None:
    path = package.root / filename
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        package._parse_findings.append(
            Finding("toml.read", "error", filename, filename, str(error))
        )
    except tomllib.TOMLDecodeError as error:
        package._parse_findings.append(
            Finding("toml.syntax", "error", filename, filename, str(error), _toml_line(error))
        )
    return None


def require_current_package_edition(root: str | os.PathLike[str]) -> None:
    """Fail closed unless a directory declares a readable current package edition."""

    path = Path(root) / "package.quoll.toml"
    try:
        with path.open("rb") as stream:
            manifest = tomllib.load(stream)
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"{path}: a readable package manifest declaring edition {CURRENT_EDITION} is required: {error}") from error
    edition = manifest.get("edition")
    if edition != CURRENT_EDITION:
        raise ValueError(f"{path}: unsupported edition {edition!r}; only {CURRENT_EDITION} is supported")


def _classify_file(path: str) -> str | None:
    name = path.rsplit("/", 1)[-1]
    top = "/" not in path
    if top and name == "package.quoll.toml":
        return "manifest"
    if top and name == "modules.quoll.toml":
        return "modules"
    if top and name == "package.lock.quoll.toml":
        return "lock"
    if name == "target-map.quoll.toml":
        return "target map"
    if name == "target-map.lock.quoll.toml":
        return "target lock"
    if top and name == "workspace.decisions.md":
        return "workspace decisions"
    if name.endswith(".private.h.md"):
        return "private header"
    if name.endswith(".h.md"):
        return "header"
    if name.endswith(".body.md"):
        return "body"
    if name.endswith(".decisions.md"):
        return "decisions"
    return None


def _valid_module_path(path: str) -> bool:
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        return False
    return all(segment not in {"", ".", ".."} for segment in path.split("/"))


def _valid_logical_module_path(path: object) -> bool:
    """Recognize a dotted non-root logical path independently of its directory."""

    return (
        isinstance(path, str)
        and bool(path)
        and path == path.strip()
        and all(_SEMANTIC_IDENTIFIER.fullmatch(part) for part in path.split("."))
    )


def _logical_identity(path: str) -> str:
    """Use the existing internal slash form for ancestry and stable identities."""

    return path.replace(".", "/")


def _logical_display(path: str) -> str:
    return path.replace("/", ".")


def _source_text(package: Package, path: str) -> str:
    try:
        return (package.root / path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        package._parse_findings.append(
            Finding("source.read", "error", path, path, str(error))
        )
        return ""


def _parse_front(
    package: Package, source: SourceFile, lines: list[str]
) -> list[str]:
    if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
        return lines
    if not lines or lines[0].rstrip("\r\n") != "+++":
        return lines
    closing = next(
        (index for index in range(1, len(lines)) if lines[index].rstrip("\r\n") == "+++"),
        None,
    )
    if closing is None:
        package._parse_findings.append(
            Finding("front.unclosed", "error", source.path, source.path, "front matter has no closing +++", 1)
        )
        return lines
    text = "".join(lines[1:closing])
    try:
        source.front = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        package._parse_findings.append(
            Finding("front.toml", "error", source.path, source.path, str(error), 1 + _toml_line(error))
        )
        source.front = {}
        return lines
    return ["\n"] * (closing + 1) + lines[closing + 1 :]


def _valid_exposure_spelling(value: object) -> bool:
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    if any(character in value for character in "[]\r\n"):
        return False
    parts = value.split(".")
    return all(part and part == part.strip() for part in parts)


def _toml_assignment_key(line: str) -> str | None:
    """Return the raw TOML key before an assignment's unquoted equals sign."""

    quote: str | None = None
    escaped = False
    for index, character in enumerate(line):
        if quote == '"':
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == quote:
                quote = None
        elif quote == "'":
            if character == quote:
                quote = None
        elif character in {'"', "'"}:
            quote = character
        elif character == "=":
            return line[:index]
    return None


def _toml_declares_key(raw_key: str, key: str) -> bool:
    """Decode bare, dotted, literal and escaped basic keys with the TOML parser."""

    try:
        parsed = tomllib.loads(f"{raw_key} = 0")
    except tomllib.TOMLDecodeError:
        return False
    return key in parsed


def _front_mapping_line(source: SourceFile, key: str) -> int:
    """Locate a decoded key only in the actual exposes table or inline table."""

    in_exposes = False
    for number, line in enumerate(source.text.splitlines(), 1):
        stripped = line.strip()
        if stripped == "+++":
            if number > 1:
                break
            continue
        if stripped.startswith("["):
            try:
                table = tomllib.loads(stripped)
            except tomllib.TOMLDecodeError:
                in_exposes = False
            else:
                nested = table.get("exposes")
                in_exposes = table == {"exposes": {}}
                if (
                    not in_exposes
                    and set(table) == {"exposes"}
                    and isinstance(nested, dict)
                    and key in nested
                ):
                    return number
            continue
        raw_key = _toml_assignment_key(line)
        if raw_key is None:
            continue
        if in_exposes and _toml_declares_key(raw_key, key):
            return number
        try:
            parsed = tomllib.loads(line)
        except tomllib.TOMLDecodeError:
            continue
        inline = parsed.get("exposes")
        if isinstance(inline, dict) and key in inline:
            return number
    return 0


def _front_keys(text: str) -> dict:
    """Parse a file's front matter without diagnostics; malformed matter has no keys."""

    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "+++":
        return {}
    closing = next(
        (index for index in range(1, len(lines)) if lines[index].rstrip("\r\n") == "+++"),
        None,
    )
    if closing is None:
        return {}
    try:
        return tomllib.loads("".join(lines[1:closing]))
    except tomllib.TOMLDecodeError:
        return {}


def _front_key_line(source: SourceFile, key: str) -> int:
    """Locate a top-level front-matter assignment by its decoded key."""

    for number, line in enumerate(source.text.splitlines(), 1):
        raw_key = _toml_assignment_key(line)
        if raw_key is None:
            continue
        try:
            parsed = tomllib.loads(line)
        except tomllib.TOMLDecodeError:
            continue
        if key in parsed:
            return number
    return 0


def _retired_key_detail(value: object) -> str:
    if value == "self":
        return (
            "retired front-matter key; a header or private header declares self "
            "implementation by naming its own interface in implements"
        )
    return (
        "retired front-matter key with a value that never declared self "
        "implementation; remove the key"
    )


def _validate_front(package: Package, source: SourceFile) -> None:
    if not source.front:
        return
    allowed = {"aliases", "use", "prelude"}
    if source.kind == "body":
        allowed.add("implements")
    elif source.kind in {"header", "private header"}:
        allowed.update({"includes", "exposes", "module lead", "kind", "implements"})
    for key, value in source.front.items():
        if key == "implementation":
            # Retired notation: still read as what it will become, reported once.
            if not package.baseline:
                package._parse_findings.append(
                    Finding(
                        "notation.retired-key",
                        "error",
                        source.path,
                        key,
                        _retired_key_detail(value),
                        _front_key_line(source, key),
                    )
                )
        elif key not in allowed:
            package._parse_findings.append(
                Finding("front.keys", "error", source.path, key, "key is not allowed in this file kind")
            )
        elif key in {"implements", "includes"} and (
            not isinstance(value, list) or any(not isinstance(name, str) or not name for name in value)
        ):
            package._parse_findings.append(
                Finding("front.type", "error", source.path, key, "value must be a list of names")
            )
        elif key == "kind" and value not in {"consumer", "provider"}:
            package._parse_findings.append(
                Finding("front.type", "error", source.path, key, "value must be consumer or provider")
            )
        elif key == "prelude":
            if not isinstance(value, list) or any(not isinstance(name, str) for name in value):
                package._parse_findings.append(
                    Finding("front.type", "error", source.path, key, "value must be a TOML string array")
                )
                continue
            seen: set[str] = set()
            for name in value:
                if name not in EDITION_PRELUDE:
                    package._parse_findings.append(
                        Finding("front.prelude", "error", source.path, name, "unknown edition prelude alias")
                    )
                if name in seen:
                    package._parse_findings.append(
                        Finding("front.prelude", "error", source.path, name, "duplicate edition prelude alias")
                    )
                seen.add(name)
        elif key == "use":
            if not isinstance(value, dict):
                package._parse_findings.append(
                    Finding("front.type", "error", source.path, key, "value must be a table of string arrays")
                )
                continue
            for prefix, continuations in value.items():
                if not _valid_exposure_spelling(prefix):
                    package._parse_findings.append(
                        Finding("front.use", "error", source.path, str(prefix), "use prefix is not a nonempty abstract reference")
                    )
                if not isinstance(continuations, list) or any(
                    not isinstance(continuation, str) for continuation in continuations
                ):
                    package._parse_findings.append(
                        Finding("front.type", "error", source.path, str(prefix), "use value must be a TOML string array")
                    )
                    continue
                seen_continuations: set[str] = set()
                for continuation in continuations:
                    if (
                        not _valid_exposure_spelling(continuation)
                        or continuation.startswith("pkg:")
                    ):
                        package._parse_findings.append(
                            Finding("front.use", "error", source.path, continuation, "use continuation is not a nonempty relative reference")
                        )
                    if continuation in seen_continuations:
                        package._parse_findings.append(
                            Finding("front.use", "error", source.path, continuation, "duplicate use continuation")
                        )
                    seen_continuations.add(continuation)
        elif key == "exposes":
            if not isinstance(value, dict):
                package._parse_findings.append(
                    Finding("front.type", "error", source.path, key, "value must be a table of string targets")
                )
            else:
                for exposed, target in value.items():
                    line = _front_mapping_line(source, exposed)
                    if not _valid_exposure_spelling(exposed):
                        package._parse_findings.append(
                            Finding("front.exposure", "error", source.path, str(exposed), "exposed path is not a reference spelling without brackets", line)
                        )
                    if not isinstance(target, str):
                        detail = (
                            "dotted exposure keys must be quoted wholly as one TOML key"
                            if isinstance(target, dict)
                            else "exposure target must be a TOML string"
                        )
                        package._parse_findings.append(
                            Finding("front.type", "error", source.path, str(exposed), detail, line)
                        )
                    elif not _valid_exposure_spelling(target):
                        package._parse_findings.append(
                            Finding("front.exposure", "error", source.path, str(exposed), "target is not a reference spelling without brackets", line)
                        )
        elif key == "module lead" and value is not True:
            package._parse_findings.append(
                Finding("front.type", "error", source.path, key, "value must be true")
            )
        elif key == "aliases":
            if not isinstance(value, dict) or any(
                not isinstance(alias, str) or not isinstance(target, str) or not target
                for alias, target in value.items()
            ):
                package._parse_findings.append(
                    Finding("front.type", "error", source.path, key, "value must be a string table")
                )
            else:
                for alias, target in value.items():
                    if target.startswith("pkg:") and source.kind != "workspace decisions":
                        try:
                            if "@" in target:
                                parse_selector(target.split("#", 1)[0])
                            else:
                                _validate_package_id(target.split("#", 1)[0])
                        except ValueError as error:
                            package._parse_findings.append(
                                Finding("front.alias", "error", source.path, alias, str(error))
                            )


class Opener(NamedTuple):
    """One recognized opener line: its marker, its pair target and its retirement.

    ``direction`` is ``defines``, ``requires`` or ``open`` for a current marker
    and ``None`` for a pair opener or for a retired ``implements:``/``ensures:``
    line, which reads as the default. ``impl`` is the pair target of
    ``implements [x]:`` or of the retired ``impl [x]:``.
    """

    direction: str | None
    impl: str | None
    retired: bool


def _opener(content: str) -> Opener | None:
    text = content.strip()
    match = re.fullmatch(r"(defines|requires|open):?", text)
    if match:
        return Opener(match.group(1), None, False)
    match = re.fullmatch(r"implements\s+\[([^\]]+)\]:?", text)
    if match:
        return Opener(None, match.group(1), False)
    match = re.fullmatch(r"(implements|ensures):?", text)
    if match:
        return Opener(None, None, True)
    match = re.fullmatch(r"impl\s+\[([^\]]+)\]:?", text)
    if match:
        return Opener(None, match.group(1), True)
    return None


def _item_start(content: str) -> tuple[str, str]:
    parts = re.split(r"[ ]{2,}", content.strip(), maxsplit=1)
    if len(parts) == 1:
        return parts[0], ""
    return parts[0].strip(), parts[1].strip()


def _parse_view(
    lines: list[str],
    start: int,
    end: int,
    *,
    view: str = "",
    default_defines: bool = False,
    retired: list[tuple[int, str]] | None = None,
) -> list[Item]:
    """Parse one view block's items under the default and its marked exceptions.

    ``default_defines`` marks a file in which ``defines:`` is retired notation: a
    body, or an interface that declares self implementation. ``retired`` collects
    every retired opener line as its number and text.

    Nothing stacks. A retired pair opener stacked with a marker reads as the
    marker alone, so an unmigrated stack yields its retired-opener errors and no
    further finding; a current pair opener stacked with a marker keeps both.
    """

    candidates = [
        (index, len(lines[index]) - len(lines[index].lstrip(" ")))
        for index in range(start, end)
        if lines[index].strip() and not lines[index].lstrip(" ").startswith("\t")
    ]
    if not candidates:
        return []
    base = min(indent for _, indent in candidates)
    items: list[Item] = []
    current: Item | None = None
    item_indent = base
    grouped = False
    pending_group = False
    direction: str | None = None
    impl: str | None = None
    marker: str | None = None
    dropped_pair = False
    stack_marker = False
    stack_pair = False
    stack_retired_pair = False

    for index in range(start, end):
        raw = lines[index]
        if not raw.strip() or raw.lstrip(" ").startswith("\t"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        content = raw[indent:].strip()
        opening = _opener(content)

        if indent == base and opening:
            if not grouped or not pending_group:
                direction, impl, marker = None, None, None
                dropped_pair = False
                stack_marker = stack_pair = stack_retired_pair = False
            if opening.direction is not None:
                direction = opening.direction
                marker = None
                if opening.direction == "defines" and (
                    default_defines or view not in {"", "Structure"}
                ):
                    # Read as the default: the line goes and its items stay unmarked.
                    direction, marker = None, "defines"
                stack_marker = True
            if opening.impl is not None:
                impl = opening.impl
                if opening.retired:
                    stack_retired_pair = True
                else:
                    stack_pair = True
            if stack_marker and stack_retired_pair and not stack_pair:
                impl = None
                dropped_pair = True
            if retired is not None and (
                opening.retired or (opening.direction == "defines" and default_defines)
            ):
                retired.append((index + 1, content))
            grouped = True
            pending_group = True
            current = None
            continue

        if grouped and indent == base:
            grouped = False
            pending_group = False
            direction = None
            impl = None
            marker = None
            dropped_pair = False
            item_indent = base
            current = None

        if pending_group:
            if indent <= base:
                continue
            item_indent = indent
            pending_group = False

        if indent == item_indent:
            name, statement = _item_start(content)
            current = Item(
                name=name,
                statements=statement,
                direction=direction,
                impl=impl,
                line=index + 1,
                end_line=index + 1,
                opener=marker,
                retired_pair=dropped_pair,
            )
            items.append(current)
        elif current is not None and indent > item_indent:
            current.statements = " ".join(
                part for part in (current.statements, content) if part
            )
            current.end_line = index + 1
    return items


def _fence_marker(line: str) -> str | None:
    match = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
    return match.group(1) if match else None


def _is_fence_close(line: str, marker: str) -> bool:
    raw = line.rstrip("\r\n")
    return bool(
        re.fullmatch(rf" {{0,3}}{re.escape(marker[0])}{{{len(marker)},}}[ \t]*", raw)
    )


def _atx_heading(line: str) -> tuple[int, str] | None:
    """Return a canonical plain ATX heading's level and text."""

    raw = line.rstrip("\r\n")
    match = re.fullmatch(r"(#{1,6}) (.+)", raw)
    if match is None:
        return None
    text = match.group(2)
    if text != text.strip() or re.search(r"(?:^|[ \t])#+$", text):
        return None
    return len(match.group(1)), text


def _view_blocks(lines: list[str]) -> list[tuple[str, int, int]]:
    """Return each admitted section's first fence content bounds in source order."""

    blocks: list[tuple[str, int, int]] = []
    fence: str | None = None
    view_start: int | None = None
    view_section: str | None = None
    section: str | None = None
    section_had_fence = False
    seen_standard_sections: set[str] = set()

    for index, line in enumerate(lines):
        raw = line.rstrip("\r\n")
        if fence is not None:
            if _is_fence_close(raw, fence):
                if view_start is not None and view_section is not None:
                    blocks.append((view_section, view_start, index))
                    view_start = None
                    view_section = None
                fence = None
            continue

        heading = _atx_heading(raw)
        if heading is not None:
            level, text = heading
            if level <= 2:
                section = None
                section_had_fence = False
                if level == 2:
                    if text in {"Structure", "Flow", "Rules"}:
                        if text not in seen_standard_sections:
                            section = text
                            seen_standard_sections.add(text)
                    else:
                        # An unrecognized section is admitted only when a fence
                        # actually arrives; arbitrary prose alone supplies no view.
                        section = text
            continue

        marker = _fence_marker(raw)
        if marker is not None:
            fence = marker
            if section is not None and not section_had_fence:
                view_start = index + 1
                view_section = section
                section_had_fence = True

    if view_start is not None and view_section is not None:
        blocks.append((view_section, view_start, len(lines)))
    return blocks


def _retired_opener_detail(text: str) -> str:
    if text.startswith("impl "):
        return "retired pair opener; a pair group opens with `implements [interface]:`"
    if text.startswith("defines"):
        return (
            "retired opener in a self interface or a body; remove the line and "
            "leave its items unmarked"
        )
    return "retired opener; remove the line and leave its items unmarked"


def _retired_opener_finding(source: SourceFile, number: int, text: str) -> Finding:
    """Return the one finding a retired opener line yields, whatever its spelling."""

    return Finding(
        "notation.retired-opener",
        "error",
        source.path,
        text.rstrip(":"),
        f"line {number}: {_retired_opener_detail(text)}",
        number,
    )


def _parse_views(package: Package, source: SourceFile, lines: list[str]) -> None:
    default_defines = source.kind == "body" or source.front.get("implementation") == "self"
    for view, start, end in _view_blocks(lines):
        retired: list[tuple[int, str]] = []
        parsed = _parse_view(
            lines,
            start,
            end,
            view=view,
            default_defines=default_defines,
            retired=retired,
        )
        standard = view in {"Structure", "Flow", "Rules"}
        source.items.extend(
            Item(
                name=item.name,
                statements=item.statements,
                direction=item.direction if standard else None,
                impl=item.impl if standard else None,
                line=item.line,
                end_line=item.end_line,
                view=view,
                opener=item.opener,
                retired_pair=item.retired_pair if standard else False,
            )
            for item in parsed
        )
        if package.baseline:
            continue
        for number, text in retired:
            package._parse_findings.append(_retired_opener_finding(source, number, text))


def _self_implemented_paths(package: Package) -> set[str]:
    """Return the paths of the interfaces that declare self implementation.

    An entry of a header's or private header's ``implements`` that resolves to
    the declaring interface declares it, and so does the retired
    ``implementation`` key, which is still read as what it will become. The
    front relations are resolved as the semantic check resolves them, so every
    tool that asks sees the interfaces the checker sees.
    """

    checker = _SemanticChecker(package, ())
    checker._resolve_implements()
    return {interface.source.path for interface in checker.model.self_implemented}


def self_implemented_paths(root: str | os.PathLike[str] | Package) -> set[str]:
    """Return a package's self-implementing interface paths for the structural tools."""

    package = root if isinstance(root, Package) else load_package(root)
    return _self_implemented_paths(package)


def _retire_self_defines(package: Package) -> None:
    """Read a self interface's ``defines:`` group as retired notation.

    A self interface has no ``defines:``. The retired key's spelling is known
    while the views are parsed; an interface that declares self implementation
    by ``implements`` is known only once its front relations resolve, so its
    ``defines:`` opener lines are reported here, once per line in every view,
    and their items are read as the default, as the parse would have read them.
    """

    candidates: dict[str, tuple[SourceFile, list[tuple[int, str]]]] = {}
    for module in package.modules:
        for source in module.files:
            if source.kind not in {"header", "private header"} or source.front.get("implementation") == "self":
                continue
            lines = source.content.splitlines(keepends=True)
            retired: list[tuple[int, str]] = []
            for view, start, end in _view_blocks(lines):
                _parse_view(lines, start, end, view=view, default_defines=True, retired=retired)
            if retired:
                candidates[source.path] = (source, retired)
    if not candidates:
        return
    for path in _self_implemented_paths(package):
        candidate = candidates.get(path)
        if candidate is None:
            continue
        source, retired = candidate
        if not package.baseline:
            for number, text in retired:
                package._parse_findings.append(_retired_opener_finding(source, number, text))
        for item in source.items:
            if item.view == "Structure" and item.direction == "defines":
                item.direction, item.opener = None, "defines"


_ONE_LINE_POINTER_STUB = re.compile(
    r"^\s*\*\*([^\s*.]+)\.\*\*[ \t]+\*Superseded by\*[ \t]+([^\s*.]+)\s*$",
    re.IGNORECASE,
)


def _parse_decisions(source: SourceFile, lines: list[str]) -> None:
    current: Decision | None = None
    last_field: str | None = None
    for index, line in enumerate(lines):
        stub = _ONE_LINE_POINTER_STUB.fullmatch(line)
        if stub:
            successor = stub.group(2)
            source.decisions.append(
                Decision(
                    id=stub.group(1),
                    fields={"Superseded by": successor},
                    line=index + 1,
                    end_line=index + 1,
                    active=False,
                    successor=successor,
                )
            )
            current = None
            last_field = None
            continue
        entry = re.match(r"^\s*\*\*([^\s*.]+)\.(?:\s+(.+?))?\s*\*\*\s*$", line)
        if entry:
            current = Decision(
                id=entry.group(1),
                title=(entry.group(2) or "").strip(),
                line=index + 1,
                end_line=index + 1,
            )
            source.decisions.append(current)
            last_field = None
            continue
        if current is None:
            continue
        if not line.strip():
            current = None
            last_field = None
            continue
        current.end_line = index + 1
        field_match = re.match(r"^\s*\*([^*\n]+)\*[ \t]+(.*?)\s*$", line)
        if field_match:
            key = field_match.group(1).strip()
            value = field_match.group(2).strip()
            current.fields[key] = value
            last_field = key
        elif last_field:
            current.fields[last_field] += " " + line.strip()
        if current.fields:
            superseded = next(
                (value for key, value in current.fields.items() if key.lower() == "superseded by"),
                None,
            )
            if superseded is not None:
                current.active = False
                reference = re.search(r"\[([^\]]+)\]", superseded)
                current.successor = (reference.group(1) if reference else superseded.split()[0]).strip("`*_ .")
    for decision in source.decisions:
        decision.text = "".join(lines[decision.line - 1 : decision.end_line])


def _parse_source(package: Package, source: SourceFile) -> None:
    if source.kind == "target map":
        try:
            source.metadata = tomllib.loads(source.text)
        except tomllib.TOMLDecodeError as error:
            package._parse_findings.append(
                Finding("toml.syntax", "error", source.path, source.path, str(error), _toml_line(error))
            )
        return
    lines = source.text.splitlines(keepends=True)
    lines = _parse_front(package, source, lines)
    _validate_front(package, source)
    source.content = "".join(lines)
    if source.kind in {"decisions", "workspace decisions"}:
        _parse_decisions(source, lines)
    elif source.kind in {"header", "private header", "body"}:
        _parse_views(package, source, lines)


def _add_module(package: Package, path: str, name: str, location: str | None = None) -> Module:
    location = path if location is None else location
    module = Module(path=path, name=name, package_id=package.id, location=location)
    directory = package.root / location if location else package.root
    try:
        entries = sorted(directory.iterdir(), key=lambda entry: entry.name)
    except OSError as error:
        package._parse_findings.append(
            Finding("module.read", "error", location, location or ".", str(error))
        )
        entries = []
    for entry in entries:
        if entry.name.startswith(".") or not entry.is_file():
            continue
        relative = f"{location}/{entry.name}" if location else entry.name
        kind = _classify_file(relative)
        if kind is None:
            continue
        source = SourceFile(
            path=relative,
            kind=kind,
            text=_source_text(package, relative),
            module=path,
        )
        module.files.append(source)
        _parse_source(package, source)
    package.modules.append(module)
    return module


def _baseline_copy_root(package: Package, candidate: Path) -> bool:
    """Recognize a nested copy of the baseline package, not another package."""

    try:
        for filename in ("package.quoll.toml", "modules.quoll.toml"):
            left = (package.root / filename).read_bytes() if (package.root / filename).is_file() else None
            right = (candidate / filename).read_bytes() if (candidate / filename).is_file() else None
            if left != right:
                return False
        return True
    except OSError:
        return False


def _discover_modules(package: Package, member_paths: dict[str, str], baseline: bool = False) -> None:
    _add_module(package, "", package.name, "")
    for logical, location in member_paths.items():
        path = _logical_identity(logical)
        if not path:
            continue
        _add_module(package, path, path.rsplit("/", 1)[-1], location)

    # Source outside a mapped module is still parsed and checked: placing it in
    # a synthetic module keeps a bad reference from disappearing with the
    # placement error itself. Physical ancestors acquire no semantic identity.
    loaded = {source.path for source in package.files}
    unlisted: dict[str, list[str]] = {}
    workspace_roots = set()
    if package.workspace is not None:
        workspace_roots = {
            path
            for path in package.workspace.get("packages", [])
            if isinstance(path, str)
            and _valid_module_path(path)
            and (package.root / path / "package.quoll.toml").is_file()
        }
    for directory, dirnames, filenames in os.walk(package.root):
        dirnames[:] = sorted(name for name in dirnames if not name.startswith("."))
        relative_directory = Path(directory).relative_to(package.root)
        dirnames[:] = [
            name
            for name in dirnames
            if (relative_directory / name).as_posix() not in workspace_roots
            and not (
                baseline
                and _baseline_copy_root(package, Path(directory) / name)
            )
        ]
        for filename in sorted(filenames):
            if filename.startswith("."):
                continue
            path = Path(directory, filename).relative_to(package.root).as_posix()
            if path in loaded or _classify_file(path) is None:
                continue
            unlisted.setdefault(path.rsplit("/", 1)[0] if "/" in path else "", []).append(path)
    for module_path, paths in sorted(unlisted.items()):
        module = Module(
            path=module_path,
            name=module_path.rsplit("/", 1)[-1],
            package_id=package.id,
            location=module_path,
        )
        for path in paths:
            package._parse_findings.append(
                Finding(
                    "source.placement",
                    "error",
                    path,
                    path,
                    "source file is outside every mapped module directory",
                )
            )
            source = SourceFile(
                path=path,
                kind=_classify_file(path) or "file",
                text=_source_text(package, path),
                module=module_path,
            )
            module.files.append(source)
            _parse_source(package, source)
        package.modules.append(module)


def _error(findings: list[Finding], rule: str, path: str, subject: str, detail: str) -> None:
    findings.append(Finding(rule, "error", path, subject, detail))


def _exact_keys(
    findings: list[Finding],
    data: dict,
    expected: set[str],
    path: str,
    subject: str,
    optional: set[str] | None = None,
) -> None:
    optional = optional or set()
    for key in sorted(expected - set(data) - optional):
        _error(findings, f"{subject}.keys", path, key, "required key is missing")
    for key in sorted(set(data) - expected):
        _error(findings, f"{subject}.keys", path, key, "key is not allowed")


def _string_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _valid_native_identity(value: object) -> bool:
    """Check an unversioned native PURL's type and path/name shape only."""

    if not isinstance(value, str) or value != value.strip() or any(character.isspace() for character in value):
        return False
    if any(character in value for character in "@?#\\"):
        return False
    match = re.fullmatch(r"pkg:([a-z][a-z0-9.+-]*)/(.+)", value)
    if match is None:
        return False
    segments = match.group(2).split("/")
    return all(segments) and bool(segments[-1])


def _valid_native_path(value: object) -> bool:
    return value == "." or _valid_module_path(value)


def _toml_key_path(raw: str) -> tuple[str, ...] | None:
    """Decode one bare/quoted/dotted TOML key with the standard parser."""

    try:
        parsed = tomllib.loads(f"{raw} = 0")
    except tomllib.TOMLDecodeError:
        return None
    path: list[str] = []
    current = parsed
    while True:
        if len(current) != 1:
            return None
        key, value = next(iter(current.items()))
        path.append(key)
        if isinstance(value, dict) and value:
            current = value
            continue
        return tuple(path)


def _toml_without_noncode(source: str) -> str:
    """Mask TOML comments and multiline string data while retaining quoted keys."""

    characters = list(source)
    index = 0
    mode = "code"

    def mask(position: int) -> None:
        if characters[position] != "\n":
            characters[position] = " "

    while index < len(source):
        character = source[index]
        if mode == "comment":
            if character == "\n":
                mode = "code"
            else:
                mask(index)
            index += 1
            continue
        if mode in {"multiline-basic", "multiline-literal"}:
            delimiter = '"""' if mode == "multiline-basic" else "'''"
            if mode == "multiline-basic" and character == "\\":
                mask(index)
                if index + 1 < len(source):
                    mask(index + 1)
                index += 2
                continue
            if source.startswith(delimiter, index):
                for position in range(index, index + 3):
                    mask(position)
                index += 3
                mode = "code"
                continue
            mask(index)
            index += 1
            continue
        if mode in {"basic", "literal"}:
            if mode == "basic" and character == "\\" and index + 1 < len(source):
                index += 2
                continue
            if character == "\n":
                mode = "code"
            elif (mode == "basic" and character == '"') or (mode == "literal" and character == "'"):
                mode = "code"
            index += 1
            continue
        if character == "#":
            mask(index)
            mode = "comment"
            index += 1
            continue
        if source.startswith('"""', index) or source.startswith("'''", index):
            delimiter = source[index : index + 3]
            for position in range(index, index + 3):
                mask(position)
            mode = "multiline-basic" if delimiter == '"""' else "multiline-literal"
            index += 3
            continue
        if character == '"':
            mode = "basic"
        elif character == "'":
            mode = "literal"
        index += 1
    return "".join(characters)


def _noninline_realization_form(source: str) -> bool:
    """Reject dotted assignments and every quoted/unquoted nested-table variant."""

    source = _toml_without_noncode(source)
    table: tuple[str, ...] = ()
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("[["):
            closing = stripped.rfind("]]")
            if closing >= 2:
                table = _toml_key_path(stripped[2:closing]) or ()
                if table and table[0] == "realizations" and table != ("realizations",):
                    return True
                continue
        if stripped.startswith("["):
            closing = stripped.rfind("]")
            if closing >= 1:
                table = _toml_key_path(stripped[1:closing]) or ()
                if table and table[0] == "realizations" and table != ("realizations",):
                    return True
                continue
        raw_key = _toml_assignment_key(line)
        if raw_key is None:
            continue
        key = _toml_key_path(raw_key.strip())
        if not key:
            continue
        path = (*table, *key)
        if not path or path[0] != "realizations":
            continue
        if path == ("realizations",):
            return True
        if table == ("realizations",) and len(key) == 1:
            value = line[len(raw_key) + 1 :].strip()
            if value.startswith("{"):
                continue
        if path and path[0] == "realizations":
            return True
    return False


def _validate_realizations(package: Package, findings: list[Finding]) -> None:
    path = "package.quoll.toml"
    data = package.manifest or {}
    if "realizations" not in data:
        return
    realizations = data["realizations"]
    if not isinstance(realizations, dict):
        _error(findings, "manifest.type", path, "realizations", "value must be a table of named inline compositions")
        return
    try:
        source = (package.root / path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        source = ""
    if _noninline_realization_form(source):
        _error(findings, "manifest.realizations", path, "realizations", "each realization value must be one inline composition, not dotted keys or nested tables")
    for alias, composition in realizations.items():
        subject = f"realizations.{alias}"
        if not _SEMANTIC_IDENTIFIER.fullmatch(alias):
            _error(findings, "manifest.realization-alias", path, str(alias), "realization alias is not a lowercase ASCII identifier")
        if not isinstance(composition, dict):
            _error(findings, "manifest.type", path, subject, "value must be an inline table with root and members")
            continue
        _exact_keys(findings, composition, {"root", "members"}, path, subject)
        if not _valid_native_identity(composition.get("root")):
            _error(findings, "manifest.realization", path, f"{subject}.root", "root must be one unversioned native Package URL")
        members = composition.get("members")
        if not isinstance(members, list) or not members or any(not isinstance(member, dict) for member in members):
            _error(findings, "manifest.realization", path, f"{subject}.members", "members must be a nonempty array of inline tables")
            continue
        for index, member in enumerate(members):
            member_subject = f"{subject}.members[{index}]"
            _exact_keys(findings, member, {"native", "profile", "path"}, path, member_subject)
            if not _valid_native_identity(member.get("native")):
                _error(findings, "manifest.realization", path, f"{member_subject}.native", "native must be one unversioned native Package URL")
            profile = member.get("profile")
            if not isinstance(profile, str) or not profile or profile != profile.strip():
                _error(findings, "manifest.realization", path, f"{member_subject}.profile", "profile must be one nonempty trimmed string")
            if not _valid_native_path(member.get("path")):
                _error(findings, "manifest.realization", path, f"{member_subject}.path", "path must be '.' or a canonical package-relative native directory")


def _validate_manifest(package: Package, findings: list[Finding]) -> None:
    path = "package.quoll.toml"
    data = package.manifest
    if data is None:
        return
    _exact_keys(
        findings,
        data,
        {"id", "edition", "description", "dependencies", "realizations"},
        path,
        "manifest",
        optional={"realizations"},
    )
    for key in ("id", "edition", "description"):
        if key in data and not isinstance(data[key], str):
            _error(findings, "manifest.type", path, key, "value must be a string")
    if "dependencies" in data and not _string_list(data["dependencies"]):
        _error(findings, "manifest.type", path, "dependencies", "value must be a list of selectors")
    package_id = data.get("id")
    if isinstance(package_id, str):
        try:
            _validate_package_id(package_id)
        except ValueError as error:
            _error(findings, "manifest.id", path, "id", str(error))
    edition = data.get("edition")
    if isinstance(edition, str) and not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", edition):
        _error(findings, "manifest.edition", path, "edition", "edition must be a quoted X.Y.Z version")
    selectors: list[Selector] = []
    dependencies = data.get("dependencies", [])
    if isinstance(dependencies, list):
        for index, raw in enumerate(dependencies):
            if not isinstance(raw, str):
                continue
            try:
                selectors.append(parse_selector(raw))
            except ValueError as error:
                _error(findings, "manifest.selector", path, f"dependencies[{index}]", str(error))
    seen: dict[tuple[str, int], Selector] = {}
    for selector in selectors:
        if selector.series in seen:
            _error(
                findings,
                "manifest.duplicate",
                path,
                selector.id,
                f"multiple selectors for major series v{selector.major}",
            )
        else:
            seen[selector.series] = selector
    package.dependencies = selectors
    _validate_realizations(package, findings)


def _validate_membership(package: Package, findings: list[Finding]) -> None:
    path = "modules.quoll.toml"
    data = package.membership
    if data is None:
        return
    _exact_keys(findings, data, {"modules"}, path, "modules")
    modules = data.get("modules")
    if not isinstance(modules, dict):
        _error(findings, "modules.type", path, "modules", "value must be a logical-path to physical-directory table")
        return
    seen_locations: dict[str, str] = {}
    for logical, location in modules.items():
        subject = f"modules.{logical}"
        if not _valid_logical_module_path(logical):
            _error(findings, "modules.path", path, subject, "logical path must be nonempty, dotted lowercase identifiers")
        if not isinstance(location, str) or not _valid_module_path(location):
            _error(findings, "modules.path", path, subject, "physical directory must be canonical and package-relative")
            continue
        if location in seen_locations:
            _error(findings, "modules.duplicate", path, subject, f"physical directory is already mapped by {seen_locations[location]}")
        else:
            seen_locations[location] = logical


_PROJECTIONS = {"interface", "body"}
_NATIVE_ATTACHMENT_RE = re.compile(r"#n(?:\(([^()]*)\))?=([^\s]+)$")
_NATIVE_OCCURRENCE_RE = re.compile(r"n(?:\(([^()]*)\))?:(.*)$", re.DOTALL)


def _native_marker(value: str) -> bool:
    return value.startswith("n:") or value.startswith("n(")


def _split_native_projection(value: str) -> tuple[str, str | None]:
    if not isinstance(value, str) or not value or value != value.strip() or any(character in value for character in "\r\n"):
        raise ValueError("native locator must be one nonempty trimmed string")
    if "@" not in value:
        return value, None
    base, selector = value.rsplit("@", 1)
    # Scoped or otherwise opaque profile paths containing slashes are not
    # mistaken for the two profile-neutral terminal projections.
    if "/" in selector or "\\" in selector:
        return value, None
    if not base or selector not in _PROJECTIONS:
        raise ValueError(f"unknown native structural selector @{selector}; only @interface and @body are supported")
    if re.search(r"@(?:interface|body)$", base):
        raise ValueError("native locator admits exactly one terminal @interface or @body projection")
    return base, selector


def _validate_native_target(value: str) -> None:
    """Keep a native write target inside its module without parsing its profile grammar."""

    base, _projection = _split_native_projection(value)
    if base.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", base):
        raise ValueError("native target must be module-relative, not absolute")
    depth = 0
    for segment in base.replace("\\", "/").split("/"):
        if segment in {"", "."}:
            continue
        if segment == "..":
            depth -= 1
            if depth < 0:
                raise ValueError("native target must not escape its module through a parent segment")
        else:
            depth += 1


def parse_native_attachment(
    raw: str,
    *,
    path: str = "",
    line: int = 0,
    owner: str = "",
    enclosing: str | None = None,
) -> NativeAttachment:
    match = _NATIVE_ATTACHMENT_RE.fullmatch(raw)
    if match is None:
        raise ValueError("attachment must be #n=<ref> or #n(<realization>)=<ref>")
    alias, locator = match.groups()
    if alias is not None and not _SEMANTIC_IDENTIFIER.fullmatch(alias):
        raise ValueError("realization alias is not a lowercase ASCII identifier")
    _base, projection = _split_native_projection(locator)
    return NativeAttachment(raw, locator, alias, projection, path, line, owner, enclosing)


def parse_native_occurrence(
    raw: str,
    *,
    path: str = "",
    line: int = 0,
) -> NativeOccurrence:
    match = _NATIVE_OCCURRENCE_RE.fullmatch(raw)
    if match is None:
        raise ValueError("native occurrence must be [n:<ref>] or [n(<realization>):<ref>]")
    alias, locator = match.groups()
    if alias is not None and not _SEMANTIC_IDENTIFIER.fullmatch(alias):
        raise ValueError("realization alias is not a lowercase ASCII identifier")
    if not locator:
        raise ValueError("native occurrence locator is empty")
    _base, projection = _split_native_projection(locator)
    return NativeOccurrence(raw, locator, alias, projection, path, line)


def extract_native_occurrences(text: str, *, path: str = "", line_offset: int = 0) -> list[NativeOccurrence]:
    """Extract native occurrences without admitting them to semantic resolution."""

    masked = _mask_literals(text)
    result: list[NativeOccurrence] = []
    for match in re.finditer(r"\[([^\[\]\n]+)\](?!\()", masked):
        value = match.group(1).strip()
        if not _native_marker(value):
            continue
        line = line_offset + masked.count("\n", 0, match.start()) + 1
        try:
            result.append(parse_native_occurrence(value, path=path, line=line))
        except ValueError:
            # Structural validation reports the malformed reserved marker.
            continue
    return result


def _active_regions(source: SourceFile) -> list[tuple[str, int]]:
    if source.kind not in {"decisions", "workspace decisions"}:
        return [(source.content, 0)]
    lines = source.content.splitlines(keepends=True)
    return [
        ("".join(lines[decision.line - 1 : decision.end_line]), decision.line - 1)
        for decision in source.decisions
        if decision.active
    ]


def _attachment_tokens(source: SourceFile) -> list[tuple[str, int, str]]:
    owners: dict[int, str] = {
        item.end_line: item.name
        for item in source.items
    }
    owners.update({
        decision.end_line: decision.id
        for decision in source.decisions
        if decision.active
    })
    lines = source.content.splitlines()
    result: list[tuple[str, int, str]] = []
    for line, owner in owners.items():
        if not 1 <= line <= len(lines):
            continue
        raw = lines[line - 1].rstrip("\r\n")
        match = re.search(r"(?:^| )((?:#\S+)(?: #\S+)*)[ \t]*$", raw)
        if match is None:
            continue
        for token in match.group(1).split():
            if token == "#n" or token.startswith(("#n=", "#n(")):
                result.append((token, line, owner))
    return result


def native_attachments(source: SourceFile) -> list[NativeAttachment]:
    result: list[NativeAttachment] = []
    for token, line, owner in _attachment_tokens(source):
        try:
            result.append(parse_native_attachment(token, path=source.path, line=line, owner=owner, enclosing=source.kind))
        except ValueError:
            continue
    return result


def _validate_native_forms(package: Package, findings: list[Finding]) -> None:
    manifest = package.manifest or {}
    realizations = manifest.get("realizations", {})
    aliases = set(realizations) if isinstance(realizations, dict) else set()
    for source in package.files:
        if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
            continue
        for token, line, owner in _attachment_tokens(source):
            try:
                attachment = parse_native_attachment(token, path=source.path, line=line, owner=owner)
            except ValueError as error:
                findings.append(Finding("native.attachment", "error", source.path, token, str(error), line))
                continue
            if attachment.realization is not None and attachment.realization not in aliases:
                findings.append(Finding("native.alias", "error", source.path, attachment.realization, "realization alias is not declared in package.quoll.toml", line))
        for text, offset in _active_regions(source):
            masked = _mask_literals(text)
            for match in re.finditer(r"\[([^\[\]\n]+)\](?!\()", masked):
                value = match.group(1).strip()
                if not _native_marker(value):
                    continue
                line = offset + masked.count("\n", 0, match.start()) + 1
                try:
                    occurrence = parse_native_occurrence(value, path=source.path, line=line)
                except ValueError as error:
                    findings.append(Finding("native.occurrence", "error", source.path, value, str(error), line))
                    continue
                if occurrence.realization is not None and occurrence.realization not in aliases:
                    findings.append(Finding("native.alias", "error", source.path, occurrence.realization, "realization alias is not declared in package.quoll.toml", line))


def parse_structural_locator(package: Package, value: str) -> StructuralLocator:
    """Resolve a fully qualified structural designation without public sight."""

    if not isinstance(value, str) or not value or value != value.strip() or any(character in value for character in "[]\r\n"):
        raise ValueError("structural source must be one nonempty trimmed locator")
    if value.count("@") > 1:
        raise ValueError("structural source admits at most one @interface or @body selector")
    if "@" in value:
        base, selected = value.split("@", 1)
        selected_parts = selected.split(".", 1)
        projection = selected_parts[0]
        item_name = selected_parts[1] if len(selected_parts) == 2 else None
        if projection not in _PROJECTIONS or item_name == "":
            raise ValueError(f"unknown structural selector @{projection}; only @interface and @body are supported")
    else:
        base, projection, item_name = value, None, None
    prefix = package.name + "."
    if base == package.name:
        remainder = ""
    elif base.startswith(prefix):
        remainder = base[len(prefix) :]
    else:
        raise ValueError(f"structural source must be fully qualified with package name {package.name}")
    if remainder and any(not part or part != part.strip() for part in remainder.split(".")):
        raise ValueError("structural source has an empty or untrimmed path segment")
    modules = package.module_map

    def selected_item(source: SourceFile, name: str | None) -> None:
        if name is None:
            return
        matches = [item for item in source.items if item.name == name]
        if len(matches) != 1:
            raise ValueError("structural source item is missing or ambiguous")

    if projection is not None:
        module_path = _logical_identity(remainder)
        module = modules.get(module_path)
        if module is None:
            raise ValueError("structural source module is not declared")
        if projection == "body":
            sources = [candidate for candidate in module.files if candidate.kind == "body"]
            kind = "body"
            interface_name = None
            selection = "implementation"
        else:
            sources = [
                candidate
                for candidate in module.files
                if candidate.kind == "header" and _semantic_stem(candidate) == module.name
            ]
            kind = "interface"
            interface_name = module.name
            selection = "contract"
        if len(sources) != 1:
            raise ValueError(f"structural source {projection} artifact is missing or ambiguous")
        source = sources[0]
        selected_item(source, item_name)
        return StructuralLocator(
            value, package.id, module_path, kind, interface_name, item_name, selection
        )

    candidates: list[StructuralLocator] = []
    failures: list[ValueError] = []
    module_path = _logical_identity(remainder)
    if module_path in modules:
        candidates.append(StructuralLocator(value, package.id, module_path, "module"))

    for module in package.modules:
        logical = _logical_display(module.path)
        if not logical:
            tail = remainder.split(".") if remainder else []
        elif remainder.startswith(logical + "."):
            tail = remainder[len(logical) + 1 :].split(".")
        else:
            continue
        if len(tail) not in {1, 2} or tail[0] == "default":
            continue
        interface_name = tail[0]
        sources = [
            candidate
            for candidate in module.files
            if candidate.kind in {"header", "private header"}
            and _semantic_stem(candidate) == interface_name
        ]
        if len(sources) != 1:
            if sources:
                failures.append(ValueError("structural source interface is ambiguous"))
            continue
        continued_item = tail[1] if len(tail) == 2 else None
        try:
            selected_item(sources[0], continued_item)
        except ValueError as error:
            failures.append(error)
            continue
        candidates.append(
            StructuralLocator(
                value, package.id, module.path, "interface", interface_name, continued_item
            )
        )
    unique = list(dict.fromkeys(candidates))
    if failures:
        # A successful interpretation never suppresses another matching
        # interpretation whose selected item or interface is not established.
        raise failures[0]
    if len(unique) == 1:
        return unique[0]
    if len(unique) > 1:
        raise ValueError("structural source target is ambiguous")
    raise ValueError("structural source does not identify a declared module or provided interface")


def _binding_candidates(package: Package, module: Module, entry: dict) -> list[tuple[str, str]]:
    manifest = package.manifest or {}
    realizations = manifest.get("realizations", {})
    if not isinstance(realizations, dict):
        return []
    selected_alias = entry.get("realization")
    selected_member = entry.get("member")
    result: list[tuple[str, str]] = []
    for alias, composition in realizations.items():
        if selected_alias is not None and alias != selected_alias:
            continue
        if not isinstance(composition, dict) or not isinstance(composition.get("members"), list):
            continue
        for member in composition.get("members", []):
            if not isinstance(member, dict):
                continue
            native = member.get("native")
            if selected_member is not None and native != selected_member:
                continue
            if selected_member is None:
                location = member.get("path")
                if location != "." and (
                    not isinstance(location, str)
                    or not (module.location == location or module.location.startswith(location + "/"))
                ):
                    continue
            if isinstance(native, str):
                result.append((alias, native))
    return result


def _validate_target_map(package: Package, module: Module, source: SourceFile, findings: list[Finding]) -> None:
    data = source.metadata
    if data is None:
        return
    _exact_keys(findings, data, {"mappings"}, source.path, "target-map")
    mappings = data.get("mappings")
    if not isinstance(mappings, list) or any(not isinstance(entry, dict) for entry in mappings):
        _error(findings, "target-map.type", source.path, "mappings", "value must be an array of tables")
        return
    manifest = package.manifest or {}
    realizations = manifest.get("realizations", {})
    aliases = set(realizations) if isinstance(realizations, dict) else set()
    native_members = {
        member.get("native")
        for composition in realizations.values()
        if isinstance(composition, dict) and isinstance(composition.get("members"), list)
        for member in composition["members"]
        if isinstance(member, dict) and isinstance(member.get("native"), str)
    } if isinstance(realizations, dict) else set()
    seen_ids: set[str] = set()
    for index, entry in enumerate(mappings):
        subject = f"mappings[{index}]"
        _exact_keys(
            findings,
            entry,
            {"id", "sources", "targets", "realization", "member"},
            source.path,
            subject,
            optional={"realization", "member"},
        )
        identifier = entry.get("id")
        if not isinstance(identifier, str) or not identifier or identifier != identifier.strip():
            _error(findings, "target-map.id", source.path, f"{subject}.id", "id must be one nonempty trimmed module-local string")
        elif identifier in seen_ids:
            _error(findings, "target-map.id", source.path, identifier, "mapping id is not unique within this module")
        else:
            seen_ids.add(identifier)
        for key in ("sources", "targets"):
            values = entry.get(key)
            if not _string_list(values) or not values or any(not value or value != value.strip() for value in values):
                _error(findings, "target-map.type", source.path, f"{subject}.{key}", f"{key} must be a nonempty array of nonempty trimmed strings")
        for raw in entry.get("sources", []) if _string_list(entry.get("sources")) else []:
            try:
                parse_structural_locator(package, raw)
            except ValueError as error:
                _error(findings, "target-map.source", source.path, raw, str(error))
        for raw in entry.get("targets", []) if _string_list(entry.get("targets")) else []:
            try:
                _validate_native_target(raw)
            except ValueError as error:
                _error(findings, "target-map.target", source.path, raw, str(error))
        alias = entry.get("realization")
        member = entry.get("member")
        invalid_binding = False
        if alias is not None and (not isinstance(alias, str) or alias not in aliases):
            _error(findings, "target-map.binding", source.path, f"{subject}.realization", "realization alias is not declared in package.quoll.toml")
            invalid_binding = True
        if member is not None and (not isinstance(member, str) or member not in native_members):
            _error(findings, "target-map.binding", source.path, f"{subject}.member", "native member is not declared in package.quoll.toml")
            invalid_binding = True
        if invalid_binding:
            continue
        candidates = _binding_candidates(package, module, entry)
        if alias is not None and member is not None and len(candidates) != 1:
            _error(findings, "target-map.binding", source.path, identifier if isinstance(identifier, str) else subject, "realization and member do not form one declared composition")
        elif len(candidates) > 1:
            choices = ", ".join(f"{name}:{native}" for name, native in candidates)
            findings.append(Finding("target-map.binding", "review", source.path, identifier if isinstance(identifier, str) else subject, f"optional binding inference is ambiguous; operation evidence must select among {choices}"))
        elif not candidates:
            findings.append(Finding("target-map.binding", "review", source.path, identifier if isinstance(identifier, str) else subject, "optional binding inference is unresolved; operation evidence must supply the realization and native member"))


def _validate_target_maps(package: Package, findings: list[Finding]) -> None:
    for module in package.modules:
        for source in module.files:
            if source.kind == "target map":
                _validate_target_map(package, module, source, findings)
            elif source.kind == "target lock":
                _error(findings, "target-map.lock", source.path, source.path, "0.8.0 has no target-map.lock.quoll.toml or persistent realization evidence registry")


def parse_locator(value: str) -> Locator:
    """Parse a source locator without accessing its repository."""

    if not isinstance(value, str) or "@" not in value or any(c.isspace() for c in value):
        raise ValueError("locator must be repository[/package-path]@request")
    location, request = value.rsplit("@", 1)
    if not request or any(character in request for character in "/?#\\"):
        raise ValueError("locator request must be a nonempty version or committish")
    if any(character in location for character in "?#\\"):
        raise ValueError("locator repository or package path contains an invalid character")
    scheme = ""
    rest = location
    scheme_match = re.match(r"^(https?)://(.+)$", location)
    if scheme_match:
        scheme = scheme_match.group(1) + "://"
        rest = scheme_match.group(2)
    elif "://" in location:
        raise ValueError("locator scheme must be HTTP or HTTPS")
    segments = rest.split("/")
    if len(segments) < 2 or any(not segment for segment in segments):
        raise ValueError("locator repository path is incomplete")
    host = segments[0]
    if ":" in host or host.startswith("-"):
        raise ValueError("locator host is invalid")
    hostless_github = not scheme and "." not in host and host.lower() != "github.com"
    git_indices = [index for index, segment in enumerate(segments) if segment.endswith(".git")]
    if hostless_github:
        repository_segments = ["github.com", *segments[:2]]
        package_segments = segments[2:]
    elif git_indices:
        boundary = git_indices[0]
        if boundary < 1:
            raise ValueError("invalid .git repository boundary")
        repository_segments = segments[: boundary + 1]
        package_segments = segments[boundary + 1 :]
    else:
        if host.lower() != "github.com" or len(segments) < 3:
            raise ValueError("shorthand locator must be [github.com/]owner/repository")
        repository_segments = segments[:3]
        package_segments = segments[3:]
    if any(segment in {".", ".."} for segment in package_segments):
        raise ValueError("locator package path is not canonical")
    package_path = "/".join(package_segments)
    repository = scheme + "/".join(repository_segments)
    return Locator(value, repository, package_path, request)


def _validate_lock(package: Package, findings: list[Finding]) -> None:
    path = "package.lock.quoll.toml"
    data = package.lock
    if data is None:
        return
    _exact_keys(findings, data, {"dependencies"}, path, "lock")
    dependencies = data.get("dependencies")
    if not isinstance(dependencies, list) or any(not isinstance(entry, dict) for entry in dependencies):
        _error(findings, "lock.type", path, "dependencies", "value must be an array of tables")
        return
    for index, entry in enumerate(dependencies):
        subject = f"dependencies[{index}]"
        _exact_keys(findings, entry, {"id", "hash", "sources"}, path, subject)
        selector: Selector | None = None
        raw_id = entry.get("id")
        if not isinstance(raw_id, str):
            _error(findings, "lock.type", path, f"{subject}.id", "value must be an exact selector")
        else:
            try:
                selector = parse_selector(raw_id)
                if not selector.exact:
                    _error(findings, "lock.selector", path, f"{subject}.id", "partial selector is not allowed in a lock")
            except ValueError as error:
                _error(findings, "lock.selector", path, f"{subject}.id", str(error))
        digest = entry.get("hash")
        if not isinstance(digest, str) or not re.fullmatch(r"1220[0-9a-f]{64}", digest):
            _error(findings, "lock.hash", path, f"{subject}.hash", "hash must be 1220 plus 64 lowercase hexadecimal digits")
        sources = entry.get("sources")
        if not isinstance(sources, list) or any(not isinstance(source, dict) for source in sources):
            _error(findings, "lock.type", path, f"{subject}.sources", "value must be an array of tables")
            continue
        if not sources:
            _error(findings, "lock.sources", path, f"{subject}.sources", "at least one source is required")
        for source_index, source in enumerate(sources):
            source_subject = f"{subject}.sources[{source_index}]"
            expected = {"locator", "commit"} | ({"tag"} if selector and selector.release else set())
            _exact_keys(findings, source, expected, path, source_subject)
            commit = source.get("commit")
            if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
                _error(findings, "lock.commit", path, f"{source_subject}.commit", "commit must be 40 lowercase hexadecimal characters")
            raw_locator = source.get("locator")
            locator: Locator | None = None
            if not isinstance(raw_locator, str):
                _error(findings, "lock.type", path, f"{source_subject}.locator", "value must be a string")
            else:
                try:
                    locator = parse_locator(raw_locator)
                except ValueError as error:
                    _error(findings, "lock.locator", path, f"{source_subject}.locator", str(error))
            tag = source.get("tag")
            if selector and selector.development and "tag" in source:
                _error(findings, "lock.tag", path, f"{source_subject}.tag", "development sources must not have a tag")
            if selector and selector.release:
                expected_tag = selector.version
                if locator and locator.package_path:
                    expected_tag = f"{locator.package_path}/{selector.version}"
                if not isinstance(tag, str) or tag != expected_tag:
                    _error(findings, "lock.tag", path, f"{source_subject}.tag", f"release tag must be {expected_tag}")


def _validate_workspace(package: Package, findings: list[Finding]) -> None:
    path = "workspace.quoll.toml"
    data = package.workspace
    if data is None:
        return
    _exact_keys(findings, data, {"packages", "edition", "description"}, path, "workspace")
    if "description" in data and not isinstance(data["description"], str):
        _error(findings, "workspace.type", path, "description", "value must be a string")
    edition = data.get("edition")
    if "edition" in data and not isinstance(edition, str):
        _error(findings, "workspace.type", path, "edition", "value must be a string")
    if edition != CURRENT_EDITION:
        _error(findings, "workspace.edition", path, "edition", "every current and baseline workspace requires exactly 0.8.0")
    packages = data.get("packages")
    if not _string_list(packages):
        _error(findings, "workspace.type", path, "packages", "value must be a list of workspace-relative paths")
        return
    seen: set[str] = set()
    for index, member in enumerate(packages):
        subject = f"packages[{index}]"
        if not _valid_module_path(member):
            _error(findings, "workspace.path", path, subject, "member path must be canonical and workspace-relative")
        if member in seen:
            _error(findings, "workspace.duplicate", path, subject, "member path is listed more than once")
        seen.add(member)


def validate_structured(package: Package) -> list[Finding]:
    """Return all structured findings for an already discovered package."""

    findings = list(package._parse_findings)
    if package.manifest is None and package.workspace is not None:
        _validate_workspace(package, findings)
        return _sorted_findings(findings)
    for filename, rule in (
        ("package.quoll.toml", "manifest.required"),
        ("package.lock.quoll.toml", "lock.required"),
    ):
        if not (package.root / filename).is_file():
            _error(findings, rule, filename, filename, "required package file is missing")
    _validate_manifest(package, findings)
    _validate_membership(package, findings)
    _validate_lock(package, findings)
    _validate_native_forms(package, findings)
    _validate_target_maps(package, findings)
    if package.workspace is not None:
        _validate_workspace(package, findings)
    return _sorted_findings(findings)


def _load_related_decisions(package: Package) -> None:
    """Load only the decision collection of a workspace declaring this package."""

    if package.workspace is not None:
        return
    package_root = package.root.resolve()
    for ancestor in package.root.parents:
        manifest_path = ancestor / "workspace.quoll.toml"
        if not manifest_path.is_file():
            continue
        try:
            with manifest_path.open("rb") as stream:
                workspace = tomllib.load(stream)
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        members = workspace.get("packages", [])
        if not isinstance(members, list) or not any(
            isinstance(member, str)
            and _valid_module_path(member)
            and (ancestor / member).resolve() == package_root
            for member in members
        ):
            continue
        if workspace.get("edition") != CURRENT_EDITION:
            package._parse_findings.append(
                Finding(
                    "workspace.edition",
                    "error",
                    str(manifest_path),
                    "edition",
                    "related workspace decisions require workspace edition 0.8.0 before front parsing",
                )
            )
            return
        decision_path = ancestor / "workspace.decisions.md"
        try:
            text = decision_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return
        source = SourceFile(
            path=str(decision_path),
            kind="workspace decisions",
            text=text,
            module="<workspace>",
        )
        lines = _parse_front(package, source, text.splitlines(keepends=True))
        _validate_front(package, source)
        source.content = "".join(lines)
        _parse_decisions(source, lines)
        package.related_decisions.append(
            (Module(path="<workspace>", name="workspace", files=[source]), source)
        )
        return


def _edition_role_valid(package: Package, baseline: bool, workspace_only: bool) -> bool:
    """Validate the package or workspace edition before source/front discovery."""

    data = package.workspace if workspace_only else package.manifest
    edition = data.get("edition") if data else None
    if edition == CURRENT_EDITION:
        return True
    path = "workspace.quoll.toml" if workspace_only else "package.quoll.toml"
    rule = "workspace.edition" if workspace_only else "manifest.edition"
    role = "baseline" if baseline else "current"
    if not isinstance(edition, str):
        detail = f"a quoted edition 0.8.0 is required for every {role} package or workspace"
    elif not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", edition):
        detail = f"edition is malformed; every {role} package or workspace requires exactly 0.8.0"
    else:
        detail = f"unsupported {role} edition {edition}; only 0.8.0 is supported"
    package._parse_findings.append(
        Finding(rule, "error", path, "edition", detail)
    )
    return False


def load_package(root: str | os.PathLike[str], baseline: bool = False) -> Package:
    """Discover a current 0.8.0 package or an explicit verification baseline."""

    root_path = Path(root)
    package = Package(root=root_path, name=root_path.name, baseline=baseline)
    package.manifest = _read_toml(package, "package.quoll.toml")
    package.workspace = _read_toml(package, "workspace.quoll.toml")
    workspace_only = package.manifest is None and (root_path / "workspace.quoll.toml").is_file()
    if package.manifest and isinstance(package.manifest.get("id"), str):
        package.id = package.manifest["id"]
        package.name = package.id.rsplit("/", 1)[-1]
    if package.manifest and isinstance(package.manifest.get("edition"), str):
        package.edition = package.manifest["edition"]
    elif workspace_only and package.workspace and isinstance(package.workspace.get("edition"), str):
        package.edition = package.workspace["edition"]
    if not _edition_role_valid(package, baseline, workspace_only):
        package.findings = validate_structured(package)
        return package

    package.membership = _read_toml(package, "modules.quoll.toml")
    package.lock = _read_toml(package, "package.lock.quoll.toml")
    if workspace_only and package.workspace and isinstance(package.workspace.get("packages"), list):
        for member_path in package.workspace["packages"]:
            if isinstance(member_path, str) and _valid_module_path(member_path):
                package.workspace_members.append(
                    load_package(root_path / member_path, baseline=baseline)
                )
    members: dict[str, str] = {}
    if package.membership and isinstance(package.membership.get("modules"), dict):
        members = {
            logical: location
            for logical, location in package.membership["modules"].items()
            if _valid_logical_module_path(logical)
            and isinstance(location, str)
            and _valid_module_path(location)
        }
    _discover_modules(package, members, baseline=baseline)
    _retire_self_defines(package)
    if not workspace_only:
        _load_related_decisions(package)
    package.findings = validate_structured(package)
    return package


def discover_package(root: str | os.PathLike[str], baseline: bool = False) -> Package:
    """Public discovery entry point; parsing errors remain package findings."""

    return load_package(root, baseline=baseline)


def structured_findings(
    root: str | os.PathLike[str] | Package, baseline: bool = False
) -> list[Finding]:
    if isinstance(root, Package):
        return validate_structured(root)
    return load_package(root, baseline=baseline).findings


def _mask_code_spans(text: str) -> str:
    characters = list(text)
    index = 0
    while index < len(text):
        if text[index] != "`":
            index += 1
            continue
        run = len(text[index:]) - len(text[index:].lstrip("`"))
        delimiter = "`" * run
        closing = text.find(delimiter, index + run)
        if closing < 0:
            index += run
            continue
        for position in range(index, closing + run):
            if characters[position] != "\n":
                characters[position] = " "
        index = closing + run
    return "".join(characters)


def _mask_literals(text: str) -> str:
    """Blank code and literal fences while retaining every admitted view block."""

    lines = text.splitlines(keepends=True)
    output = list(lines)
    view_openings = {start - 1 for _view, start, _end in _view_blocks(lines)}
    fence: str | None = None
    fence_is_view = False
    for index, line in enumerate(lines):
        marker = _fence_marker(line)
        if marker is not None:
            if fence is None:
                fence = marker
                fence_is_view = index in view_openings
                output[index] = "\n" if line.endswith("\n") else ""
                continue
            if _is_fence_close(line, fence):
                fence = None
                output[index] = "\n" if line.endswith("\n") else ""
                continue
            if not fence_is_view:
                output[index] = "\n" if line.endswith("\n") else ""
                continue
        if fence is not None and not fence_is_view:
            output[index] = "\n" if line.endswith("\n") else ""
        elif re.match(r"^\s*(?:[-*+]|\d+[.)])\s+\[[ xX]\]", line):
            output[index] = re.sub(r"\[[ xX]\]", "   ", line, count=1)
    return _mask_code_spans("".join(output))


def extract_refs(text: str | SourceFile, with_lines: bool = False):
    """Extract bracketed names, excluding code spans and literal fenced blocks."""

    if isinstance(text, SourceFile):
        text = text.content or text.text
    masked = _mask_literals(text)
    references = []
    for match in re.finditer(r"\[([^\[\]\n]+)\](?!\()", masked):
        name = match.group(1).strip()
        if not name or _native_marker(name):
            continue
        if with_lines:
            references.append((name, masked.count("\n", 0, match.start()) + 1))
        else:
            references.append(name)
    return references


# The semantic checker is deliberately self-contained.  It consumes the parsed
# source above and never resolves or loads dependencies itself.
@dataclass(eq=False)
class _SemanticInterface:
    package: Package
    module: Module
    source: SourceFile
    name: str
    default: bool
    includes: list["_SemanticInterface"] = field(default_factory=list)
    implements: list["_SemanticInterface"] = field(default_factory=list)

    @property
    def kind(self) -> str | None:
        value = self.source.front.get("kind")
        return value if isinstance(value, str) else None

    @property
    def public(self) -> bool:
        return self.source.kind == "header"

    @property
    def root_public(self) -> bool:
        return self.public and self.module.path == ""


@dataclass(eq=False)
class _SemanticTarget:
    kind: str
    package: Package
    name: str
    module: Module | None = None
    interface: _SemanticInterface | None = None
    item: Item | None = None
    decision: Decision | None = None
    source: SourceFile | None = None
    dependency: Selector | None = None
    external: bool = False
    paired_half: bool = False
    exposure: _SemanticExposure | None = None
    exposure_chain: tuple[_SemanticExposure, ...] = ()


@dataclass
class _SemanticSite:
    source: SourceFile
    module: Module
    reference: str
    line: int
    context: str
    owner: _SemanticInterface | None = None
    in_item: bool = False
    item: Item | None = None


@dataclass
class _SemanticResolution:
    targets: list[_SemanticTarget] = field(default_factory=list)
    status: str = "ok"
    detail: str = ""
    edition: bool = False


@dataclass
class _SemanticAlias:
    name: str
    value: str
    source: SourceFile
    purl: bool
    selectors: list[Selector] = field(default_factory=list)
    derived: bool = False
    prelude: bool = False


@dataclass(eq=False)
class _SemanticExposure:
    module: Module
    source: SourceFile
    key: tuple[str, ...]
    value: str
    line: int
    resolution: _SemanticResolution | None = None
    dependencies: set["_SemanticExposure"] = field(default_factory=set)

    @property
    def name(self) -> str:
        return ".".join(self.key)

    @property
    def target(self) -> _SemanticTarget | None:
        if self.resolution is None or self.resolution.status != "ok" or len(self.resolution.targets) != 1:
            return None
        return self.resolution.targets[0]


@dataclass(frozen=True)
class PublicUnit:
    """One self-contained canonical source file needed by an external reader."""

    identity: str
    path: str
    locator: str
    package_id: str
    dependencies: tuple[str, ...] = ()
    exposures: tuple[str, ...] = ()
    edition: str = CURRENT_EDITION
    text: str = ""


@dataclass(frozen=True)
class PublicModule:
    """An exposed module's identity and directory place, without its contents."""

    identity: str
    path: str
    locator: str
    package_id: str
    name: str


@dataclass(frozen=True)
class PublicReading:
    """A deterministic, bounded canonical public-reader input."""

    units: tuple[PublicUnit, ...]
    dependencies: tuple[str, ...]
    modules: tuple[PublicModule, ...] = ()

    @property
    def paths(self) -> tuple[str, ...]:
        return tuple(unit.path for unit in self.units)

    @property
    def identities(self) -> tuple[str, ...]:
        return tuple(unit.identity for unit in self.units)


_SEMANTIC_IDENTIFIER = re.compile(r"^[a-z][a-z0-9_]*$")


def _semantic_stem(source: SourceFile) -> str:
    name = source.path.rsplit("/", 1)[-1]
    for suffix in (".private.h.md", ".h.md"):
        if name.endswith(suffix):
            return name[: -len(suffix)]
    return name


def _semantic_unique(targets: Iterable[_SemanticTarget]) -> list[_SemanticTarget]:
    result: list[_SemanticTarget] = []
    seen: set[int] = set()
    for target in targets:
        if id(target) not in seen:
            seen.add(id(target))
            result.append(target)
    return result


def _graph_cycle_nodes(graph: dict, *, include_self: bool) -> set:
    """Return cyclic SCC members with an explicit, host-stack-independent DFS."""

    index = 0
    indices: dict[object, int] = {}
    low: dict[object, int] = {}
    stack: list[object] = []
    on_stack: set[object] = set()
    result: set[object] = set()
    for root in graph:
        if root in indices:
            continue
        indices[root] = low[root] = index
        index += 1
        stack.append(root)
        on_stack.add(root)
        frames: list[tuple[object, Iterator[object]]] = [(root, iter(graph.get(root, set())))]
        while frames:
            node, neighbors = frames[-1]
            other = next(neighbors, None)
            if other is not None:
                if other not in indices:
                    indices[other] = low[other] = index
                    index += 1
                    stack.append(other)
                    on_stack.add(other)
                    frames.append((other, iter(graph.get(other, set()))))
                elif other in on_stack:
                    low[node] = min(low[node], indices[other])
                continue
            frames.pop()
            if low[node] == indices[node]:
                component: list[object] = []
                while True:
                    member = stack.pop()
                    on_stack.remove(member)
                    component.append(member)
                    if member is node:
                        break
                if len(component) > 1:
                    result.update(component)
                elif include_self and node in graph.get(node, set()):
                    result.add(node)
            if frames:
                parent = frames[-1][0]
                low[parent] = min(low[parent], low[node])
    return result


class _SemanticModel:
    def __init__(self, package: Package) -> None:
        self.package = package
        self.relations_ready = False
        self.interfaces: list[_SemanticInterface] = []
        self.by_source: dict[str, _SemanticInterface] = {}
        self.by_module: dict[str, list[_SemanticInterface]] = {}
        self.modules = {module.path: _SemanticTarget("module", package, module.name, module=module) for module in package.modules}
        self.body_items: dict[str, list[_SemanticTarget]] = {}
        self.decisions: dict[str, list[_SemanticTarget]] = {}
        self.item_targets: dict[tuple[int, int], _SemanticTarget] = {}
        self.implemented: dict[str, set[_SemanticInterface]] = {module.path: set() for module in package.modules}
        self.body_implementations: dict[_SemanticInterface, list[tuple[Module, str]]] = {}
        self.self_implemented: set[_SemanticInterface] = set()
        self.pair_targets: dict[tuple[str, int], list[_SemanticTarget]] = {}
        self.pair_interfaces: dict[tuple[str, int], _SemanticInterface] = {}
        self.dependency_targets: dict[int, _SemanticTarget] = {}
        self.exposures: list[_SemanticExposure] = []
        self.exposures_by_module: dict[str, list[_SemanticExposure]] = {}
        for module in package.modules:
            for source in module.files:
                if source.kind in {"header", "private header"}:
                    name = _semantic_stem(source)
                    interface = _SemanticInterface(
                        package,
                        module,
                        source,
                        name,
                        source.kind == "header" and name == module.name,
                    )
                    self.interfaces.append(interface)
                    self.by_source[source.path] = interface
                    self.by_module.setdefault(module.path, []).append(interface)
                elif source.kind == "body":
                    self.body_items[module.path] = [
                        _SemanticTarget(
                            "body-item",
                            package,
                            item.name,
                            module=module,
                            item=item,
                            source=source,
                        )
                        for item in source.items
                    ]
                elif source.kind == "decisions":
                    self.decisions[module.path] = [
                        _SemanticTarget(
                            "decision",
                            package,
                            decision.id,
                            module=module,
                            decision=decision,
                            source=source,
                        )
                        for decision in source.decisions
                    ]
        for selector in package.dependencies:
            self.dependency_targets[id(selector)] = _SemanticTarget(
                "dependency",
                package,
                selector.id.rsplit("/", 1)[-1],
                dependency=selector,
            )
        for module in package.modules:
            for source in module.files:
                if source.kind not in {"header", "private header"}:
                    continue
                raw_exposures = source.front.get("exposes", {})
                if not isinstance(raw_exposures, dict):
                    continue
                for key, value in raw_exposures.items():
                    if not _valid_exposure_spelling(key) or not _valid_exposure_spelling(value):
                        continue
                    exposure = _SemanticExposure(
                        module,
                        source,
                        tuple(key.split(".")),
                        value,
                        _front_mapping_line(source, key),
                    )
                    self.exposures.append(exposure)
                    self.exposures_by_module.setdefault(module.path, []).append(exposure)

    def default_interface(self, module: Module) -> _SemanticInterface | None:
        return next((interface for interface in self.by_module.get(module.path, []) if interface.default), None)

    def item_target(self, interface: _SemanticInterface, item: Item) -> _SemanticTarget:
        key = (id(interface), id(item))
        if key not in self.item_targets:
            self.item_targets[key] = _SemanticTarget(
                "item",
                interface.package,
                item.name,
                module=interface.module,
                interface=interface,
                item=item,
                source=interface.source,
            )
        return self.item_targets[key]

    def interface_items(self, interface: _SemanticInterface) -> list[_SemanticTarget]:
        result: list[_SemanticTarget] = []
        pending = [interface]
        seen_interfaces: set[int] = set()
        while pending:
            current = pending.pop()
            if id(current) in seen_interfaces:
                continue
            seen_interfaces.add(id(current))
            result.extend(self.item_target(current, item) for item in current.source.items)
            pending.extend(reversed(current.includes))
        return result

    def paired_targets(self, target: _SemanticTarget) -> list[_SemanticTarget]:
        if target.kind not in {"item", "body-item"} or target.source is None or target.item is None:
            return [target]
        return [target, *self.pair_targets.get((target.source.path, id(target.item)), [])]

    def root_interfaces(self, package: Package | None = None) -> list[_SemanticInterface]:
        return [interface for interface in self.interfaces if interface.root_public]

    def root_exposures(self) -> list[_SemanticExposure]:
        return [
            exposure
            for exposure in self.exposures
            if exposure.module.path == "" and exposure.target is not None
        ]

    def reachable_exposures(
        self,
        roots: Iterable[_SemanticExposure] | None = None,
    ) -> list[_SemanticExposure]:
        result: list[_SemanticExposure] = []
        pending = list(self.root_exposures() if roots is None else roots)
        seen: set[_SemanticExposure] = set()
        while pending:
            exposure = pending.pop()
            if exposure in seen:
                continue
            seen.add(exposure)
            result.append(exposure)
            pending.extend(exposure.dependencies)
            target = exposure.target
            if target is not None and target.package is self.package and target.kind == "module" and target.module is not None:
                pending.extend(
                    candidate
                    for candidate in self.exposures_by_module.get(target.module.path, [])
                    if candidate.target is not None
                )
        return result

    def public_interfaces(self) -> list[_SemanticInterface]:
        return _semantic_unique(
            exposure.target.interface
            for exposure in self.root_exposures()
            if exposure.target is not None
            and exposure.target.kind == "interface"
            and exposure.target.interface is not None
        )

    def public_item_paths(self) -> list[tuple[_SemanticTarget, str]]:
        result: list[tuple[_SemanticTarget, str]] = []
        for exposure in self.root_exposures():
            target = exposure.target
            if (
                target is None
                or target.kind != "interface"
                or target.interface is None
            ):
                continue
            result.extend(
                (item, f"{exposure.name}.{item.name}")
                for item in self.interface_items(target.interface)
            )
        return result

    def public_items(self) -> list[_SemanticTarget]:
        return _semantic_unique(target for target, _path in self.public_item_paths())


class _SemanticResolver:
    def __init__(
        self,
        checker: "_SemanticChecker",
        source: SourceFile,
        module: Module,
        context: str,
        owner: _SemanticInterface | None,
    ) -> None:
        self.checker = checker
        self.model = checker.model
        self.source = source
        self.module = module
        self.context = context
        self.owner = owner
        raw_aliases = source.front.get("aliases", {})
        self.aliases: dict[str, _SemanticAlias] = {}
        self.alias_declarations: list[_SemanticAlias] = []
        self.prelude_names: set[str] = set()
        if self.model.package.edition == CURRENT_EDITION:
            selected = source.front.get("prelude", list(EDITION_PRELUDE))
            if isinstance(selected, list):
                self.prelude_names = {
                    name for name in selected if isinstance(name, str) and name in EDITION_PRELUDE
                }
            for name in sorted(self.prelude_names):
                self.aliases[name] = _SemanticAlias(
                    name, EDITION_PRELUDE[name], source, False, prelude=True
                )
        declarations: list[_SemanticAlias] = []
        if isinstance(raw_aliases, dict):
            for name, value in raw_aliases.items():
                if isinstance(name, str) and isinstance(value, str):
                    purl = value.startswith("pkg:") and context != "workspace decision"
                    declarations.append(_SemanticAlias(name, value, source, purl))
        raw_use = source.front.get("use", {})
        if isinstance(raw_use, dict):
            for prefix, continuations in raw_use.items():
                if not isinstance(prefix, str) or not isinstance(continuations, list):
                    continue
                for continuation in continuations:
                    if not isinstance(continuation, str) or not continuation:
                        continue
                    local = continuation.rsplit(".", 1)[-1]
                    declarations.append(
                        _SemanticAlias(
                            local,
                            f"{prefix}.{continuation}",
                            source,
                            False,
                            derived=True,
                        )
                    )
        self.alias_declarations = declarations
        for alias in declarations:
            # An included edition spelling stays reserved even when a collision
            # is also diagnosed; duplicate user declarations are never order-dependent.
            if alias.name not in self.aliases:
                self.aliases[alias.name] = alias

    def _reference_parts(self, reference: str) -> list[str]:
        if self.context == "workspace decision" and reference.startswith("pkg:quoll/"):
            for member in self.checker.workspace_members:
                if reference == member.id:
                    return [member.id]
                if reference.startswith(member.id + "."):
                    rest = reference[len(member.id) + 1 :]
                    return [member.id, *rest.split(".")]
        return reference.split(".")

    def resolve(
        self,
        reference: str,
        *,
        include_implemented: bool = True,
        allow_parent: bool = False,
        relation: bool = False,
        alias_stack: tuple[str, ...] = (),
        item: Item | None = None,
    ) -> _SemanticResolution:
        parts = [part.strip() for part in self._reference_parts(reference)]
        if (
            self.context == "workspace decision"
            or not parts
            or parts[0] in self.aliases
            or any(not part for part in parts)
        ):
            return self._resolve_structural(
                reference,
                include_implemented=include_implemented,
                allow_parent=allow_parent,
                relation=relation,
                alias_stack=alias_stack,
                item=item,
            )
        if len(parts) > 1 and parts[0] == self.model.package.name:
            root = next(
                (module for module in self.model.package.modules if module.path == ""),
                None,
            )
            if root is None:
                return _SemanticResolution(
                    status="unresolved", detail="package has no root module"
                )
            public = self._exposure_continuation(root, parts[1:], external=True)
            matching_dependencies = [
                self.model.dependency_targets[id(selector)]
                for selector in self.model.package.dependencies
                if selector.id.rsplit("/", 1)[-1] == self.model.package.name
            ]
            if matching_dependencies:
                return self._merge(
                    public,
                    *(
                        self._dependency_continuation(dependency, parts[1:])
                        for dependency in matching_dependencies
                    ),
                )
            return public
        return self._resolve_structural(
            reference,
            include_implemented=include_implemented,
            allow_parent=allow_parent,
            relation=relation,
            alias_stack=alias_stack,
            item=item,
        )

    def _resolve_structural(
        self,
        reference: str,
        *,
        include_implemented: bool = True,
        allow_parent: bool = False,
        relation: bool = False,
        alias_stack: tuple[str, ...] = (),
        item: Item | None = None,
    ) -> _SemanticResolution:
        parts = [part.strip() for part in self._reference_parts(reference)]
        if not reference or any(not part for part in parts):
            return _SemanticResolution(status="form", detail="reference has an empty name segment")
        if parts[0] in self.aliases:
            base = self._resolve_alias(parts[0], alias_stack)
            if base.status != "ok":
                return base
            if len(base.targets) != 1:
                return _SemanticResolution(status="ambiguous", detail="alias does not identify one target")
            return self._continue(base.targets[0], parts[1:], edition=base.edition)
        candidates = self._first_candidates(parts, include_implemented, allow_parent, item)
        visible = [target for target in candidates if self._visible(target, include_implemented, allow_parent)]
        if candidates and not visible:
            return _SemanticResolution(status="sight", detail="target exists but is outside the module's sight")
        candidates = _semantic_unique(visible)
        if not candidates:
            if self.context == "interface" and not relation and len(parts) == 1:
                forbidden = [
                    *self.model.body_items.get(self.module.path, []),
                    *self.model.decisions.get(self.module.path, []),
                ]
                matches = [target for target in forbidden if target.name == parts[0]]
                if len(matches) == 1:
                    return _SemanticResolution(matches)
                if matches:
                    return _SemanticResolution(status="ambiguous", detail="name has multiple forbidden local targets")
            return _SemanticResolution(status="unresolved", detail="no target bears this name")
        if len(candidates) > 1:
            return _SemanticResolution(status="ambiguous", detail="name identifies multiple targets at one precedence")
        target = candidates[0]
        if len(parts) == 1 and target.kind in {"item", "body-item"}:
            return _SemanticResolution(self.model.paired_targets(target))
        return self._continue(target, parts[1:])

    def _first_candidates(
        self,
        parts: list[str],
        include_implemented: bool,
        allow_parent: bool,
        item: Item | None,
    ) -> list[_SemanticTarget]:
        name = parts[0]
        if self.context == "workspace decision":
            members = []
            for member in self.checker.workspace_members:
                if name not in {member.name, member.id}:
                    continue
                root = next((module for module in member.modules if module.path == ""), None)
                if root is not None:
                    members.append(_SemanticTarget("member", member, member.name, module=root))
            return members
        root_default_path = self.module.path == "" and len(parts) > 1 and parts[1] == "default"
        own_interfaces = self.model.by_module.get(self.module.path, [])
        if self.context == "interface" and self.owner is not None:
            items = [
                target
                for target in self.model.interface_items(self.owner)
                if target.name == name
            ]
            if items:
                return items
        elif self.context == "body":
            items = [target for target in self.model.body_items.get(self.module.path, []) if target.name == name]
            if items:
                return items
            pair_interface = (
                self.model.pair_interfaces.get((self.source.path, id(item)))
                if item is not None and item.impl is not None
                else None
            )
            if pair_interface is not None:
                interface_items = [
                    target
                    for target in self.model.interface_items(pair_interface)
                    if target.name == name
                ]
                if interface_items:
                    return interface_items
        elif self.context == "decision":
            items = [target for target in self.model.body_items.get(self.module.path, []) if target.name == name]
            if items:
                return items
            default = self.model.default_interface(self.module)
            if default is not None:
                interface_items = [
                    target
                    for target in self.model.interface_items(default)
                    if target.name == name
                ]
                if interface_items:
                    return interface_items
        interfaces = [
            self._interface_target(interface)
            for interface in own_interfaces
            if (interface.default and name == "default")
            or (not interface.default and interface.name == name and not root_default_path)
        ]
        if interfaces:
            return interfaces
        if self.context == "decision":
            decisions = [target for target in self.model.decisions.get(self.module.path, []) if target.name == name]
            if decisions:
                return decisions
        modules = [
            target
            for target in self.model.modules.values()
            if target.name == name
            or (target.module is not None and target.module.path == "" and self.model.package.name == name)
        ]
        dependencies = [
            self.model.dependency_targets[id(selector)]
            for selector in self.model.package.dependencies
            if selector.id.rsplit("/", 1)[-1] == name
        ]
        return [*modules, *dependencies]

    def _merge(self, *resolutions: _SemanticResolution) -> _SemanticResolution:
        successful_resolutions = [resolution for resolution in resolutions if resolution.status == "ok"]
        if len(successful_resolutions) == 1:
            return successful_resolutions[0]
        successful: list[_SemanticTarget] = []
        seen: set[tuple] = set()
        for resolution in successful_resolutions:
            for target in resolution.targets:
                key = self.checker._target_key(target)
                if key not in seen:
                    seen.add(key)
                    successful.append(target)
        if len(successful) == 1:
            return _SemanticResolution(successful)
        if len(successful) > 1:
            return _SemanticResolution(status="ambiguous", detail="name identifies multiple targets without precedence")
        for status in ("ambiguous", "alias-cycle", "exposure-cycle", "deferred", "sight", "wrong-dependency", "form", "unavailable"):
            match = next((resolution for resolution in resolutions if resolution.status == status), None)
            if match is not None:
                return match
        return next(
            (resolution for resolution in resolutions if resolution.status == "unresolved"),
            _SemanticResolution(status="unresolved", detail="no target bears this name"),
        )

    def _exposure_continuation(
        self,
        module: Module,
        parts: list[str],
        *,
        external: bool,
        model: "_SemanticModel | None" = None,
    ) -> _SemanticResolution:
        model = model or self.model
        candidates: list[tuple[_SemanticExposure, list[str], bool]] = []
        for exposure in model.exposures_by_module.get(module.path, []):
            if len(exposure.key) <= len(parts) and tuple(parts[: len(exposure.key)]) == exposure.key:
                candidates.append((exposure, parts[len(exposure.key) :], False))
            if parts and parts[0] != "default" and exposure.key == ("default",):
                candidates.append((exposure, parts, True))
        if not candidates:
            return _SemanticResolution(status="unresolved", detail="no exposure bears this path")
        resolutions: list[tuple[_SemanticResolution, bool]] = []
        for exposure, rest, collapsed in candidates:
            resolution = self.checker._resolve_exposure(exposure)
            if self.checker._exposure_resolving and self.checker._exposure_resolving[-1] is not exposure:
                self.checker._exposure_resolving[-1].dependencies.add(exposure)
            if resolution.status != "ok" or len(resolution.targets) != 1:
                resolutions.append((resolution, collapsed))
                continue
            target = resolution.targets[0]
            if collapsed and (
                target.kind != "interface"
                or target.interface is None
                or not target.interface.default
            ):
                continue
            provenance = (
                exposure
                if target.package is model.package
                else target.exposure or exposure
            )
            target = replace(
                target,
                external=target.external or external,
                exposure=provenance,
                exposure_chain=(exposure, *target.exposure_chain),
            )
            if not external and module is self.module and not self._visible(target, True, False):
                resolutions.append((
                    _SemanticResolution(status="sight", detail="exposure target is outside the author's sight"),
                    collapsed,
                ))
                continue
            if external and rest and target.kind == "module":
                resolutions.append((self._module_continuation(target, rest, dependency=True), collapsed))
                continue
            continued = self._continue(target, rest)
            if continued.status == "ok":
                continued = _SemanticResolution(
                    [
                        replace(
                            candidate,
                            external=candidate.external or external,
                            exposure=candidate.exposure or (None if candidate.paired_half else provenance),
                            exposure_chain=candidate.exposure_chain or (() if candidate.paired_half else target.exposure_chain),
                        )
                        for candidate in continued.targets
                    ]
                )
            resolutions.append((continued, collapsed))
        if (
            len({collapsed for _resolution, collapsed in resolutions}) > 1
            and any(resolution.status == "ok" for resolution, _collapsed in resolutions)
            and any(resolution.status == "ambiguous" for resolution, _collapsed in resolutions)
        ):
            return _SemanticResolution(
                status="ambiguous",
                detail="direct and collapsed paths identify multiple targets without precedence",
            )
        return self._merge(*(resolution for resolution, _collapsed in resolutions))

    def _interface_target(self, interface: _SemanticInterface) -> _SemanticTarget:
        return _SemanticTarget(
            "interface",
            interface.package,
            interface.name,
            module=interface.module,
            interface=interface,
            source=interface.source,
        )

    def _visible(self, target: _SemanticTarget, include_implemented: bool, allow_parent: bool) -> bool:
        if target.kind == "member":
            return self.context == "workspace decision" and any(
                target.package is member for member in self.checker.workspace_members
            )
        if target.package is not self.model.package:
            return True
        if target.kind == "dependency":
            return True
        if target.kind in {"body-item", "decision"}:
            return target.module is self.module
        if target.kind == "item":
            return target.interface is not None and self._interface_visible(
                target.interface, include_implemented, allow_parent
            )
        if target.kind == "interface":
            return target.interface is not None and self._interface_visible(
                target.interface, include_implemented, allow_parent
            )
        if target.kind == "module":
            other = target.module
            if other is None:
                return False
            if other is self.module or self._is_part(other, self.module) or self._is_sibling(other, self.module):
                return True
            return any(
                interface.module is other and self._interface_visible(interface, include_implemented, allow_parent)
                for interface in self.model.by_module.get(other.path, [])
            )
        return False

    @staticmethod
    def _parent_path(path: str) -> str:
        return path.rsplit("/", 1)[0] if "/" in path else ""

    def _is_part(self, candidate: Module, module: Module) -> bool:
        prefix = f"{module.path}/" if module.path else ""
        return candidate.path.startswith(prefix) and candidate.path != module.path and "/" not in candidate.path[len(prefix) :]

    def _is_sibling(self, candidate: Module, module: Module) -> bool:
        return candidate is not module and self._parent_path(candidate.path) == self._parent_path(module.path) and bool(candidate.path)

    def _interface_visible(
        self,
        interface: _SemanticInterface,
        include_implemented: bool,
        allow_parent: bool,
    ) -> bool:
        other = interface.module
        if other is self.module:
            return True
        if include_implemented and interface in self.model.implemented.get(self.module.path, set()):
            return True
        if allow_parent and other.path == self._parent_path(self.module.path):
            return True
        ancestors: list[str] = []
        path = self.module.path
        while path:
            path = self._parent_path(path)
            ancestors.append(path)
        if not interface.public:
            return other.path in ancestors
        if self._is_part(other, self.module) or self._is_sibling(other, self.module):
            return True
        return any(
            self._is_sibling(other, self.model.modules[ancestor].module)  # type: ignore[union-attr]
            for ancestor in ancestors
            if ancestor in self.model.modules
        )

    def _continue(
        self,
        target: _SemanticTarget,
        rest: list[str],
        *,
        edition: bool = False,
    ) -> _SemanticResolution:
        if not rest:
            return _SemanticResolution([target], edition=edition)
        if target.kind == "module":
            return self._module_continuation(target, rest, dependency=target.external)
        if target.kind == "dependency":
            return self._dependency_continuation(target, rest)
        if target.kind == "member":
            return self._module_continuation(target, rest, dependency=True)
        if target.kind == "interface" and target.interface is not None:
            owner_model = self.checker.models.get(id(target.interface.package), self.model)
            matches = [
                candidate
                for candidate in owner_model.interface_items(target.interface)
                if candidate.name == rest[0]
            ]
            matches = _semantic_unique(matches)
            if not matches:
                return _SemanticResolution(status="unresolved", detail="interface has no item with this name")
            if len(rest) > 1:
                return _SemanticResolution(status="form", detail="no segment may follow an item")
            if len(matches) > 1:
                return _SemanticResolution(status="ambiguous", detail="included interfaces give this item more than one meaning")
            return _SemanticResolution(owner_model.paired_targets(matches[0]))
        if target.kind in {"item", "body-item", "decision", "edition-item"}:
            return _SemanticResolution(status="form", detail="no segment may follow this target", edition=edition)
        return _SemanticResolution(status="unresolved", detail="target cannot be continued")

    def _module_continuation(
        self,
        target: _SemanticTarget,
        rest: list[str],
        *,
        dependency: bool,
    ) -> _SemanticResolution:
        module = target.module
        if module is None:
            return _SemanticResolution(status="unresolved", detail="dependency has no loaded root")
        model = self.checker.models.get(id(target.package), self.model)
        if dependency:
            return self._exposure_continuation(
                module, rest, external=True, model=model
            )
        if rest[0] == "default" and len(rest) > 1:
            return _SemanticResolution(
                status="form", detail="no segment may follow a module's default"
            )
        exposed = self._exposure_continuation(module, rest, external=False, model=model)
        if rest[0] == "default":
            candidates = [
                interface
                for interface in model.by_module.get(module.path, [])
                if interface.default
            ]
        else:
            candidates = [
                interface
                for interface in model.by_module.get(module.path, [])
                if not interface.default and interface.name == rest[0]
            ]
            default = model.default_interface(module)
            if default is not None:
                items = _semantic_unique(item for item in model.interface_items(default) if item.name == rest[0])
                if items:
                    if len(rest) > 1:
                        structural = _SemanticResolution(status="form", detail="no segment may follow an item")
                        return self._merge(structural, exposed)
                    if candidates or len(items) > 1:
                        structural = _SemanticResolution(
                            status="ambiguous",
                            detail="name is both an interface and a default item" if candidates else "default path names multiple included items",
                        )
                        return self._merge(structural, exposed)
                    return self._merge(_SemanticResolution(model.paired_targets(items[0])), exposed)
        targets = [self._interface_target_for(model, interface) for interface in candidates]
        if rest[0] != "default":
            targets.extend(
                candidate
                for candidate in model.modules.values()
                if candidate.module is not None
                and candidate.module.path
                and self._parent_path(candidate.module.path) == module.path
                and candidate.name == rest[0]
            )
        visible = [candidate for candidate in targets if self._visible(candidate, True, False)]
        if targets and not visible:
            structural = _SemanticResolution(status="sight", detail="interface is private at this point")
            return self._merge(structural, exposed)
        targets = _semantic_unique(visible)
        if not targets:
            structural = _SemanticResolution(status="unresolved", detail="module has no child module, interface, or default item with this name")
            return self._merge(structural, exposed)
        if len(targets) > 1:
            structural = _SemanticResolution(status="ambiguous", detail="module path has multiple targets")
            return self._merge(structural, exposed)
        return self._merge(self._continue(targets[0], rest[1:]), exposed)

    def _interface_target_for(self, model: _SemanticModel, interface: _SemanticInterface) -> _SemanticTarget:
        return _SemanticTarget(
            "interface",
            interface.package,
            interface.name,
            module=interface.module,
            interface=interface,
            source=interface.source,
        )

    def _dependency_continuation(self, target: _SemanticTarget, rest: list[str]) -> _SemanticResolution:
        supplied = self.checker.supplied_for(target.dependency)
        if supplied is not None and id(supplied) in self.checker._preparing:
            return _SemanticResolution(
                status="unavailable",
                detail="dependency preparation is cyclic",
            )
        if supplied is None:
            if target.dependency is not None and any(
                package.id != target.dependency.id
                and package.name == target.dependency.id.rsplit("/", 1)[-1]
                for package in self.checker.dependencies
            ):
                return _SemanticResolution(
                    status="wrong-dependency",
                    detail="supplied package ID does not match the declared dependency",
                )
            return _SemanticResolution(status="unavailable", detail="dependency surface is not supplied")
        model = self.checker.models[id(supplied)]
        root = next((module for module in supplied.modules if module.path == ""), None)
        if root is None:
            return _SemanticResolution(status="unresolved", detail="dependency has no root module")
        external = _SemanticTarget("module", supplied, root.name, module=root, external=True)
        return self._module_continuation(external, rest, dependency=True)

    def _resolve_prelude_alias(self, alias: _SemanticAlias) -> _SemanticResolution:
        target_path = EDITION_PRELUDE[alias.name].split(".")
        if len(target_path) == 3:
            module_path, interface_name, item_name = target_path
        else:
            module_path, item_name = target_path
            interface_name = module_path

        def canonical(model: _SemanticModel) -> list[_SemanticTarget]:
            return [
                model.item_target(interface, item)
                for interface in model.interfaces
                if interface.module.path == module_path and interface.name == interface_name
                for item in interface.source.items
                if item.name == item_name
            ]

        local = (
            _semantic_unique(canonical(self.model))
            if self.model.package.id == LANGUAGE_PACKAGE_ID
            else []
        )
        if len(local) == 1:
            return _SemanticResolution(local, edition=True)
        if len(local) > 1:
            return _SemanticResolution(status="ambiguous", detail="edition alias has multiple local target items")
        foreign = _semantic_unique(
            target
            for model in self.checker.models.values()
            if model is not self.model and model.package.id == LANGUAGE_PACKAGE_ID
            for target in canonical(model)
        )
        if len(foreign) == 1:
            return _SemanticResolution(foreign, edition=True)
        if len(foreign) > 1:
            return _SemanticResolution(status="ambiguous", detail="edition alias has multiple target items")
        return _SemanticResolution(
            [_SemanticTarget("edition-item", self.model.package, alias.name, external=True)],
            edition=True,
        )

    def _resolve_alias(self, name: str, stack: tuple[str, ...]) -> _SemanticResolution:
        path = list(stack)
        continuations: list[str] = []
        current_name = name
        while True:
            if current_name in path:
                return _SemanticResolution(
                    status="alias-cycle",
                    detail=" -> ".join((*path, current_name)),
                )
            path.append(current_name)
            alias = self.aliases[current_name]
            if alias.prelude:
                base = self._resolve_prelude_alias(alias)
            elif alias.purl:
                selectors = self.checker.alias_selectors(alias)
                alias.selectors = selectors
                if not selectors:
                    base = _SemanticResolution(status="unresolved", detail="alias Package URL matches no manifest dependency")
                elif len(selectors) > 1:
                    base = _SemanticResolution(status="ambiguous", detail="unqualified alias selects several manifest dependencies")
                else:
                    base = _SemanticResolution([self.model.dependency_targets[id(selectors[0])]])
            else:
                parts = [part.strip() for part in self._reference_parts(alias.value)]
                if parts and parts[0] in self.aliases:
                    continuations = [*parts[1:], *continuations]
                    current_name = parts[0]
                    continue
                base = self.resolve(alias.value, alias_stack=tuple(path))
            break
        if current_name == name and (alias.prelude or alias.purl):
            return base
        if base.status in {"unavailable", "alias-cycle"}:
            return base
        if base.status != "ok":
            return base
        if continuations:
            if len(base.targets) != 1:
                return _SemanticResolution(status="ambiguous", detail="alias does not identify one target")
            base = self._continue(base.targets[0], continuations, edition=base.edition)
            if base.status != "ok":
                return base
        if self.context == "workspace decision":
            allowed = {"member", "module", "interface", "item", "edition-item"}
        elif self.context == "interface":
            allowed = {"module", "interface", "item", "edition-item"}
        else:
            allowed = {"module", "interface", "item", "body-item", "edition-item"}
        if len(base.targets) != 1 or base.targets[0].kind not in allowed:
            return _SemanticResolution(status="form", detail="qualified alias must name one visible module, interface or item")
        return base


class _SemanticChecker:
    def __init__(
        self,
        package: Package,
        dependency_packages: Iterable[Package],
        _prepared: dict[int, "_SemanticChecker"] | None = None,
        _preparing: set[int] | None = None,
        _prepare_dependencies: bool = True,
    ) -> None:
        self.package = package
        self.dependencies = list(dependency_packages)
        self.models: dict[int, _SemanticModel] = {id(package): _SemanticModel(package)}
        self.model = self.models[id(package)]
        self._exposure_resolving: list[_SemanticExposure] = []
        self._exposure_cycles: set[_SemanticExposure] = set()
        prepared = {} if _prepared is None else _prepared
        preparing = set() if _preparing is None else _preparing
        self._preparing = preparing
        prepared[id(package)] = self
        preparing.add(id(package))
        if _prepare_dependencies:
            pending: list[tuple[_SemanticChecker, Package, tuple[Package, ...]]] = []
            declared = {selector.id for selector in package.dependencies}
            for dependency in reversed(self.dependencies):
                if dependency.id not in declared:
                    continue
                supplied = tuple(candidate for candidate in self.dependencies if candidate is not dependency)
                pending.append((self, dependency, supplied))
            preparation_order: list[_SemanticChecker] = []
            preparation_edges: dict[int, list[int]] = {}
            while pending:
                owner, dependency, supplied = pending.pop()
                preparation_edges.setdefault(id(owner.package), []).append(id(dependency))
                if id(dependency) in prepared:
                    owner.models[id(dependency)] = prepared[id(dependency)].model
                    continue
                prepared_dependency = _SemanticChecker(
                    dependency,
                    supplied,
                    prepared,
                    preparing,
                    _prepare_dependencies=False,
                )
                owner.models[id(dependency)] = prepared_dependency.model
                preparation_order.append(prepared_dependency)
                declared = {selector.id for selector in prepared_dependency.package.dependencies}
                for candidate in reversed(prepared_dependency.dependencies):
                    if candidate.id not in declared:
                        continue
                    candidate_supplied = tuple(
                        other
                        for other in prepared_dependency.dependencies
                        if other is not candidate
                    )
                    pending.append((prepared_dependency, candidate, candidate_supplied))
            order_ids = {id(prepared_dependency.package) for prepared_dependency in preparation_order}
            remaining = {
                id(prepared_dependency.package): {
                    dependency
                    for dependency in preparation_edges.get(id(prepared_dependency.package), [])
                    if dependency in order_ids
                }
                for prepared_dependency in preparation_order
            }
            dependents: dict[int, list[int]] = {identifier: [] for identifier in order_ids}
            for dependent, dependencies in remaining.items():
                for dependency in dependencies:
                    dependents[dependency].append(dependent)
            ready = [
                identifier
                for identifier in order_ids
                if not remaining[identifier]
            ]
            completed: set[int] = set()
            by_id = {id(prepared_dependency.package): prepared_dependency for prepared_dependency in preparation_order}
            while len(completed) < len(preparation_order):
                if not ready:
                    ready.append(next(identifier for identifier in order_ids if identifier not in completed))
                identifier = ready.pop()
                if identifier in completed:
                    continue
                prepared_dependency = by_id[identifier]
                prepared_dependency._resolve_implements()
                prepared_dependency._resolve_includes()
                prepared_dependency._check_implementations()
                prepared_dependency._resolve_exposures()
                prepared_dependency._resolve_impl_items()
                prepared_dependency.model.relations_ready = True
                preparing.discard(identifier)
                completed.add(identifier)
                for dependent in dependents[identifier]:
                    remaining[dependent].discard(identifier)
                    if not remaining[dependent]:
                        ready.append(dependent)
            preparing.discard(id(package))
            for identifier, prepared_checker in prepared.items():
                self.models[identifier] = prepared_checker.model
        self.workspace_members = package.workspace_members
        for member in self.workspace_members:
            prepared = _SemanticChecker(member, ())
            prepared._resolve_implements()
            prepared._resolve_includes()
            prepared._check_implementations()
            prepared._resolve_exposures()
            prepared._resolve_impl_items()
            prepared.model.relations_ready = True
            self.models[id(member)] = prepared.model
        self.findings: list[Finding] = []
        self.resolved_sites: list[tuple[_SemanticSite, _SemanticResolution]] = []
        self.structural_sites: list[tuple[_SemanticSite, StructuralLocator]] = []
        self.unavailable_sites: list[tuple[_SemanticSite, _SemanticResolution]] = []
        self.include_targets: dict[
            tuple[_SemanticInterface, _SemanticInterface], _SemanticTarget
        ] = {}
        self.used_modules: dict[str, set[str]] = {module.path: set() for module in package.modules}
        self.used_interfaces: dict[str, set[_SemanticInterface]] = {module.path: set() for module in package.modules}
        self.declared_uses: dict[str, set[str]] = {}
        self.provider_backing: dict[ProviderOperation, _SemanticTarget] = {}
        self.resolvers: dict[str, _SemanticResolver] = {}

    def error(self, rule: str, source: SourceFile | str, subject: str, detail: str, line: int = 0) -> None:
        self.findings.append(Finding(rule, "error", source if isinstance(source, str) else source.path, subject, detail, line))

    def resolver_for(self, source: SourceFile, module: Module) -> _SemanticResolver:
        owner = self.model.by_source.get(source.path)
        context = (
            "interface"
            if owner is not None
            else "workspace decision"
            if source.kind == "workspace decisions"
            else "decision"
            if source.kind == "decisions"
            else "body"
        )
        key = source.path
        if key not in self.resolvers:
            self.resolvers[key] = _SemanticResolver(self, source, module, context, owner)
        return self.resolvers[key]

    def supplied_for(self, selector: Selector | None) -> Package | None:
        if selector is None:
            return None
        candidates = [package for package in self.dependencies if package.id == selector.id]
        return candidates[0] if len(candidates) == 1 else None

    def alias_selectors(self, alias: _SemanticAlias) -> list[Selector]:
        raw = alias.value.split("#", 1)[0]
        if "@" not in raw:
            return [selector for selector in self.package.dependencies if selector.id == raw]
        try:
            selected = parse_selector(raw)
        except ValueError:
            return []
        result = []
        for selector in self.package.dependencies:
            if selector.id != selected.id or selector.major != selected.major:
                continue
            if selected.partial and selector.kind != "stable":
                continue
            if selected.minor is not None and selector.minor is not None and selected.minor != selector.minor:
                continue
            if selected.patch is not None and selector.patch is not None and selected.patch != selector.patch:
                continue
            if selected.exact and selector.exact and selected.version != selector.version:
                continue
            result.append(selector)
        return result

    def run(self, *, check_public_closure: bool = True) -> list[Finding]:
        self._check_names_and_leads()
        if not self.model.relations_ready:
            self._resolve_implements()
            self._resolve_includes()
            self._check_implementations()
        self._check_provider_backing()
        self._check_exposure_names()
        if not self.model.relations_ready:
            self._resolve_exposures()
            self._resolve_impl_items()
            self.model.relations_ready = True
        self._check_body_unique_names()
        self._check_public_pair_unique_names()
        self._check_aliases()
        self._resolve_sites()
        self._check_decision_statements()
        self._check_definitions()
        self._compute_uses()
        self._check_cycles()
        self._check_complete_uses()
        self._check_structural_joins()
        if check_public_closure:
            self._check_public_closure()
        self._check_independent_modules()
        existing = {finding.key for finding in self.package.findings}
        return sorted(
            {finding for finding in self.findings if finding.key not in existing},
            key=lambda finding: finding.sort_key,
        )

    def _check_names_and_leads(self) -> None:
        if self.package.workspace is None and not _SEMANTIC_IDENTIFIER.fullmatch(self.package.name):
            self.error("semantic.identifiers", self.package.name, self.package.name, "package name is not a lowercase ASCII identifier")
        for module in self.package.modules:
            if self.package.workspace is not None and module.path == "":
                continue
            if not _SEMANTIC_IDENTIFIER.fullmatch(module.name):
                self.error("semantic.identifiers", module.path or self.package.name, module.name, "module name is not a lowercase ASCII identifier")
            headers = [source for source in module.files if source.kind in {"header", "private header"}]
            named = [source for source in headers if _semantic_stem(source) != module.name or source.kind != "header"]
            marked = [source for source in named if source.front.get("module lead") is True]
            default = self.model.default_interface(module)
            if len(marked) > 1:
                self.error("semantic.one-module-lead", module.path or self.package.name, module.name, "more than one named interface is marked module lead")
            if module.path == "" and not headers and module.body is None:
                # The manifest alone supplies a degenerate root's identity,
                # purpose and boundary; no synthetic private interface exists.
                continue
            if module.body is None and default is None and len(marked) != 1:
                self.error("semantic.one-module-lead", module.path or self.package.name, module.name, "a module without a body or default header needs exactly one named module lead")
            seen_interfaces: dict[str, list[_SemanticInterface]] = {}
            for interface in self.model.by_module.get(module.path, []):
                seen_interfaces.setdefault(interface.name, []).append(interface)
                if "kind" not in interface.source.front:
                    self.error(
                        "semantic.interface-kind",
                        interface.source,
                        interface.name,
                        "interface must declare kind = \"consumer\" or \"provider\"",
                    )
                if not _SEMANTIC_IDENTIFIER.fullmatch(interface.name) or interface.name == "default":
                    self.error("semantic.identifiers" if interface.name != "default" else "semantic.defaults", interface.source, interface.name, "interface name is reserved or is not a lowercase ASCII identifier")
                item_names: dict[str, list[Item]] = {}
                for item in interface.source.items:
                    if "." in item.name or item.name == "default":
                        self.error("semantic.defaults" if item.name == "default" else "semantic.identifiers", interface.source, item.name, "item name contains a dot or is reserved", item.line)
                    if item.impl is None:
                        item_names.setdefault(item.name, []).append(item)
                for name, items in item_names.items():
                    if len(items) > 1:
                        self.error("semantic.unique-names", interface.source, name, "interface declares an item name more than once", items[1].line)
                if interface.default:
                    for other in self.model.by_module.get(module.path, []):
                        if other is not interface and any(item.name == other.name for item in interface.source.items):
                            self.error("semantic.defaults", interface.source, other.name, "default item name collides with another provided interface")
            for name, interfaces in seen_interfaces.items():
                if len(interfaces) > 1:
                    self.error("semantic.unique-names", interfaces[1].source, name, "module provides this interface name more than once")
                children = [
                    child
                    for child in self.package.modules
                    if child.path and self._parent_module_path(child.path) == module.path and child.name == name
                ]
                if children and any(not interface.default for interface in interfaces):
                    interface = next(interface for interface in interfaces if not interface.default)
                    self.error("semantic.unique-names", interface.source, name, "named interface collides with a sibling module")
            if module.body is not None:
                for item in module.body.items:
                    if "." in item.name or item.name == "default":
                        self.error("semantic.defaults" if item.name == "default" else "semantic.identifiers", module.body, item.name, "item name contains a dot or is reserved", item.line)

    @staticmethod
    def _front_relations(source: SourceFile, key: str) -> list:
        """Return a front-matter relation list; a malformed value is already reported."""

        value = source.front.get(key, [])
        return value if isinstance(value, list) else []

    def _resolve_implements(self) -> None:
        for module in self.package.modules:
            body = module.body
            if body is not None:
                resolver = self.resolver_for(body, module)
                for reference in self._front_relations(body, "implements"):
                    if not isinstance(reference, str):
                        continue
                    resolution = resolver.resolve(reference, include_implemented=False, allow_parent=True, relation=True)
                    interface = self._one_interface(resolution)
                    if interface is None:
                        self.error("semantic.implementable", body, reference, resolution.detail or "implements relation does not name one visible interface")
                        continue
                    if interface.kind == "consumer" and interface.module is not module:
                        self.error("semantic.implementable", body, reference, "an external module cannot implement a consumer interface")
                        continue
                    self.model.implemented[module.path].add(interface)
                    if interface.kind == "consumer":
                        self.model.body_implementations.setdefault(interface, []).append((module, reference))
        for interface in self.model.interfaces:
            source = interface.source
            resolver = self.resolver_for(source, interface.module)
            seen: set[str] = set()
            for reference in self._front_relations(source, "implements"):
                if not isinstance(reference, str):
                    continue
                resolution = resolver.resolve(reference, include_implemented=False, allow_parent=True, relation=True)
                implemented = self._one_interface(resolution)
                if interface.kind == "provider":
                    if implemented is interface:
                        self.error(
                            "semantic.implemented",
                            source,
                            interface.name,
                            "a provider interface cannot declare self implementation",
                        )
                    else:
                        self.error("semantic.provider-purity", source, reference, "a provider interface implements nothing")
                    continue
                if reference in seen:
                    self.error("semantic.implementable", source, reference, "implements lists the same entry more than once")
                    continue
                seen.add(reference)
                if implemented is None:
                    self.error("semantic.implementable", source, reference, resolution.detail or "implements relation does not name one visible interface")
                    continue
                if implemented is interface:
                    self.model.self_implemented.add(interface)
                    continue
                if implemented.kind != "provider":
                    self.error("semantic.implementable", source, reference, "an interface implements only a declared provider interface or itself")
                    continue
                interface.implements.append(implemented)
            if source.front.get("implementation") == "self":
                # Retired notation, still read as what it will become.
                if interface.kind == "provider":
                    self.error(
                        "semantic.implemented",
                        source,
                        interface.name,
                        "a provider interface cannot declare self implementation",
                    )
                else:
                    self.model.self_implemented.add(interface)
            if interface.kind == "provider":
                for item in source.items:
                    if item.impl is not None:
                        self.error("semantic.provider-purity", source, item.impl, "a provider interface cannot contain implementation pairs", item.line)

    def _check_responsibility(self) -> None:
        """Account for every item: the default, its marked exceptions and its pair."""

        admitted = {
            "Structure": {"defines", "open"},
            "Flow": {"open"},
            "Rules": {"requires", "open"},
        }
        pair_conflicts = {
            "defines": "a self-contained defines item cannot also have a pair",
            "requires": "a consumer requires item cannot also have a pair",
            "open": "an unsettled open item cannot also have a pair",
        }
        for module in self.package.modules:
            for source in module.files:
                if source.kind not in {"header", "private header", "body"}:
                    continue
                interface = self.model.by_source.get(source.path)
                self_interface = interface is not None and interface in self.model.self_implemented
                for item in source.items:
                    if item.view not in admitted:
                        # Opaque items retain statements and attachments but carry
                        # no standard direction, pair or implementation default.
                        continue
                    if (
                        item.opener == "defines"
                        and item.view != "Structure"
                        and source.kind != "body"
                        and not self_interface
                    ):
                        # A `defines:` outside Structure is read as the default and
                        # reported per item; one in a self interface, in any view, is
                        # retired notation, reported once per opener line at load.
                        self.error(
                            "semantic.direction",
                            source,
                            item.name,
                            f"defines is not admitted in {item.view}",
                            item.line,
                        )
                    if item.direction is not None and item.direction not in admitted[item.view]:
                        self.error(
                            "semantic.direction",
                            source,
                            item.name,
                            f"{item.direction} is not admitted in {item.view}",
                            item.line,
                        )
                    if item.impl is not None and item.direction is not None:
                        self.error(
                            "semantic.responsibility",
                            source,
                            item.name,
                            pair_conflicts[item.direction],
                            item.line,
                        )

    def _implementation_required(self, interface: _SemanticInterface) -> bool:
        for target in self.model.interface_items(interface):
            item = target.item
            if (
                item is None
                or item.view not in {"Structure", "Flow", "Rules"}
                or item.direction is not None
                or item.impl is not None
            ):
                continue
            declaring = target.interface
            if declaring is not None and declaring in self.models.get(
                id(declaring.package), self.model
            ).self_implemented:
                # An included interface that implements itself already keeps the
                # including interface's promise for that item: the including
                # interface owes no implementation of it, as R48 has it.
                continue
            # An unmarked item is implementation-required in every view. An
            # existing public pair is itself the consumer interface's
            # implementation evidence for a provider, not a request for a
            # second owning-body implementation of that consumer.
            return True
        return False

    def _check_implementations(self) -> None:
        self._check_responsibility()
        for interface in self.model.interfaces:
            if interface.kind != "consumer":
                continue
            self_implemented = interface in self.model.self_implemented
            body_implementations = self.model.body_implementations.get(interface, [])
            if self_implemented and body_implementations:
                self.error(
                    "semantic.implemented",
                    interface.source,
                    interface.name,
                    "self-implementing consumer interface also has an owning-body implementation",
                )
            elif len(body_implementations) > 1:
                self.error(
                    "semantic.implemented",
                    interface.source,
                    interface.name,
                    "consumer interface has duplicate owning-body implementations",
                )
            elif not self_implemented and self._implementation_required(interface) and not body_implementations:
                self.error(
                    "semantic.implemented",
                    interface.source,
                    interface.name,
                    "consumer interface with implementation-required behavior has no explicit owning-body implementation",
                )

    def _check_provider_backing(self) -> None:
        operations = getattr(self.package, "provider_operations", ())
        if not operations:
            return
        root = next((module for module in self.package.modules if module.path == ""), None)
        default = self.model.default_interface(root) if root is not None else None
        source = default.source if default is not None else root.header if root is not None else None
        if root is None or source is None:
            for operation in operations:
                if operation.capability == "reference":
                    self.error(
                        "semantic.provider-reference",
                        operation.interface,
                        operation.interface,
                        "provider contract reference has no root resolution context",
                    )
                else:
                    self.error(
                        "semantic.provider-backed",
                        operation.interface,
                        operation.capability,
                        "operational use has no root context for selecting a provider implementation",
                    )
            return
        resolver = self.resolver_for(source, root)
        selections = getattr(self.package, "provider_selections", {})
        for operation in operations:
            contract = resolver.resolve(operation.interface, relation=True)
            provider = (
                contract.targets[0].interface
                if contract.status == "ok"
                and len(contract.targets) == 1
                and contract.targets[0].kind == "interface"
                else None
            )
            if provider is None or provider.kind != "provider":
                detail = "provider contract reference must resolve to exactly one provider interface"
                if contract.detail:
                    detail += f"; {contract.detail}"
                self.error(
                    "semantic.provider-reference",
                    operation.interface,
                    operation.interface,
                    detail,
                )
                continue
            if operation.capability == "reference":
                continue
            selected = selections.get(operation.interface)
            if selected is None:
                self.error(
                    "semantic.provider-backed",
                    operation.interface,
                    operation.capability,
                    "operational use requires a selected implementation supplying this provider capability",
                )
                continue
            realization = resolver.resolve(selected, allow_parent=True, relation=True)
            backed = False
            if (
                contract.status == "ok"
                and len(contract.targets) == 1
                and realization.status == "ok"
                and len(realization.targets) == 1
            ):
                contract_target = contract.targets[0]
                provider = contract_target.interface
                selected_target = realization.targets[0]
                if provider is not None and provider.kind == "provider":
                    if selected_target.kind == "interface" and selected_target.interface is not None:
                        backed = provider in selected_target.interface.implements
                    elif selected_target.kind == "module" and selected_target.module is not None:
                        model = self.models.get(id(selected_target.package), self.model)
                        backed = provider in model.implemented.get(selected_target.module.path, set())
            if not backed:
                self.error(
                    "semantic.provider-backed",
                    operation.interface,
                    operation.capability,
                    "selected implementation does not supply the operation's provider capability",
                )
                continue
            self.provider_backing[operation] = realization.targets[0]

    def _resolve_includes(self) -> None:
        for interface in self.model.interfaces:
            resolver = self.resolver_for(interface.source, interface.module)
            for reference in interface.source.front.get("includes", []):
                if not isinstance(reference, str):
                    continue
                resolution = resolver.resolve(reference, relation=True)
                included = self._one_interface(resolution)
                if included is None:
                    self.error("semantic.includable", interface.source, reference, resolution.detail or "includes relation does not name one visible interface")
                elif interface.kind is not None and included.kind is not None and interface.kind != included.kind:
                    self.error("semantic.includable", interface.source, reference, "includes requires interfaces of the same consumer or provider kind")
                else:
                    interface.includes.append(included)
                    if len(resolution.targets) == 1:
                        self.include_targets[(interface, included)] = resolution.targets[0]

    def _check_exposure_names(self) -> None:
        for module in self.package.modules:
            declared: dict[tuple[str, ...], list[_SemanticExposure]] = {}
            for exposure in self.model.exposures_by_module.get(module.path, []):
                declared.setdefault(exposure.key, []).append(exposure)
            for exposures in declared.values():
                if len(exposures) > 1:
                    for exposure in exposures[1:]:
                        self.error(
                            "semantic.exposure-unique",
                            exposure.source,
                            exposure.name,
                            "exposure path is declared more than once by one module",
                            exposure.line,
                        )

    def _resolve_exposure(self, exposure: _SemanticExposure) -> _SemanticResolution:
        if exposure.resolution is not None:
            return exposure.resolution
        if exposure in self._exposure_resolving:
            start = self._exposure_resolving.index(exposure)
            self._exposure_cycles.update(self._exposure_resolving[start:])
            return _SemanticResolution(status="exposure-cycle", detail="exposure declarations form a cycle")
        if self._exposure_resolving:
            return _SemanticResolution(status="deferred", detail="exposure dependency is not resolved yet")
        self._exposure_resolving.append(exposure)
        try:
            resolver = self.resolver_for(exposure.source, exposure.module)
            resolution = resolver.resolve(exposure.value)
            if resolution.status == "ok":
                if len(resolution.targets) != 1 or resolution.targets[0].kind != "interface":
                    resolution = _SemanticResolution(
                        status="form",
                        detail="exposure target must be one whole interface",
                    )
            exposure.resolution = resolution
            if resolution.status == "ok":
                self._exposure_cycles.discard(exposure)
            return resolution
        finally:
            self._exposure_resolving.pop()

    def _resolve_exposures(self) -> None:
        for exposure in self.model.exposures:
            self._resolve_exposure(exposure)
        while True:
            deferred = [
                exposure
                for exposure in self.model.exposures
                if exposure.resolution is not None and exposure.resolution.status == "deferred"
            ]
            if not deferred:
                break
            progressed = False
            for exposure in deferred:
                dependencies = exposure.dependencies
                if any(
                    dependency.resolution is None or dependency.resolution.status == "deferred"
                    for dependency in dependencies
                ):
                    continue
                exposure.resolution = None
                resolution = self._resolve_exposure(exposure)
                progressed = progressed or resolution.status != "deferred"
            if progressed:
                continue
            graph = {
                exposure: {
                    dependency
                    for dependency in exposure.dependencies
                    if dependency.resolution is not None and dependency.resolution.status == "deferred"
                }
                for exposure in deferred
            }
            cycles = self._cycle_nodes(graph, include_self=True)
            if not cycles:
                raise ValueError("deferred exposure resolution has no progress or cycle")
            for exposure in cycles:
                exposure.resolution = _SemanticResolution(
                    status="exposure-cycle",
                    detail="exposure declarations form a cycle",
                )
            self._exposure_cycles.update(cycles)
        for exposure in self.model.exposures:
            resolution = exposure.resolution
            if resolution is None:
                continue
            if exposure in self._exposure_cycles:
                self.error(
                    "semantic.exposure-cycle",
                    exposure.source,
                    exposure.name,
                    resolution.detail or "exposure declarations form a cycle",
                    exposure.line,
                )
                continue
            if resolution.status != "ok":
                self.error(
                    "semantic.exposure-target",
                    exposure.source,
                    exposure.value,
                    resolution.detail or "exposure does not resolve to one visible whole interface",
                    exposure.line,
                )
                continue
        self._check_composed_exposure_paths()

    def _check_composed_exposure_paths(self) -> None:
        paths: dict[tuple[int, str, str], list[tuple[_SemanticExposure, _SemanticTarget, Package]]] = {}

        pending: list[
            tuple[_SemanticModel, Module, str, frozenset[tuple[int, str]], Package, str]
        ] = []
        for model in self.models.values():
            for module in model.package.modules:
                pending.append((model, module, "", frozenset(), model.package, module.path))
        while pending:
            model, module, prefix, stack, namespace, namespace_root = pending.pop()
            marker = (id(model.package), module.path)
            if marker in stack:
                continue
            next_stack = stack | {marker}
            for exposure in model.exposures_by_module.get(module.path, []):
                target = exposure.target
                if target is None:
                    continue
                path = f"{prefix}.{exposure.name}" if prefix else exposure.name
                paths.setdefault((id(namespace), namespace_root, path), []).append(
                    (exposure, target, model.package)
                )
                if target.kind == "module" and target.module is not None:
                    target_model = self.models.get(id(target.package), model)
                    pending.append((
                        target_model,
                        target.module,
                        path,
                        next_stack,
                        namespace,
                        namespace_root,
                    ))
                elif target.kind == "interface" and target.interface is not None:
                    for item in model.interface_items(target.interface):
                        item_paths = [f"{path}.{item.name}"]
                        if exposure.key == ("default",) and target.interface.default:
                            item_paths.append(f"{prefix}.{item.name}" if prefix else item.name)
                        for item_path in item_paths:
                            paths.setdefault((id(namespace), namespace_root, item_path), []).append(
                                (exposure, item, model.package)
                            )
        for (_package_id, _namespace_root, path), declarations in paths.items():
            distinct = {self._target_key(target) for _, target, _ in declarations}
            if len(distinct) < 2:
                continue
            for exposure, _target, owner in declarations:
                if owner is not self.package:
                    continue
                self.error(
                    "semantic.exposure-unique",
                    exposure.source,
                    exposure.name,
                    f"composed exposure path {path} identifies multiple targets",
                    exposure.line,
                )

    @staticmethod
    def _same_target(left: _SemanticTarget, right: _SemanticTarget) -> bool:
        return _SemanticChecker._target_key(left) == _SemanticChecker._target_key(right)

    @staticmethod
    def _target_key(target: _SemanticTarget) -> tuple:
        return (
            id(target.package),
            target.kind,
            target.module.path if target.module is not None else None,
            target.interface.source.path if target.interface is not None else None,
            id(target.item) if target.item is not None else None,
            target.decision.id if target.decision is not None else None,
            target.dependency.raw if target.dependency is not None else None,
        )

    @staticmethod
    def _parent_module_path(path: str) -> str:
        return path.rsplit("/", 1)[0] if "/" in path else ""

    def _resolve_impl_items(self) -> None:
        for module in self.package.modules:
            body = module.body
            if body is not None:
                resolver = self.resolver_for(body, module)
                implemented = self.model.implemented[module.path]
                implemented_items: dict[str, list[_SemanticTarget]] = {}
                for interface in implemented:
                    for target in self.model.interface_items(interface):
                        implemented_items.setdefault(target.name, []).append(target)
                for item in body.items:
                    if item.view not in {"Structure", "Flow", "Rules"}:
                        continue
                    if item.impl is None:
                        # An item whose retired pair opener was stacked with a
                        # marker reads as the marker alone; its retired opener
                        # line is reported and nothing cascades from its pairing.
                        if item.name in implemented_items and not item.retired_pair:
                            self.error("semantic.paired", body, item.name, "unpaired body item bears an implemented interface item's name", item.line)
                        continue
                    resolution = resolver.resolve(item.impl, relation=True)
                    interface = self._one_interface(resolution)
                    if interface is None or interface not in implemented:
                        self.error("semantic.relations", body, item.impl, "pair relation does not name an interface this module implements", item.line)
                        continue
                    self.model.pair_interfaces[(body.path, id(item))] = interface
                    matches = [target for target in self.model.interface_items(interface) if target.name == item.name]
                    if len(matches) != 1:
                        self.error("semantic.paired", body, item.name, "pair has no unique same-named interface item", item.line)
                    else:
                        self.model.pair_targets[(body.path, id(item))] = self._pair_target_provenance(resolution, matches)
        for interface in self.model.interfaces:
            if interface.kind == "provider":
                continue
            source = interface.source
            resolver = self.resolver_for(source, interface.module)
            implemented = set(interface.implements)
            for item in source.items:
                if item.impl is None:
                    continue
                resolution = resolver.resolve(item.impl, relation=True)
                provided = self._one_interface(resolution)
                if provided is None or provided not in implemented:
                    self.error("semantic.relations", source, item.impl, "public pair relation does not name a provider interface this consumer implements", item.line)
                    continue
                self.model.pair_interfaces[(source.path, id(item))] = provided
                matches = [target for target in self.model.interface_items(provided) if target.name == item.name]
                if len(matches) != 1:
                    self.error("semantic.paired", source, item.name, "public pair has no unique same-named provider item", item.line)
                else:
                    self.model.pair_targets[(source.path, id(item))] = self._pair_target_provenance(resolution, matches)
        self._check_required_pairs()

    def _required_pair_target(self, target: _SemanticTarget) -> bool:
        """Apply the current implementing qualifier and included-self exception."""

        item = target.item
        if (
            item is None
            or item.view not in {"Structure", "Flow", "Rules"}
            or item.direction is not None
            or item.impl is not None
        ):
            return False
        declaring = target.interface
        if declaring is None:
            return False
        model = self.models.get(id(declaring.package), self.model)
        return declaring not in model.self_implemented

    def _has_required_pair(
        self,
        source: SourceFile,
        interface: _SemanticInterface,
        item_name: str,
    ) -> bool:
        return any(
            item.name == item_name
            and self.model.pair_interfaces.get((source.path, id(item))) is interface
            for item in source.items
        )

    def _check_required_pairs(self) -> None:
        """Require every explicit implementation to account for each required item."""

        for module in self.package.modules:
            body = module.body
            if body is None:
                continue
            for implemented in self.model.implemented.get(module.path, set()):
                implemented_model = self.models.get(id(implemented.package), self.model)
                if implemented in implemented_model.self_implemented:
                    continue
                for target in self.model.interface_items(implemented):
                    if not self._required_pair_target(target):
                        continue
                    if self._has_required_pair(body, implemented, target.name):
                        continue
                    item = target.item
                    self.error(
                        "semantic.paired",
                        target.source or implemented.source,
                        target.name,
                        f"implementation-required item has no explicit same-named pair in the owning body of {module.name}",
                        item.line if item is not None else 0,
                    )
        for consumer in self.model.interfaces:
            if consumer.kind != "consumer":
                continue
            for provided in consumer.implements:
                provided_model = self.models.get(id(provided.package), self.model)
                if provided in provided_model.self_implemented:
                    continue
                for target in self.model.interface_items(provided):
                    if not self._required_pair_target(target):
                        continue
                    if self._has_required_pair(consumer.source, provided, target.name):
                        continue
                    item = target.item
                    self.error(
                        "semantic.paired",
                        target.source or consumer.source,
                        target.name,
                        f"implementation-required provider item has no explicit same-named public pair in consumer interface {consumer.name}",
                        item.line if item is not None else 0,
                    )

    def _check_body_unique_names(self) -> None:
        for module in self.package.modules:
            body = module.body
            if body is None:
                continue
            groups: dict[str, list[Item]] = {}
            for item in body.items:
                groups.setdefault(item.name, []).append(item)
            for name, items in groups.items():
                if len(items) < 2:
                    continue
                interfaces = [
                    self.model.pair_interfaces.get((body.path, id(item)))
                    for item in items
                ]
                distinct_pairs = all(interface is not None for interface in interfaces) and len({id(interface) for interface in interfaces}) == len(items)
                if not distinct_pairs:
                    self.error("semantic.unique-names", body, name, "body declares an item name more than once for one interface", items[1].line)

    def _check_public_pair_unique_names(self) -> None:
        for interface in self.model.interfaces:
            groups: dict[str, list[Item]] = {}
            for item in interface.source.items:
                groups.setdefault(item.name, []).append(item)
            for name, items in groups.items():
                if len(items) < 2:
                    continue
                # Only same-named public pairs under genuinely different
                # provider relations share a name. A pair never legalizes an
                # additional unpaired or same-relation declaration.
                if any(item.impl is None for item in items):
                    if all(item.impl is None for item in items):
                        continue  # The early unpaired-name check reports this once.
                    self.error("semantic.unique-names", interface.source, name, "public pairs and unpaired items declare one item name", items[1].line)
                    continue
                providers = [
                    self.model.pair_interfaces.get((interface.source.path, id(item)))
                    for item in items
                ]
                distinct_pairs = all(provided is not None for provided in providers) and len({id(provided) for provided in providers}) == len(items)
                if not distinct_pairs:
                    self.error("semantic.unique-names", interface.source, name, "public pairs declare an item name more than once for one provider interface", items[1].line)

    @staticmethod
    def _pair_target_provenance(
        resolution: _SemanticResolution,
        matches: list[_SemanticTarget],
    ) -> list[_SemanticTarget]:
        if resolution.status != "ok" or len(resolution.targets) != 1:
            return matches
        public = resolution.targets[0]
        return [
            replace(
                match,
                external=match.external or public.external,
                paired_half=True,
                exposure=match.exposure or public.exposure,
                exposure_chain=match.exposure_chain or public.exposure_chain,
            )
            for match in matches
        ]

    @staticmethod
    def _one_interface(resolution: _SemanticResolution) -> _SemanticInterface | None:
        if resolution.status == "ok" and len(resolution.targets) == 1:
            return resolution.targets[0].interface if resolution.targets[0].kind == "interface" else None
        return None

    def _check_aliases(self) -> None:
        for source in self.package.files:
            if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
                continue
            module = self.package.module_map[source.module]
            resolver = self.resolver_for(source, module)
            declarations = resolver.alias_declarations
            if not declarations:
                continue
            local_names = self._local_names(resolver)
            counts = {
                name: sum(alias.name == name for alias in declarations)
                for name in {alias.name for alias in declarations}
            }
            for alias in declarations:
                if not alias.derived and not _SEMANTIC_IDENTIFIER.fullmatch(alias.name):
                    self.error("semantic.alias-unique", source, alias.name, "rename alias is not a lowercase ASCII identifier")
                if counts[alias.name] > 1:
                    self.error("semantic.alias-unique", source, alias.name, "explicit and derived aliases declare the same local name more than once")
                if alias.name in resolver.prelude_names:
                    self.error("semantic.alias-unique", source, alias.name, "alias collides with an included edition prelude spelling")
                if alias.name in local_names:
                    self.error("semantic.alias-unique", source, alias.name, "alias collides with a visible dependency or local reference name")
                if resolver.aliases.get(alias.name) is not alias:
                    continue
                resolution = resolver._resolve_alias(alias.name, ())
                if resolution.status == "alias-cycle":
                    path = resolution.detail.split(" -> ")
                    repeated = path[-1]
                    participants = path[path.index(repeated) : -1] if repeated in path[:-1] else []
                    if alias.name in participants:
                        self.error("semantic.alias-cycle", source, alias.name, resolution.detail)
                elif resolution.status == "ambiguous":
                    self.error("semantic.alias-ambiguous", source, alias.name, resolution.detail)
                elif resolution.status in {"unresolved", "form", "sight", "wrong-dependency"}:
                    self.error("semantic.alias-target", source, alias.name, resolution.detail)

    def _local_names(self, resolver: _SemanticResolver) -> set[str]:
        if resolver.context == "workspace decision":
            return {member.name for member in self.workspace_members}
        names = {selector.id.rsplit("/", 1)[-1] for selector in self.package.dependencies}
        for interface in self.model.by_module.get(resolver.module.path, []):
            names.add("default" if interface.default else interface.name)
            if (
                resolver.context == "interface" and interface is resolver.owner
            ) or (
                resolver.context == "decision" and interface.default
            ):
                names.update(target.name for target in self.model.interface_items(interface))
        if resolver.context in {"body", "decision"}:
            names.update(target.name for target in self.model.body_items.get(resolver.module.path, []))
        if resolver.context == "body":
            for item in resolver.source.items:
                pair_interface = self.model.pair_interfaces.get((resolver.source.path, id(item)))
                if pair_interface is not None:
                    names.update(target.name for target in self.model.interface_items(pair_interface))
        if resolver.context == "decision":
            names.update(target.name for target in self.model.decisions.get(resolver.module.path, []))
        for target in self.model.modules.values():
            if resolver._visible(target, True, False):
                names.add(target.name)
                if target.module is not None and target.module.path == "":
                    names.add(self.package.name)
        for exposure in self.model.exposures_by_module.get(resolver.module.path, []):
            names.add(exposure.key[0])
        return names

    def _decision_file_mnemonic(self, source: SourceFile) -> str | None:
        mnemonics: set[str] = set()
        for decision in source.decisions:
            match = re.fullmatch(r"([A-Za-z][A-Za-z0-9-]*)-[0-9]+", decision.id)
            if match:
                mnemonics.add(match.group(1))
        return mnemonics.pop() if len(mnemonics) == 1 else None

    @staticmethod
    def _bare_decision_refs(
        source: SourceFile, decision: Decision, mnemonic: str
    ) -> list[tuple[str, int]]:
        lines = _mask_literals(source.content).splitlines(keepends=True)
        text = "".join(lines[decision.line - 1 : decision.end_line])
        opening = re.match(r"\s*\*\*" + re.escape(decision.id) + r"(?=\.)", text)
        if opening:
            text = " " * opening.end() + text[opening.end() :]
        kept_lines: list[str] = []
        in_formerly = False
        for line in text.splitlines(keepends=True):
            field = re.match(r"^\s*\*([^*\n]+)\*[ \t]+", line)
            if field:
                in_formerly = field.group(1).strip().casefold() == "formerly"
            kept_lines.append(
                "".join("\n" if character == "\n" else " " for character in line)
                if in_formerly
                else line
            )
        text = "".join(kept_lines)
        text = re.sub(r"\[[^\[\]\n]+\]", lambda match: " " * len(match.group(0)), text)
        pattern = re.compile(
            rf"(?<![A-Za-z0-9-]){re.escape(mnemonic)}-[0-9]+(?![0-9-])"
        )
        return [
            (match.group(0), decision.line + text.count("\n", 0, match.start()))
            for match in pattern.finditer(text)
        ]

    def _sites(self) -> list[_SemanticSite]:
        sites: list[_SemanticSite] = []
        for module in self.package.modules:
            for source in module.files:
                if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
                    continue
                owner = self.model.by_source.get(source.path)
                context = (
                    "interface"
                    if owner is not None
                    else "workspace decision"
                    if source.kind == "workspace decisions"
                    else "decision"
                    if source.kind == "decisions"
                    else "body"
                )
                ranges: list[tuple[int, int, int]] = []
                if source.kind in {"decisions", "workspace decisions"}:
                    ranges = [(decision.line, decision.end_line, decision.line - 1) for decision in source.decisions if decision.active]
                else:
                    ranges = [(1, len(source.content.splitlines()), 0)]
                lines = source.content.splitlines(keepends=True)
                for start, end, offset in ranges:
                    text = "".join(lines[start - 1 : end])
                    relation_lines = {
                        start + index
                        for index, line in enumerate(text.splitlines())
                        if re.match(r"^\s*(?:implements|impl)\s+\[[^\]]+\]\s*:?\s*$", line)
                    }
                    for reference, line in extract_refs(text, with_lines=True):
                        physical = line + offset
                        if physical in relation_lines:
                            continue
                        containing_item = next(
                            (
                                item
                                for item in source.items
                                if item.line <= physical <= item.end_line
                            ),
                            None,
                        )
                        sites.append(
                            _SemanticSite(
                                source,
                                module,
                                reference,
                                physical,
                                context,
                                owner,
                                containing_item is not None,
                                containing_item,
                            )
                        )
                if source.kind in {"decisions", "workspace decisions"}:
                    mnemonic = self._decision_file_mnemonic(source)
                    if mnemonic is not None:
                        for decision in source.decisions:
                            if not decision.active:
                                continue
                            for reference, physical in self._bare_decision_refs(source, decision, mnemonic):
                                sites.append(
                                    _SemanticSite(source, module, reference, physical, context, owner)
                                )
        return sites

    def _resolve_sites(self) -> None:
        for site in self._sites():
            if "@" in site.reference:
                try:
                    locator = parse_structural_locator(self.package, site.reference)
                except ValueError as error:
                    self.error("semantic.structural-locator", site.source, site.reference, str(error), site.line)
                else:
                    self.structural_sites.append((site, locator))
                continue
            resolver = self.resolver_for(site.source, site.module)
            resolution = resolver.resolve(site.reference, item=site.item)
            if resolution.status == "unresolved":
                hidden = self._hidden_dependency(site.reference)
                if hidden:
                    self.error("semantic.dependency", site.source, site.reference, "reference uses a supplied package that is not a declared dependency", site.line)
                else:
                    self.error("semantic.resolved", site.source, site.reference, resolution.detail, site.line)
                continue
            if resolution.status == "ambiguous":
                self.error("semantic.ambiguous", site.source, site.reference, resolution.detail, site.line)
                continue
            if resolution.status == "sight":
                self.error("semantic.sight", site.source, site.reference, resolution.detail, site.line)
                continue
            if resolution.status == "form":
                self.error("semantic.reference-form", site.source, site.reference, resolution.detail, site.line)
                continue
            if resolution.status == "wrong-dependency":
                self.error("semantic.dependency", site.source, site.reference, resolution.detail, site.line)
                continue
            if resolution.status == "unavailable":
                self.unavailable_sites.append((site, resolution))
            if resolution.status != "ok":
                continue
            self.resolved_sites.append((site, resolution))
            self._review_default_item_path(site, resolution, resolver)
            if site.context == "interface" and any(target.kind in {"body-item", "decision"} for target in resolution.targets):
                self.error("semantic.independent", site.source, site.reference, "interface reference lands on a body item or decision", site.line)

    def _review_default_item_path(
        self,
        site: _SemanticSite,
        resolution: _SemanticResolution,
        resolver: _SemanticResolver,
    ) -> None:
        if site.context == "workspace decision":
            return
        parts = [part.strip() for part in site.reference.split(".")]
        if len(parts) != 2 or parts[0] != "default" or not parts[1] or "default" in resolver.aliases:
            return
        default = self.model.default_interface(site.module)
        if default is None:
            return
        default_items = {self._target_key(target) for target in self.model.interface_items(default)}
        if not any(self._target_key(target) in default_items for target in resolution.targets):
            return
        suggestion = f"{site.module.name}.{parts[1]}"
        named = resolver.resolve(suggestion, item=site.item)
        if named.status != "ok" or not named.targets:
            return
        original_identities = {self._target_key(target) for target in resolution.targets}
        named_identities = {self._target_key(target) for target in named.targets}
        if original_identities != named_identities:
            return
        self.findings.append(Finding(
            "semantic.default-item-path",
            "review",
            site.source.path,
            site.reference,
            f"prefer module-named collapsed path [{suggestion}]; both forms resolve to the same target",
            site.line,
        ))

    def _hidden_dependency(self, reference: str) -> bool:
        parts = reference.split(".")
        declared = {selector.id for selector in self.package.dependencies}
        for dependency in self.dependencies:
            if dependency.id in declared or dependency.name != parts[0]:
                continue
            model = self.models.get(id(dependency))
            if model is None:
                supplied = [candidate for candidate in self.dependencies if candidate is not dependency]
                prepared = _SemanticChecker(dependency, supplied)
                prepared._resolve_implements()
                prepared._resolve_includes()
                prepared._check_implementations()
                prepared._resolve_exposures()
                prepared._resolve_impl_items()
                self.models[id(dependency)] = prepared.model
                model = prepared.model
            root = next((module for module in dependency.modules if module.path == ""), None)
            if len(parts) == 1:
                return True
            if root is None:
                continue
            resolver = next(iter(self.resolvers.values()), None)
            if resolver is None:
                continue
            target = _SemanticTarget("module", dependency, root.name, module=root)
            resolution = resolver._module_continuation(target, parts[1:], dependency=True)
            if resolution.status == "ok":
                return True
        return False

    def _decision_item_references(self, text: str) -> tuple[list[tuple[str, bool]], str]:
        """Return bracketed item references and their joining punctuation."""

        references = [(reference, False) for reference in extract_refs(text)]
        shape = re.sub(r"\[[^\[\]\n]+\](?!\()", "\x00", text.strip())
        return references, shape

    def _resolve_decision_reference(
        self,
        resolver: _SemanticResolver,
        reference: str,
        *,
        bare: bool,
    ) -> _SemanticResolution:
        return resolver.resolve(reference)

    def _check_decision_statements(self) -> None:
        for module in self.package.modules:
            for source in module.files:
                if source.kind != "decisions":
                    continue
                resolver = self.resolver_for(source, module)
                for decision in source.decisions:
                    if not decision.active:
                        continue
                    fields = list(decision.fields.items())
                    stated_by_index = next(
                        (index for index, (key, _value) in enumerate(fields) if key == "Stated by"),
                        None,
                    )
                    if stated_by_index is None:
                        continue
                    if stated_by_index != 0:
                        self.error(
                            "semantic.stated-by-form",
                            source,
                            decision.id,
                            "Stated by, when present, must be the active decision's first field",
                            decision.line,
                        )
                        continue
                    stated_by = fields[0][1]
                    references, shape = self._decision_item_references(stated_by)
                    if not references or not re.fullmatch(
                        r"\x00(?:(?:\s*,\s*(?:and\s+)?|\s+and\s+)\x00)*\.?",
                        shape,
                    ):
                        self.error(
                            "semantic.stated-by-form",
                            source,
                            decision.id,
                            "Stated by must hold item references with only permitted joining punctuation and words",
                            decision.line,
                        )
                    for reference, bare in references:
                        if "@" in reference:
                            # Structural designation evidence is collected by
                            # _resolve_sites and adds no ordinary Stated by edge.
                            continue
                        resolution = self._resolve_decision_reference(
                            resolver, reference, bare=bare
                        )
                        if resolution.status != "ok" or not any(
                            target.kind in {"item", "body-item", "edition-item", "interface", "module"}
                            for target in resolution.targets
                        ):
                            self.error(
                                "semantic.stated-by-target",
                                source,
                                decision.id,
                                f"Stated by reference [{reference}] does not land on one item or unit",
                                decision.line,
                            )

    def _check_definitions(self) -> None:
        nodes: dict[tuple[str, int], tuple[SourceFile, Item]] = {}
        graph: dict[tuple[str, int], set[tuple[str, int]]] = {}
        for module in self.package.modules:
            for source in module.files:
                for item in source.items:
                    node = (source.path, id(item))
                    nodes[node] = (source, item)
                    graph[node] = set()
        for site, resolution in self.resolved_sites:
            origin = next(
                (
                    item
                    for item in site.source.items
                    if item.line <= site.line <= item.end_line
                ),
                None,
            )
            if origin is None:
                continue
            origin_node = (site.source.path, id(origin))
            for target in resolution.targets:
                if (
                    target.kind not in {"item", "body-item"}
                    or target.source is None
                    or target.item is None
                ):
                    continue
                target_node = (target.source.path, id(target.item))
                if target_node not in graph:
                    continue
                graph[origin_node].add(target_node)

        for member in _graph_cycle_nodes(graph, include_self=False):
            source, item = nodes[member]
            self.error(
                "semantic.definition-cycle",
                source,
                item.name,
                "item definitions form a reference cycle",
                item.line,
            )

    def _compute_uses(self) -> None:
        for site, resolution in self.resolved_sites:
            if resolution.edition:
                continue
            for target in resolution.targets:
                interface = target.interface if target.kind in {"interface", "item"} else None
                if interface is None or interface.package is not self.package:
                    continue
                if interface.module is site.module:
                    continue
                self.used_modules[site.module.path].add(interface.module.path)
                self.used_interfaces[site.module.path].add(interface)

    def _interface_graphs(
        self,
    ) -> tuple[
        dict[_SemanticInterface, set[_SemanticInterface]],
        dict[_SemanticInterface, set[_SemanticInterface]],
    ]:
        include_graph = {interface: set(interface.includes) for interface in self.model.interfaces}
        reference_graph = {interface: set() for interface in self.model.interfaces}
        for site, resolution in self.resolved_sites:
            if site.owner is None:
                continue
            for target in resolution.targets:
                if target.interface is None:
                    continue
                # An item naming another item on its own interface is not an
                # interface dependency.  Explicit interface self-references and
                # inclusion edges remain in the graph and are still diagnosed.
                if target.kind == "item" and target.interface is site.owner:
                    continue
                reference_graph[site.owner].add(target.interface)
        return include_graph, reference_graph

    def _check_cycles(self) -> None:
        include_graph, reference_graph = self._interface_graphs()
        combined_graph = {
            interface: include_graph[interface] | reference_graph[interface]
            for interface in self.model.interfaces
        }
        include_cycles = self._cycle_nodes(include_graph, include_self=True)
        for interface in self._cycle_nodes(combined_graph, include_self=True):
            if interface in include_cycles:
                self.error("semantic.includes-cycle", interface.source, interface.name, "interface inclusion forms a cycle")
            else:
                self.error("semantic.interface-cycle", interface.source, interface.name, "interface inclusion and references form a cycle")
        for interface in self.model.interfaces:
            groups: dict[str, list[_SemanticTarget]] = {}
            for target in self.model.interface_items(interface):
                groups.setdefault(target.name, []).append(target)
            for name, targets in groups.items():
                distinct = _semantic_unique(targets)
                if len(distinct) > 1 and len({id(target.interface) for target in distinct}) > 1 and not self._distinct_public_pair_name(distinct):
                    self.error("semantic.unique-names", interface.source, name, "included interfaces expose colliding item names")

    def _distinct_public_pair_name(self, targets: list[_SemanticTarget]) -> bool:
        providers: list[_SemanticInterface] = []
        for target in targets:
            if target.kind != "item" or target.interface is None or target.item is None or target.item.impl is None:
                return False
            model = self.models.get(id(target.package), self.model)
            provided = model.pair_interfaces.get((target.interface.source.path, id(target.item)))
            if provided is None:
                return False
            providers.append(provided)
        return len({id(provided) for provided in providers}) == len(providers)

    @staticmethod
    def _cycle_nodes(
        graph: dict[_SemanticInterface, set[_SemanticInterface]],
        *,
        include_self: bool,
    ) -> set[_SemanticInterface]:
        return _graph_cycle_nodes(graph, include_self=include_self)

    def _check_complete_uses(self) -> None:
        root = next((module for module in self.package.modules if module.path == ""), None)
        if root is None or root.body is None:
            return
        declarations: dict[str, tuple[Item, set[str]]] = {}
        ambiguous: set[str] = set()
        resolver = self.resolver_for(root.body, root)
        for item in root.body.items:
            parsed = self._parse_complete_use(item, resolver)
            if parsed is None:
                continue
            subject, expected = parsed
            if subject in declarations:
                ambiguous.add(subject)
            else:
                declarations[subject] = (item, expected)
        for subject in ambiguous:
            declarations.pop(subject, None)
        self.declared_uses = {
            subject: expected for subject, (_, expected) in declarations.items()
        }
        for subject, (item, expected) in declarations.items():
            actual = self.used_modules.get(subject, set())
            if actual != expected:
                missing = sorted(expected - actual)
                unexpected = sorted(actual - expected)
                details = []
                if missing:
                    details.append("missing " + ", ".join(missing))
                if unexpected:
                    details.append("undeclared " + ", ".join(unexpected))
                self.error("semantic.uses", root.body, subject or self.package.name, "; ".join(details) or "use declaration differs from resolved references", item.line)

    @staticmethod
    def _edition_contract_item(target: _SemanticTarget, name: str) -> bool:
        if target.kind == "edition-item":
            return target.name == name
        if (
            target.kind != "item"
            or target.item is None
            or target.interface is None
            or target.package.id != LANGUAGE_PACKAGE_ID
        ):
            return False
        target_path = EDITION_PRELUDE[name].split(".")
        if len(target_path) == 3:
            module_path, interface_name, item_name = target_path
        else:
            module_path, item_name = target_path
            interface_name = module_path
        return (
            target.interface.module.path == module_path
            and target.interface.name == interface_name
            and target.item.name == item_name
        )

    def _contract_reference(
        self, resolver: _SemanticResolver, reference: str, name: str
    ) -> bool:
        resolution = resolver.resolve(reference)
        return resolution.status == "ok" and any(
            self._edition_contract_item(target, name) for target in resolution.targets
        )

    def _parse_complete_use(
        self, item: Item, resolver: _SemanticResolver
    ) -> tuple[str, set[str]] | None:
        text = item.statements.strip()
        references = extract_refs(text)
        uses_indices = [
            index
            for index, reference in enumerate(references)
            if self._contract_reference(resolver, reference, "uses")
        ]
        if len(uses_indices) != 1:
            return None
        uses_index = uses_indices[0]
        if uses_index < 1 or not references[uses_index - 1].endswith(".default"):
            return None
        subject_name = references[uses_index - 1][: -len(".default")]
        subject = self._direct_default_module(subject_name)
        if subject is None:
            return None
        trailing = references[uses_index + 1 :]
        if len(trailing) == 1 and self._contract_reference(resolver, trailing[0], "interface"):
            if not re.search(rf"\bno\s+\[{re.escape(trailing[0])}\]", text):
                return None
            return subject, set()
        if (
            not text.endswith("alone")
            or len(trailing) < 3
            or not self._contract_reference(resolver, trailing[0], "interface")
            or not self._contract_reference(resolver, trailing[1], "module")
        ):
            return None
        expected: set[str] = set()
        root = next((module for module in self.package.modules if module.path == ""), None)
        if root is None:
            return None
        for reference in trailing[2:]:
            resolution = resolver.resolve(reference)
            if resolution.status != "ok" or len(resolution.targets) != 1:
                return None
            target = resolution.targets[0]
            if target.kind != "interface" or target.interface is None:
                return None
            module = target.interface.module
            if not self._is_direct_part(module, root):
                return None
            expected.add(module.path)
        return subject, expected

    def _direct_default_module(self, name: str) -> str | None:
        root = next((module for module in self.package.modules if module.path == ""), None)
        if root is None:
            return None
        for module in self.package.modules:
            if module.name == name and self._is_direct_part(module, root) and self.model.default_interface(module) is not None:
                return module.path
        return None

    @staticmethod
    def _is_direct_part(module: Module, root: Module) -> bool:
        prefix = f"{root.path}/" if root.path else ""
        return module.path.startswith(prefix) and module.path != root.path and "/" not in module.path[len(prefix) :]

    def _check_structural_joins(self) -> None:
        defaults: dict[str, _SemanticInterface] = {}
        for name in ("model", "grammar", "source"):
            module = next((module for module in self.package.modules if module.name == name), None)
            default = self.model.default_interface(module) if module is not None else None
            if default is None:
                return
            defaults[name] = default
        model_items = {item.name for item in defaults["model"].source.items}
        grammar_items = {item.name for item in defaults["grammar"].source.items}
        for item in defaults["source"].source.items:
            if item.name not in model_items or item.name not in grammar_items:
                continue
            references = set(extract_refs(item.statements))
            required = {f"model.{item.name}", f"grammar.{item.name}"}
            missing = sorted(required - references)
            if missing:
                self.error(
                    "semantic.join",
                    defaults["source"].source,
                    item.name,
                    "same-named source item does not reference " + " and ".join(missing),
                    item.line,
                )

    def _available_public_targets(self, model: _SemanticModel) -> set[tuple]:
        available: set[tuple] = set()
        for exposure in model.reachable_exposures():
            target = exposure.target
            if (
                target is None
                or target.kind != "interface"
                or target.interface is None
            ):
                continue
            available.add(self._target_key(target))
            available.update(
                self._target_key(item)
                for item in model.interface_items(target.interface)
            )
        return available

    def _target_available(self, target: _SemanticTarget, available: set[tuple]) -> bool:
        if target.kind == "edition-item":
            return True
        if target.kind == "dependency":
            return target.dependency in self.package.dependencies
        if target.kind == "member":
            return any(target.package is member for member in self.workspace_members)
        if target.kind not in {"module", "interface", "item"}:
            return False
        if target.kind == "module":
            return target.module is not None and target.module.path == ""
        model = self.models.get(id(target.package))
        if model is None:
            return False
        return self._target_key(target) in self._available_public_targets(model)

    @staticmethod
    def _exposure_descriptor(exposure: _SemanticExposure) -> tuple:
        return (
            exposure.module.path,
            exposure.source.path,
            exposure.key,
            exposure.value,
        )

    def _exposure_scope_for_target(self, target: _SemanticTarget) -> list[_SemanticExposure]:
        """Return only root chains and descendants needed for one foreign target."""

        exposures = {
            self._exposure_descriptor(exposure): exposure
            for exposure in self.model.reachable_exposures()
        }
        goals: list[_SemanticExposure] = []
        if target.exposure is not None:
            goal = exposures.get(self._exposure_descriptor(target.exposure))
            if goal is not None:
                goals.append(goal)
        if not goals:
            direct = [
                exposure
                for exposure in exposures.values()
                if exposure.target is not None
                and self._same_target(exposure.target, target)
            ]
            goals.extend(direct)
        if not goals and target.kind == "item":
            for exposure in exposures.values():
                exposed = exposure.target
                if exposed is None or exposed.kind != "interface" or exposed.interface is None:
                    continue
                if any(self._same_target(item, target) for item in self.model.interface_items(exposed.interface)):
                    goals.append(exposure)

        related: set[_SemanticExposure] = set()
        reachable = self.model.reachable_exposures()
        reverse: dict[_SemanticExposure, set[_SemanticExposure]] = {}
        reachable_set = set(reachable)
        for parent in reachable:
            children = list(parent.dependencies)
            exposed = parent.target
            if (
                exposed is not None
                and exposed.package is self.package
                and exposed.kind == "module"
                and exposed.module is not None
            ):
                children.extend(
                    candidate
                    for candidate in self.model.exposures_by_module.get(exposed.module.path, [])
                    if candidate.target is not None
                )
            for child in children:
                if child in reachable_set:
                    reverse.setdefault(child, set()).add(parent)
        pending = list(goals)
        while pending:
            current = pending.pop()
            if current in related:
                continue
            related.add(current)
            pending.extend(reverse.get(current, set()))
        scope = set(related)
        for goal in goals:
            scope.update(self.model.reachable_exposures([goal]))
        return [
            exposure
            for exposure in reachable
            if exposure in scope
        ]

    def _compute_public_closure(
        self,
        exposure_scope: Iterable[_SemanticExposure] | None = None,
        _scheduler: dict | None = None,
    ) -> tuple[dict[tuple[str, int, str], tuple[_SemanticSite, _SemanticResolution]], PublicReading]:
        initial_exposures = (
            self.model.reachable_exposures()
            if exposure_scope is None
            else list(exposure_scope)
        )
        own_scheduler = _scheduler is None
        scheduler = _scheduler if _scheduler is not None else {"pending": [], "queued": set(), "active": set(), "exposure_owners": {}}
        marker = (
            id(self.package),
            tuple(sorted(self._exposure_descriptor(exposure) for exposure in initial_exposures)),
        )
        scheduler["active"].add(marker)
        sources: dict[str, SourceFile] = {}
        contract_sources: set[str] = set()
        module_paths: set[str] = set()
        foreign_units: dict[tuple[str, str], PublicUnit] = {}
        foreign_modules: dict[tuple[str, str], PublicModule] = {}
        foreign_checkers: dict[int, _SemanticChecker] = {}
        foreign_readings: dict[tuple, PublicReading] = {}
        selected_exposures: list[_SemanticExposure] = []
        selected_exposure_set: set[_SemanticExposure] = set()

        def add_module(path: str) -> None:
            while path:
                module_paths.add(path)
                path = self._parent_module_path(path)

        exposure_owners: dict[int, tuple[_SemanticExposure, str]] = scheduler["exposure_owners"]

        def exposure_owner(through: _SemanticExposure | None) -> str:
            if through is None:
                return self.package.id
            marker = id(through)
            cached = exposure_owners.get(marker)
            if cached is not None and cached[0] is through:
                return cached[1]
            owner = next(
                (
                    model.package.id
                    for model in self.models.values()
                    if any(candidate is through for candidate in model.exposures)
                ),
                self.package.id,
            )
            exposure_owners[marker] = (through, owner)
            return owner

        def schedule_foreign(
            target: _SemanticTarget,
            through: _SemanticExposure | None,
        ) -> None:
            request = (
                exposure_owner(through),
                None
                if through is None
                else (*self._exposure_descriptor(through), through.line),
                self._target_key(target),
            )
            if request in scheduler["queued"]:
                return
            scheduler["queued"].add(request)
            scheduler["pending"].append((self, target, through))

        def merge_foreign(
            target: _SemanticTarget,
            through: _SemanticExposure | None = None,
            _context: _SemanticChecker | None = None,
        ) -> None:
            context = _context or self
            if through is None and target.exposure_chain:
                schedule_foreign(target, target.exposure_chain[0])
                return
            if scheduler["active"]:
                schedule_foreign(target, through)
                return
            if through is None:
                package = target.package
            else:
                owner = next(
                    (
                        model
                        for model in context.models.values()
                        if through in model.exposures
                    ),
                    None,
                )
                if owner is None:
                    return
                package = owner.package
                target = replace(target, exposure=through)
            if id(package) not in foreign_checkers:
                supplied = [
                    candidate for candidate in context.dependencies if candidate is not package
                ]
                checker = _SemanticChecker(package, supplied, _prepare_dependencies=False)
                if id(package) in context.models:
                    checker.models.update(context.models)
                    checker.model = context.models[id(package)]
                checker.run(check_public_closure=False)
                foreign_checkers[id(package)] = checker
            checker = foreign_checkers[id(package)]
            scope = checker._exposure_scope_for_target(target)
            if not scope:
                return
            key = (
                id(package),
                tuple(sorted(self._exposure_descriptor(exposure) for exposure in scope)),
            )
            if key not in foreign_readings:
                _selected, foreign_readings[key] = checker._compute_public_closure(scope, _scheduler=scheduler)
            reading = foreign_readings[key]
            for unit in reading.units:
                key = (unit.package_id, unit.path)
                previous = foreign_units.get(key)
                if previous is not None:
                    unit = replace(
                        previous,
                        dependencies=tuple(
                            sorted(set(previous.dependencies) | set(unit.dependencies))
                        ),
                        exposures=tuple(
                            sorted(set(previous.exposures) | set(unit.exposures))
                        ),
                    )
                foreign_units[key] = unit
            for module in reading.modules:
                foreign_modules[(module.package_id, module.path)] = module

        def add_source(source: SourceFile, *, contract: bool = True) -> None:
            if source.path not in sources:
                sources[source.path] = source
                add_module(source.module)
            if not contract or source.path in contract_sources:
                return
            contract_sources.add(source.path)
            owner = self.model.by_source.get(source.path)
            if owner is None:
                return
            pending = list(owner.includes)
            seen: set[_SemanticInterface] = set()
            while pending:
                included = pending.pop()
                if included in seen:
                    continue
                seen.add(included)
                if included.package is self.package:
                    add_source(included.source)
                    pending.extend(included.includes)
                    continue
                target = self.include_targets.get((owner, included))
                if target is None:
                    target = _SemanticTarget(
                        "interface",
                        included.package,
                        included.name,
                        module=included.module,
                        interface=included,
                        source=included.source,
                        external=True,
                    )
                merge_foreign(target)

        def add_exposure(exposure: _SemanticExposure) -> None:
            if exposure in selected_exposure_set:
                return
            selected_exposure_set.add(exposure)
            selected_exposures.append(exposure)
            add_source(exposure.source, contract=False)
            target = exposure.target
            if target is None:
                return
            if target.package is not self.package:
                if self._target_available(target, set()):
                    merge_foreign(target)
                return
            if target.source is not None:
                add_source(target.source)

        for exposure in initial_exposures:
            if any(source is exposure.source for source in self.package.files):
                add_exposure(exposure)
            elif exposure.target is not None and self._target_available(exposure.target, set()):
                merge_foreign(exposure.target)

        available = self._available_public_targets(self.model)
        selected: dict[tuple[str, int, str], tuple[_SemanticSite, _SemanticResolution]] = {}
        changed = True
        while changed:
            changed = False
            before = len(sources)
            for site, resolution in self.resolved_sites:
                if site.source.path not in sources:
                    continue
                key = (site.source.path, site.line, site.reference)
                selected[key] = (site, resolution)
                if resolution.edition:
                    continue
                for target in resolution.targets:
                    if not self._target_available(target, available):
                        continue
                    if target.package is not self.package:
                        if target.kind not in {"dependency", "member"}:
                            merge_foreign(target)
                        continue
                    for needed in self._exposure_scope_for_target(target):
                        add_exposure(needed)
                    if target.source is not None:
                        add_source(target.source)
                    if target.kind == "module" and target.module is not None:
                        add_module(target.module.path)
            changed = len(sources) != before

        scheduler["active"].discard(marker)
        if own_scheduler:
            while scheduler["pending"]:
                context, target, through = scheduler["pending"].pop()
                merge_foreign(target, through, context)

        own_dependencies = tuple(sorted(selector.raw for selector in self.package.dependencies))
        own_units = [
            PublicUnit(
                identity=f"{self.package.id}:source:{path}",
                path=path,
                locator=f"{self.package.id}:source:{path}",
                package_id=self.package.id,
                dependencies=own_dependencies,
                exposures=tuple(
                    sorted(
                        exposure.name
                        for exposure in selected_exposures
                        if exposure.source.path == path
                    )
                ),
                edition=self.package.edition,
                text=sources[path].text,
            )
            for path in sources
        ]
        own_modules = [
            PublicModule(
                identity=f"{self.package.id}:module:{path}",
                path=path,
                locator=f"{self.package.id}:module:{path}",
                package_id=self.package.id,
                name=path.rsplit("/", 1)[-1],
            )
            for path in module_paths
        ]
        units = sorted(
            [*own_units, *foreign_units.values()],
            key=lambda unit: (unit.package_id, unit.path),
        )
        modules = sorted(
            [*own_modules, *foreign_modules.values()],
            key=lambda module: (module.package_id, module.path),
        )
        reading = PublicReading(
            units=tuple(units),
            dependencies=own_dependencies,
            modules=tuple(modules),
        )
        return selected, reading

    def _check_public_closure(self) -> None:
        selected, self.public_reading = self._compute_public_closure()
        available = self._available_public_targets(self.model)
        for site, resolution in selected.values():
            if resolution.edition:
                continue
            if all(self._target_available(target, available) for target in resolution.targets):
                continue
            self.error(
                "semantic.public-closure",
                site.source,
                site.reference,
                "public reading reference does not resolve from the supplied units and public dependencies",
                site.line,
            )

    def _check_independent_modules(self) -> None:
        for site, resolution in self.resolved_sites:
            if site.owner is None:
                continue
            for target in resolution.targets:
                if target.kind != "module" or target.module is None:
                    continue
                if site.owner in self.model.implemented.get(target.module.path, set()) or site.owner in self.used_interfaces.get(target.module.path, set()):
                    self.error("semantic.independent", site.source, site.reference, "interface references a module that implements or uses it", site.line)


def semantic_findings(package: Package, dependency_packages: Iterable[Package] = ()) -> list[Finding]:
    """Return package-owned local and supplied-dependency semantic findings."""

    dependencies = tuple(dependency_packages)

    def owned_run(
        current: Package, supplied: tuple[Package, ...]
    ) -> list[Finding]:
        return [
            replace(finding, package_id=current.id)
            for finding in _SemanticChecker(current, supplied).run()
        ]

    findings = owned_run(package, dependencies)
    for dependency in dependencies:
        supplied = tuple(candidate for candidate in dependencies if candidate is not dependency)
        findings.extend(owned_run(dependency, supplied))
    return _sorted_findings(findings)


def public_reading(
    package: Package,
    dependency_packages: Iterable[Package] = (),
) -> PublicReading:
    """Collect identified canonical public units and public dependency metadata."""

    supplied = tuple(dependency_packages)
    unsupported = [candidate for candidate in (package, *supplied) if candidate.edition != CURRENT_EDITION]
    if unsupported:
        raise ValueError("public reading requires current edition 0.8.0 for every supplied package")
    checker = _SemanticChecker(package, supplied)
    checker.run()
    return checker.public_reading


@dataclass(frozen=True, order=True)
class ResolvedTargetSite:
    """One mechanically resolved dependent site and its stable target identity."""

    target: str
    path: str
    line: int
    reference: str
    context: str


@dataclass(frozen=True)
class DependentSiteEvidence:
    sites: tuple[ResolvedTargetSite, ...]
    complete: bool
    limits: tuple[str, ...] = ()


def _resolved_target_identity(target: _SemanticTarget) -> str:
    if target.kind == "edition-item":
        return f"edition:{CURRENT_EDITION}:{EDITION_PRELUDE[target.name]}"
    package = target.package.id or target.package.name
    if target.kind == "item" and target.interface is not None and target.item is not None:
        return f"{package}:item:{target.interface.module.path}:{target.interface.name}:{target.item.name}"
    if target.kind == "interface" and target.interface is not None:
        return f"{package}:interface:{target.interface.module.path}:{target.interface.name}"
    if target.kind == "module" and target.module is not None:
        return f"{package}:module:{target.module.path}"
    if target.kind == "member":
        return f"{package}:package:"
    if target.kind == "dependency" and target.dependency is not None:
        return f"{package}:dependency:{target.dependency.raw}"
    if target.kind == "body-item" and target.module is not None and target.item is not None:
        return f"{package}:body-item:{target.module.path}:{target.item.name}"
    if target.kind == "decision" and target.module is not None and target.decision is not None:
        return f"{package}:decision:{target.module.path}:{target.decision.id}"
    return f"{package}:{target.kind}:{target.name}"


def _structural_target_identity(locator: StructuralLocator) -> str:
    owner = locator.package_id
    if locator.kind == "module":
        return f"{owner}:module:{locator.module_path}"
    if locator.kind == "body":
        if locator.item_name is not None:
            return f"{owner}:body-item:{locator.module_path}:{locator.item_name}"
        return f"{owner}:body:{locator.module_path}"
    if locator.item_name is not None:
        return f"{owner}:item:{locator.module_path}:{locator.interface_name}:{locator.item_name}"
    return f"{owner}:interface:{locator.module_path}:{locator.interface_name}"


def dependent_site_evidence(
    package: Package,
    dependency_packages: Iterable[Package] = (),
) -> DependentSiteEvidence:
    """Return resolved prose and relation sites; textual search remains supplemental."""

    checker = _SemanticChecker(package, dependency_packages)
    findings = checker.run()
    records: list[ResolvedTargetSite] = []
    limits: list[str] = []

    def add(site: _SemanticSite, resolution: _SemanticResolution) -> None:
        if resolution.status == "unavailable":
            limits.append(
                f"unavailable dependency surface omits {site.context} site {site.source.path}:{site.reference}"
            )
            return
        if resolution.status != "ok":
            return
        for target in resolution.targets:
            records.append(
                ResolvedTargetSite(
                    _resolved_target_identity(target),
                    site.source.path,
                    site.line,
                    site.reference,
                    site.context,
                )
            )

    for site, resolution in checker.resolved_sites:
        add(site, resolution)
    for site, resolution in checker.unavailable_sites:
        add(site, resolution)
    for site, locator in checker.structural_sites:
        records.append(
            ResolvedTargetSite(
                _structural_target_identity(locator),
                site.source.path,
                site.line,
                site.reference,
                "structural",
            )
        )
    for module in package.modules:
        body = module.body
        if body is not None:
            resolver = checker.resolver_for(body, module)
            for reference in checker._front_relations(body, "implements"):
                if isinstance(reference, str):
                    add(
                        _SemanticSite(body, module, reference, 1, "implements"),
                        resolver.resolve(reference, include_implemented=False, allow_parent=True, relation=True),
                    )
            for item in body.items:
                if item.impl is not None:
                    add(
                        _SemanticSite(body, module, item.impl, item.line, "impl"),
                        resolver.resolve(item.impl, relation=True),
                    )
        for source in module.files:
            owner = checker.model.by_source.get(source.path)
            if owner is not None:
                resolver = checker.resolver_for(source, module)
                for reference in checker._front_relations(source, "implements"):
                    if isinstance(reference, str):
                        add(
                            _SemanticSite(source, module, reference, 1, "implements"),
                            resolver.resolve(reference, include_implemented=False, allow_parent=True, relation=True),
                        )
                for reference in source.front.get("includes", []):
                    if isinstance(reference, str):
                        add(
                            _SemanticSite(source, module, reference, 1, "includes"),
                            resolver.resolve(reference, relation=True),
                        )
                for item in source.items:
                    if item.impl is not None:
                        add(
                            _SemanticSite(source, module, item.impl, item.line, "impl"),
                            resolver.resolve(item.impl, relation=True),
                        )
    for module in package.modules:
        for source in module.files:
            if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
                continue
            resolver = checker.resolver_for(source, module)
            for alias in resolver.alias_declarations:
                resolution = resolver._resolve_alias(alias.name, ())
                if resolution.status == "unavailable":
                    limits.append(
                        f"unavailable dependency surface omits binding {source.path}:{alias.name}"
                    )
    for exposure in checker.model.exposures:
        resolution = checker._resolve_exposure(exposure)
        add(
            _SemanticSite(exposure.source, exposure.module, exposure.value, exposure.line, "exposes"),
            resolution,
        )

    if package.related_decisions and package.workspace is None:
        limits.append("related workspace decisions require evidence collection from the workspace root")
    if any(finding.rule.startswith("front.") for finding in package.findings):
        limits.append("malformed or absent front bindings may omit dependent sites")
    incomplete_rules = {
        "semantic.resolved",
        "semantic.ambiguous",
        "semantic.sight",
        "semantic.reference-form",
        "semantic.alias-target",
        "semantic.alias-ambiguous",
        "semantic.alias-cycle",
        "semantic.exposure-target",
        "semantic.exposure-cycle",
        "semantic.implementable",
        "semantic.includable",
        "semantic.relations",
        "semantic.structural-locator",
    }
    if any(finding.rule in incomplete_rules for finding in findings):
        limits.append("sites with unresolved or invalid references are absent from mechanical evidence")
    return DependentSiteEvidence(
        sites=tuple(sorted(set(records))),
        complete=not limits,
        limits=tuple(dict.fromkeys(limits)),
    )


@dataclass(frozen=True)
class LifetimeDestination:
    id: str
    package: str
    module: str


@dataclass(frozen=True)
class LifetimeMove:
    old: str
    kind: str
    complete: bool
    successors: tuple[LifetimeDestination, ...]


@dataclass(frozen=True)
class LifetimeStub:
    id: str
    successor: str
    package: str
    module: str


@dataclass(frozen=True)
class LifetimeRestoration:
    id: str
    package: str
    module: str
    source: str
    uncommitted_successor: str


@dataclass(frozen=True)
class LifetimePlan:
    path: str
    moves: tuple[LifetimeMove, ...] = ()
    stubs: tuple[LifetimeStub, ...] = ()
    withdraw_uncommitted: tuple[str, ...] = ()
    restore_committed: tuple[LifetimeRestoration, ...] = ()


def _plan_keys(record: object, expected: set[str], label: str) -> dict:
    if not isinstance(record, dict) or set(record) != expected:
        raise ValueError(f"{label} must contain exactly {', '.join(sorted(expected))}")
    return record


def _plan_string(record: dict, key: str, label: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{label}.{key} must be one nonempty trimmed string")
    return value


def _plan_module(record: dict, key: str, label: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not (value == "" or _valid_module_path(value)):
        raise ValueError(f"{label}.{key} must be a canonical module path or the empty root path")
    return value


def load_lifetime_plan(path: str | os.PathLike[str]) -> LifetimePlan:
    """Load the exhaustive, current-edition decision lifetime plan schema."""

    plan_path = Path(path)
    try:
        with plan_path.open("rb") as stream:
            data = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f"cannot load lifetime plan {plan_path}: {error}") from error
    allowed = {"version", "move", "stub", "withdraw_uncommitted", "restore_committed"}
    if set(data) - allowed or data.get("version") != 1:
        raise ValueError("lifetime plan requires version = 1 and only the lifetime record families")

    moves: list[LifetimeMove] = []
    seen_moves: set[str] = set()
    raw_moves = data.get("move", [])
    if not isinstance(raw_moves, list):
        raise ValueError("move must be an array of tables")
    for index, raw in enumerate(raw_moves):
        label = f"move[{index}]"
        record = _plan_keys(raw, {"old", "kind", "complete", "successors"}, label)
        old = _plan_string(record, "old", label)
        kind = _plan_string(record, "kind", label)
        complete = record.get("complete")
        raw_successors = record.get("successors")
        if old in seen_moves or kind not in {"whole", "split"} or not isinstance(complete, bool):
            raise ValueError(f"{label} has a duplicate old ID, invalid kind, or non-Boolean complete")
        if not isinstance(raw_successors, list):
            raise ValueError(f"{label}.successors must be an array of inline tables")
        successors: list[LifetimeDestination] = []
        for successor_index, raw_successor in enumerate(raw_successors):
            successor_label = f"{label}.successors[{successor_index}]"
            successor = _plan_keys(raw_successor, {"id", "package", "module"}, successor_label)
            successors.append(LifetimeDestination(
                _plan_string(successor, "id", successor_label),
                _plan_string(successor, "package", successor_label),
                _plan_module(successor, "module", successor_label),
            ))
        destinations = [(item.package, item.module) for item in successors]
        successor_ids = [item.id for item in successors]
        if (
            (kind == "whole" and (len(successors) != 1 or not complete))
            or (kind == "split" and (not successors or (complete and len(successors) < 2)))
            or len(set(destinations)) != len(destinations)
            or len(set(successor_ids)) != len(successor_ids)
            or (kind == "split" and old in successor_ids)
        ):
            raise ValueError(f"{label} has an invalid, duplicate, self, or incomplete successor set")
        seen_moves.add(old)
        moves.append(LifetimeMove(old, kind, complete, tuple(successors)))

    stubs: list[LifetimeStub] = []
    seen_stubs: set[str] = set()
    split_successors = {
        move.old: {successor.id for successor in move.successors}
        for move in moves
        if move.kind == "split" and move.complete
    }
    raw_stubs = data.get("stub", [])
    if not isinstance(raw_stubs, list):
        raise ValueError("stub must be an array of tables")
    for index, raw in enumerate(raw_stubs):
        label = f"stub[{index}]"
        record = _plan_keys(raw, {"id", "successor", "package", "module"}, label)
        stub = LifetimeStub(
            _plan_string(record, "id", label),
            _plan_string(record, "successor", label),
            _plan_string(record, "package", label),
            _plan_module(record, "module", label),
        )
        if (
            stub.id in seen_stubs
            or (stub.id in seen_moves and stub.id not in split_successors)
            or stub.id == stub.successor
        ):
            raise ValueError(f"{label} duplicates another record, combines a whole move with a stub, or names itself as successor")
        if stub.id in split_successors and stub.successor not in split_successors[stub.id]:
            raise ValueError(f"{label} must name one declared active successor of its complete split")
        seen_stubs.add(stub.id)
        stubs.append(stub)

    withdrawals = data.get("withdraw_uncommitted", [])
    if (
        not isinstance(withdrawals, list)
        or any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in withdrawals)
        or len(set(withdrawals)) != len(withdrawals)
        or set(withdrawals) & (seen_moves | seen_stubs)
    ):
        raise ValueError("withdraw_uncommitted must be unique IDs disjoint from moves and stubs")

    restorations: list[LifetimeRestoration] = []
    raw_restorations = data.get("restore_committed", [])
    if not isinstance(raw_restorations, list):
        raise ValueError("restore_committed must be an array of tables")
    for index, raw in enumerate(raw_restorations):
        label = f"restore_committed[{index}]"
        record = _plan_keys(
            raw,
            {"id", "package", "module", "source", "uncommitted_successor"},
            label,
        )
        restoration = LifetimeRestoration(
            _plan_string(record, "id", label),
            _plan_string(record, "package", label),
            _plan_module(record, "module", label),
            _plan_string(record, "source", label),
            _plan_string(record, "uncommitted_successor", label),
        )
        if restoration.id not in seen_stubs or restoration.uncommitted_successor not in withdrawals:
            raise ValueError(f"{label} must pair a planned stub with its planned uncommitted withdrawal")
        restorations.append(restoration)
    if len({item.id for item in restorations}) != len(restorations):
        raise ValueError("restore_committed IDs must be unique")
    return LifetimePlan(
        str(plan_path), tuple(moves), tuple(stubs), tuple(withdrawals), tuple(restorations)
    )


@dataclass(frozen=True)
class _DecisionLocation:
    module: Module
    source: SourceFile
    decision: Decision
    package_id: str = ""


@dataclass(frozen=True)
class _ItemLocation:
    module: Module
    source: SourceFile
    item: Item


def _decision_locations(package: Package) -> list[_DecisionLocation]:
    locations = [
        _DecisionLocation(module, source, decision, module.package_id or package.id)
        for module in package.modules
        for source in module.files
        if source.kind in {"decisions", "workspace decisions"}
        for decision in source.decisions
    ]
    locations.extend(
        _DecisionLocation(module, source, decision, module.package_id)
        for module, source in package.related_decisions
        for decision in source.decisions
    )
    return locations


def _item_locations(package: Package) -> list[_ItemLocation]:
    return [
        _ItemLocation(module, source, item)
        for module in package.modules
        for source in module.files
        for item in source.items
    ]


def _decision_field(decision: Decision, name: str) -> str | None:
    return next(
        (value for key, value in decision.fields.items() if key.casefold() == name.casefold()),
        None,
    )


def _canonical_decision(text: str, *, without_successor: bool = False) -> str:
    kept: list[str] = []
    skipping = False
    for line in text.splitlines():
        field_match = re.match(r"^\s*\*([^*\n]+)\*[ \t]+", line)
        if field_match:
            skipping = without_successor and field_match.group(1).strip().casefold() == "superseded by"
        elif re.match(r"^\s*\*\*[^\s*.]+\.\s+", line):
            skipping = False
        if not skipping:
            kept.append(line)
    return " ".join(" ".join(kept).split())


def _decision_index(
    package: Package,
) -> dict[tuple[str, str, str], list[_DecisionLocation]]:
    index: dict[tuple[str, str, str], list[_DecisionLocation]] = {}
    for location in _decision_locations(package):
        key = (location.package_id, location.module.path, location.decision.id)
        index.setdefault(key, []).append(location)
    return index


def _lifetime_finding(
    findings: list[Finding],
    rule: str,
    location: _DecisionLocation,
    detail: str,
    severity: str = "error",
) -> None:
    findings.append(
        Finding(rule, severity, location.source.path, location.decision.id, detail, location.decision.line)
    )


def _successor_locations(
    index: dict[tuple[str, str, str], list[_DecisionLocation]],
    location: _DecisionLocation,
    successor: str,
) -> list[_DecisionLocation]:
    """Resolve locally first; a pointer-only move may cross collection bounds."""

    local = index.get((location.package_id, location.module.path, successor), [])
    if local or not _pointer_only_stub(location.decision):
        return local
    return [
        candidate
        for locations in index.values()
        for candidate in locations
        if candidate.decision.id == successor
    ]


def _successor_cycles(
    index: dict[tuple[str, str, str], list[_DecisionLocation]]
) -> set[tuple[str, str, str]]:
    graph: dict[tuple[str, str, str], set[tuple[str, str, str]]] = {key: set() for key in index}
    for key, locations in index.items():
        package_id, module_path, decision_id = key
        for location in locations:
            successor = location.decision.successor
            if successor is not None and successor != decision_id:
                targets = _successor_locations(index, location, successor)
                if len(targets) == 1:
                    target = targets[0]
                    graph[key].add((target.package_id, target.module.path, successor))

    return _graph_cycle_nodes(graph, include_self=False)


def _pointer_only_stub(decision: Decision) -> bool:
    if decision.active or decision.successor is None:
        return False
    fields = {key.casefold() for key in decision.fields}
    lines = [line.strip() for line in decision.text.splitlines() if line.strip()]
    one_line = len(lines) == 1 and _ONE_LINE_POINTER_STUB.fullmatch(lines[0]) is not None
    two_lines = (
        len(lines) == 2
        and re.match(r"^\*Superseded by\*[ \t]+", lines[1], re.IGNORECASE) is not None
    )
    return (
        decision.title in {"", "Superseded."}
        and fields == {"superseded by"}
        and (one_line or two_lines)
    )


def _decision_history_matches(old: Decision, current: Decision) -> bool:
    if _pointer_only_stub(current):
        # Pointer-only stubs carry no active choice whose text can be replaced.
        # A dependent pointer may migrate to the successor of its former target.
        if _pointer_only_stub(old):
            return True
        # B10 permits committed prose to leave the active file for Git history.
        # Remaining successor checks enforce existence, freshness and cycles.
        return old.successor is None or old.successor == current.successor
    unchanged = _canonical_decision(old.text) == _canonical_decision(current.text)
    gained_successor = (
        old.successor is None
        and current.successor is not None
        and _canonical_decision(old.text)
        == _canonical_decision(current.text, without_successor=True)
    )
    return unchanged or gained_successor


def _committed_predecessor(
    previous: list[_DecisionLocation], location: _DecisionLocation
) -> _DecisionLocation:
    if len(previous) == 1:
        return previous[0]
    return next(
        (
            candidate
            for candidate in previous
            if _decision_history_matches(candidate.decision, location.decision)
        ),
        previous[0],
    )


def _planned_moved_active(
    index: dict[tuple[str, str, str], list[_DecisionLocation]],
    plan: LifetimePlan | None,
    predecessor: str,
    successor: str,
) -> bool:
    """Resolve an explicit move end without treating an absent future portion as present."""

    if plan is None:
        return False
    for move in plan.moves:
        if move.old != predecessor:
            continue
        for destination in move.successors:
            if destination.id != successor:
                continue
            occurrences = [
                location
                for locations in index.values()
                for location in locations
                if location.decision.id == successor
            ]
            matching = [
                location for location in occurrences
                if location.package_id == destination.package
                and location.module.path == destination.module
            ]
            if len(occurrences) == 1 and len(matching) == 1 and matching[0].decision.active:
                return True
    return False


def _dependent_pointer_migration(
    index: dict[tuple[str, str, str], list[_DecisionLocation]],
    location: _DecisionLocation,
    old: Decision,
    current: Decision,
    plan: LifetimePlan | None = None,
) -> bool:
    """Accept old supersession chains and their explicit fresh active move ends."""

    if (
        not _pointer_only_stub(old)
        or not _pointer_only_stub(current)
        or old.successor is None
        or current.successor is None
    ):
        return False
    seen = {current.id}
    successor = old.successor
    followed_supersession = False
    while True:
        if _planned_moved_active(index, plan, successor, current.successor):
            return True
        locations = _successor_locations(index, location, successor)
        if len(locations) != 1:
            return False
        location = locations[0]
        candidate = location.decision
        if candidate.active:
            return followed_supersession and current.successor == candidate.id
        if not _pointer_only_stub(candidate) or candidate.successor is None:
            return False
        if candidate.id in seen:
            return False
        seen.add(candidate.id)
        followed_supersession = True
        successor = candidate.successor


def _planned_pointer_declaration(
    location: _DecisionLocation,
    plan: LifetimePlan | None,
) -> bool:
    decision = location.decision
    return (
        plan is not None
        and _pointer_only_stub(decision)
        and decision.successor is not None
        and any(
            stub.id == decision.id
            and stub.successor == decision.successor
            and stub.package == location.package_id
            and stub.module == location.module.path
            for stub in plan.stubs
        )
    )


def _unchanged_planned_pointer_migration(
    committed: dict[tuple[str, str, str], list[_DecisionLocation]],
    location: _DecisionLocation,
    plan: LifetimePlan | None,
) -> bool:
    """A relocated stub may keep its committed pointer; its target is checked separately."""

    decision = location.decision
    if not _planned_pointer_declaration(location, plan):
        return False
    previous = [
        candidate
        for locations in committed.values()
        for candidate in locations
        if candidate.decision.id == decision.id
    ]
    return (
        len(previous) == 1
        and _pointer_only_stub(previous[0].decision)
        and previous[0].decision.successor == decision.successor
    )


def _staged_workspace_baseline(current: Package, baseline: Package | None) -> Package | None:
    """Load same-path current members omitted only from the intermediate baseline membership."""

    if baseline is None or current.workspace is None or baseline.workspace is None:
        return baseline
    listed = {member.id for member in baseline.workspace_members}
    additions: list[Package] = []
    staged_paths: list[str] = []
    for member in current.workspace_members:
        if member.id in listed:
            continue
        try:
            relative = member.root.relative_to(current.root)
        except ValueError:
            continue
        candidate_root = baseline.root / relative
        if not (candidate_root / "package.quoll.toml").is_file():
            continue
        candidate = load_package(candidate_root, baseline=True)
        if candidate.id != member.id or candidate.edition != CURRENT_EDITION:
            continue
        additions.append(candidate)
        listed.add(candidate.id)
        staged_paths.append(relative.as_posix())
    if not additions:
        return baseline

    def is_staged_module(module: Module) -> bool:
        return any(
            module.path == path or module.path.startswith(path + "/")
            for path in staged_paths
        )

    return Package(
        root=baseline.root,
        name=baseline.name,
        id=baseline.id,
        edition=baseline.edition,
        description=baseline.description,
        dependencies=list(baseline.dependencies),
        modules=[module for module in baseline.modules if not is_staged_module(module)],
        manifest=baseline.manifest,
        membership=baseline.membership,
        workspace=baseline.workspace,
        lock=baseline.lock,
        workspace_members=[*baseline.workspace_members, *additions],
        related_decisions=list(baseline.related_decisions),
        findings=list(baseline.findings),
        _parse_findings=list(baseline._parse_findings),
    )


def _combined_lifetime_package(packages: Iterable[Package]) -> Package:
    supplied = tuple(packages)
    related = {} if any(
        candidate.manifest is None and candidate.workspace is not None for candidate in supplied
    ) else {
        source.path: (module, source)
        for package in supplied
        for module, source in package.related_decisions
    }
    return Package(
        root=supplied[0].root if supplied else Path("."),
        name="lifetime",
        id="<lifetime>",
        modules=[module for package in supplied for module in package.modules],
        related_decisions=list(related.values()),
        workspace_members=list(supplied),
    )


def _global_decision_index(
    index: dict[tuple[str, str, str], list[_DecisionLocation]],
) -> dict[str, list[_DecisionLocation]]:
    result: dict[str, list[_DecisionLocation]] = {}
    for locations in index.values():
        for location in locations:
            result.setdefault(location.decision.id, []).append(location)
    return result


def _plan_finding(plan: LifetimePlan, rule: str, subject: str, detail: str) -> Finding:
    return Finding(rule, "error", plan.path, subject, detail)


def _decision_source_paths(
    baseline: Package | None,
    locations: list[_DecisionLocation],
    plan: LifetimePlan,
    identifier: str,
) -> tuple[str, ...]:
    """Map baseline decisions to exact repository-relative sources, failing closed if unknown."""

    sources = {
        restoration.source
        for restoration in plan.restore_committed
        if restoration.uncommitted_successor == identifier
    }
    if baseline is not None:
        for location in locations:
            source = Path(location.source.path)
            if source.is_absolute() or ".." in source.parts:
                continue
            owners = [
                candidate for candidate in baseline.workspace_members
                if any(module is location.module for module in candidate.modules)
                or any(module is location.module for module, _source in candidate.related_decisions)
            ]
            for owner in owners:
                try:
                    owner_path = owner.root.relative_to(baseline.root)
                except ValueError:
                    continue
                sources.add((owner_path / source).as_posix())
    return tuple(sorted(sources))


def _git_id_absent(
    git_root: Path, identifier: str, decision_sources: tuple[str, ...]
) -> tuple[bool, str]:
    if not decision_sources:
        return False, "no baseline decision source is available for committed-absence evidence"
    result = subprocess.run(
        [
            "git", "-C", str(git_root), "log", "--all", "--format=%H",
            f"-S{identifier}", "--", *(f":(literal){source}" for source in decision_sources),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    source_detail = ", ".join(decision_sources)
    if result.returncode != 0:
        return False, f"Git decision-source history evidence failed for {source_detail}: {result.stderr.strip()}"
    if result.stdout.strip():
        return False, f"ID occurs in committed decision-source history: {source_detail}"
    return True, f"ID is absent from committed decision-source history: {source_detail}"


def _restored_committed_decision(
    plan: LifetimePlan,
    restoration: LifetimeRestoration,
    baseline_locations: list[_DecisionLocation],
    git_root: Path | None,
    absence_cache: dict[str, tuple[bool, str]],
    decision_sources: tuple[str, ...],
) -> tuple[Decision | None, list[Finding]]:
    findings: list[Finding] = []
    if git_root is None:
        return None, [_plan_finding(
            plan, "lifetime.restoration-unproved", restoration.id,
            "restoration requires --lifetime-git-root and read-only Git evidence",
        )]
    if len(baseline_locations) != 1:
        return None, [_plan_finding(
            plan, "lifetime.restoration-shape", restoration.id,
            "the working-tree baseline must contain exactly one restored ID",
        )]
    location = baseline_locations[0]
    old = location.decision
    source_matches = (
        location.source.path == restoration.source
        or restoration.source.endswith("/" + location.source.path)
    )
    if (
        location.package_id != restoration.package
        or location.module.path != restoration.module
        or not source_matches
        or not _pointer_only_stub(old)
        or old.successor != restoration.uncommitted_successor
    ):
        findings.append(_plan_finding(
            plan, "lifetime.restoration-shape", restoration.id,
            "baseline is not the declared pointer-only uncommitted amendment at its recorded destination",
        ))
    committed = subprocess.run(
        ["git", "-C", str(git_root), "show", f"HEAD:{restoration.source}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if committed.returncode != 0:
        findings.append(_plan_finding(
            plan, "lifetime.restoration-unproved", restoration.id,
            "cannot read the recorded HEAD decision source: " + committed.stderr.decode("utf-8", "replace").strip(),
        ))
        return None, findings
    try:
        text = committed.stdout.decode("utf-8")
    except UnicodeDecodeError:
        findings.append(_plan_finding(
            plan, "lifetime.restoration-unproved", restoration.id,
            "the recorded HEAD decision source is not UTF-8",
        ))
        return None, findings
    source = SourceFile(path=restoration.source, kind="decisions", text=text)
    _parse_decisions(source, text.splitlines(keepends=True))
    predecessors = [decision for decision in source.decisions if decision.id == restoration.id]
    if len(predecessors) != 1 or not predecessors[0].active or predecessors[0].successor is not None:
        findings.append(_plan_finding(
            plan, "lifetime.restoration-unproved", restoration.id,
            "HEAD does not contain exactly one active committed predecessor",
        ))
        return None, findings
    absent = absence_cache.get(restoration.uncommitted_successor)
    if absent is None:
        absent = _git_id_absent(git_root, restoration.uncommitted_successor, decision_sources)
        absence_cache[restoration.uncommitted_successor] = absent
    if not absent[0]:
        findings.append(_plan_finding(
            plan, "lifetime.restoration-unproved", restoration.uncommitted_successor,
            absent[1],
        ))
        return None, findings
    return predecessors[0], findings


def _unchanged_existing_move_successor(
    move: LifetimeMove,
    destination: LifetimeDestination,
    committed: list[_DecisionLocation],
    current: list[_DecisionLocation],
) -> bool:
    """Recognize only an exact active move successor already present in the immediate baseline."""

    if move.kind not in {"whole", "split"} or len(committed) != 1 or len(current) != 1:
        return False
    previous = committed[0]
    location = current[0]
    expected = move.old if move.kind == "whole" else f"{move.old}, in part"
    return (
        previous.package_id == destination.package
        and location.package_id == destination.package
        and previous.module.path == destination.module
        and location.module.path == destination.module
        and previous.decision.active
        and location.decision.active
        and _decision_field(previous.decision, "Formerly") == expected
        and _decision_field(location.decision, "Formerly") == expected
        and previous.decision.text == location.decision.text
    )


def _unchanged_relocated_stub(
    stub: LifetimeStub,
    committed: list[_DecisionLocation],
    current: list[_DecisionLocation],
) -> bool:
    """Recognize an unchanged pointer at its planned destination amid its staged old copies."""

    if len(current) != 1 or not _pointer_only_stub(current[0].decision):
        return False
    location = current[0]
    previous = [
        candidate for candidate in committed
        if candidate.package_id == stub.package and candidate.module.path == stub.module
    ]
    return (
        location.package_id == stub.package
        and location.module.path == stub.module
        and location.decision.successor == stub.successor
        and len(previous) == 1
        and all(_pointer_only_stub(candidate.decision) for candidate in committed)
        and previous[0].decision.successor == stub.successor
        and previous[0].decision.text == location.decision.text
    )


def _planned_decision_lifetime_findings(
    package: Package,
    baseline: Package | None,
    review: bool,
    plan: LifetimePlan,
    git_root: Path | None,
) -> list[Finding]:
    """Validate only mechanical identities, destinations, links and planned sets."""

    findings: list[Finding] = []
    current = _decision_index(package)
    committed = _decision_index(baseline) if baseline is not None else {}
    global_current = _global_decision_index(current)
    global_committed = _global_decision_index(committed)
    baseline_ids = set(global_committed)
    planned_old_ids = {move.old for move in plan.moves}
    planned_stub_ids = {stub.id for stub in plan.stubs}
    authorized_absent = planned_old_ids | planned_stub_ids | set(plan.withdraw_uncommitted)
    visible = {
        member.id
        for view in (package, baseline)
        if view is not None
        for member in view.workspace_members
        if member.id
    }
    for record_package in [
        *(successor.package for move in plan.moves if move.complete for successor in move.successors),
        *(stub.package for stub in plan.stubs),
        *(restoration.package for restoration in plan.restore_committed),
    ]:
        if record_package not in visible:
            findings.append(_plan_finding(
                plan, "lifetime.plan-scope", record_package,
                "package-scoped check cannot see a required old/new surface; use a scoped plan or workspace mode",
            ))
    if baseline is None and (plan.moves or plan.stubs or plan.withdraw_uncommitted or plan.restore_committed):
        findings.append(_plan_finding(
            plan, "lifetime.plan-baseline", "baseline",
            "a nonempty lifetime plan requires an explicit baseline",
        ))

    absence_cache: dict[str, tuple[bool, str]] = {}
    withdrawal_sources = {
        identifier: _decision_source_paths(
            baseline, global_committed.get(identifier, []), plan, identifier
        )
        for identifier in plan.withdraw_uncommitted
    }
    restored: dict[str, Decision] = {}
    restorations = {restoration.id: restoration for restoration in plan.restore_committed}
    for restoration in plan.restore_committed:
        predecessor, restoration_findings = _restored_committed_decision(
            plan,
            restoration,
            global_committed.get(restoration.id, []),
            git_root,
            absence_cache,
            withdrawal_sources.get(restoration.uncommitted_successor, (restoration.source,)),
        )
        findings.extend(restoration_findings)
        if predecessor is not None:
            restored[restoration.id] = predecessor

    for identifier in plan.withdraw_uncommitted:
        if identifier in global_current:
            findings.append(_plan_finding(
                plan, "lifetime.withdrawal-present", identifier,
                "an ID planned for withdrawal remains in a current decision collection",
            ))
        if git_root is None:
            findings.append(_plan_finding(
                plan, "lifetime.withdrawal-unproved", identifier,
                "uncommitted withdrawal requires --lifetime-git-root evidence",
            ))
            continue
        absent = absence_cache.get(identifier)
        if absent is None:
            absent = _git_id_absent(git_root, identifier, withdrawal_sources[identifier])
            absence_cache[identifier] = absent
        if not absent[0]:
            findings.append(_plan_finding(
                plan, "lifetime.withdrawal-unproved", identifier, absent[1]
            ))

    findings.extend(_decision_lifetime_history_findings(
        package, baseline, review=review, lifetime_plan=plan, restored=restored
    ))
    findings = [
        finding for finding in findings
        if not (finding.rule == "lifetime.withdrawn" and finding.subject in authorized_absent)
    ]

    for move in plan.moves:
        old_locations = global_committed.get(move.old, [])
        if len(old_locations) != 1 or not old_locations[0].decision.active:
            findings.append(_plan_finding(
                plan, "lifetime.plan-old", move.old,
                "the plan requires exactly one active baseline predecessor",
            ))
        elif old_locations[0].package_id not in visible:
            findings.append(_plan_finding(
                plan, "lifetime.plan-scope", old_locations[0].package_id,
                f"old surface for {move.old} is not visible in package mode",
            ))
        for successor in move.successors:
            occurrences = global_current.get(successor.id, [])
            same_id_whole = move.kind == "whole" and successor.id == move.old
            changed_destination = bool(old_locations) and (
                old_locations[0].package_id != successor.package
                or old_locations[0].module.path != successor.module
            )
            if same_id_whole and not changed_destination:
                findings.append(_plan_finding(
                    plan, "lifetime.same-id-destination", successor.id,
                    "a same-ID whole move requires an exact changed package/module destination",
                ))
            existing = _unchanged_existing_move_successor(
                move, successor, global_committed.get(successor.id, []), occurrences
            )
            if successor.id in baseline_ids and not existing and not (same_id_whole and changed_destination):
                findings.append(_plan_finding(
                    plan, "lifetime.successor-stale", successor.id,
                    f"successor for {move.old} was already committed and is not fresh",
                ))
            matching = [
                location for location in occurrences
                if location.package_id == successor.package
                and location.module.path == successor.module
            ]
            elsewhere = [
                location for location in occurrences
                if location not in matching
            ]
            if elsewhere:
                findings.append(_plan_finding(
                    plan, "lifetime.successor-destination", successor.id,
                    f"successor for {move.old} occurs outside {successor.package}:{successor.module}",
                ))
            if len(matching) > 1:
                findings.append(_plan_finding(
                    plan, "lifetime.successor-ambiguous", successor.id,
                    f"multiple destinations claim the successor for {move.old}",
                ))
            if not matching:
                if move.complete:
                    findings.append(_plan_finding(
                        plan, "lifetime.successor-missing", successor.id,
                        f"complete {move.kind} set for {move.old} lacks its declared destination",
                    ))
                continue
            location = matching[0]
            decision = location.decision
            expected = move.old if move.kind == "whole" else f"{move.old}, in part"
            formerly = _decision_field(decision, "Formerly")
            if not decision.active or formerly != expected:
                findings.append(_plan_finding(
                    plan, "lifetime.successor-formerly", successor.id,
                    f"successor must be fresh active and carry exactly Formerly {expected}",
                ))
        old_current = global_current.get(move.old, [])
        allowed_old_current = False
        if move.complete and move.kind == "whole" and len(move.successors) == 1:
            successor = move.successors[0]
            allowed_old_current = (
                successor.id == move.old
                and bool(old_locations)
                and (
                    old_locations[0].package_id != successor.package
                    or old_locations[0].module.path != successor.module
                )
                and len(old_current) == 1
            )
            if allowed_old_current:
                location = old_current[0]
                allowed_old_current = (
                    location.package_id == successor.package
                    and location.module.path == successor.module
                    and location.decision.active
                    and _decision_field(location.decision, "Formerly") == move.old
                )
        elif move.complete and move.kind == "split":
            split_stubs = [stub for stub in plan.stubs if stub.id == move.old]
            if len(split_stubs) == 1 and len(old_current) == 1:
                stub = split_stubs[0]
                location = old_current[0]
                allowed_old_current = (
                    _pointer_only_stub(location.decision)
                    and location.decision.successor == stub.successor
                    and location.package_id == stub.package
                    and location.module.path == stub.module
                )
        if move.complete:
            if old_current and not allowed_old_current:
                findings.append(_plan_finding(
                    plan, "lifetime.move-old-present", move.old,
                    "a complete whole/split move requires the old ID to be absent",
                ))
        elif (
            len(old_current) != 1
            or not old_current[0].decision.active
            or not old_locations
            or old_current[0].package_id != old_locations[0].package_id
            or old_current[0].module.path != old_locations[0].module.path
        ):
            findings.append(_plan_finding(
                plan, "lifetime.incomplete-old", move.old,
                "an incomplete split retains exactly one original active ID at its old destination",
            ))
        claimed = []
        for location in _decision_locations(package):
            formerly = _decision_field(location.decision, "Formerly")
            if location.decision.active and formerly in {move.old, f"{move.old}, in part"}:
                claimed.append(location.decision.id)
        unexpected = set(claimed) - {successor.id for successor in move.successors}
        for identifier in sorted(unexpected):
            findings.append(_plan_finding(
                plan, "lifetime.successor-unexpected", identifier,
                f"unplanned whole/split successor claims Formerly {move.old}",
            ))

    for stub in plan.stubs:
        old_locations = global_committed.get(stub.id, [])
        new_locations = global_current.get(stub.id, [])
        unchanged_relocation = _unchanged_relocated_stub(stub, old_locations, new_locations)
        if len(old_locations) != 1 and not unchanged_relocation:
            findings.append(_plan_finding(
                plan, "lifetime.stub-old", stub.id,
                "a planned stub requires exactly one committed baseline ID or one unchanged relocated destination",
            ))
            continue
        matching = [
            location for location in new_locations
            if location.package_id == stub.package and location.module.path == stub.module
        ]
        if len(matching) != 1 or len(new_locations) != 1:
            findings.append(_plan_finding(
                plan, "lifetime.stub-destination", stub.id,
                f"stub must occur exactly once at {stub.package}:{stub.module}",
            ))
            continue
        location = matching[0]
        decision = location.decision
        restoration = restorations.get(stub.id)
        if (
            restoration is not None
            and stub.id in restored
            and decision.active
            and decision.successor is None
        ):
            # A proved restoration may return the committed predecessor to the
            # active file instead of leaving it as a pointer into Git history.
            # Here stub.successor names the baseline pointer's withdrawn
            # uncommitted successor; the pointer-only branch below instead
            # reads it as the current pointer's target.
            if stub.successor != restoration.uncommitted_successor:
                findings.append(_plan_finding(
                    plan, "lifetime.restoration-shape", stub.id,
                    "a restored committed predecessor must keep its planned stub pointer "
                    "naming the withdrawn uncommitted successor",
                ))
            continue
        if not _pointer_only_stub(decision) or decision.successor != stub.successor:
            findings.append(_plan_finding(
                plan, "lifetime.stub-shape", stub.id,
                f"stub must be pointer-only and name exactly {stub.successor}",
            ))
            continue
        if unchanged_relocation:
            continue
        old = restored.get(stub.id, old_locations[0].decision)
        if old.active:
            if stub.successor in baseline_ids:
                findings.append(_plan_finding(
                    plan, "lifetime.successor-stale", stub.successor,
                    f"successor for {stub.id} was already committed and is not fresh",
                ))
        elif old.successor != stub.successor:
            if not _dependent_pointer_migration(current, location, old, decision, plan):
                findings.append(_plan_finding(
                    plan, "lifetime.successor-changed", stub.id,
                    "a committed stub may retarget only along its former successor's supersession chain",
                ))
            elif stub.successor in baseline_ids:
                findings.append(_plan_finding(
                    plan, "lifetime.successor-stale", stub.successor,
                    f"retargeted successor for {stub.id} was already committed and is not fresh",
                ))

    planned_links = {
        (successor.id, move.old if move.kind == "whole" else f"{move.old}, in part")
        for move in plan.moves for successor in move.successors
    }
    for location in _decision_locations(package):
        decision = location.decision
        formerly = _decision_field(decision, "Formerly")
        if formerly is not None and decision.active:
            previous = global_committed.get(decision.id, [])
            inherited = any(_decision_field(item.decision, "Formerly") == formerly for item in previous)
            restored_predecessor = restored.get(decision.id)
            if restored_predecessor is not None and _decision_field(
                restored_predecessor, "Formerly"
            ) == formerly:
                # The proved committed predecessor carries this inherited field.
                inherited = True
            if not inherited and (decision.id, formerly) not in planned_links:
                findings.append(_plan_finding(
                    plan, "lifetime.formerly-forged", decision.id,
                    f"Formerly {formerly} is not an inherited field or planned successor link",
                ))
        previous = global_committed.get(decision.id, [])
        if (
            not decision.active
            and decision.id not in planned_stub_ids
            and len(previous) == 1
            and previous[0].decision.active
        ):
            findings.append(_plan_finding(
                plan, "lifetime.stub-unplanned", decision.id,
                "a new supersession/stub requires an explicit planned record",
            ))
    return _sorted_findings(findings)


def _decision_lifetime_history_findings(
    package: Package,
    baseline: Package | None = None,
    review: bool = False,
    lifetime_plan: LifetimePlan | None = None,
    restored: dict[str, Decision] | None = None,
) -> list[Finding]:
    """Check committed decision persistence, with narrowly plan-aware pointer moves."""

    findings: list[Finding] = []
    current = _decision_index(package)
    committed = _decision_index(baseline) if baseline is not None else {}
    baseline_ids = {decision_id for _, _, decision_id in committed}

    global_current: dict[str, list[_DecisionLocation]] = {}
    for location in _decision_locations(package):
        global_current.setdefault(location.decision.id, []).append(location)
    for decision_id, locations in global_current.items():
        if len(locations) < 2:
            continue
        first = locations[0]
        _lifetime_finding(
            findings,
            "lifetime.duplicate-id",
            first,
            "decision ID is not unique; occurrences: "
            + ", ".join(f"{location.source.path}:{location.decision.line}" for location in locations),
        )

    for key, locations in current.items():
        _package_id, _module_path, decision_id = key
        for location in locations:
            decision = location.decision
            successor = decision.successor
            if successor is not None:
                if successor == decision_id:
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-self",
                        location,
                        "successor differs from its predecessor",
                    )
                elif not _successor_locations(current, location, successor):
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-missing",
                        location,
                        f"successor {successor} does not exist in a visible decision collection",
                    )

            previous_locations = committed.get(key)
            if baseline is None:
                continue
            if previous_locations is None:
                unchanged_planned_pointer = _unchanged_planned_pointer_migration(
                    committed, location, lifetime_plan
                )
                if (
                    not unchanged_planned_pointer
                    and successor is not None
                    and successor != decision_id
                    and successor in baseline_ids
                ):
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-stale",
                        location,
                        f"successor {successor} was already committed and is not fresh",
                    )
                continue

            old = _committed_predecessor(previous_locations, location).decision
            old = (restored or {}).get(decision.id, old)
            if not _decision_history_matches(old, decision):
                altered_history = successor is not None or old.successor is not None
                if altered_history or review:
                    _lifetime_finding(
                        findings,
                        "lifetime.in-place-replacement",
                        location,
                        (
                            "historical entry text changed despite supersession"
                            if altered_history
                            else "committed entry text changed without supersession; review for possible choice replacement"
                        ),
                        "error" if altered_history else "review",
                    )
            pointer_migration = _dependent_pointer_migration(
                current,
                location,
                old,
                decision,
                lifetime_plan if _planned_pointer_declaration(location, lifetime_plan) else None,
            )
            if old.successor is not None and successor != old.successor:
                if not pointer_migration:
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-changed",
                        location,
                        "committed successor link was changed or removed",
                    )
                elif successor in baseline_ids:
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-stale",
                        location,
                        f"successor {successor} was already committed and is not fresh",
                    )
            elif old.successor is None and successor is not None and successor != decision_id:
                if successor in baseline_ids:
                    _lifetime_finding(
                        findings,
                        "lifetime.successor-stale",
                        location,
                        f"successor {successor} was already committed and is not fresh",
                    )

    if baseline is not None:
        for key, previous_locations in committed.items():
            if key in current:
                continue
            for previous in previous_locations:
                findings.append(
                    Finding(
                        "lifetime.withdrawn",
                        "error",
                        previous.source.path,
                        previous.decision.id,
                        "committed decision ID does not persist in the same module",
                        previous.decision.line,
                    )
                )

    for key in _successor_cycles(current):
        for location in current[key]:
            _lifetime_finding(
                findings,
                "lifetime.successor-cycle",
                location,
                "successor links form a cycle",
            )
    return _sorted_findings(findings)


def decision_lifetime_findings(
    package: Package,
    baseline: Package | None = None,
    review: bool = False,
    lifetime_plan: LifetimePlan | None = None,
    git_root: str | os.PathLike[str] | None = None,
) -> list[Finding]:
    """Check committed decision persistence and all current successor links."""

    if lifetime_plan is not None:
        return _planned_decision_lifetime_findings(
            package,
            baseline,
            review,
            lifetime_plan,
            Path(git_root) if git_root is not None else None,
        )
    return _decision_lifetime_history_findings(package, baseline, review=review)


_NEGATIVE_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\b(?:does|do)\s+not\s+(?:contain|include|hold|list|provide|comprise|consist\s+of)\b",
        r"\b(?:contains?|includes?|holds?|lists?|provides?)\s+(?:no|none|nothing)\b",
        r"\b(?:must|shall|may)\s+(?:not|never)\s+(?:contain|include|hold|list|provide)\b",
        r"\b(?:excluding|except(?:ing)?|other\s+than)\b",
        r"\bwithout\s+(?:any\s+)?[\w-]+",
    )
)
_PROSE_CORE_WORDS = {
    "structure",
    "flow",
    "rules",
    "defines",
    "implements",
    "open",
    "requires",
    "default",
}


def _negative_material(text: str) -> bool:
    return any(pattern.search(text) for pattern in _NEGATIVE_PATTERNS)


def _stated_by_decisions(
    package: Package, item_location: _ItemLocation
) -> list[_DecisionLocation]:
    checker = _SemanticChecker(package, ())
    checker._resolve_includes()
    associations: list[_DecisionLocation] = []
    for location in _decision_locations(package):
        decision = location.decision
        if not decision.active:
            continue
        stated_by = _decision_field(decision, "Stated by")
        if stated_by is None:
            continue
        resolver = checker.resolver_for(location.source, location.module)
        references, _shape = checker._decision_item_references(stated_by)
        for reference, bare in references:
            if (
                not bare
                and "." not in reference
                and reference not in resolver.aliases
                and location.module.path != item_location.module.path
            ):
                continue
            resolution = checker._resolve_decision_reference(
                resolver, reference, bare=bare
            )
            if resolution.status != "ok":
                continue
            if any(
                target.item is item_location.item and target.module is item_location.module
                for target in resolution.targets
            ):
                associations.append(location)
                break
    return associations


def _rejected_associations(
    package: Package, item_location: _ItemLocation
) -> dict[tuple[str, str], str]:
    result: dict[tuple[str, str], str] = {}
    for location in _stated_by_decisions(package, item_location):
        rejected = _decision_field(location.decision, "Rejected")
        if rejected is not None:
            result[(location.module.path, location.decision.id)] = " ".join(rejected.split())
    return result


def _negative_definition_findings(package: Package) -> list[Finding]:
    findings: list[Finding] = []
    for location in _item_locations(package):
        item = location.item
        if item.view != "Structure" or not _negative_material(item.statements):
            continue
        associations = _stated_by_decisions(package, location)
        if associations:
            evidence = "; ".join(
                f"{associated.decision.id}: "
                + (
                    "Rejected present"
                    if _decision_field(associated.decision, "Rejected") is not None
                    else "no Rejected field"
                )
                for associated in associations
            )
        else:
            evidence = "no active Stated by decision"
        findings.append(
            Finding(
                "prose.negative-definition",
                "review",
                location.source.path,
                item.name,
                "negative or exclusion inventory; " + evidence,
                item.line,
            )
        )
    return findings


def _preservation_findings(package: Package, baseline: Package) -> list[Finding]:
    current_items = {
        (location.source.path, location.item.name): location
        for location in _item_locations(package)
        if location.item.view == "Structure"
    }
    findings: list[Finding] = []
    for old in _item_locations(baseline):
        if old.item.view != "Structure" or not _negative_material(old.item.statements):
            continue
        current = current_items.get((old.source.path, old.item.name))
        if current is None or _negative_material(current.item.statements):
            continue
        before = _rejected_associations(baseline, old)
        after = _rejected_associations(package, current)
        unchanged = sorted(
            decision_id
            for (module_path, decision_id), rejected in before.items()
            if after.get((module_path, decision_id)) == rejected
        )
        if not unchanged:
            continue
        findings.append(
            Finding(
                "prose.rejected-preservation",
                "review",
                current.source.path,
                current.item.name,
                "negative material disappeared while Rejected text remained unchanged for "
                + ", ".join(unchanged)
                + "; verify the alternatives were preserved",
                current.item.line,
            )
        )
    return findings


def _blank_match(match: re.Match[str]) -> str:
    return "".join("\n" if character == "\n" else " " for character in match.group(0))


def _mask_prose(text: str) -> str:
    masked = _mask_literals(text)
    masked = re.sub(r"!?\[[^\]\n]*\]\([^\)\n]*\)", _blank_match, masked)
    masked = re.sub(r"<(?:https?://|mailto:)[^>\n]+>", _blank_match, masked)
    return re.sub(r"\[[^\[\]\n]+\](?!\()", _blank_match, masked)


def _ambiguous_english_use(text: str, match: re.Match[str]) -> bool:
    preceding = re.search(r"([A-Za-z]+)\s*$", text[: match.start()])
    if preceding is not None and preceding.group(1).casefold() in {"own", "one"}:
        return True
    return re.match(r"(?:own|one)(?:\s|-)", match.group(0), re.IGNORECASE) is not None


def _definition_spans(source: SourceFile) -> list[tuple[int, int]]:
    lines = _mask_prose(source.content).splitlines(keepends=True)
    offsets: list[int] = []
    offset = 0
    for line in lines:
        offsets.append(offset)
        offset += len(line)
    spans: list[tuple[int, int]] = []
    for item in source.items:
        if not (1 <= item.line <= len(lines)):
            continue
        line = lines[item.line - 1]
        match = re.search(rf"(?<![\w-]){re.escape(item.name)}(?![\w-])", line)
        if match is not None:
            start = offsets[item.line - 1] + match.start()
            spans.append((start, start + (match.end() - match.start())))
    return spans


def _prose_regions(source: SourceFile) -> list[tuple[str, int]]:
    if source.kind not in {"decisions", "workspace decisions"}:
        return [(source.content, 1)]
    lines = source.content.splitlines(keepends=True)
    return [
        ("".join(lines[decision.line - 1 : decision.end_line]), decision.line)
        for decision in source.decisions
        if decision.active
    ]


def _word_forms(word: str) -> list[str]:
    if word.endswith("y") and len(word) > 1 and word[-2].casefold() not in "aeiou":
        plural = word[:-1] + "ies"
    elif word.casefold().endswith(("s", "x", "z", "ch", "sh")):
        plural = word + "es"
    else:
        plural = word + "s"
    forms = {
        word,
        plural,
        word + "'s",
        word + "’s",
        plural + "'s",
        plural + "’s",
        plural + "'",
        plural + "’",
    }
    return sorted(forms, key=len, reverse=True)


@dataclass(frozen=True)
class _BareCandidate:
    start: int
    end: int
    finding: Finding


def _graph_reaches(
    graph: dict[_SemanticInterface, set[_SemanticInterface]],
    start: _SemanticInterface,
    goal: _SemanticInterface,
) -> bool:
    pending = [start]
    seen: set[_SemanticInterface] = set()
    while pending:
        current = pending.pop()
        if current is goal:
            return True
        if current in seen:
            continue
        seen.add(current)
        pending.extend(graph.get(current, set()))
    return False


def _module_dependency_reaches(
    used_modules: dict[str, set[str]], start: str, goal: str
) -> bool:
    pending = [start]
    seen: set[str] = set()
    while pending:
        current = pending.pop()
        if current == goal:
            return True
        if current in seen:
            continue
        seen.add(current)
        pending.extend(used_modules.get(current, set()))
    return False


def _item_reference(
    checker: _SemanticChecker,
    source: SourceFile,
    compound: str,
    line: int,
    reference_graph: dict[_SemanticInterface, set[_SemanticInterface]],
) -> str | None:
    """Return a visible reference spelling that preserves dependency direction."""

    module = checker.package.module_map[source.module]
    resolver = checker.resolver_for(source, module)
    owner = checker.model.by_source.get(source.path)
    declared_uses = checker.declared_uses.get(module.path)
    containing_item = next(
        (item for item in source.items if item.line <= line <= item.end_line),
        None,
    )
    references = [compound]
    if source.kind == "workspace decisions":
        for member in checker.workspace_members:
            model = checker.models[id(member)]
            for target, public_path in model.public_item_paths():
                if target.name != compound:
                    continue
                references.append(f"{member.name}.{public_path}")
                references.append(f"{member.id}.{public_path}")
    for interface in checker.model.interfaces:
        if not any(item.name == compound for item in interface.source.items):
            continue
        if interface.module is module:
            prefix = "default" if interface.default else interface.name
        elif interface.module.path == "":
            prefix = checker.package.name if interface.default else interface.name
        else:
            prefix = interface.module.name
            if not interface.default:
                prefix += f".{interface.name}"
        references.append(f"{prefix}.{compound}")

    candidates = dict.fromkeys(references)
    ordered = sorted(candidates) if source.kind == "workspace decisions" else candidates
    for reference in ordered:
        resolution = resolver.resolve(reference, item=containing_item)
        if resolution.status != "ok":
            continue
        targets = [
            target
            for target in resolution.targets
            if target.kind in {"item", "body-item"}
        ]
        if not targets:
            continue
        if source.kind == "workspace decisions":
            return reference
        if any(
            target.kind == "item"
            and target.interface is not None
            and target.interface.module is not module
            and (
                _module_dependency_reaches(
                    checker.used_modules, target.interface.module.path, module.path
                )
                or (
                    declared_uses is not None
                    and target.interface.module.path not in declared_uses
                )
            )
            for target in targets
        ):
            continue
        if owner is not None and any(
            target.kind == "item"
            and target.interface is not None
            and target.interface is not owner
            and _graph_reaches(reference_graph, target.interface, owner)
            for target in targets
        ):
            continue
        return reference
    return None


def _bare_candidates(package: Package, review: bool) -> list[Finding]:
    checker = _SemanticChecker(package, ())
    checker.run()
    _, reference_graph = checker._interface_graphs()
    names = {location.item.name for location in _item_locations(package)}
    for member in package.workspace_members:
        model = checker.models[id(member)]
        names.update(target.name for target in model.public_items())
    compounds = [name for name in names if re.split(r"[ -]+", name.strip()) and len(re.split(r"[ -]+", name.strip())) > 1]
    excluded_words = _PROSE_CORE_WORDS
    singles = [
        name
        for name in names
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name) and name.casefold() not in excluded_words
    ]
    findings: list[Finding] = []
    for source in package.files:
        if source.kind not in {"header", "private header", "body", "decisions", "workspace decisions"}:
            continue
        definitions = _definition_spans(source)
        for region, base_line in _prose_regions(source):
            masked = _mask_prose(region)
            candidates: list[_BareCandidate] = []
            for name in compounds:
                words = re.split(r"[ -]+", name.strip())
                final_forms = _word_forms(words[-1])
                expression = r"[ -]".join(
                    [*(re.escape(word) for word in words[:-1]), "(?:" + "|".join(map(re.escape, final_forms)) + ")"]
                )
                pattern = re.compile(rf"(?<![\w-]){expression}(?![\w-])")
                for match in pattern.finditer(masked):
                    if _ambiguous_english_use(masked, match):
                        continue
                    if any(start < match.end() and match.start() < end for start, end in definitions):
                        continue
                    line = base_line + masked.count("\n", 0, match.start())
                    reference = _item_reference(checker, source, name, line, reference_graph)
                    if reference is None:
                        continue
                    candidates.append(
                        _BareCandidate(
                            match.start(),
                            match.end(),
                            Finding(
                                "prose.bare-compound",
                                "error",
                                source.path,
                                name,
                                f"bare multiword item name; write [{reference}] when this use names the item",
                                line,
                            ),
                        )
                    )
            if review:
                for name in singles:
                    expression = "(?:" + "|".join(map(re.escape, _word_forms(name))) + ")"
                    pattern = re.compile(rf"(?<![\w-]){expression}(?![\w-])")
                    for match in pattern.finditer(masked):
                        if _ambiguous_english_use(masked, match):
                            continue
                        if any(start < match.end() and match.start() < end for start, end in definitions):
                            continue
                        line = base_line + masked.count("\n", 0, match.start())
                        suggestion = _item_reference(checker, source, name, line, reference_graph)
                        detail = "ambiguous bare item name"
                        if suggestion is not None:
                            detail += f"; write [{suggestion}] if this use names the item"
                        candidates.append(
                            _BareCandidate(
                                match.start(),
                                match.end(),
                                Finding(
                                    "prose.bare-word",
                                    "review",
                                    source.path,
                                    name,
                                    detail,
                                    line,
                                ),
                            )
                        )
            occupied: list[tuple[int, int]] = []
            for candidate in sorted(candidates, key=lambda candidate: (candidate.start, -(candidate.end - candidate.start), candidate.finding.key)):
                if any(start < candidate.end and candidate.start < end for start, end in occupied):
                    continue
                occupied.append((candidate.start, candidate.end))
                findings.append(candidate.finding)
    grouped: dict[tuple[str, str, str, str], list[Finding]] = {}
    for finding in findings:
        key = (finding.rule, finding.path, finding.subject, finding.detail)
        grouped.setdefault(key, []).append(finding)
    result: list[Finding] = []
    for (rule, path, subject, detail), occurrences in grouped.items():
        result.append(
            Finding(
                rule,
                occurrences[0].severity,
                path,
                subject,
                f"{detail}; occurrence count {len(occurrences)}",
                min(finding.line for finding in occurrences),
            )
        )
    return result


def _sorted_findings(findings: Iterable[Finding]) -> list[Finding]:
    unique: dict[tuple[str, str, str, str, str, str], Finding] = {}
    for finding in findings:
        previous = unique.get(finding.key)
        if previous is None or (finding.line and (not previous.line or finding.line < previous.line)):
            unique[finding.key] = finding
    severity = {"error": 0, "review": 1}
    return sorted(unique.values(), key=lambda finding: (severity[finding.severity], finding.sort_key))


def prose_findings(
    package: Package, baseline: Package | None = None, review: bool = False
) -> list[Finding]:
    """Check high-confidence bare compounds and bounded definition-style reviews."""

    findings = _bare_candidates(package, review)
    findings.extend(_negative_definition_findings(package))
    if baseline is not None:
        findings.extend(_preservation_findings(package, baseline))
    return _sorted_findings(findings)


def _dependency_surface_findings(
    package: Package,
    dependencies: tuple[Package, ...],
    role: str,
) -> list[Finding]:
    findings: list[Finding] = []
    for selector in package.dependencies:
        matching = [dependency for dependency in dependencies if dependency.id == selector.id]
        if len(matching) == 1:
            continue
        detail = (
            f"declared {role} dependency surface is missing"
            if not matching
            else f"declared {role} dependency surface is ambiguous"
        )
        findings.append(Finding(
            "semantic.dependency-surface",
            "error",
            "package.quoll.toml",
            selector.id,
            detail,
            package_id=package.id,
        ))
    return findings


def check_package(
    package: Package,
    baseline: Package | None = None,
    dependency_packages: Iterable[Package] = (),
    review: bool = False,
    baseline_dependency_packages: Iterable[Package] | None = None,
    lifetime_plan: LifetimePlan | None = None,
    lifetime_git_root: str | os.PathLike[str] | None = None,
    check_decision_lifetime: bool = True,
) -> list[Finding]:
    """Aggregate current checks, with one planned lifetime evaluation when requested."""

    dependencies = tuple(dependency_packages)
    baseline_dependencies = (
        dependencies
        if baseline_dependency_packages is None
        else tuple(baseline_dependency_packages)
    )
    current = [
        *structured_findings(package),
        *(
            replace(finding, package_id=dependency.id)
            for dependency in dependencies
            for finding in structured_findings(dependency)
        ),
        *semantic_findings(package, dependencies),
        *prose_findings(package, baseline=baseline, review=review),
    ]
    if baseline is not None:
        committed = [
            *structured_findings(baseline),
            *(
                replace(finding, package_id=dependency.id)
                for dependency in baseline_dependencies
                for finding in structured_findings(dependency)
            ),
            *semantic_findings(baseline, baseline_dependencies),
            *prose_findings(baseline, review=review),
        ]
        committed_keys = {finding.key for finding in committed}
        current = [
            finding
            for finding in current
            if finding.rule in EDITION_FINDING_RULES or finding.key not in committed_keys
        ]
        current.extend(
            replace(finding, package_id=baseline.id)
            for finding in baseline.findings
            if finding.rule in EDITION_FINDING_RULES
        )
    current.extend(_dependency_surface_findings(package, dependencies, "current"))
    if baseline is not None:
        current.extend(
            replace(finding, package_id=baseline.id)
            for finding in _dependency_surface_findings(baseline, baseline_dependencies, "baseline")
        )
    if not check_decision_lifetime:
        pass
    elif lifetime_plan is None:
        current.extend(decision_lifetime_findings(package, baseline, review=review))
    else:
        current_view = _combined_lifetime_package((package, *dependencies))
        baseline_view = (
            _combined_lifetime_package((baseline, *baseline_dependencies))
            if baseline is not None
            else None
        )
        current.extend(decision_lifetime_findings(
            current_view,
            baseline_view,
            review=review,
            lifetime_plan=lifetime_plan,
            git_root=lifetime_git_root,
        ))
    if not review:
        current = [finding for finding in current if finding.severity == "error"]
    return _sorted_findings(current)


def _unique_workspace_members(
    members: list[Package],
    role: str,
) -> tuple[dict[str, Package], list[Finding]]:
    """Reject every duplicate ID set before constructing a routing dictionary."""

    identifiers = [member.id for member in members]
    duplicate_ids = sorted({identifier for identifier in identifiers if identifiers.count(identifier) > 1})
    findings = [
        Finding(
            "semantic.duplicate-package-id",
            "error",
            "workspace.quoll.toml",
            identifier,
            f"{role} workspace has duplicate member package ID; member paths: " + ", ".join(
                sorted(member.root.name for member in members if member.id == identifier)
            ),
        )
        for identifier in duplicate_ids
    ]
    unique = {
        member.id: member
        for member in members
        if member.id not in duplicate_ids
    }
    return unique, findings


def check_workspace(
    package: Package,
    baseline: Package | None = None,
    review: bool = False,
    lifetime_plan: LifetimePlan | None = None,
    lifetime_git_root: str | os.PathLike[str] | None = None,
) -> list[Finding]:
    """Check members with automatic same-role member surfaces and one global plan."""

    findings = list(check_package(
        package,
        baseline,
        review=review,
        check_decision_lifetime=lifetime_plan is None,
    ))
    _current_members, current_duplicates = _unique_workspace_members(
        package.workspace_members, "current"
    )
    baseline_members, baseline_duplicates = _unique_workspace_members(
        baseline.workspace_members if baseline else [], "baseline"
    )
    findings.extend(current_duplicates)
    findings.extend(baseline_duplicates)
    for member in package.workspace_members:
        baseline_member = baseline_members.get(member.id)
        dependencies = tuple(
            candidate
            for selector in member.dependencies
            for candidate in package.workspace_members
            if candidate.id == selector.id
        )
        baseline_dependencies = tuple(
            candidate
            for selector in (baseline_member.dependencies if baseline_member else ())
            for candidate in (baseline.workspace_members if baseline else ())
            if candidate.id == selector.id
        )
        findings.extend(check_package(
            member,
            baseline_member,
            dependency_packages=dependencies,
            baseline_dependency_packages=baseline_dependencies,
            review=review,
            check_decision_lifetime=lifetime_plan is None,
        ))
    if lifetime_plan is not None:
        current_view = _combined_lifetime_package((package, *package.workspace_members))
        lifetime_baseline = _staged_workspace_baseline(package, baseline)
        baseline_view = (
            _combined_lifetime_package((lifetime_baseline, *lifetime_baseline.workspace_members))
            if lifetime_baseline is not None
            else None
        )
        findings.extend(decision_lifetime_findings(
            current_view,
            baseline_view,
            review=review,
            lifetime_plan=lifetime_plan,
            git_root=lifetime_git_root,
        ))
    return _sorted_findings(findings)


_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL"} | {
    f"{prefix}{number}" for prefix in ("COM", "LPT") for number in range(1, 10)
}
_WINDOWS_BAD = set('<>:"\\|?*')


def _validate_hash_path(path: str) -> str:
    if not isinstance(path, str) or not path or path.startswith("/"):
        raise ValueError("content path must be nonempty and package-relative")
    if "\\" in path or "\x00" in path:
        raise ValueError(f"noncanonical content path: {path!r}")
    try:
        path.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ValueError("content path must be valid UTF-8") from error
    for component in path.split("/"):
        if component in {"", ".", ".."}:
            raise ValueError(f"noncanonical content path: {path!r}")
        if component.endswith((".", " ")):
            raise ValueError(f"Windows-incompatible trailing dot or space: {path!r}")
        if any(ord(character) < 32 or character in _WINDOWS_BAD for character in component):
            raise ValueError(f"Windows-incompatible content path: {path!r}")
        if component.split(".", 1)[0].upper() in _WINDOWS_RESERVED:
            raise ValueError(f"Windows-reserved content path: {path!r}")
    return path


def _validate_mode(mode: int, path: str) -> None:
    if not isinstance(mode, int) or not stat.S_ISREG(mode):
        raise ValueError(f"non-regular content file: {path}")
    if mode & 0o111:
        raise ValueError(f"executable content file: {path}")
    if mode & 0o7000:
        raise ValueError(f"special-mode content file: {path}")


def content_hash(records: Iterable[FileRecord]) -> str:
    """Return Go dirhash.Hash1 as a SHA-256 multihash.

    The leading ``1220`` is the hexadecimal form of the multihash prefix
    ``0x12 0x20`` (SHA-256, 32 bytes), defined by the community specification at
    https://github.com/multiformats/multihash.
    """

    rows: list[tuple[bytes, str, bytes]] = []
    folded: dict[str, str] = {}
    for record in records:
        path = _validate_hash_path(record.path)
        _validate_mode(record.mode, path)
        collision = path.casefold()
        if collision in folded:
            raise ValueError(f"case-insensitive content path collision: {folded[collision]!r} and {path!r}")
        folded[collision] = path
        if not isinstance(record.data, bytes):
            raise ValueError(f"content bytes must be bytes: {path}")
        rows.append((path.encode("utf-8"), path, record.data))
    rows.sort(key=lambda row: row[0])
    summary = b"".join(
        hashlib.sha256(data).hexdigest().encode("ascii")
        + b"  "
        + path.encode("utf-8")
        + b"\n"
        for _, path, data in rows
    )
    return "1220" + hashlib.sha256(summary).hexdigest()


def _directory_records(root: Path, directory: Path, prefix: str = "") -> Iterator[FileRecord]:
    try:
        entries = list(os.scandir(directory))
    except OSError as error:
        raise ValueError(f"cannot scan content directory {directory}: {error}") from error
    for entry in sorted(entries, key=lambda item: item.name):
        if entry.name.startswith("."):
            continue
        path = f"{prefix}/{entry.name}" if prefix else entry.name
        mode = entry.stat(follow_symlinks=False).st_mode
        if stat.S_ISLNK(mode):
            raise ValueError(f"symlink content file: {path}")
        if stat.S_ISDIR(mode):
            yield from _directory_records(root, Path(entry.path), path)
            continue
        if not stat.S_ISREG(mode):
            raise ValueError(f"non-regular content file: {path}")
        try:
            data = Path(entry.path).read_bytes()
        except OSError as error:
            raise ValueError(f"cannot read content file {path}: {error}") from error
        yield FileRecord(path, data, mode, _classify_file(path) or "file")


def hash_directory(root: str | os.PathLike[str]) -> str:
    """Hash real files below root, omitting every dot-named file or directory."""

    root_path = Path(root)
    mode = root_path.lstat().st_mode
    if stat.S_ISLNK(mode) or not stat.S_ISDIR(mode):
        raise ValueError("content root must be a real directory")
    return content_hash(_directory_records(root_path, root_path))
