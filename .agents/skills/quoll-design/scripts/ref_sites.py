"""List sites resting on items and decisions changed between two package copies.

Usage: ref_sites.py OLD_DIR NEW_DIR. Both directories are current 0.8.0 package
states; OLD_DIR is the same-edition diff/lifetime baseline.
Ordinary references and fully qualified structural-locator sites are matched
textually, without sight or resolution checks; module-local target-map sources
are additionally joined by structural identity. Structural sites add no ordinary
reference-closure edge.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quollcheck import (  # noqa: E402
    Decision,
    Module,
    Package,
    SourceFile,
    StructuralLocator,
    _atx_heading,
    _mask_literals,
    dependent_site_evidence,
    load_package,
    parse_structural_locator,
)


@dataclass(frozen=True)
class UnitChange:
    kind: str
    module_path: str
    module_name: str
    stem: str | None
    how: str
    aspects: tuple[str, ...]
    package_id: str = ""
    package_name: str = ""
    public_names: tuple[str, ...] = ()

    @property
    def default(self) -> bool:
        return self.kind == "interface" and self.stem == self.module_name

    @property
    def name(self) -> str:
        if self.kind == "body":
            return f"{self.module_name} body"
        if self.kind == "module":
            return self.module_name
        return f"{self.module_name}.default" if self.default else f"{self.module_name}.{self.stem}"



@dataclass(frozen=True)
class Change:
    module_path: str
    module_name: str
    stem: str | None
    item: str
    how: str
    impl: str | None = None
    package_id: str = ""
    package_name: str = ""
    public_names: tuple[str, ...] = ()

    @property
    def default(self) -> bool:
        return self.stem == self.module_name


@dataclass(frozen=True)
class ExposureChange:
    package_id: str
    package_name: str
    module_path: str
    stem: str
    old_paths: tuple[str, ...]
    new_paths: tuple[str, ...]

    @property
    def how(self) -> str:
        if not self.old_paths:
            return "added"
        if not self.new_paths:
            return "removed"
        return "changed"


def normalized(text: str) -> str:
    return " ".join(text.split())


# The pair opener and its retired spelling, so a not yet migrated new copy is read.
PAIR_OPENER = re.compile(r"^\s*(?:implements|impl)\s+\[([^\]]+)\]\s*:\s*$", re.MULTILINE)


def interface_stem(source: SourceFile) -> str:
    name = Path(source.path).name
    if name.endswith(".private.h.md"):
        return name[: -len(".private.h.md")]
    return name[: -len(".h.md")]


def interfaces(module: Module | None) -> dict[str, SourceFile]:
    if module is None:
        return {}
    result: dict[str, SourceFile] = {}
    for source in sorted(module.files, key=lambda file: file.path):
        if source.kind in {"header", "private header"}:
            result[interface_stem(source)] = source
    return result


def interface_identity(module: Module, relation: str) -> tuple[str, str] | None:
    stem = module.name if relation == "default" else relation
    if stem in interfaces(module):
        return module.path, stem
    return None


def resolved_interface(
    package: Package, module: Module | None, relation: str
) -> tuple[str, str] | None:
    relation = relation.strip().strip("\"'")
    if module is not None and ("." not in relation or relation == "default"):
        local = interface_identity(module, relation)
        if local is not None:
            return local
    parts = relation.split(".")
    candidates: list[tuple[str, str]] = []
    root_candidate: tuple[str, str] | None = None
    for target in package.modules:
        if len(parts) == 1:
            identity = interface_identity(target, "default") if target.name == relation else None
            if target.path == "":
                root_candidate = interface_identity(target, relation)
        else:
            qualifiers = {target.name, target.path.replace("/", ".")}
            if target.path == "":
                qualifiers.add(package.name)
            identity = (
                interface_identity(target, parts[-1])
                if ".".join(parts[:-1]) in qualifiers
                else None
            )
        if identity is not None:
            candidates.append(identity)
    if root_candidate is not None:
        return root_candidate
    unique = list(dict.fromkeys(candidates))
    return unique[0] if len(unique) == 1 else None


def relation_identity(
    package: Package, module: Module | None, relation: str | None
) -> str | None:
    if relation is None:
        return None
    resolved = resolved_interface(package, module, relation)
    if resolved is None:
        return f"relation:{relation}"
    path, stem = resolved
    return f"interface:{path}:{stem}"


def public_interface_spellings(package: Package) -> dict[tuple[str, str], set[str]]:
    """Map interfaces to package-qualified root and nested exposure paths."""

    result: dict[tuple[str, str], set[str]] = {}
    root = package.module_map.get("")
    default = default_interface(root)
    if root is None:
        return result

    # Continuations depend on the identities already on the branch, not on the
    # public prefix or the order in which those identities were visited.
    memo: dict[
        tuple[tuple[str, str], frozenset[tuple[str, str]]],
        dict[tuple[str, str], set[str]],
    ] = {}

    def continuations(
        module: Module,
        source: SourceFile,
        ancestors: frozenset[tuple[str, str]],
    ) -> dict[tuple[str, str], set[str]]:
        initial_key = ((module.path, interface_stem(source)), ancestors)
        if initial_key in memo:
            return memo[initial_key]
        users: dict[
            tuple[tuple[str, str], frozenset[tuple[str, str]]], int
        ] = {}
        scheduled = {initial_key}
        pending: list[
            tuple[Module, SourceFile, frozenset[tuple[str, str]], bool]
        ] = [(module, source, ancestors, False)]
        while pending:
            current_module, current_source, current_ancestors, expanded = pending.pop()
            identity = (current_module.path, interface_stem(current_source))
            key = (identity, current_ancestors)
            if key in memo:
                scheduled.discard(key)
                continue
            exposes = current_source.front.get("exposes", {})
            if not expanded:
                # The postorder frame runs only after every child above it has
                # completed, without consuming Python call-stack depth.
                pending.append((current_module, current_source, current_ancestors, True))
                if isinstance(exposes, dict):
                    for alias, relation in exposes.items():
                        if not isinstance(alias, str) or not isinstance(relation, str):
                            continue
                        target_identity = resolved_interface(package, current_module, relation)
                        if target_identity is None or target_identity in current_ancestors:
                            continue
                        target_module = package.module_map.get(target_identity[0])
                        target = interfaces(target_module).get(target_identity[1])
                        if target_module is None or target is None:
                            continue
                        child_ancestors = current_ancestors | {target_identity}
                        child_key = (target_identity, child_ancestors)
                        users[child_key] = users.get(child_key, 0) + 1
                        if child_key not in memo and child_key not in scheduled:
                            scheduled.add(child_key)
                            pending.append((target_module, target, child_ancestors, False))
                continue
            found: dict[tuple[str, str], set[str]] = {}
            if isinstance(exposes, dict):
                for alias, relation in exposes.items():
                    if not isinstance(alias, str) or not isinstance(relation, str):
                        continue
                    target_identity = resolved_interface(package, current_module, relation)
                    if target_identity is None:
                        continue
                    found.setdefault(target_identity, set()).add(alias)
                    if target_identity in current_ancestors:
                        continue
                    target_module = package.module_map.get(target_identity[0])
                    target = interfaces(target_module).get(target_identity[1])
                    if target_module is None or target is None:
                        continue
                    child_ancestors = current_ancestors | {target_identity}
                    child_key = (target_identity, child_ancestors)
                    nested = memo[child_key]
                    for nested_identity, nested_paths in nested.items():
                        found.setdefault(nested_identity, set()).update(
                            f"{alias}.{path}" for path in nested_paths
                        )
                    remaining = users[child_key] - 1
                    if remaining:
                        users[child_key] = remaining
                    else:
                        users.pop(child_key)
                        if child_key != initial_key:
                            memo.pop(child_key, None)
            memo[key] = found
            scheduled.discard(key)
        return memo[initial_key]

    if default is not None:
        identity = (root.path, interface_stem(default))
        result.setdefault(identity, set()).update({package.name, f"{package.name}.default"})
    for source in interfaces(root).values():
        identity = (root.path, interface_stem(source))
        for target_identity, paths in continuations(
            root, source, frozenset({identity})
        ).items():
            result.setdefault(target_identity, set()).update(
                f"{package.name}.{path}" for path in paths
            )
    return result


def public_names(
    old: Package,
    new: Package,
    module_path: str,
    stem: str | None,
) -> tuple[str, ...]:
    if stem is None:
        return ()
    names: set[str] = set()
    for package in (old, new):
        names.update(public_interface_spellings(package).get((module_path, stem), set()))
    return tuple(sorted(names))


def exposure_changes(old: Package, new: Package) -> list[ExposureChange]:
    """Represent added, removed, renamed, and retargeted public alias paths."""

    old_exposures = public_interface_spellings(old)
    new_exposures = public_interface_spellings(new)
    owner = new if new.manifest is not None else old
    changes: list[ExposureChange] = []
    for module_path, stem in sorted(set(old_exposures) | set(new_exposures)):
        old_paths = set(old_exposures.get((module_path, stem), set()))
        new_paths = set(new_exposures.get((module_path, stem), set()))
        removed = old_paths - new_paths
        added = new_paths - old_paths
        if not removed and not added:
            continue
        changes.append(ExposureChange(
            owner.id,
            owner.name,
            module_path,
            stem,
            tuple(sorted(removed)),
            tuple(sorted(added)),
        ))
    return changes


def items(
    source: SourceFile | None, package: Package, module: Module | None
) -> dict[tuple[str, str | None, int], tuple[str | None, str]]:
    if source is None:
        return {}
    result: dict[tuple[str, str | None, int], tuple[str | None, str]] = {}
    occurrences: dict[tuple[str, str | None], int] = {}
    for item in source.items:
        identity = (item.name, relation_identity(package, module, item.impl))
        occurrence = occurrences.get(identity, 0)
        occurrences[identity] = occurrence + 1
        result[(*identity, occurrence)] = (item.direction, normalized(item.statements))
    return result


def module_name(old: Module | None, new: Module | None) -> str:
    return (new or old).name  # type: ignore[union-attr]


def item_changes(old: Package, new: Package) -> list[Change]:
    changes: list[Change] = []
    old_modules = old.module_map
    new_modules = new.module_map
    for path in sorted(set(old_modules) | set(new_modules)):
        old_module = old_modules.get(path)
        new_module = new_modules.get(path)
        name = module_name(old_module, new_module)
        old_interfaces = interfaces(old_module)
        new_interfaces = interfaces(new_module)
        targets: list[tuple[str | None, SourceFile | None, SourceFile | None]] = [
            (
                stem,
                old_interfaces.get(stem),
                new_interfaces.get(stem),
            )
            for stem in sorted(set(old_interfaces) | set(new_interfaces))
        ]
        targets.append(
            (
                None,
                old_module.body if old_module else None,
                new_module.body if new_module else None,
            )
        )
        for stem, old_source, new_source in targets:
            old_items = items(old_source, old, old_module)
            new_items = items(new_source, new, new_module)
            keys = sorted(
                set(old_items) | set(new_items),
                key=lambda key: (key[0], key[1] or "", key[2]),
            )
            for item, impl, occurrence in keys:
                key = (item, impl, occurrence)
                if key not in new_items:
                    how = "gone"
                elif key not in old_items:
                    how = "new"
                elif old_items[key] != new_items[key]:
                    how = "changed"
                else:
                    continue
                changes.append(Change(
                    path,
                    name,
                    stem,
                    item,
                    how,
                    impl,
                    (new if new.manifest is not None else old).id,
                    (new if new.manifest is not None else old).name,
                    public_names(old, new, path, stem),
                ))
    return changes


def lead_text(source: SourceFile | None) -> str:
    if source is None:
        return ""
    lines: list[str] = []
    for line in source.content.splitlines():
        if _atx_heading(line) is not None:
            break
        lines.append(line)
    return normalized(" ".join(lines))


def relation_front(source: SourceFile | None) -> str:
    if source is None:
        return ""
    keys = ("kind", "implements", "includes", "exposes", "module lead", "implementation")
    return normalized(repr({key: source.front.get(key) for key in keys if key in source.front}))


def default_interface(module: Module | None) -> SourceFile | None:
    if module is None:
        return None
    return next(
        (
            source
            for source in module.files
            if source.kind == "header" and interface_stem(source) == module.name
        ),
        None,
    )


def module_lead_source(module: Module | None) -> SourceFile | None:
    if module is None:
        return None
    if module.body is not None:
        return module.body
    default = default_interface(module)
    if default is not None:
        return default
    return next(
        (source for source in module.files if source.front.get("module lead") is True),
        None,
    )


def module_lead_text(package: Package, module: Module | None) -> str:
    if module is not None and module.path == "" and package.manifest:
        return normalized(str(package.manifest.get("description", "")))
    return lead_text(module_lead_source(module))


def module_relation_text(module: Module | None) -> str:
    if module is None:
        return ""
    # Representation moves preserve identity; compare semantic roles and fronts,
    # not the physical filenames through which they happen to be read.
    return normalized(repr([
        (
            interface_stem(source) if source.kind in {"header", "private header"} else "body",
            relation_front(source),
        )
        for source in module.files
        if source.kind in {"header", "private header", "body"}
    ]))


def parent_path(path: str) -> str:
    return path.rsplit("/", 1)[0] if "/" in path else ""


def make_unit_change(
    old: Package,
    new: Package,
    kind: str,
    module_path: str,
    name: str,
    stem: str | None,
    how: str,
    aspects: tuple[str, ...],
) -> UnitChange:
    owner = new if new.manifest is not None else old
    return UnitChange(
        kind, module_path, name, stem, how, aspects,
        owner.id,
        owner.name,
        public_names(old, new, module_path, name if kind == "module" else stem),
    )


def unit_changes(old: Package, new: Package, items: list[Change]) -> list[UnitChange]:
    changes: list[UnitChange] = []
    old_modules = old.module_map
    new_modules = new.module_map

    for path in sorted(set(old_modules) | set(new_modules)):
        old_module = old_modules.get(path)
        new_module = new_modules.get(path)
        name = module_name(old_module, new_module)
        if old_module is None or new_module is None:
            changes.append(make_unit_change(old, new, "module", path, name, None, "new" if old_module is None else "gone", ("unit",)))
        else:
            aspects: list[str] = []
            if module_lead_text(old, old_module) != module_lead_text(new, new_module):
                aspects.append("lead")
            if module_relation_text(old_module) != module_relation_text(new_module):
                aspects.append("relations")
            if set(interfaces(old_module)) != set(interfaces(new_module)) or (old_module.body is None) != (new_module.body is None):
                aspects.append("members")
            if aspects:
                changes.append(make_unit_change(old, new, "module", path, name, None, "changed", tuple(aspects)))

        old_interfaces = interfaces(old_module)
        new_interfaces = interfaces(new_module)
        for stem in sorted(set(old_interfaces) | set(new_interfaces)):
            old_source = old_interfaces.get(stem)
            new_source = new_interfaces.get(stem)
            if old_source is None or new_source is None:
                changes.append(make_unit_change(old, new, "interface", path, name, stem, "new" if old_source is None else "gone", ("unit",)))
                continue
            aspects = []
            if lead_text(old_source) != lead_text(new_source):
                aspects.append("lead")
            if relation_front(old_source) != relation_front(new_source):
                aspects.append("relations")
            if any(change.module_path == path and change.stem == stem and change.how in {"new", "gone"} for change in items):
                aspects.append("members")
            if aspects:
                changes.append(make_unit_change(old, new, "interface", path, name, stem, "changed", tuple(aspects)))

        old_body = old_module.body if old_module else None
        new_body = new_module.body if new_module else None
        if old_body is None and new_body is not None:
            changes.append(make_unit_change(old, new, "body", path, name, None, "new", ("unit",)))
        elif old_body is not None and new_body is None:
            changes.append(make_unit_change(old, new, "body", path, name, None, "gone", ("unit",)))
        else:
            aspects = []
            if lead_text(old_body) != lead_text(new_body):
                aspects.append("lead")
            if relation_front(old_body) != relation_front(new_body):
                aspects.append("relations")
            if any(change.module_path == path and change.stem is None and change.how in {"new", "gone"} for change in items):
                aspects.append("members")
            if aspects:
                changes.append(make_unit_change(old, new, "body", path, name, None, "changed", tuple(aspects)))

    def logical_membership(package: Package) -> set[str]:
        if not package.membership or not isinstance(package.membership.get("modules"), dict):
            return set()
        return {
            logical.replace(".", "/")
            for logical in package.membership["modules"]
            if isinstance(logical, str)
        }

    old_membership = logical_membership(old)
    new_membership = logical_membership(new)
    for path in sorted(old_membership | new_membership):
        if path in old_membership and path in new_membership:
            continue
        parent = parent_path(path)
        owner = new_modules.get(parent) or old_modules.get(parent)
        if owner is not None:
            changes.append(make_unit_change(old, new, "module", parent, owner.name, None, "changed", ("members",)))

    return changes


def site_packages(packages: Package | list[Package]) -> list[Package]:
    return [packages] if isinstance(packages, Package) else packages


def site_path(package: Package, source: SourceFile, workspace: bool) -> str:
    if workspace and package.manifest is not None:
        return f"{package.name}/{source.path}"
    return source.path


def change_heading(name: str, change: Change | UnitChange, workspace: bool) -> str:
    return f"{change.package_name}.{name}" if workspace else name


def inside_change(package: Package, module: Module, change: Change | UnitChange) -> bool:
    return package.id == change.package_id and module.path == change.module_path


def retired_impl_source(
    package: Package,
    module: Module,
    source: SourceFile,
    change: Change | UnitChange,
    changes: list[Change],
    workspace: bool,
) -> bool:
    if not workspace or not PAIR_OPENER.search(source.text):
        return False
    related = [
        item for item in changes
        if item.package_id == change.package_id
        and item.module_path == change.module_path
        and item.stem == change.stem
        and item.how != "new"
    ]
    if not related:
        return False
    for item in related:
        wanted = spellings(item, inside_change(package, module, item))
        if any(normalized(match.group(1)) in wanted for match in re.finditer(r"\[([^\]\n]+)\]", source.text)):
            return False
        if re.search(rf"^\s*{re.escape(item.item)}\s+", source.text, re.MULTILINE):
            return False
    return True


def structural_unit_spellings(change: UnitChange) -> set[str]:
    base = change.package_name + (
        "." + change.module_path.replace("/", ".") if change.module_path else ""
    )
    if change.kind == "module":
        return {base}
    if change.kind == "body":
        return {base + "@body"}
    if change.default:
        return {base + "@interface"}
    return {f"{base}.{change.stem}"}


def unit_spellings(change: UnitChange, inside: bool) -> set[str]:
    structural = structural_unit_spellings(change)
    if change.kind == "module":
        return {change.module_name} | set(change.public_names) | structural
    if change.kind == "body":
        return structural
    if change.default:
        local = {"default", f"{change.module_name}.default"} if inside else set()
        return local | set(change.public_names) | ({f"{change.module_name}.default"} if not change.public_names else set()) | structural
    local = {change.stem or ""}
    outside = {change.stem or ""} if change.module_path == "" else {f"{change.module_name}.{change.stem}"}
    return local | outside | structural if inside else outside | set(change.public_names) | structural


def print_unit_reference_sites(
    change: UnitChange,
    new: Package | list[Package],
    workspace: bool = False,
    changes: list[Change] | None = None,
) -> None:
    heading = f"## {change_heading(change.name, change, workspace)} ({change.how}: {', '.join(change.aspects)})"
    if change.how == "new":
        if not workspace:
            print(heading)
        return
    sites: list[str] = []
    for package in site_packages(new):
        for source in markdown_sources(package):
            module = next((module for module in package.modules if source in module.files), None)
            if module is None:
                continue
            if retired_impl_source(package, module, source, change, changes or [], workspace):
                continue
            wanted = unit_spellings(change, inside_change(package, module, change))
            if not wanted:
                continue
            history = historical_lines(source)
            seen: set[int] = set()
            masked = _mask_literals(source.text)
            for match in re.finditer(r"\[([^\]\n]+(?:\n *[^\]\n]+)*)\](?!\()", masked):
                if normalized(match.group(1)) not in wanted:
                    continue
                line = masked.count("\n", 0, match.start()) + 1
                if line in history or line in seen:
                    continue
                seen.add(line)
                text = source.text.splitlines()[line - 1].strip()[:160]
                sites.append(f"  {site_path(package, source, workspace)}:{line}: {text}")
    if sites or not workspace:
        print(heading)
        for site in sites:
            print(site)


def unit_relation_matches(value: str, change: UnitChange, inside: bool) -> bool:
    value = value.strip().strip("\"'")
    return value in unit_spellings(change, inside)


def print_unit_relation_sites(
    change: UnitChange,
    new: Package | list[Package],
    workspace: bool = False,
    changes: list[Change] | None = None,
) -> None:
    if change.how == "new" or change.kind == "body":
        return
    sites: list[str] = []
    for package in site_packages(new):
        for module in package.modules:
            for source in module.files:
                if not source.path.endswith(".md"):
                    continue
                if retired_impl_source(package, module, source, change, changes or [], workspace):
                    continue
                inside = inside_change(package, module, change)
                for key in ("includes", "implements"):
                    for value in relation_values(source.front, key):
                        if unit_relation_matches(value, change, inside):
                            line_number = front_relation_line(source, key)
                            line = source.text.splitlines()[line_number - 1].strip()[:160]
                            sites.append(f"  {site_path(package, source, workspace)}:{line_number}: {line}")
                for match in PAIR_OPENER.finditer(source.text):
                    if unit_relation_matches(match.group(1), change, inside):
                        line_number = source.text.count("\n", 0, match.start()) + 1
                        sites.append(f"  {site_path(package, source, workspace)}:{line_number}: {match.group(0).strip()[:160]}")
    if sites:
        print(f"## {change_heading(change.name, change, workspace)} (relations)")
        for site in dict.fromkeys(sites):
            print(site)


def markdown_sources(package: Package) -> list[SourceFile]:
    files = {
        source.path: source
        for module in package.modules
        for source in module.files
        if source.path.endswith(".md")
    }
    return [files[path] for path in sorted(files)]


def historical_lines(source: SourceFile) -> set[int]:
    lines: set[int] = set()
    for decision in source.decisions:
        if decision.active:
            continue
        end = max(decision.line, decision.end_line)
        lines.update(range(decision.line, end + 1))
    return lines


def structural_item_spellings(change: Change) -> set[str]:
    base = change.package_name + (
        "." + change.module_path.replace("/", ".") if change.module_path else ""
    )
    if change.stem is None:
        return {f"{base}@body.{change.item}"}
    if change.default:
        return {f"{base}@interface.{change.item}"}
    return {f"{base}.{change.stem}.{change.item}"}


def spellings(change: Change, inside: bool) -> set[str]:
    stem = change.stem
    item = change.item
    name = change.module_name
    default = change.default
    structural = structural_item_spellings(change)
    outside = set() if stem is None else (
        {f"{name}.{item}"} if default else {f"{name}.{stem}.{item}"}
    )
    if stem is not None and not default and change.module_path == "":
        outside.add(f"{stem}.{item}")
    if not inside:
        return outside | {f"{name}.{item}" for name in change.public_names} | structural
    local = {item}
    if stem and not default:
        local.add(f"{stem}.{item}")
    if default:
        local.add(f"default.{item}")
    return local | outside | structural


def print_reference_sites(
    change: Change,
    new: Package | list[Package],
    workspace: bool = False,
) -> None:
    stem = change.stem
    if stem:
        suffix = "" if change.default else f".{stem}"
        name = f"{change.module_name}{suffix}.{change.item}"
        heading = f"## {change_heading(name, change, workspace)} ({change.how})"
    else:
        name = f"{change.module_name} body: {change.item}"
        heading = f"## {change_heading(name, change, workspace)} ({change.how})"
    if change.how == "new":
        if not workspace:
            print(heading)
        return
    sites: list[str] = []
    for package in site_packages(new):
        for source in markdown_sources(package):
            module = next(
                (module for module in package.modules if source in module.files),
                None,
            )
            if module is None:
                continue
            wanted = spellings(change, inside_change(package, module, change))
            if not wanted:
                continue
            history = historical_lines(source)
            seen: set[int] = set()
            masked = _mask_literals(source.text)
            for match in re.finditer(
                r"\[([^\]\n]+(?:\n *[^\]\n]+)*)\](?!\()",
                masked,
            ):
                if normalized(match.group(1)) not in wanted:
                    continue
                line = masked.count("\n", 0, match.start()) + 1
                if line in history or line in seen:
                    continue
                seen.add(line)
                text = source.text.splitlines()[line - 1].strip()[:160]
                sites.append(f"  {site_path(package, source, workspace)}:{line}: {text}")
    if sites or not workspace:
        print(heading)
        for site in sites:
            print(site)


def decisions(module: Module | None) -> dict[str, Decision]:
    if module is None or module.decisions is None:
        return {}
    return {decision.id: decision for decision in module.decisions.decisions}


def decision_key(identifier: str) -> tuple[str, int, str]:
    prefix, separator, number = identifier.rpartition("-")
    if separator and number.isdigit():
        return prefix, int(number), identifier
    return identifier, 0, identifier


def decision_changes(old: Package, new: Package) -> list[tuple[str, str]]:
    changes: list[tuple[str, str]] = []
    old_modules = old.module_map
    new_modules = new.module_map
    for path in sorted(set(old_modules) | set(new_modules)):
        old_decisions = decisions(old_modules.get(path))
        new_decisions = decisions(new_modules.get(path))
        for identifier in sorted(old_decisions, key=decision_key):
            previous = old_decisions[identifier]
            current = new_decisions.get(identifier)
            if not previous.active:
                continue
            if current is not None and not current.active:
                # Gaining a successor retires the entry; it is not a current edit.
                continue
            if current is None:
                changes.append((identifier, "gone"))
            elif normalized(previous.text) != normalized(current.text):
                changes.append((identifier, "changed"))
    return changes


def print_decision_sites(
    identifier: str,
    how: str,
    new: Package | list[Package],
    workspace: bool = False,
) -> None:
    sites: list[str] = []
    pattern = re.compile(r"(?<![A-Za-z0-9-])" + re.escape(identifier) + r"(?![0-9-])")
    for package in site_packages(new):
        for source in markdown_sources(package):
            history = historical_lines(source)
            for line_number, line in enumerate(source.text.splitlines(), 1):
                if line_number in history or line.startswith(f"**{identifier}. "):
                    continue
                if pattern.search(line):
                    sites.append(f"  {site_path(package, source, workspace)}:{line_number}: {line.strip()[:160]}")
    if sites or not workspace:
        print(f"## {identifier} ({how})")
        for site in sites:
            print(site)


def relation_values(front: dict, key: str) -> list[str]:
    value = front.get(key)
    if isinstance(value, list):
        return [entry for entry in value if isinstance(entry, str)]
    return []


def _pair_opener_lines(source: SourceFile) -> list[int]:
    """Locate pair relations by their opener, not by a contained item's line."""

    return [
        source.text.count("\n", 0, match.start(1)) + 1
        for match in PAIR_OPENER.finditer(source.text)
    ]


def _semantic_relation_index(packages: list[Package]) -> dict[tuple[int, str], list]:
    """Resolve relation sites once, with each declaring file's aliases and scope."""

    result: dict[tuple[int, str], list] = {}
    for package in packages:
        declared = {selector.id for selector in package.dependencies}
        dependencies = [
            candidate
            for candidate in packages
            if candidate is not package and candidate.id in declared
        ]
        evidence = dependent_site_evidence(package, dependencies)
        sources = {source.path: source for source in package.files}
        for site in evidence.sites:
            if site.context not in {"includes", "implements", "impl"}:
                continue
            if site.context == "impl":
                source = sources[site.path]
                openers = [line for line in _pair_opener_lines(source) if line <= site.line]
                if openers:
                    site = replace(site, line=max(openers))
            result.setdefault((id(package), site.path), []).append(site)
    return result


def _relation_sites_match(
    sites: list,
    change: Change,
    context: str,
    line: int | None = None,
) -> bool:
    target = f"{change.package_id}:interface:{change.module_path}:{change.stem}"
    return any(
        site.target == target
        and site.context == context
        and (line is None or site.line == line)
        for site in sites
    )


def relation_matches(value: str, change: Change, inside: bool) -> bool:
    value = value.strip().strip("\"'")
    local = {change.stem or ""}
    if change.default:
        local.add("default")
    outside = (
        {change.module_name, f"{change.module_name}.default"}
        if change.default
        else {f"{change.module_name}.{change.stem}"}
    )
    if change.stem is not None and not change.default and change.module_path == "":
        outside.add(change.stem)
    return value in outside or (not inside and value in change.public_names) or (inside and value in local)


def front_relation_line(source: SourceFile, key: str) -> int:
    pattern = re.compile(rf"^\s*{re.escape(key)}\s*=", re.MULTILINE)
    match = pattern.search(source.text)
    if match is None:
        return 1
    return source.text.count("\n", 0, match.start()) + 1


def print_relation_sites(
    change: Change,
    new: Package | list[Package],
    workspace: bool = False,
    semantic_relations: dict[tuple[int, str], list] | None = None,
) -> None:
    if change.how == "new" or change.stem is None:
        return
    if semantic_relations is None:
        semantic_relations = _semantic_relation_index(site_packages(new))
    sites: list[str] = []
    for package in site_packages(new):
        for module in package.modules:
            for source in module.files:
                if not source.path.endswith(".md"):
                    continue
                if retired_impl_source(package, module, source, change, [change], workspace):
                    continue
                inside = inside_change(package, module, change)
                related = semantic_relations.get((id(package), source.path), [])
                for key in ("includes", "implements"):
                    values = relation_values(source.front, key)
                    if (
                        any(relation_matches(value, change, inside) for value in values)
                        or _relation_sites_match(related, change, key)
                    ):
                        line_number = front_relation_line(source, key)
                        line = source.text.splitlines()[line_number - 1].strip()[:160]
                        sites.append(f"  {site_path(package, source, workspace)}:{line_number}: {line}")
                for match in PAIR_OPENER.finditer(source.text):
                    line_number = source.text.count("\n", 0, match.start(1)) + 1
                    if (
                        relation_matches(match.group(1), change, inside)
                        or _relation_sites_match(related, change, "impl", line_number)
                    ):
                        sites.append(
                            f"  {site_path(package, source, workspace)}:{line_number}: {match.group(0).strip()[:160]}"
                        )
    owner = next((package for package in site_packages(new) if package.id == change.package_id), None)
    if change.default and owner is not None and not workspace:
        module = owner.module_map.get(change.module_path)
        if module and module.body:
            source = module.body
            explicitly_implements = any(
                resolved_interface(owner, module, value) == (change.module_path, change.stem)
                for value in relation_values(source.front, "implements")
            ) or _relation_sites_match(
                semantic_relations.get((id(owner), source.path), []),
                change,
                "implements",
            )
            if explicitly_implements:
                sites.append(
                    f"  {site_path(owner, source, workspace)}: the body of [{change.module_name}], implementing its default"
                )
    if sites:
        suffix = "" if change.default else f".{change.stem}"
        name = f"{change.module_name}{suffix}.{change.item}"
        print(f"## {change_heading(name, change, workspace)} (relations)")
        for site in dict.fromkeys(sites):
            print(site)


def resolve_include_interface(
    package: Package,
    module: Module,
    source: SourceFile,
    relation: str,
    members: list[Package],
) -> tuple[Package, tuple[str, str]] | None:
    """Resolve local, package-qualified, exposed, and package-alias includes."""

    relation = relation.strip().strip("\"'")
    packages = [package, *(member for member in members if member is not package)]
    aliases = source.front.get("aliases", {})
    if isinstance(aliases, dict):
        for alias, value in aliases.items():
            if not isinstance(alias, str) or not isinstance(value, str) or not relation.startswith(alias + "."):
                continue
            raw = value.split("#", 1)[0]
            targets = [
                member for member in packages
                if raw == member.id or raw.startswith(member.id + "@")
            ]
            if len(targets) == 1:
                relation = targets[0].name + relation[len(alias):]
            break
    exposed = [
        (member, identity)
        for member in packages
        for identity, paths in public_interface_spellings(member).items()
        if relation in paths
    ]
    if len(exposed) == 1:
        return exposed[0]
    for member in packages:
        prefix = member.name + "."
        if not relation.startswith(prefix):
            continue
        remainder = relation[len(prefix):]
        identity = resolved_interface(member, None, remainder)
        if identity is not None:
            return member, identity
    identity = resolved_interface(package, module, relation)
    return (package, identity) if identity is not None else None


def transitive_include_item_names(
    package: Package,
    module: Module,
    source: SourceFile,
    members: list[Package],
) -> set[str]:
    """Collect direct/pair and inherited item names once, terminating on cycles."""

    names: set[str] = set()
    visited: set[tuple[str, str, str]] = set()
    pending: list[tuple[Package, Module, SourceFile]] = [(package, module, source)]
    while pending:
        owner, current_module, current_source = pending.pop(0)
        identity = (owner.id, current_module.path, interface_stem(current_source))
        if identity in visited:
            continue
        visited.add(identity)
        names.update(item.name for item in current_source.items)
        for relation in relation_values(current_source.front, "includes"):
            resolved = resolve_include_interface(
                owner, current_module, current_source, relation, members
            )
            if resolved is None:
                continue
            target_package, (module_path, stem) = resolved
            target_module = target_package.module_map.get(module_path)
            target_source = interfaces(target_module).get(stem)
            if target_module is None or target_source is None:
                continue
            target_identity = (target_package.id, module_path, stem)
            if target_identity not in visited:
                pending.append((target_package, target_module, target_source))
    return names


def print_exposure_sites(
    change: ExposureChange,
    old: Package,
    targets: list[Package],
    old_members: list[Package],
) -> None:
    """Scan old public paths and every interface/item continuation."""

    if not change.old_paths:
        return
    old_module = old.module_map.get(change.module_path)
    old_source = interfaces(old_module).get(change.stem)
    wanted = set(change.old_paths)
    if old_source is not None and old_module is not None:
        item_names = transitive_include_item_names(old, old_module, old_source, old_members)
        wanted.update(
            f"{path}.{item_name}"
            for path in change.old_paths
            for item_name in item_names
        )
    sites: list[str] = []
    for package in targets:
        for source in markdown_sources(package):
            history = historical_lines(source)
            seen: set[int] = set()
            masked = _mask_literals(source.text)
            for match in re.finditer(
                r"\[([^\]\n]+(?:\n *[^\]\n]+)*)\](?!\()",
                masked,
            ):
                if normalized(match.group(1)) not in wanted:
                    continue
                line_number = masked.count("\n", 0, match.start()) + 1
                if line_number in history or line_number in seen:
                    continue
                seen.add(line_number)
                line = source.text.splitlines()[line_number - 1].strip()[:160]
                sites.append(f"  {site_path(package, source, True)}:{line_number}: {line}")
            if not source.path.endswith(".md"):
                continue
            module = next((module for module in package.modules if source in module.files), None)
            if module is None:
                continue
            for key in ("includes", "implements"):
                if any(value.strip().strip("\"'") in change.old_paths for value in relation_values(source.front, key)):
                    line_number = front_relation_line(source, key)
                    line = source.text.splitlines()[line_number - 1].strip()[:160]
                    sites.append(f"  {site_path(package, source, True)}:{line_number}: {line}")
            exposes = source.front.get("exposes", {})
            if isinstance(exposes, dict) and any(
                isinstance(value, str) and value.strip().strip("\"'") in change.old_paths
                for value in exposes.values()
            ):
                line_number = next(
                    (
                        number
                        for number, line in enumerate(source.text.splitlines(), 1)
                        if any(re.match(rf"^\s*{re.escape(alias)}\s*=", line) for alias in exposes)
                    ),
                    1,
                )
                line = source.text.splitlines()[line_number - 1].strip()[:160]
                sites.append(f"  {site_path(package, source, True)}:{line_number}: {line}")
            for match in PAIR_OPENER.finditer(source.text):
                if match.group(1).strip() not in change.old_paths:
                    continue
                line_number = source.text.count("\n", 0, match.start()) + 1
                sites.append(f"  {site_path(package, source, True)}:{line_number}: {match.group(0).strip()[:160]}")
    sites = list(dict.fromkeys(sites))
    if sites:
        old_paths = ", ".join(change.old_paths)
        new_paths = ", ".join(change.new_paths) or "none"
        print(f"## {old_paths} (exposure {change.how}; new: {new_paths})")
        for site in sites:
            print(site)


def _target_map_entries(package: Package):
    for module in package.modules:
        source = module.target_map
        if source is None or not isinstance(source.metadata, dict):
            continue
        mappings = source.metadata.get("mappings", [])
        if not isinstance(mappings, list):
            continue
        for entry in mappings:
            if not isinstance(entry, dict):
                continue
            sources = entry.get("sources", [])
            if not isinstance(sources, list):
                continue
            for raw in sources:
                if not isinstance(raw, str):
                    continue
                try:
                    locator = parse_structural_locator(package, raw)
                except ValueError:
                    continue
                yield source, entry, locator


@dataclass
class _TargetMapEntry:
    package: Package
    source: SourceFile
    entry: dict
    locator: StructuralLocator
    covered: frozenset[str]
    removed: bool = False
    limits: tuple[str, ...] = ()


@dataclass
class _Coverage:
    targets: frozenset[str]
    limits: tuple[tuple[str, str], ...] = ()


@dataclass
class _TargetMapView:
    entries: list[_TargetMapEntry]
    limits: tuple[str, ...] = ()


def _target_map_key(package: Package, entry: dict, locator: StructuralLocator) -> tuple[str, str, str, str]:
    return (package.id, locator.module_path, str(entry.get("id", "<missing>")), locator.raw)


def _locator_sources(package: Package, locator: StructuralLocator) -> list[SourceFile]:
    module = package.module_map.get(locator.module_path)
    if module is None:
        return []
    if locator.kind == "module":
        return [
            source
            for source in module.files
            if source.kind in {"header", "private header", "body"}
        ]
    if locator.kind == "body":
        return [module.body] if module.body is not None else []
    return [
        source
        for source in module.files
        if source.kind in {"header", "private header"}
        and interface_stem(source) == locator.interface_name
    ]


@dataclass
class _ReferenceClosure:
    sites: dict[tuple[str, str], list]
    target_files: dict[str, set[tuple[str, str]]]
    sources: dict[tuple[str, str], SourceFile]
    limits: dict[str, tuple[str, ...]]


def _reference_file_identities(package: Package) -> dict[str, set[tuple[str, str]]]:
    """Map identities to package-qualified files whose own references continue closure."""

    result: dict[str, set[tuple[str, str]]] = {}
    owner = package.id or package.name

    def add(identity: str, source: SourceFile) -> None:
        result.setdefault(identity, set()).add((owner, source.path))

    for module in package.modules:
        module_sources = [
            source
            for source in module.files
            if source.kind in {"header", "private header", "body"}
        ]
        for source in module_sources:
            add(f"{owner}:module:{module.path}", source)
        for source in module_sources:
            if source.kind in {"header", "private header"}:
                stem = interface_stem(source)
                add(f"{owner}:interface:{module.path}:{stem}", source)
                for item in source.items:
                    add(f"{owner}:item:{module.path}:{stem}:{item.name}", source)
            elif source.kind == "body":
                for item in source.items:
                    add(f"{owner}:body-item:{module.path}:{item.name}", source)
    return result


def _reference_closure(packages: list[Package]) -> _ReferenceClosure:
    """Build one iterative graph across every supplied dependency-local source tree."""

    graph = _ReferenceClosure({}, {}, {}, {})
    for package in packages:
        owner = package.id or package.name
        declared = {selector.id for selector in package.dependencies}
        dependencies = [
            candidate
            for candidate in packages
            if candidate is not package and candidate.id in declared
        ]
        evidence = dependent_site_evidence(package, dependencies)
        graph.limits[owner] = evidence.limits
        for site in evidence.sites:
            if site.context == "structural":
                # A structural designation is a dependent site, never an
                # ordinary reference edge through which target-map closure grows.
                continue
            graph.sites.setdefault((owner, site.path), []).append(site)
        for identity, sources in _reference_file_identities(package).items():
            graph.target_files.setdefault(identity, set()).update(sources)
        for module in package.modules:
            for source in module.files:
                if source.kind in {"header", "private header", "body"}:
                    graph.sources[(owner, source.path)] = source
    return graph


def _covered_targets(
    package: Package,
    locator: StructuralLocator,
    graph: _ReferenceClosure,
) -> _Coverage:
    """Follow edges iteratively and retain limits from every graph actually visited."""

    owner = package.id or package.name
    initial_sources = _locator_sources(package, locator)
    initial = {(owner, source.path) for source in initial_sources}
    pending = list(initial)
    seen: set[tuple[str, str]] = set()
    covered: set[str] = set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        source = graph.sources.get(key)
        if source is None:
            continue
        for site in graph.sites.get(key, []):
            if locator.item_name is not None and key in initial:
                item = next(
                    (
                        candidate
                        for candidate in source.items
                        if candidate.name == locator.item_name
                        and candidate.line <= site.line <= candidate.end_line
                    ),
                    None,
                )
                if item is None:
                    continue
            covered.add(site.target)
            pending.extend(graph.target_files.get(site.target, set()) - seen)
    return _Coverage(
        frozenset(covered),
        tuple(dict.fromkeys(
            (owner, limit)
            for owner in {key[0] for key in seen}
            for limit in graph.limits.get(owner, ())
        )),
    )


def _target_map_coverage(
    package: Package,
    graph: _ReferenceClosure,
) -> dict[tuple[str, str, str, str], _Coverage]:
    entries = list(_target_map_entries(package))
    return {
        _target_map_key(package, entry, locator): _covered_targets(package, locator, graph)
        for _source, entry, locator in entries
    }


def _format_coverage_limit(role: str, owner: str, limit: str) -> str:
    """Retain unique package identity; deduplicate only after this full form."""

    return f"{role} {owner}: {limit}"


def _make_target_map_view(
    old: Package | list[Package],
    new: Package | list[Package],
) -> _TargetMapView:
    """Join current and old closure, retaining old-only mappings for review."""

    current_packages = site_packages(new)
    old_packages = site_packages(old)
    if not any(
        True
        for package in [*current_packages, *old_packages]
        for _entry in _target_map_entries(package)
    ):
        return _TargetMapView([])
    current_graph = _reference_closure(current_packages)
    old_graph = _reference_closure(old_packages)
    current_coverage: dict[int, dict] = {}
    old_coverage: dict[int, dict] = {}
    for package in current_packages:
        current_coverage[id(package)] = _target_map_coverage(package, current_graph)
    for package in old_packages:
        old_coverage[id(package)] = _target_map_coverage(package, old_graph)

    current_keys = {
        _target_map_key(package, entry, locator)
        for package in current_packages
        for _source, entry, locator in _target_map_entries(package)
    }
    result: list[_TargetMapEntry] = []
    for package in current_packages:
        coverage = current_coverage[id(package)]
        for source, entry, locator in _target_map_entries(package):
            key = _target_map_key(package, entry, locator)
            current = coverage.get(key, _Coverage(frozenset()))
            covered = current.targets
            limits = [_format_coverage_limit("current", owner, limit) for owner, limit in current.limits]
            for old_package in old_packages:
                previous = old_coverage[id(old_package)].get(key, _Coverage(frozenset()))
                covered = covered | previous.targets
                limits.extend(_format_coverage_limit("old", owner, limit) for owner, limit in previous.limits)
            result.append(_TargetMapEntry(package, source, entry, locator, covered, limits=tuple(limits)))
    for package in old_packages:
        coverage = old_coverage[id(package)]
        for source, entry, locator in _target_map_entries(package):
            key = _target_map_key(package, entry, locator)
            if key in current_keys:
                continue
            previous = coverage.get(key, _Coverage(frozenset()))
            limits = tuple(_format_coverage_limit("old", owner, limit) for owner, limit in previous.limits)
            result.append(_TargetMapEntry(package, source, entry, locator, previous.targets, True, limits))
    limits = tuple(dict.fromkeys(limit for entry in result for limit in entry.limits))
    return _TargetMapView(result, limits)


def _change_target_identities(change: Change | UnitChange) -> frozenset[str]:
    owner = change.package_id
    if isinstance(change, Change):
        if change.stem is None:
            return frozenset({
                f"{owner}:body-item:{change.module_path}:{change.item}",
                f"{owner}:module:{change.module_path}",
            })
        return frozenset({
            f"{owner}:item:{change.module_path}:{change.stem}:{change.item}",
            f"{owner}:interface:{change.module_path}:{change.stem}",
            f"{owner}:module:{change.module_path}",
        })
    if change.kind == "module":
        return frozenset({f"{owner}:module:{change.module_path}"})
    if change.kind == "interface":
        return frozenset({f"{owner}:interface:{change.module_path}:{change.stem}"})
    return frozenset()


def _locator_covers_item(locator: StructuralLocator, change: Change) -> bool:
    if locator.module_path != change.module_path:
        return False
    if locator.kind == "module":
        return True
    if change.stem is None:
        return locator.kind == "body" and locator.item_name in {None, change.item}
    return (
        locator.kind == "interface"
        and locator.interface_name == change.stem
        and locator.item_name in {None, change.item}
    )


def _locator_covers_unit(locator: StructuralLocator, change: UnitChange) -> bool:
    if locator.module_path != change.module_path:
        return False
    if change.kind == "module" or locator.kind == "module":
        return True
    return locator.kind == change.kind and (
        change.kind != "interface" or locator.interface_name == change.stem
    )


def print_target_map_sites(
    change: Change | UnitChange,
    view: _TargetMapView,
    workspace: bool = False,
) -> None:
    """List current or removed mappings whose direct/reference closure contains a change."""

    if change.how == "new":
        return
    identities = _change_target_identities(change)
    sites: list[str] = []
    for mapped in view.entries:
        direct = (
            _locator_covers_item(mapped.locator, change)
            if isinstance(change, Change)
            else _locator_covers_unit(mapped.locator, change)
        )
        if not direct and not identities & mapped.covered:
            continue
        identifier = mapped.entry.get("id", "<missing>")
        removed = " [removed old mapping]" if mapped.removed else ""
        sites.append(f"  {site_path(mapped.package, mapped.source, workspace)}: mapping {identifier}: {mapped.locator.raw}{removed}")
    if not sites:
        return
    if isinstance(change, Change):
        if change.stem:
            suffix = "" if change.default else f".{change.stem}"
            name = f"{change.module_name}{suffix}.{change.item}"
        else:
            name = f"{change.module_name} body: {change.item}"
    else:
        name = change.name
    print(f"## {change_heading(name, change, workspace)} (target maps)")
    for site in dict.fromkeys(sites):
        print(site)


def print_target_map_limits(view: _TargetMapView) -> None:
    """Never present unavailable old/new reference closure as complete silence."""

    if view.entries and view.limits:
        print("## Target-map closure limits")
        for limit in view.limits:
            print(f"  {limit}")


def report_changes(
    old: Package,
    new: Package,
    targets: Package | list[Package],
    workspace: bool = False,
    old_pool: list[Package] | None = None,
    semantic_relations: dict[tuple[int, str], list] | None = None,
) -> None:
    changes = item_changes(old, new)
    units = unit_changes(old, new, changes)
    target_maps = _make_target_map_view(old_pool or old, targets) if changes or units else _TargetMapView([])
    if semantic_relations is None:
        semantic_relations = _semantic_relation_index(site_packages(targets))
    for change in changes:
        print_reference_sites(change, targets, workspace)
    for change in units:
        print_unit_reference_sites(change, targets, workspace, changes)
    for identifier, how in decision_changes(old, new):
        print_decision_sites(identifier, how, targets, workspace)
    for change in changes:
        print_relation_sites(change, targets, workspace, semantic_relations)
    for change in units:
        print_unit_relation_sites(change, targets, workspace, changes)
    for change in [*changes, *units]:
        print_target_map_sites(change, target_maps, workspace)
    print_target_map_limits(target_maps)


def empty_member(package_id: str, root: Path) -> Package:
    return Package(
        root=root,
        name=package_id.rsplit("/", 1)[-1],
        id=package_id,
        manifest={"id": package_id},
        membership={"modules": {}},
    )


def report_workspace(old: Package, new: Package) -> list[str]:
    """Report only actual dependent sites across all current members and root decisions."""

    errors: list[str] = []
    old_identifiers = [member.id for member in old.workspace_members]
    new_identifiers = [member.id for member in new.workspace_members]
    duplicate_errors = [
        f"{label}: duplicate member package ID {identifier}"
        for label, identifiers in (("OLD_WORKSPACE", old_identifiers), ("NEW_WORKSPACE", new_identifiers))
        for identifier in sorted({item for item in identifiers if identifiers.count(item) > 1})
    ]
    if duplicate_errors:
        return duplicate_errors
    old_members = {member.id: member for member in old.workspace_members}
    new_members = {member.id: member for member in new.workspace_members}
    for role, members in (("OLD_WORKSPACE", old_members), ("NEW_WORKSPACE", new_members)):
        for member in members.values():
            for selector in member.dependencies:
                if selector.id not in members:
                    errors.append(
                        f"{role}: {member.id}: missing declared dependency surface {selector.id}"
                    )
    if errors:
        return errors
    targets = [new, *new.workspace_members]
    old_pool = [old, *old.workspace_members]
    semantic_relations = _semantic_relation_index(targets)
    report_changes(old, new, targets, workspace=True, old_pool=old_pool, semantic_relations=semantic_relations)
    for change in exposure_changes(old, new):
        print_exposure_sites(change, old, targets, old.workspace_members)
    for package_id in sorted(set(old_members) | set(new_members)):
        old_member = old_members.get(package_id) or empty_member(package_id, old.root)
        new_member = new_members.get(package_id) or empty_member(package_id, new.root)
        report_changes(old_member, new_member, targets, workspace=True, old_pool=old_pool, semantic_relations=semantic_relations)
        for change in exposure_changes(old_member, new_member):
            print_exposure_sites(change, old_member, targets, old.workspace_members)
    return []


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(
        description="List textual sites resting on changes between two package copies."
    )
    result.add_argument(
        "--workspace",
        nargs=2,
        metavar=("OLD_WORKSPACE", "NEW_WORKSPACE"),
        help="compare workspace members by package ID and scan every current dependent",
    )
    result.add_argument("old", metavar="OLD_DIR", nargs="?", help="old same-0.8.0 package copy")
    result.add_argument("new", metavar="NEW_DIR", nargs="?", help="current 0.8.0 package copy")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if bool(args.workspace) == bool(args.old or args.new):
        parser().error("name OLD_DIR NEW_DIR or --workspace OLD_WORKSPACE NEW_WORKSPACE")
    old_path, new_path = args.workspace if args.workspace else (args.old, args.new)
    if not Path(old_path).is_dir() or not Path(new_path).is_dir():
        parser().error("old and new inputs must be package/workspace directories")
    try:
        old = load_package(old_path, baseline=True)
        new = load_package(new_path)
    except (OSError, ValueError) as error:
        print(f"ref_sites.py: {error}", file=sys.stderr)
        return 2
    untrusted = False
    for label, package in (("OLD_DIR", old), ("NEW_DIR", new)):
        checked = [package, *package.workspace_members] if args.workspace else [package]
        for candidate in checked:
            for finding in candidate.findings:
                print(f"{label}: {finding}", file=sys.stderr)
                untrusted = True
    if untrusted:
        return 2
    if args.workspace:
        errors = report_workspace(old, new)
        if errors:
            for error in errors:
                print(f"ref_sites.py: {error}", file=sys.stderr)
            return 2
        return 0
    report_changes(old, new, new)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
