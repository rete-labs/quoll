from __future__ import annotations

from pathlib import Path
import re
import shutil
import sys
import tempfile
import textwrap
import tomllib
import unittest


TEST_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TEST_DIR.parent / "scripts"))

from quollcheck import (  # noqa: E402
    Finding,
    Package,
    _opener,
    _parse_view,
    _SemanticChecker,
    _view_blocks,
    check_package,
    decision_lifetime_findings,
    dependent_site_evidence,
    load_package,
    prose_findings,
    public_reading,
    semantic_findings,
)


PID = "pkg:quoll/example.com/demo"


def module_mapping(modules) -> str:
    return "[modules]\n" + "".join(
        f"\"{module.replace('/', '.')}\" = \"{module}\"\n" for module in modules
    )


def define_unmarked_structure(text: str) -> str:
    """Mark an ordinary consumer header's unmarked Structure items `defines:`.

    An unmarked item is implementation-required in every view, so a fixture header
    whose Structure items are self-contained declarations says so.
    """

    lines = text.splitlines(keepends=True)
    edits = []
    for view, start, end in _view_blocks(lines):
        if view != "Structure":
            continue
        parsed = _parse_view(lines, start, end)
        runs = []
        run = []
        for item in parsed:
            if item.direction is None and item.impl is None:
                run.append(item)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
        candidates = [
            len(lines[index]) - len(lines[index].lstrip(" "))
            for index in range(start, end)
            if lines[index].strip() and not lines[index].lstrip(" ").startswith("\t")
        ]
        if not candidates:
            continue
        base = min(candidates)
        for items in runs:
            first = items[0].line - 1
            stop = end
            for index in range(first + 1, end):
                raw = lines[index]
                indent = len(raw) - len(raw.lstrip(" "))
                if indent == base and raw.strip() and _opener(raw.strip()) is not None:
                    stop = index
                    break
            edits.append((first, stop, base))
    for first, stop, base in reversed(edits):
        newline = "\r\n" if lines[first].endswith("\r\n") else "\n"
        for index in range(first, stop):
            if lines[index].strip():
                lines[index] = "  " + lines[index]
        lines.insert(first, " " * base + "defines:" + newline)
    return "".join(lines)


def front_matter(text: str) -> dict:
    """Parse a fixture's front matter; absent or malformed matter has no keys."""

    lines = text.splitlines()
    if not lines or lines[0].strip() != "+++":
        return {}
    try:
        closing = lines.index("+++", 1)
    except ValueError:
        return {}
    try:
        return tomllib.loads("\n".join(lines[1:closing]))
    except tomllib.TOMLDecodeError:
        return {}


def own_interface_name(relative: str, package_name: str = "demo") -> str:
    """Return the name by which a header's own interface answers in `implements`."""

    name = relative.rsplit("/", 1)[-1]
    stem = name.removesuffix(".private.h.md").removesuffix(".h.md")
    module = relative.rsplit("/", 1)[0] if "/" in relative else ""
    module_name = module.rsplit("/", 1)[-1] if module else package_name
    if name.endswith(".h.md") and not name.endswith(".private.h.md") and stem == module_name:
        return "default"
    return stem


def declares_self(front: dict, own_name: str) -> bool:
    """Tell whether a header declares self implementation, in either notation."""

    if front.get("implementation") == "self":
        return True
    implements = front.get("implements")
    return isinstance(implements, list) and own_name in implements


def add_explicit_pairs(text: str, relation: str, *names: str) -> str:
    """Insert explicit supplied pairs into a fixture's first standard view."""

    text = textwrap.dedent(text)
    lines = text.splitlines(keepends=True)
    block = next(
        ((start, end) for view, start, end in _view_blocks(lines) if view in {"Structure", "Flow", "Rules"}),
        None,
    )
    if block is None:
        return text + "## Structure\n```\n  implements [" + relation + "]:\n" + "".join(f"    {name}    supplied account\n" for name in names) + "```\n"
    start, end = block
    candidates = [
        len(lines[index]) - len(lines[index].lstrip(" "))
        for index in range(start, end)
        if lines[index].strip() and not lines[index].lstrip(" ").startswith("\t")
    ]
    base = min(candidates) if candidates else 2
    addition = [" " * base + f"implements [{relation}]:\n"]
    addition.extend(" " * (base + 2) + f"{name}    supplied account\n" for name in names)
    lines[end:end] = addition
    return "".join(lines)


def add_pair_inventory(text: str, pairs: dict[str, tuple[str, ...]]) -> str:
    for relation, names in pairs.items():
        text = add_explicit_pairs(text, relation, *names)
    return text


class PackageFixtures:
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.extra_temporaries: list[tempfile.TemporaryDirectory] = []

    def tearDown(self) -> None:
        self.temporary.cleanup()
        for temporary in self.extra_temporaries:
            temporary.cleanup()

    def write(self, relative: str, text: str, root: Path | None = None) -> None:
        path = (root or self.root) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def make(
        self,
        files: dict[str, str] | None = None,
        *,
        dependencies: list[str] | None = None,
        modules: tuple[str, ...] = ("mod",),
        defaults: bool = True,
        root: Path | None = None,
        pid: str = PID,
        edition: str = "0.8.0",
    ) -> Package:
        root = root or self.root
        dependency_text = ", ".join(f'"{dependency}"' for dependency in (dependencies or []))
        self.write(
            "package.quoll.toml",
            f'id = "{pid}"\nedition = "{edition}"\ndescription = "Demo."\ndependencies = [{dependency_text}]\n',
            root,
        )
        self.write("modules.quoll.toml", module_mapping(modules), root)
        self.write("package.lock.quoll.toml", "dependencies = []\n", root)
        name = pid.rsplit("/", 1)[-1]
        supplied = {
            relative: textwrap.dedent(text)
            for relative, text in (files or {}).items()
        }
        generated = {
            f"{name}.h.md",
            *(f"{module}/{module.rsplit('/', 1)[-1]}.h.md" for module in modules),
        } if defaults else set()
        body_defaults = {
            relative: relative.removesuffix(".body.md") + ".h.md"
            for relative in supplied
            if relative.endswith(".body.md")
            and relative.removesuffix(".body.md") + ".h.md" in generated | supplied.keys()
        }
        implemented_headers = set(body_defaults.values())
        for body, body_text in supplied.items():
            if not body.endswith(".body.md"):
                continue
            match = re.search(r"(?m)^implements\s*=\s*(\[[^\]]*\])", body_text)
            if match is None:
                continue
            module_path = body.rsplit("/", 1)[0] if "/" in body else ""
            default_header = body.removesuffix(".body.md") + ".h.md"
            for reference in re.findall(r"[\"']([^\"']+)[\"']", match.group(1)):
                header = None
                if reference == "default":
                    header = default_header
                elif "." not in reference:
                    header = f"{module_path}/{reference}.h.md" if module_path else f"{reference}.h.md"
                elif module_path and reference.startswith(module_path + "."):
                    suffix = reference[len(module_path) + 1 :]
                    header = default_header if suffix == "default" else f"{module_path}/{suffix}.h.md"
                if header in generated | supplied.keys():
                    implemented_headers.add(header)

        def with_kind(text: str) -> str:
            if re.search(r"(?m)^kind\s*=", text) is not None:
                return text
            if text.startswith("+++\n"):
                return text.replace("+++\n", '+++\nkind = "consumer"\n', 1)
            return '+++\nkind = "consumer"\n+++\n' + text

        def header_text(relative: str, text: str) -> str:
            text = with_kind(text)
            front = front_matter(text)
            if front.get("kind") == "provider" or declares_self(front, own_interface_name(relative, name)):
                return text
            if relative in implemented_headers:
                # An owning body supplies its interface's unmarked items.
                return text
            return define_unmarked_structure(text)

        def standalone_header(relative: str, text: str) -> str:
            text = header_text(relative, text)
            if 'kind = "provider"' in text or "kind = 'provider'" in text or "## Flow" in text:
                return text
            return text.replace("+++\n", "+++\n\n", 1)

        def explicit_default(text: str) -> str:
            implements_line = next((line for line in text.splitlines() if line.startswith("implements")), "")
            if '"default"' in implements_line or "'default'" in implements_line:
                return text
            if "implements = [" in text:
                return text.replace("implements = [", 'implements = ["default", ', 1)
            if text.startswith("+++\n"):
                return text.replace("+++\n", '+++\nimplements = ["default"]\n', 1)
            return '+++\nimplements = ["default"]\n+++\n' + text

        if defaults:
            root_header = f"{name}.h.md"
            self.write(root_header, standalone_header(root_header, "Root.\n") if root_header not in implemented_headers else header_text(root_header, "Root.\n"), root)
            for module in modules:
                leaf = module.rsplit("/", 1)[-1]
                header = f"{module}/{leaf}.h.md"
                self.write(header, standalone_header(header, "Module.\n") if header not in implemented_headers else header_text(header, "Module.\n"), root)
        for relative, text in supplied.items():
            if relative.endswith(".h.md"):
                if relative not in implemented_headers:
                    text = standalone_header(relative, text)
                else:
                    text = header_text(relative, text)
            if relative in body_defaults:
                default_text = supplied.get(body_defaults[relative], "")
                if 'kind = "provider"' not in default_text and "kind = 'provider'" not in default_text:
                    text = explicit_default(text)
            self.write(relative, text, root)
        return load_package(root)

    def dependency(self, name: str, files: dict[str, str] | None = None) -> Package:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        root = Path(temporary.name)
        pid = f"pkg:quoll/example.com/{name}"
        dependency_files = {
            f"{name}.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    public\n```\n',
            **(files or {}),
        }
        return self.make(dependency_files, modules=(), root=root, pid=pid)

    def findings(self, package: Package, *dependencies: Package) -> list[Finding]:
        return semantic_findings(package, dependencies)

    def assert_rule(self, findings: list[Finding], rule: str, count: int | None = None) -> None:
        matching = [finding for finding in findings if finding.rule == rule]
        self.assertTrue(matching, f"missing {rule}; got {[str(finding) for finding in findings]}")
        if count is not None:
            self.assertEqual(count, len(matching), [str(finding) for finding in findings])

    def target_sites(self, package: Package, *dependencies: Package):
        evidence = dependent_site_evidence(package, dependencies)
        targets: dict[str, set[str]] = {}
        for site in evidence.sites:
            targets.setdefault(site.reference, set()).add(site.target)
        return evidence, targets

    def assert_same_site_targets(
        self,
        package: Package,
        collapsed: str,
        explicit: str,
        *dependencies: Package,
    ) -> set[str]:
        evidence, targets = self.target_sites(package, *dependencies)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertIn(collapsed, targets)
        self.assertIn(explicit, targets)
        self.assertTrue(targets[collapsed])
        self.assertEqual(targets[explicit], targets[collapsed])
        return targets[collapsed]


class ResolutionCase(PackageFixtures, unittest.TestCase):
    def test_valid_local_included_body_decision_and_restored_text(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                includes = ["api"]
                +++
                ## Structure
                ```
                  first    [run]
                ```
                """,
            "mod/api.h.md": """\
                ## Structure
                ```
                  run    nothing
                ```
                """,
            "mod/mod.body.md": add_explicit_pairs("""\
                ## Flow
                ```
                  implements [default]:
                    run    [first]
                ```
                """, "default", "first"),
            "mod/mod.decisions.md": """\
                **D-1. Old**
                *Stated by* [missing]
                *Because* D-999 is retired with this entry.
                *Superseded by* [D-2]

                **D-2. Restored**
                *Stated by* [run]
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_unlisted_module_reference_does_not_evade_semantic_checking(self) -> None:
        package = self.make(
            {"orphan/orphan.h.md": "A [missing].\n"},
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assertEqual("orphan/orphan.h.md", next(finding.path for finding in findings if finding.rule == "semantic.resolved"))

    def test_bare_decision_ids_resolve_with_file_mnemonic_and_boundaries(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  thing    meaning\n```\n",
            "mod/mod.decisions.md": """\
                **D-1. First**
                *Stated by* [thing]
                *Because* D-2 and [D-2] land, while `D-999`, X-999, and the opening D-1 do not add sites.

                **D-2. Second**
                *Stated by* [thing]
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_missing_bare_decision_id_is_resolved_like_a_bracketed_one(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  thing    meaning\n```\n",
            "mod/mod.decisions.md": """\
                **D-1. Missing target**
                *Stated by* [thing]
                *Formerly* D-998
                *Because* D-999 does not exist.
                """,
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assertEqual("D-999", next(finding.subject for finding in findings if finding.rule == "semantic.resolved"))

    def test_formerly_id_is_not_a_bare_decision_reference(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  thing    meaning\n```\n",
            "mod/mod.decisions.md": """\
                **D-2. Moved decision**
                *Stated by* [thing]
                *Formerly* D-1
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_unresolved_reference(self) -> None:
        package = self.make({"mod/mod.h.md": "A [missing].\n"})
        self.assert_rule(self.findings(package), "semantic.resolved", 1)

    def test_private_interface_of_sibling_is_out_of_sight(self) -> None:
        package = self.make(
            {
                "a/secret.private.h.md": "Secret.\n",
                "b/b.h.md": "A [a.secret].\n",
            },
            modules=("a", "b"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.sight", 1)
        self.assertNotIn("semantic.resolved", {finding.rule for finding in findings})

    def test_interface_cannot_reference_body_item(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                ## Structure
                ```
                  visible    [hidden]
                ```
                """,
            "mod/mod.body.md": """\
                ## Flow
                ```
                  hidden    implementation
                ```
                """,
        })
        self.assert_rule(self.findings(package), "semantic.independent", 1)

    def test_named_interface_cannot_collide_with_sibling_module(self) -> None:
        package = self.make(
            {
                "api.h.md": "## Structure\n```\n  facade    public\n```\n",
                "api/api.h.md": "## Structure\n```\n  internal    private implementation face\n```\n",
            },
            modules=("api",),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.unique-names", 1)
        self.assertEqual("api.h.md", findings[0].path)

    def test_ambiguous_default_dependency_leaf(self) -> None:
        package = self.make(
            {"mod/mod.h.md": "A [shared].\n"},
            dependencies=[
                "pkg:quoll/example.com/one/shared@v1.0.0",
                "pkg:quoll/example.com/two/shared@v2.0.0",
            ],
        )
        self.assert_rule(self.findings(package), "semantic.ambiguous", 1)

    def test_supplied_but_undeclared_dependency_is_hidden(self) -> None:
        dependency = self.dependency("external")
        package = self.make({"mod/mod.h.md": "An [external.default.open].\n"})
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.dependency", 1)
        self.assertNotIn("semantic.resolved", {finding.rule for finding in findings})

    def test_same_leaf_different_package_id_cannot_supply_dependency(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        wrong = self.make(
            {"demo.h.md": "## Structure\n```\n  open    public\n```\n"},
            modules=(),
            root=Path(temporary.name),
            pid="pkg:quoll/other.example/demo",
        )
        package = self.make(
            {"mod/mod.h.md": "A [demo.open].\n"},
            dependencies=["pkg:quoll/example.com/demo@v1.0.0"],
        )
        findings = self.findings(package, wrong)
        self.assert_rule(findings, "semantic.dependency", 1)
        self.assertNotIn("semantic.resolved", {finding.rule for finding in findings})

    def test_unavailable_dependency_does_not_invent_missing_items(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    extbase = "pkg:quoll/example.com/external@v1.0.0"
                    +++
                    References [external.absent] and [extbase.absent].
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])


class InterfaceItemScopeCase(PackageFixtures, unittest.TestCase):
    def test_interface_pool_is_current_direct_and_included_items_only(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                ## Structure
                ```
                  default_item    [named_only]
                ```
                """,
            "mod/api.h.md": """\
                +++
                includes = ["base"]
                [aliases]
                unrelated_alias = "default.default_item"
                +++
                ## Structure
                ```
                  local         [local] [included] [transitive] [default_item] [other_item] [secret_item] [default.default_item] [other.other_item] [secret.secret_item] [unrelated_alias]
                  named_only    current
                ```
                """,
            "mod/base.h.md": '+++\nincludes = ["deep"]\n+++\n## Structure\n```\n  included    base\n```\n',
            "mod/deep.h.md": "## Structure\n```\n  transitive    deep\n```\n",
            "mod/other.h.md": "## Structure\n```\n  other_item        other\n  unrelated_alias   unrelated\n```\n",
            "mod/secret.private.h.md": "## Structure\n```\n  secret_item    private\n```\n",
        })
        findings = self.findings(package)
        self.assertEqual(
            [
                ("mod/api.h.md", "default_item"),
                ("mod/api.h.md", "other_item"),
                ("mod/api.h.md", "secret_item"),
                ("mod/mod.h.md", "named_only"),
            ],
            sorted(
                (finding.path, finding.subject)
                for finding in findings
                if finding.rule == "semantic.resolved"
            ),
            [str(finding) for finding in findings],
        )
        self.assertNotIn("semantic.ambiguous", {finding.rule for finding in findings})
        self.assertNotIn("semantic.alias-unique", {finding.rule for finding in findings})
        evidence, targets = self.target_sites(package)
        self.assertFalse(evidence.complete)
        expected = {
            "local": {f"{PID}:item:mod:api:local"},
            "included": {f"{PID}:item:mod:base:included"},
            "transitive": {f"{PID}:item:mod:deep:transitive"},
            "default.default_item": {f"{PID}:item:mod:mod:default_item"},
            "other.other_item": {f"{PID}:item:mod:other:other_item"},
            "secret.secret_item": {f"{PID}:item:mod:secret:secret_item"},
            "unrelated_alias": {f"{PID}:item:mod:mod:default_item"},
        }
        for reference, identity in expected.items():
            with self.subTest(reference=reference):
                self.assertEqual(identity, targets[reference])
        for reference in ("default_item", "other_item", "secret_item", "named_only"):
            self.assertNotIn(reference, targets)

    def test_same_name_in_an_unrelated_interface_does_not_make_current_item_ambiguous(self) -> None:
        package = self.make({
            "mod/api.h.md": "## Structure\n```\n  shared    [shared]\n```\n",
            "mod/other.h.md": "## Structure\n```\n  shared    other\n```\n",
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence, targets = self.target_sites(package)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual({f"{PID}:item:mod:api:shared"}, targets["shared"])

    def test_body_pair_scope_belongs_to_the_containing_item(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  default_item      default\n  default_pair      default pair\n  default_for_one   default for one\n```\n",
            "mod/one.h.md": """\
                +++
                includes = ["one_base"]
                +++
                ## Structure
                ```
                  one_pair          pair
                  one_item          one
                  one_only          one only
                  one_for_default   one for default
                  one_for_two       one for two
                ```
                """,
            "mod/one_base.h.md": '+++\nincludes = ["one_deep"]\n+++\n## Structure\n```\n  included_one    included\n```\n',
            "mod/one_deep.h.md": "## Structure\n```\n  deep_one    deep\n```\n",
            "mod/two.h.md": "## Structure\n```\n  two_pair      pair\n  two_item      two\n  two_for_one   two for one\n  one_item      unrelated duplicate\n```\n",
            "mod/mod.body.md": """\
                +++
                implements = ["one", "two"]
                +++
                ## Flow
                ```
                  body_only    [body_only] [default_item] [one_only] [two_item] [default.default_item] [one.one_only] [two.two_item]
                  implements [default]:
                    default_pair    [default_item] [one_for_default]
                  implements [one]:
                    one_pair    [one_item] [included_one] [deep_one] [two_for_one] [default_for_one] [body_only] [one.one_item] [two.two_item]
                  implements [two]:
                    two_pair    [two_item] [one_for_two] [body_only]
                ```
                """,
        })
        findings = self.findings(package)
        self.assertEqual(
            {
                "default_for_one",
                "default_item",
                "one_for_default",
                "one_for_two",
                "one_only",
                "two_for_one",
                "two_item",
            },
            {
                finding.subject
                for finding in findings
                if finding.rule == "semantic.resolved"
            },
            [str(finding) for finding in findings],
        )
        self.assertEqual(7, sum(finding.rule == "semantic.resolved" for finding in findings))
        self.assertNotIn("semantic.ambiguous", {finding.rule for finding in findings})
        _evidence, targets = self.target_sites(package)
        expected = {
            "body_only": {f"{PID}:body-item:mod:body_only"},
            "default_item": {f"{PID}:item:mod:mod:default_item"},
            "one_item": {f"{PID}:item:mod:one:one_item"},
            "included_one": {f"{PID}:item:mod:one_base:included_one"},
            "deep_one": {f"{PID}:item:mod:one_deep:deep_one"},
            "two_item": {f"{PID}:item:mod:two:two_item"},
            "default.default_item": {f"{PID}:item:mod:mod:default_item"},
            "one.one_only": {f"{PID}:item:mod:one:one_only"},
            "one.one_item": {f"{PID}:item:mod:one:one_item"},
            "two.two_item": {f"{PID}:item:mod:two:two_item"},
        }
        for reference, identity in expected.items():
            with self.subTest(reference=reference):
                self.assertEqual(identity, targets[reference])

    def test_public_consumer_pair_does_not_gain_provider_items(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                includes = ["own_base"]
                implements = ["api"]
                +++
                ## Structure
                ```
                  local    own
                  implements [api]:
                    mapping    [local] [own_included] [provided_only] [included_provider] [api.provided_only] [api.included_provider]
                ```
                """,
            "mod/own_base.h.md": "## Structure\n```\n  own_included    own included\n```\n",
            "mod/api.h.md": '+++\nkind = "provider"\nincludes = ["provider_base"]\n+++\n## Structure\n```\n  mapping         pair\n  open:\n    provided_only   provider\n```\n',
            "mod/provider_base.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  open:\n    included_provider    included\n```\n',
        })
        findings = self.findings(package)
        self.assertEqual(
            ["included_provider", "provided_only"],
            sorted(
                finding.subject
                for finding in findings
                if finding.rule == "semantic.resolved"
            ),
            [str(finding) for finding in findings],
        )
        self.assertEqual(2, len(findings), [str(finding) for finding in findings])
        _evidence, targets = self.target_sites(package)
        self.assertEqual({f"{PID}:item:mod:mod:local"}, targets["local"])
        self.assertEqual({f"{PID}:item:mod:own_base:own_included"}, targets["own_included"])
        self.assertEqual({f"{PID}:item:mod:api:provided_only"}, targets["api.provided_only"])
        self.assertEqual(
            {f"{PID}:item:mod:provider_base:included_provider"},
            targets["api.included_provider"],
        )
        self.assertNotIn("provided_only", targets)
        self.assertNotIn("included_provider", targets)

    def test_module_decision_pool_is_body_default_and_decision_ids(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nincludes = ["base"]\n+++\n## Structure\n```\n  default_item    default\n  paired_item     default pair\n```\n',
            "mod/base.h.md": "## Structure\n```\n  included_item    included\n```\n",
            "mod/api.h.md": "## Structure\n```\n  named_item        named\n  unrelated_item    unrelated\n```\n",
            "mod/mod.body.md": "## Flow\n```\n  body_only    body\n  implements [default]:\n    paired_item    body pair\n```\n",
            "mod/mod.decisions.md": """\
                +++
                [aliases]
                unrelated_item = "default.default_item"
                +++
                **D-1. Scoped decision**
                *Stated by* [default_item], [included_item], [body_only], [paired_item], [api.named_item], and [default.default_item]
                *Because* [named_item] is outside the bare pool, [unrelated_item] is an alias, and D-2 plus [D-2] name the other decision.

                **D-2. Other**
                *Stated by* [default_item]
                """,
        })
        findings = self.findings(package)
        self.assertEqual(
            [("mod/mod.decisions.md", "named_item")],
            [
                (finding.path, finding.subject)
                for finding in findings
                if finding.rule == "semantic.resolved"
            ],
            [str(finding) for finding in findings],
        )
        self.assertNotIn("semantic.alias-unique", {finding.rule for finding in findings})
        evidence, targets = self.target_sites(package)
        expected = {
            "default_item": {f"{PID}:item:mod:mod:default_item"},
            "included_item": {f"{PID}:item:mod:base:included_item"},
            "body_only": {f"{PID}:body-item:mod:body_only"},
            "paired_item": {
                f"{PID}:body-item:mod:paired_item",
                f"{PID}:item:mod:mod:paired_item",
            },
            "api.named_item": {f"{PID}:item:mod:api:named_item"},
            "default.default_item": {f"{PID}:item:mod:mod:default_item"},
            "unrelated_item": {f"{PID}:item:mod:mod:default_item"},
            "D-2": {f"{PID}:decision:mod:D-2"},
        }
        for reference, identity in expected.items():
            with self.subTest(reference=reference):
                self.assertEqual(identity, targets[reference])
        self.assertEqual(
            expected["paired_item"],
            {
                site.target
                for site in evidence.sites
                if site.path == "mod/mod.decisions.md" and site.reference == "paired_item"
            },
        )
        self.assertNotIn("named_item", targets)

    def test_body_aliases_use_file_scope_but_collide_with_every_pair_pool(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  open:\n    default_item    default\n```\n",
            "mod/one.h.md": "## Structure\n```\n  pair_one    pair\n  one_item    one\n```\n",
            "mod/two.h.md": "## Structure\n```\n  pair_two    pair\n  two_item    two\n```\n",
            "mod/unused.h.md": "## Structure\n```\n  unrelated    unrelated\n```\n",
            "mod/mod.body.md": add_pair_inventory("""\
                +++
                implements = ["one", "two"]
                [aliases]
                escaped = "one_item"
                two_item = "default.default_item"
                unrelated = "default.default_item"
                [use]
                "default" = ["default_item"]
                +++
                ## Flow
                ```
                  implements [one]:
                    pair_one    [two_item] [unrelated] [default_item]
                  implements [two]:
                    pair_two    implementation
                ```
                """, {
                "one": ("one_item",),
                "two": ("two_item",),
            }),
        })
        findings = self.findings(package)
        self.assertEqual(
            {
                ("semantic.alias-target", "escaped"),
                ("semantic.alias-unique", "two_item"),
            },
            {(finding.rule, finding.subject) for finding in findings},
            [str(finding) for finding in findings],
        )
        _evidence, targets = self.target_sites(package)
        for reference in ("two_item", "unrelated", "default_item"):
            with self.subTest(reference=reference):
                self.assertEqual({f"{PID}:item:mod:mod:default_item"}, targets[reference])

    def test_qualified_ancestor_private_item_retains_sight_and_identity(self) -> None:
        package = self.make(
            {
                "parent/secret.private.h.md": "## Structure\n```\n  hidden    private\n```\n",
                "parent/child/child.h.md": "Qualified [parent.secret.hidden].\n",
            },
            modules=("parent", "parent/child"),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence, targets = self.target_sites(package)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual(
            {f"{PID}:item:parent:secret:hidden"},
            targets["parent.secret.hidden"],
        )


class DefaultPathPreferenceCase(PackageFixtures, unittest.TestCase):
    def test_default_item_review_prefers_module_named_path_and_preserves_identity(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  item    default meaning\n```\n",
            "mod/api.h.md": "Nonpreferred [default.item]; preferred [mod.item].\n",
        })
        findings = self.findings(package)
        reviews = [finding for finding in findings if finding.rule == "semantic.default-item-path"]
        self.assertEqual(1, len(reviews), [str(finding) for finding in findings])
        review = reviews[0]
        self.assertEqual("review", review.severity)
        self.assertEqual("mod/api.h.md", review.path)
        self.assertEqual("default.item", review.subject)
        self.assertEqual(
            "prefer module-named collapsed path [mod.item]; both forms resolve to the same target",
            review.detail,
        )
        self.assertEqual([], [finding for finding in findings if finding.severity == "error"])
        targets = self.assert_same_site_targets(package, "mod.item", "default.item")
        self.assertEqual({f"{PID}:item:mod:mod:item"}, targets)

    def test_included_default_items_receive_one_identity_preserving_review(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nincludes = ["base"]\n+++\nDefault.\n',
            "mod/base.h.md": '+++\nincludes = ["deep"]\n+++\n## Structure\n```\n  included    included meaning\n```\n',
            "mod/deep.h.md": "## Structure\n```\n  transitive    transitive meaning\n```\n",
            "mod/api.h.md": "Included [default.included] and [mod.included]; transitive [default.transitive] and [mod.transitive].\n",
        })
        findings = self.findings(package)
        reviews = [finding for finding in findings if finding.rule == "semantic.default-item-path"]
        self.assertEqual(2, len(reviews), [str(finding) for finding in findings])
        self.assertEqual([], [finding for finding in findings if finding.severity == "error"])
        for item, interface in (("included", "base"), ("transitive", "deep")):
            with self.subTest(item=item):
                matching = [finding for finding in reviews if finding.subject == f"default.{item}"]
                self.assertEqual(1, len(matching), [str(finding) for finding in findings])
                self.assertEqual("review", matching[0].severity)
                self.assertEqual(
                    f"prefer module-named collapsed path [mod.{item}]; both forms resolve to the same target",
                    matching[0].detail,
                )
                targets = self.assert_same_site_targets(
                    package, f"mod.{item}", f"default.{item}"
                )
                self.assertEqual({f"{PID}:item:mod:{interface}:{item}"}, targets)

    def test_included_paired_default_item_preserves_the_complete_pair_identity(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nincludes = ["base"]\n+++\nDefault.\n',
            "mod/base.h.md": '+++\nimplements = ["api"]\n+++\n## Structure\n```\n  implements [api]:\n    included    paired mapping\n```\n',
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  included    provider promise\n```\n',
            "mod/other.h.md": "Paired [default.included] and [mod.included].\n",
        })
        findings = self.findings(package)
        reviews = [finding for finding in findings if finding.rule == "semantic.default-item-path"]
        self.assertEqual(1, len(reviews), [str(finding) for finding in findings])
        self.assertEqual([], [finding for finding in findings if finding.severity == "error"])
        self.assertEqual("default.included", reviews[0].subject)
        self.assertEqual("review", reviews[0].severity)
        self.assertEqual(
            "prefer module-named collapsed path [mod.included]; both forms resolve to the same target",
            reviews[0].detail,
        )
        targets = self.assert_same_site_targets(package, "mod.included", "default.included")
        self.assertEqual(
            {
                f"{PID}:item:mod:base:included",
                f"{PID}:item:mod:api:included",
            },
            targets,
        )

    def test_whitespace_default_item_reference_preserves_subject_and_suggests_normalized_path(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  item    default meaning\n```\n",
            "mod/api.h.md": "Nonpreferred [default . item]; preferred [mod.item].\n",
        })
        findings = self.findings(package)
        reviews = [finding for finding in findings if finding.rule == "semantic.default-item-path"]
        self.assertEqual(1, len(reviews), [str(finding) for finding in findings])
        self.assertEqual([], [finding for finding in findings if finding.severity == "error"])
        self.assertEqual("default . item", reviews[0].subject)
        self.assertEqual("review", reviews[0].severity)
        self.assertEqual(
            "prefer module-named collapsed path [mod.item]; both forms resolve to the same target",
            reviews[0].detail,
        )
        targets = self.assert_same_site_targets(package, "mod.item", "default . item")
        self.assertEqual({f"{PID}:item:mod:mod:item"}, targets)

    def test_default_item_review_skips_ambiguous_hidden_and_different_named_paths(self) -> None:
        cases = {
            "ambiguous": (
                {
                    "mod/mod.h.md": "## Structure\n```\n  item    default meaning\n```\n",
                    "mod/item.h.md": "Named interface.\n",
                    "mod/api.h.md": "A [default.item] and ambiguous [mod.item].\n",
                },
                ("mod",),
                f"{PID}:item:mod:mod:item",
                "semantic.ambiguous",
            ),
            "hidden": (
                {
                    "mod/mod.h.md": "## Structure\n```\n  item    default meaning\n```\n",
                    "mod/api.h.md": '+++\n[aliases]\nmod = "other.secret"\n+++\nA [default.item] and hidden [mod.item].\n',
                    "other/secret.private.h.md": "## Structure\n```\n  item    private meaning\n```\n",
                },
                ("mod", "other"),
                f"{PID}:item:mod:mod:item",
                "semantic.sight",
            ),
            "different": (
                {
                    "demo.h.md": '+++\n[exposes]\nitem = "api"\n+++\nA [default.item] and different [demo.item].\n## Structure\n```\n  item    default meaning\n```\n',
                    "api.h.md": "Named interface.\n",
                },
                (),
                f"{PID}:item::demo:item",
                "",
            ),
        }
        for name, (files, modules, identity, candidate_error) in cases.items():
            with self.subTest(name=name):
                package = self.make(files, modules=modules, root=self.root / name)
                findings = self.findings(package)
                self.assertNotIn(
                    "semantic.default-item-path",
                    {finding.rule for finding in findings},
                    [str(finding) for finding in findings],
                )
                if candidate_error:
                    self.assertIn(
                        "mod.item",
                        {finding.subject for finding in findings if finding.rule == candidate_error},
                        [str(finding) for finding in findings],
                    )
                _evidence, targets = self.target_sites(package)
                self.assertEqual({identity}, targets["default.item"])
                if name == "different":
                    self.assertEqual({f"{PID}:interface::api"}, targets["demo.item"])
                    self.assertNotEqual(targets["default.item"], targets["demo.item"])

    def test_named_and_valid_bare_default_items_have_no_preference_review(self) -> None:
        package = self.make({
            "mod/mod.h.md": "Bare [local] and named [mod.local].\n## Structure\n```\n  local    default meaning\n```\n",
            "mod/mod.decisions.md": "**D-1. Bare decision item**\n*Because* [local] is already bare.\n",
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence, targets = self.target_sites(package)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual({f"{PID}:item:mod:mod:local"}, targets["local"])
        self.assertEqual(targets["local"], targets["mod.local"])

    def test_workspace_default_spelling_has_no_module_default_context(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            "**W-1. Member named default**\n*Because* [default.open] follows the member's public exposure.\n",
        )
        self.make(
            {
                "default.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    public\n```\n',
            },
            modules=(),
            root=self.root / "member",
            pid="pkg:quoll/example.com/default",
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence, targets = self.target_sites(package)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual(
            {"pkg:quoll/example.com/default:item::default:open"},
            targets["default.open"],
        )


class ExposureCase(PackageFixtures, unittest.TestCase):
    def natural_package(self, *, name: str = "demo", root: Path | None = None) -> Package:
        return self.make(
            {
                f"{name}.h.md": """\
                    +++
                    [exposes]
                    "model.kernel" = "model.kernel"
                    short = "model.kernel"
                    +++
                    Root declarations.
                    """,
                "model/model.h.md": "Model.\n",
                "model/kernel.h.md": "## Structure\n```\n  uses    relation\n```\n",
            },
            modules=("model",),
            root=root,
            pid=f"pkg:quoll/example.com/{name}",
        )

    @staticmethod
    def scoped_text(text: str, exposures: tuple[str, ...]) -> str:
        """Materialize only the exposure declarations present in a reading's scope."""

        kept: list[str] = []
        in_front = False
        front_closed = False
        in_exposes = False
        for line in text.splitlines(keepends=True):
            stripped = line.strip()
            if stripped == "+++" and not front_closed:
                in_front = not in_front
                front_closed = not in_front
                in_exposes = False
                kept.append(line)
                continue
            if in_front and stripped.startswith("["):
                in_exposes = stripped == "[exposes]"
            if in_front and in_exposes and "=" in line:
                try:
                    assignment = tomllib.loads(line)
                except tomllib.TOMLDecodeError:
                    assignment = {}
                if assignment and not set(assignment) & set(exposures):
                    continue
            kept.append(line)
        return "".join(kept)

    def rebuild_reading(
        self,
        package: Package,
        reading,
        *dependencies: Package,
    ) -> tuple[Package, dict[str, Package]]:
        package_ids = dict.fromkeys(
            [unit.package_id for unit in reading.units]
            + [module.package_id for module in reading.modules]
        )
        rebuilt: dict[str, Package] = {}
        for pid in package_ids:
            temporary = tempfile.TemporaryDirectory()
            self.extra_temporaries.append(temporary)
            units = [unit for unit in reading.units if unit.package_id == pid]
            files = {
                unit.path: self.scoped_text(unit.text, unit.exposures)
                for unit in units
            }
            modules = tuple(
                module.path
                for module in reading.modules
                if module.package_id == pid
            )
            declarations = reading.dependencies if pid == package.id else (units[0].dependencies if units else ())
            rebuilt[pid] = self.make(
                files,
                dependencies=list(declarations),
                modules=modules,
                defaults=False,
                root=Path(temporary.name),
                pid=pid,
                edition=units[0].edition if units else "0.8.0",
            )
        return rebuilt[package.id], rebuilt

    def assert_reading_rebuilds(
        self,
        package: Package,
        reading,
        *dependencies: Package,
        expected: dict[str, list[Finding]] | None = None,
    ) -> Package:
        rebuilt, packages = self.rebuild_reading(package, reading, *dependencies)
        for pid, current in packages.items():
            declared = {selector.id for selector in current.dependencies}
            supplied = [
                candidate
                for candidate in packages.values()
                if candidate.id in declared and candidate is not current
            ]
            findings = self.findings(current, *supplied)
            expected_findings = (expected or {}).get(pid, [])
            self.assertEqual(
                sorted(finding.key for finding in expected_findings),
                [finding.key for finding in findings],
                f"{pid}: {[str(finding) for finding in findings]}",
            )
        return rebuilt

    def test_natural_shortened_and_multiple_exposures_preserve_identity(self) -> None:
        package = self.natural_package()
        self.write(
            "inspect.private.h.md",
            '+++\nkind = "consumer"\n+++\nResolve [model.kernel.uses], [demo.short.uses], and [demo.model.kernel.uses].\n',
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        self.assertEqual(
            ("demo.h.md", "model/kernel.h.md"),
            public_reading(package).paths,
        )

    def test_collapsed_default_items_preserve_current_package_identity(self) -> None:
        package = self.make(
            {
                "demo.h.md": """\
                    +++
                    includes = ["base"]
                    [exposes]
                    default = "default"
                    again = "default"
                    +++
                    Root.
                    ## Structure
                    ```
                      open    direct
                    ```
                    """,
                "base.h.md": '+++\nincludes = ["deep"]\n+++\n## Structure\n```\n  inherited    included\n```\n',
                "deep.h.md": "## Structure\n```\n  transitive    transitive\n```\n",
                "inspect.private.h.md": """\
                    Collapsed [demo.open], [demo.inherited], and [demo.transitive].
                    Explicit [demo.default.open], [demo.default.inherited], and [demo.default.transitive].
                    Repeated [demo.again.open]; interface [demo.default].
                    """,
            },
            modules=(),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        for item in ("open", "inherited", "transitive"):
            with self.subTest(item=item):
                targets = self.assert_same_site_targets(
                    package, f"demo.{item}", f"demo.default.{item}"
                )
                self.assertTrue(all(":item:" in target for target in targets))
        _evidence, targets = self.target_sites(package)
        self.assertEqual(targets["demo.default.open"], targets["demo.again.open"])
        self.assertEqual(1, len(targets["demo.default"]))
        self.assertTrue(all(":interface:" in target for target in targets["demo.default"]))
        self.assertNotEqual(targets["demo.default"], targets["demo.default.open"])

    def test_composed_default_exposure_collapses_at_the_nested_module(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\ndefault = "branch.default"\n+++\nRoot.\n',
                "branch/branch.h.md": '## Structure\n```\n  open    nested\n```\n',
                "inspect.private.h.md": "Collapsed [demo.open]; explicit [demo.default.open]; interface [demo.default].\n",
            },
            modules=("branch",),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        targets = self.assert_same_site_targets(
            package, "demo.open", "demo.default.open"
        )
        self.assertTrue(all(":item:branch:branch:open" in target for target in targets))
        _evidence, sites = self.target_sites(package)
        self.assertTrue(all(":interface:branch:branch" in target for target in sites["demo.default"]))

    def test_collapsed_default_unknown_item_does_not_invent_a_target(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    public\n```\n',
                "inspect.private.h.md": "Unknown [demo.missing] and [demo.default.missing].\n",
            },
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 2)
        self.assertEqual(
            {"demo.missing", "demo.default.missing"},
            {finding.subject for finding in findings},
        )
        evidence, targets = self.target_sites(package)
        self.assertFalse(evidence.complete)
        self.assertNotIn("demo.missing", targets)
        self.assertNotIn("demo.default.missing", targets)

    def test_collapsed_default_item_collision_stays_ambiguous(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\ndefault = "default"\nthing = "api"\n+++\n## Structure\n```\n  thing    default item\n```\n',
                "api.h.md": "Named interface.\n",
                "inspect.private.h.md": "Collapsed [demo.thing]; explicit [demo.default.thing].\n",
            },
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.exposure-unique", 2)
        self.assert_rule(findings, "semantic.ambiguous", 1)
        self.assertNotIn("semantic.resolved", {finding.rule for finding in findings})
        evidence, targets = self.target_sites(package)
        self.assertFalse(evidence.complete)
        self.assertNotIn("demo.thing", targets)
        self.assertEqual(1, len(targets["demo.default.thing"]))
        self.assertTrue(all(":item:" in target for target in targets["demo.default.thing"]))

    def test_collapsed_direct_success_does_not_hide_included_item_ambiguity(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\nincludes = ["one", "two"]\n[exposes]\ndefault = "default"\nthing = "api"\n+++\nRoot.\n',
                "one.h.md": "## Structure\n```\n  thing    first included item\n```\n",
                "two.h.md": "## Structure\n```\n  thing    second included item\n```\n",
                "api.h.md": "Directly exposed interface.\n",
                "inspect.private.h.md": "Collapsed [demo.thing]; explicit [demo.default.thing]; direct interface [api].\n",
            },
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.ambiguous", 2)
        self.assertEqual(
            {"demo.thing", "demo.default.thing"},
            {finding.subject for finding in findings if finding.rule == "semantic.ambiguous"},
        )
        self.assert_rule(findings, "semantic.exposure-unique", 3)
        self.assert_rule(findings, "semantic.unique-names", 1)
        evidence, targets = self.target_sites(package)
        self.assertFalse(evidence.complete)
        self.assertNotIn("demo.thing", targets)
        self.assertNotIn("demo.default.thing", targets)
        self.assertEqual(1, len(targets["api"]))
        self.assertTrue(all(":interface::api" in target for target in targets["api"]))

    def test_dependency_paths_follow_only_the_same_public_exposures(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.natural_package(name="external", root=Path(temporary.name))
        package = self.make(
            {
                "mod/mod.h.md": "Resolve [external.model.kernel.uses], [external.short.uses], and [external.model.kernel].\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])

    def test_intermediate_reexport_is_public_only_through_root_chain(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {
                "external.h.md": '+++\n[exposes]\npublic = "branch.api"\n+++\nRoot.\n',
                "branch/branch.h.md": '+++\n[exposes]\napi = "deep.api"\n+++\nBranch.\n',
                "branch/deep/api.h.md": "## Structure\n```\n  run    contract\n```\n",
            },
            modules=("branch", "branch/deep"),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/external",
        )
        package = self.make(
            {"mod/mod.h.md": "Public [external.public.run]; private [external.branch.api].\n"},
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assertEqual("external.branch.api", findings[0].subject)
        self.assertEqual(
            ("branch/branch.h.md", "branch/deep/api.h.md", "external.h.md"),
            public_reading(dependency).paths,
        )

    def test_malformed_exposure_declarations_are_diagnosed_at_front_matter(self) -> None:
        cases = (
            ('exposes = "api"\n', "front.type"),
            ('[exposes]\napi = 1\n', "front.type"),
            ('[exposes]\n"bad..path" = "default"\n', "front.exposure"),
            ('[exposes]\napi = "[default]"\n', "front.exposure"),
            ('[exposes]\napi.extra = "default"\n', "front.type"),
        )
        for front, rule in cases:
            with self.subTest(front=front):
                package = self.make({"demo.h.md": f"+++\n{front}+++\nRoot.\n"}, modules=())
                self.assert_rule(package.findings, rule, 1)
        package = self.make(
            {
                "demo.h.md": '+++\n[aliases]\nbad = "default"\n[exposes]\nbad = 1\n+++\nRoot.\n',
            },
            modules=(),
        )
        finding = next(finding for finding in package.findings if finding.rule == "front.type")
        self.assertEqual(7, finding.line)
        package = self.make(
            {"demo.h.md": "+++\nexposes = { bad = 1 }\n+++\nRoot.\n"},
            modules=(),
        )
        finding = next(finding for finding in package.findings if finding.rule == "front.type")
        self.assertEqual(4, finding.line)
        package = self.make(
            {
                "demo.h.md": "+++\n[exposes.sub]\nsub = 1\n+++\nRoot.\n",
            },
            modules=(),
        )
        finding = next(finding for finding in package.findings if finding.rule == "front.type")
        self.assertEqual("sub", finding.subject)
        self.assertEqual(4, finding.line)
        for header, written in (
            ("[exposes] # public surface", r"'bad..path'"),
            ('["exposes"]', r'"bad..path"'),
            ("[ exposes ] # decoded basic key", '"bad' + chr(92) + 'u002e' + chr(92) + 'u002epath"'),
        ):
            with self.subTest(header=header, written=written):
                package = self.make(
                    {
                        "demo.h.md": (
                            f"+++\n[aliases]\nunused = \"default\"\n{header}\n"
                            f"{written} = \"default\"\n+++\nRoot.\n"
                        ),
                    },
                    modules=(),
                )
                finding = next(
                    finding
                    for finding in package.findings
                    if finding.rule == "front.exposure"
                )
                self.assertEqual("bad..path", finding.subject)
                self.assertEqual(7, finding.line)
        package = self.make(
            {
                "demo.body.md": '+++\nexposes = {}\n+++\nBody.\n',
                "demo.decisions.md": '+++\nexposes = {}\n+++\n',
            },
            modules=(),
        )
        self.assert_rule(package.findings, "front.keys", 2)

    def test_nonunique_exposures_fail_but_structural_and_public_names_stay_distinct(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nsame = "api"\n+++\nRoot.\n',
                "other.private.h.md": '+++\n[exposes]\nsame = "api"\n+++\nOther.\n',
                "api.h.md": "API.\n",
            },
            modules=(),
        )
        self.assert_rule(self.findings(package), "semantic.exposure-unique", 1)

        (self.root / "other.private.h.md").unlink()
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\napi = "other"\n+++\nRoot.\n',
                "api.h.md": "API.\n",
                "other.h.md": "Other.\n",
                "inspect.private.h.md": "Local [api]; public [demo.api].\n",
            },
            modules=(),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_exposure_cycles_terminate_and_report_each_participant(self) -> None:
        package = self.make(
            {
                "a/a.h.md": '+++\n[exposes]\nloop = "b.loop"\n+++\nA.\n',
                "b/b.h.md": '+++\n[exposes]\nloop = "a.loop"\n+++\nB.\n',
            },
            modules=("a", "b"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.exposure-cycle", 2)
        self.assertEqual(
            {"a/a.h.md", "b/b.h.md"},
            {finding.path for finding in findings if finding.rule == "semantic.exposure-cycle"},
        )

    def test_exposure_rejects_out_of_sight_and_wrong_kind_targets(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nhidden = "a.secret"\nmodule = "mod"\nitem = "mod.api.open"\n+++\nRoot.\n',
                "a/secret.private.h.md": "Secret.\n",
                "mod/mod.h.md": '+++\n[exposes]\nimplementation = "hidden"\n+++\nModule.\n',
                "mod/api.h.md": "## Structure\n```\n  open    public\n```\n",
                "mod/mod.body.md": "## Flow\n```\n  hidden    implementation\n```\n",
            },
            modules=("a", "mod"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.exposure-target", 4)
        self.assertEqual(
            {"demo.h.md", "mod/mod.h.md"},
            {finding.path for finding in findings if finding.rule == "semantic.exposure-target"},
        )

    def test_inclusion_composes_items_without_publishing_included_interface(self) -> None:
        dependency = self.dependency(
            "external",
            {
                "external.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": '+++\nincludes = ["secret"]\n+++\nAPI.\n',
                "secret.private.h.md": "## Structure\n```\n  hidden    composed\n```\n",
            },
        )
        package = self.make(
            {
                "mod/mod.h.md": "Included [external.api.hidden]; not published [external.secret] or [external.hidden].\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.resolved", 2)
        self.assertEqual(
            {"external.secret", "external.hidden"},
            {finding.subject for finding in findings},
        )

    def test_recursive_closure_and_reader_collection_need_only_public_units(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\na = "a"\nb = "b"\n+++\nRoot.\n',
                "a.h.md": "## Structure\n```\n  first    [b.run]\n```\n",
                "b.h.md": "## Structure\n```\n  run    [c.hidden]\n```\n",
                "c.private.h.md": "## Structure\n```\n  hidden    recursive\n```\n",
            },
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.public-closure", 1)
        self.assertEqual("c.hidden", findings[0].subject)

        self.write(
            "demo.h.md",
            '+++\nkind = "consumer"\n[exposes]\na = "a"\nb = "b"\nc = "c"\n+++\nRoot.\n',
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        reading = public_reading(package)
        self.assertEqual(("a.h.md", "b.h.md", "c.private.h.md", "demo.h.md"), reading.paths)
        self.assertEqual(reading, public_reading(package))

        self.assert_reading_rebuilds(package, reading)

    def test_foreign_interface_alias_preserves_dependency_public_bounds(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {
                "external.h.md": '+++\n[exposes]\napi = "mod.named"\n+++\nRoot.\n',
                "mod/mod.h.md": "## Structure\n```\n  open    private default item\n```\n",
                "mod/named.h.md": "## Structure\n```\n  run    public\n```\n",
                "mod/secret.private.h.md": "Private.\n",
                "mod/deep/deep.h.md": "Nested.\n",
            },
            modules=("mod", "mod/deep"),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/external",
        )
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    m = "external.api"
                    +++
                    Public [m.run]; private [m.default], [m.secret], [m.deep.default], and [external.mod.default].
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.resolved", 4)
        self.assertEqual(
            {"m.default", "m.secret", "m.deep.default", "external.mod.default"},
            {finding.subject for finding in findings},
        )
        self.assertNotIn("semantic.alias-target", {finding.rule for finding in findings})

    def test_composed_exposure_collision_is_rejected_without_a_reference(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\na = "m.x"\n"a.x" = "m.one"\n+++\nRoot.\n',
                "m/m.h.md": '+++\n[exposes]\nx = "two"\n+++\nModule.\n',
                "m/one.h.md": "One.\n",
                "m/two.h.md": "## Structure\n```\n  x    composed item\n```\n",
            },
            modules=("m",),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.exposure-unique", 2)
        self.assertTrue(
            all("composed exposure path a.x" in finding.detail for finding in findings)
        )

    def test_interface_item_collision_is_rejected_without_a_reference(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\na = "api"\n"a.x" = "other"\n+++\nRoot.\n',
                "api.h.md": '+++\nincludes = ["composed"]\n+++\nAPI.\n',
                "composed.private.h.md": "## Structure\n```\n  x    composed item\n```\n",
                "other.h.md": "Other.\n",
                "inspect.private.h.md": '+++\n[aliases]\nitem = "api.x"\n+++\nAn item remains terminal at [item.more].\n',
            },
            modules=(),
        )
        findings = self.findings(package)
        collisions = [
            finding
            for finding in findings
            if finding.rule == "semantic.exposure-unique"
            and "composed exposure path a.x" in finding.detail
        ]
        self.assertEqual(2, len(collisions), [str(finding) for finding in findings])
        self.assert_rule(findings, "semantic.reference-form", 1)
        self.assertEqual(
            "item.more",
            next(
                finding.subject
                for finding in findings
                if finding.rule == "semantic.reference-form"
            ),
        )

    def test_default_interface_items_collide_under_shortened_exposure_aliases(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nx = "m.default"\n"x.path" = "other"\n+++\nRoot.\n',
                "m/m.h.md": '+++\nincludes = ["composed"]\n+++\nModule.\n',
                "m/composed.private.h.md": "## Structure\n```\n  path    included default item\n```\n",
                "other.h.md": "Other.\n",
                "inspect.private.h.md": "Structural [m.default.path] remains forbidden.\n",
            },
            modules=("m",),
        )
        findings = self.findings(package)
        collisions = [
            finding
            for finding in findings
            if finding.rule == "semantic.exposure-unique"
            and "composed exposure path x.path" in finding.detail
        ]
        self.assertEqual(2, len(collisions), [str(finding) for finding in findings])
        self.assert_rule(findings, "semantic.reference-form", 1)
        self.assertEqual(
            "m.default.path",
            next(
                finding.subject
                for finding in findings
                if finding.rule == "semantic.reference-form"
            ),
        )

    def test_unrelated_modules_may_reuse_exposure_and_item_suffixes(self) -> None:
        package = self.make(
            {
                "one/one.h.md": '+++\n[exposes]\na = "api"\n+++\nOne.\n',
                "one/api.h.md": "## Structure\n```\n  x    first module item\n```\n",
                "two/two.h.md": '+++\n[exposes]\n"a.x" = "other"\n+++\nTwo.\n',
                "two/other.h.md": "Second module interface.\n",
            },
            modules=("one", "two"),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_public_closure_accepts_dependency_package_and_public_target(self) -> None:
        dependency = self.dependency("external")
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": "Whole [external].\n## Structure\n```\n  open    [external.default.open]\n```\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
        self.assertEqual(
            ("pkg:quoll/example.com/external@v1.0.0",),
            public_reading(package, (dependency,)).dependencies,
        )

    def test_whole_file_and_empty_inclusion_closure_rebuild(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\napi = "api"\nhelper = "helper"\n+++\nDeclaration holder [helper.hidden].\n',
                "api.h.md": '+++\nincludes = ["empty"]\n+++\nExposed-item lead [helper.hidden].\n## Structure\n```\n  open      public\n  sibling   [helper.hidden]\n```\n',
                "empty.private.h.md": "Included empty lead [helper.hidden].\n",
                "helper.h.md": "## Structure\n```\n  hidden    public target\n```\n",
            },
            modules=(),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        reading = public_reading(package)
        self.assertEqual(
            ("api.h.md", "demo.h.md", "empty.private.h.md", "helper.h.md"),
            reading.paths,
        )
        self.assert_reading_rebuilds(package, reading)

    def test_declaration_and_same_file_references_require_exposure(self) -> None:
        package = self.make(
            {
                "demo.h.md": """\
                    +++
                    [exposes]
                    a = "a"
                    +++
                    Declaration-only [helper.hidden] and same-file [purpose].
                    ## Structure
                    ```
                      purpose    private declaration-holder item
                    ```
                    """,
                "a.h.md": "Exposed interface.\n",
                "helper.h.md": "## Structure\n```\n  hidden    cross-file target\n```\n",
            },
            modules=(),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.public-closure", 2)
        closures = [
            finding for finding in findings if finding.rule == "semantic.public-closure"
        ]
        self.assertEqual(
            {("demo.h.md", "helper.hidden"), ("demo.h.md", "purpose")},
            {(closure.path, closure.subject) for closure in closures},
        )
        self.assertEqual(("a.h.md", "demo.h.md"), public_reading(package).paths)

        self.write(
            "demo.h.md",
            """\
            +++
            kind = "consumer"
                        [exposes]
            default = "default"
            a = "a"
            helper = "helper"
            +++
            Declaration-only [helper.hidden] and same-file [purpose].
            ## Structure
            ```
              defines:
                purpose    private declaration-holder item
            ```
            """,
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        reading = public_reading(package)
        self.assertEqual(("a.h.md", "demo.h.md", "helper.h.md"), reading.paths)
        self.assert_reading_rebuilds(package, reading)

    def test_supplied_dependency_findings_are_not_discarded(self) -> None:
        dependency = self.dependency(
            "external",
            {
                "external.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    [missing]\n```\n',
            },
        )
        package = self.make({"mod/mod.h.md": "Local only.\n"})
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.resolved", 1)
        finding = next(finding for finding in findings if finding.rule == "semantic.resolved")
        self.assertEqual(("external.h.md", "missing"), (finding.path, finding.subject))

    def test_identical_foreign_findings_keep_package_owners(self) -> None:
        first = self.dependency("first", {"api.h.md": "A [missing].\n"})
        second = self.dependency("second", {"api.h.md": "A [missing].\n"})
        package = self.make(
            {"mod/mod.h.md": "Local only.\n"},
            dependencies=[
                "pkg:quoll/example.com/first@v1.0.0",
                "pkg:quoll/example.com/second@v1.0.0",
            ],
        )
        findings = self.findings(package, first, second)
        unresolved = [finding for finding in findings if finding.rule == "semantic.resolved"]
        self.assertEqual(2, len(unresolved), [str(finding) for finding in findings])
        self.assertEqual({first.id, second.id}, {finding.package_id for finding in unresolved})
        self.assertEqual({"api.h.md"}, {finding.path for finding in unresolved})
        for finding in unresolved:
            self.assertIn(finding.package_id, str(finding))

    def test_baseline_filter_preserves_other_package_identical_finding(self) -> None:
        first = self.dependency("first", {"api.h.md": "A [missing].\n"})
        second = self.dependency("second", {"api.h.md": "A [missing].\n"})
        valid_second = self.dependency("second")
        dependencies = [
            "pkg:quoll/example.com/first@v1.0.0",
            "pkg:quoll/example.com/second@v1.0.0",
        ]
        package = self.make({"mod/mod.h.md": "Local only.\n"}, dependencies=dependencies)
        baseline_root = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(baseline_root)
        baseline = self.make(
            {"mod/mod.h.md": "Local only.\n"},
            dependencies=dependencies,
            root=Path(baseline_root.name),
        )
        findings = check_package(
            package,
            baseline,
            (first, second),
            baseline_dependency_packages=(first, valid_second),
        )
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])
        self.assertEqual(second.id, findings[0].package_id)
        self.assertEqual("semantic.resolved", findings[0].rule)

    def test_foreign_reexport_units_keep_owner_identity_and_rebuild(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {
                "external.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": "## Structure\n```\n  run    foreign\n```\n",
            },
            modules=(),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/external",
        )
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nreexported = "external.api"\nlocal = "api"\n+++\nHolder [external.api.run].\n',
                "api.h.md": "## Structure\n```\n  run    local\n```\n",
            },
            modules=(),
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
        reading = public_reading(package, (dependency,))
        self.assertEqual(2, reading.paths.count("api.h.md"))
        self.assertEqual(len(reading.units), len(set(reading.identities)))
        self.assertEqual(len(reading.units), len({unit.locator for unit in reading.units}))
        self.assertEqual(reading, public_reading(package, (dependency,)))
        self.assert_reading_rebuilds(package, reading, dependency)

    def test_foreign_closure_excludes_unrelated_public_interfaces(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {
                "external.h.md": '+++\n[exposes]\napi = "api"\nhelper = "helper"\nunrelated = "unrelated"\nother = "other"\n+++\nRoot.\n',
                "api.h.md": "## Structure\n```\n  run    [helper.run]\n```\n",
                "helper.h.md": "## Structure\n```\n  run    required transitive contract\n```\n",
                "unrelated.h.md": "## Structure\n```\n  entry    [other.run]\n```\n",
                "other.h.md": "## Structure\n```\n  run    unrelated transitive contract\n```\n",
            },
            modules=(),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/external",
        )
        for mode in ("reexport", "reference", "inclusion"):
            with self.subTest(mode=mode):
                current_root = tempfile.TemporaryDirectory()
                self.extra_temporaries.append(current_root)
                files = {
                    "demo.h.md": '+++\n[exposes]\nselected = "external.api"\n+++\nRoot.\n',
                }
                if mode != "reexport":
                    files["demo.h.md"] = '+++\n[exposes]\nselected = "local"\n+++\nRoot.\n'
                    files["local.h.md"] = (
                        '+++\nincludes = ["external.api"]\n+++\nLocal.\n'
                        if mode == "inclusion"
                        else "## Structure\n```\n  open    [external.api.run]\n```\n"
                    )
                package = self.make(
                    files,
                    modules=(),
                    root=Path(current_root.name),
                    dependencies=["pkg:quoll/example.com/external@v1.0.0"],
                )
                self.assertEqual(
                    [],
                    [str(finding) for finding in self.findings(package, dependency)],
                )
                reading = public_reading(package, (dependency,))
                foreign_paths = {
                    unit.path
                    for unit in reading.units
                    if unit.package_id == dependency.id
                }
                self.assertEqual({"api.h.md", "external.h.md", "helper.h.md"}, foreign_paths)
                foreign_root = next(
                    unit
                    for unit in reading.units
                    if unit.package_id == dependency.id and unit.path == "external.h.md"
                )
                self.assertEqual(("api", "helper"), foreign_root.exposures)
                self.assertNotIn("unrelated.h.md", reading.paths)
                self.assertNotIn("other.h.md", reading.paths)
                self.assert_reading_rebuilds(package, reading, dependency)

    def test_transitive_foreign_reexport_and_inclusion_rebuild_complete_readings(self) -> None:
        for mode in ("reexport", "inclusion"):
            with self.subTest(mode=mode):
                roots = []
                for _name in ("a", "b", "c"):
                    temporary = tempfile.TemporaryDirectory()
                    self.extra_temporaries.append(temporary)
                    roots.append(Path(temporary.name))
                a_root, b_root, c_root = roots
                c = self.make(
                    {
                        "c.h.md": '+++\n[exposes]\napi = "api"\n+++\nC root.\n',
                        "api.h.md": "## Structure\n```\n  run    C contract\n```\n",
                    },
                    modules=(),
                    root=c_root,
                    pid="pkg:quoll/example.com/c",
                )
                b_files = {
                    "b.h.md": '+++\n[exposes]\napi = "c.api"\n+++\nB root.\n',
                }
                if mode == "inclusion":
                    b_files = {
                        "b.h.md": '+++\n[exposes]\nlocal = "local"\n+++\nB root.\n',
                        "local.h.md": '+++\nincludes = ["c.api"]\n+++\nB inclusion.\n',
                    }
                b = self.make(
                    b_files,
                    modules=(),
                    root=b_root,
                    pid="pkg:quoll/example.com/b",
                    dependencies=["pkg:quoll/example.com/c@v1.0.0"],
                )
                b_path = "api" if mode == "reexport" else "local"
                a = self.make(
                    {
                        "a.h.md": '+++\n[exposes]\nlocal = "api"\n+++\nA root.\n',
                        "api.h.md": f"## Structure\n```\n  open    [b.{b_path}.run]\n```\n",
                    },
                    modules=(),
                    root=a_root,
                    pid="pkg:quoll/example.com/a",
                    dependencies=[
                        "pkg:quoll/example.com/b@v1.0.0",
                        "pkg:quoll/example.com/c@v1.0.0",
                    ],
                )
                self.assertEqual(
                    [], [str(finding) for finding in self.findings(a, b, c)]
                )
                reading = public_reading(a, (b, c))
                expected_paths = {
                    a.id: {"a.h.md", "api.h.md"},
                    b.id: {"b.h.md"} | ({"local.h.md"} if mode == "inclusion" else set()),
                    c.id: {"c.h.md", "api.h.md"},
                }
                for pid, paths in expected_paths.items():
                    self.assertEqual(
                        paths,
                        {unit.path for unit in reading.units if unit.package_id == pid},
                    )
                self.assertEqual(
                    ("local",),
                    next(unit.exposures for unit in reading.units if unit.identity == f"{a.id}:source:a.h.md"),
                )
                self.assertEqual(
                    (b_path,),
                    next(unit.exposures for unit in reading.units if unit.identity == f"{b.id}:source:b.h.md"),
                )
                self.assertEqual(
                    ("api",),
                    next(unit.exposures for unit in reading.units if unit.identity == f"{c.id}:source:c.h.md"),
                )
                self.assert_reading_rebuilds(a, reading, b, c)

    def test_foreign_rebuild_asserts_findings_outside_resolution_allowlist(self) -> None:
        dependency = self.dependency(
            "external",
            {
                "external.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": "## Structure\n```\n  duplicate    first\n  duplicate    second\n```\n",
            },
        )
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nselected = "external.api"\n+++\nRoot.\n',
            },
            modules=(),
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        reading = public_reading(package, (dependency,))
        with self.assertRaises(AssertionError) as caught:
            self.assert_reading_rebuilds(package, reading, dependency)
        self.assertIn("semantic.unique-names", str(caught.exception))

    def test_root_default_can_hold_interface_exposure_without_becoming_public(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {"std.h.md": '+++\n[exposes]\nfs = "fs.default"\n+++\nStandard library.\n'},
            modules=("fs",),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/std",
        )
        reading = public_reading(dependency)
        self.assertEqual(("fs/fs.h.md", "std.h.md"), reading.paths)
        self.assertEqual(("fs",), tuple(module.path for module in reading.modules))
        rebuilt_std = self.assert_reading_rebuilds(dependency, reading)
        package = self.make(
            {"mod/mod.h.md": "Public [std.fs]; not recursive [std.fs.default] or [std.default].\n"},
            dependencies=["pkg:quoll/example.com/std@v1.0.0"],
        )
        findings = self.findings(package, rebuilt_std)
        self.assert_rule(findings, "semantic.resolved", 2)
        self.assertEqual({"std.fs.default", "std.default"}, {finding.subject for finding in findings})

    def test_default_interface_alias_coexists_with_private_module_and_unexposed_root(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        dependency = self.make(
            {
                "std.h.md": """\
                    +++
                    [exposes]
                    fs = "fs.default"
                    copy = "std.fs"
                    +++
                    The unexposed root default holds only exposure declarations.
                    """,
                "std.body.md": "Local [fs] and [fs.path]; public [std.fs] and [std.fs.path].\n",
                "fs/fs.h.md": "The carrying module is identified without exposing descendants.\n## Structure\n```\n  path    public file-system path\n```\n",
            },
            modules=("fs",),
            root=Path(temporary.name),
            pid="pkg:quoll/example.com/std",
        )
        self.assertEqual([], [str(finding) for finding in self.findings(dependency)])
        reading = public_reading(dependency)
        self.assertEqual(("fs/fs.h.md", "std.h.md"), reading.paths)
        rebuilt_std = self.assert_reading_rebuilds(dependency, reading)
        package = self.make(
            {
                "mod/mod.h.md": '+++\nincludes = ["std.fs"]\n+++\nPublic [std.fs.path]; not structural [std.fs.default] or [std.default].\n',
            },
            dependencies=["pkg:quoll/example.com/std@v1.0.0"],
        )
        findings = self.findings(package, rebuilt_std)
        self.assert_rule(findings, "semantic.resolved", 2)
        self.assertEqual({"std.fs.default", "std.default"}, {finding.subject for finding in findings})
        self.assertNotIn("semantic.exposure-unique", {finding.rule for finding in findings})
        self.assertNotIn("semantic.ambiguous", {finding.rule for finding in findings})

    def test_same_spelled_module_does_not_hide_an_unrelated_exposure_target(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\nfs = "other"\n+++\nRoot.\n',
                "fs/fs.h.md": "Private structural module.\n",
                "other.h.md": "Unrelated exposed interface.\n",
                "inspect.private.h.md": "The local [fs] module and public [demo.fs] interface are distinct.\n",
            },
            modules=("fs",),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])


    def test_public_reading_preserves_each_front_and_rebuilds_without_author_roots(self) -> None:
        fronts = {
            "omitted": "",
            "empty": "+++\nkind = \"consumer\"\nprelude = []\n[use]\n\"helper\" = [\"uses\"]\n+++\n",
            "selective": "+++\nkind = \"consumer\"\nprelude = [\"module\"]\n+++\n",
            "use": "+++\nkind = \"consumer\"\nprelude = []\n[use]\n\"helper\" = [\"run\"]\n+++\n",
        }
        statements = {
            "omitted": "[uses]",
            "empty": "[uses]",
            "selective": "[module] and [helper.uses]",
            "use": "[run]",
        }
        for mode, front in fronts.items():
            with self.subTest(mode=mode):
                package = self.make({
                    "demo.h.md": '+++\n[exposes]\napi = "api"\nhelper = "helper.default"\n+++\nRoot.\n',
                    "api.h.md": front + f"Public {statements[mode]}.\n## Structure\n```\n  open    contract\n```\n",
                    "helper/helper.h.md": "## Structure\n```\n  run    target\n  uses   package-owned target\n```\n",
                }, modules=("helper",))
                self.write(
                    "api.h.md",
                    (front or '+++\nkind = "consumer"\n+++\n')
                    + f"Public {statements[mode]}.\n## Structure\n```\n  defines:\n    open    contract\n```\n",
                )
                package = load_package(self.root)
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                reading = public_reading(package)
                for unit in reading.units:
                    self.assertEqual("0.8.0", unit.edition)
                    self.assertEqual((package.root / unit.path).read_text(encoding="utf-8"), unit.text)
                api_unit = next(unit for unit in reading.units if unit.path == "api.h.md")
                self.assertEqual(front, api_unit.text[: len(front)])
                self.assert_reading_rebuilds(package, reading)

        self.make({"demo.h.md": "Old public input.\n"}, modules=(), edition="0.5.0")
        with self.assertRaisesRegex(ValueError, "0.8.0"):
            public_reading(load_package(self.root))


class ResponsibilityCase(PackageFixtures, unittest.TestCase):
    def test_default_defines_open_and_pair_keep_exact_responsibility(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    kind = "consumer"
                    +++
                    Consumer.
                    ## Structure
                    ```
                      defines:
                        declared    self-contained declaration
                      required    realization-required behavior
                      open:
                        unsettled    genuinely unresolved declaration
                    ```
                    """,
                "mod/mod.body.md": """\
                    +++
                    implements = ["default"]
                    +++
                    Body.
                    ## Structure
                    ```
                      implements [default]:
                        required    realization evidence
                      local    implementation-local item
                    ```
                    """,
            }
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        header = package.module_map["mod"].header
        body = package.module_map["mod"].body
        self.assertEqual(
            [("declared", "defines", None), ("required", None, None), ("unsettled", "open", None)],
            [(item.name, item.direction, item.impl) for item in header.items],
        )
        self.assertEqual(
            [("required", None, "default"), ("local", None, None)],
            [(item.name, item.direction, item.impl) for item in body.items],
        )

    def test_consumer_requires_and_open_items_need_no_owning_body(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    kind = "consumer"
                    +++
                    Consumer.
                    ## Structure
                    ```
                      defines:
                        declared    self-contained declaration
                      open:
                        unsettled    unresolved declaration
                    ```
                    ## Flow
                    ```
                      open:
                        possible    unresolved action
                    ```
                    ## Rules
                    ```
                      requires:
                        caller    consumer call-site obligation
                      open:
                        question    unresolved rule
                    ```
                    """
            }
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        items = package.module_map["mod"].header.items
        self.assertEqual("requires", next(item for item in items if item.name == "caller").direction)
        self.assertEqual("open", next(item for item in items if item.name == "possible").direction)

    def test_unmarked_items_in_every_view_require_exactly_one_owning_body(self) -> None:
        views = {
            "Structure": "  promised    realization-required declaration\n",
            "Flow": "  run    implementation-guaranteed action\n",
            "Rules": "  guaranteed    implementation guarantee\n",
        }
        for view, block in views.items():
            with self.subTest(view=view):
                body_path = self.root / "mod/mod.body.md"
                if body_path.exists():
                    body_path.unlink()
                header = f'+++\nkind = "consumer"\n+++\nConsumer.\n## {view}\n```\n{block}```\n'
                # Written as given: the fixture helper would mark an unowned
                # header's unmarked Structure items `defines:`.
                self.make({"mod/mod.h.md": "Module.\n"})
                self.write("mod/mod.h.md", header)
                package = load_package(self.root)
                findings = self.findings(package)
                self.assert_rule(findings, "semantic.implemented", 1)
                self.assertEqual(
                    "consumer interface with implementation-required behavior has no explicit owning-body implementation",
                    findings[0].detail,
                )

                required_name = {"Structure": "promised", "Flow": "run", "Rules": "guaranteed"}[view]
                self.make({"mod/mod.h.md": header, "mod/mod.body.md": add_explicit_pairs('+++\nimplements = ["default"]\n+++\nBody.\n', "default", required_name)})
                self.assertEqual([], [str(finding) for finding in self.findings(load_package(self.root))])

    def test_provider_guarantees_and_consumer_requires_keep_exact_direction(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    kind = "provider"
                    +++
                    Provider.
                    ## Structure
                    ```
                      promised    provider realization-required declaration
                    ```
                    ## Flow
                    ```
                      run    provider implementation-guaranteed action
                    ```
                    ## Rules
                    ```
                      requires:
                        caller    consumer obligation, not a provider implementation guarantee
                      guaranteed    selected provider implementation guarantee
                    ```
                    """
            }
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        items = package.module_map["mod"].header.items
        self.assertEqual("requires", next(item for item in items if item.name == "caller").direction)
        self.assertIsNone(next(item for item in items if item.name == "guaranteed").direction)
        self.assertIsNone(next(item for item in items if item.name == "run").direction)
        self.assertIsNone(next(item for item in items if item.name == "promised").direction)

    def test_no_pair_group_holds_a_defines_requires_or_open_item(self) -> None:
        package = self.make(
            {
                "demo.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  thing  realization required\n```\n',
                "demo.body.md": '+++\nimplements = ["default"]\n+++\nBody.\n## Structure\n```\n  implements [default]:\n  open:\n    thing  both paired and unsettled\n```\n',
            },
            modules=(),
        )
        self.assertEqual(
            [
                f"{PID}::demo.body.md:9: error semantic.responsibility thing: "
                "an unsettled open item cannot also have a pair"
            ],
            [str(finding) for finding in self.findings(package)],
        )
        item = package.module_map[""].body.items[0]
        self.assertEqual(("Structure", "open", "default"), (item.view, item.direction, item.impl))

        (self.root / "demo.body.md").unlink()
        package = self.make(
            {
                "demo.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  open:\n    first  unsettled\n  open:\n    second  also unsettled\n```\n'
            },
            modules=(),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_public_pair_group_conflicts_fail_explicitly(self) -> None:
        cases = {
            "defines": (
                "## Structure\n```\n  implements [api]:\n  defines:\n    run    conflicting self-contained account\n```\n",
                "a self-contained defines item cannot also have a pair",
            ),
            "requires": (
                "## Rules\n```\n  implements [api]:\n  requires:\n    run    conflicting consumer obligation\n```\n",
                "a consumer requires item cannot also have a pair",
            ),
            "open": (
                "## Flow\n```\n  implements [api]:\n  open:\n    run    conflicting unsettled action\n```\n",
                "an unsettled open item cannot also have a pair",
            ),
        }
        for marker, (views, detail) in cases.items():
            with self.subTest(marker=marker):
                package = self.make(
                    {
                        "mod/api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n## Structure\n```\n  run    contract\n```\n',
                        "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nModule.\n' + views,
                    }
                )
                findings = self.findings(package)
                self.assert_rule(findings, "semantic.responsibility", 1)
                self.assertEqual(detail, findings[0].detail)
                source = next(source for source in package.module_map["mod"].files if source.path == "mod/mod.h.md")
                item = source.items[0]
                self.assertEqual((marker, "api"), (item.direction, item.impl))

    def test_wrong_view_markers_fail_explicitly(self) -> None:
        cases = {
            "Structure": ("requires",),
            "Flow": ("defines", "requires"),
            "Rules": ("defines",),
        }
        for view, directions in cases.items():
            for direction in directions:
                with self.subTest(view=view, direction=direction):
                    package = self.make(
                        {
                            "mod/mod.h.md": (
                                f'+++\nkind = "provider"\n+++\nProvider.\n## {view}\n```\n'
                                f'  {direction}:\n    item    wrong-view marker\n```\n'
                            )
                        }
                    )
                    findings = self.findings(package)
                    self.assert_rule(findings, "semantic.direction", 1)
                    self.assertEqual(f"{direction} is not admitted in {view}", findings[0].detail)
                    item = package.module_map["mod"].header.items[0]
                    if direction == "defines":
                        self.assertEqual((None, "defines"), (item.direction, item.opener))
                    else:
                        self.assertEqual(direction, item.direction)


class NotationCase(PackageFixtures, unittest.TestCase):
    """One implements key, the default in every view, one pair opener, nothing stacked."""

    def raw(self, files: dict[str, str], *, modules: tuple[str, ...] = ("mod",)) -> Package:
        """Write source files exactly as given, past the fixture helper's marking."""

        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        root = Path(temporary.name)
        self.make({}, modules=modules, root=root)
        for relative, source in files.items():
            self.write(relative, source, root)
        return load_package(root)

    def structured(self, findings: list[Finding]) -> list[tuple[str, str, str, int]]:
        """Return structured findings by file and line, whatever order they sort in."""

        return sorted(
            ((finding.rule, finding.path, finding.subject, finding.line) for finding in findings),
            key=lambda record: (record[1], record[3]),
        )

    def relations(self, package: Package) -> tuple[set[str], dict[tuple[str, str], str], dict[tuple[str, str], list[str]]]:
        """Return self-implemented paths and each pair's interface and paired item names."""

        checker = _SemanticChecker(package, ())
        checker.run()
        names = {
            id(item): (source.path, item.name)
            for module in package.modules
            for source in module.files
            for item in source.items
        }
        self_implemented = {interface.source.path for interface in checker.model.self_implemented}
        pair_interfaces = {
            names[identity]: interface.name
            for (_path, identity), interface in checker.model.pair_interfaces.items()
        }
        pair_targets = {
            names[identity]: [target.name for target in targets]
            for (_path, identity), targets in checker.model.pair_targets.items()
        }
        return self_implemented, pair_interfaces, pair_targets

    def semantics(self, package: Package) -> list[tuple[str, str, str, str]]:
        """Return semantic findings as rule, path, subject and detail, in printed order."""

        return [
            (finding.rule, finding.path, finding.subject, finding.detail)
            for finding in self.findings(package)
        ]

    def test_retired_direction_openers_are_reported_and_read_as_the_default(self) -> None:
        header = """\
            +++
            kind = "consumer"
            +++
            Consumer.
            ## Structure
            ```
              implements:
                required    realization-required declaration
            ```
            ## Rules
            ```
              ensures:
                guaranteed    implementation guarantee
              ensures:
                second    another retired line
            ```
            """
        package = self.raw({"mod/mod.h.md": header, "mod/mod.body.md": add_explicit_pairs('+++\nimplements = ["default"]\n+++\nBody.\n', "default", "required", "guaranteed", "second")})
        self.assertEqual(
            [
                ("notation.retired-opener", "mod/mod.h.md", "implements", 7),
                ("notation.retired-opener", "mod/mod.h.md", "ensures", 12),
                ("notation.retired-opener", "mod/mod.h.md", "ensures", 14),
            ],
            self.structured(package.findings),
        )
        self.assertEqual(
            [("required", None, None), ("guaranteed", None, None), ("second", None, None)],
            [(item.name, item.direction, item.impl) for item in package.module_map["mod"].header.items],
        )
        self.assertEqual([], self.semantics(package))

        # Read as the default, the items are implementation-required.
        (package.root / "mod/mod.body.md").unlink()
        package = load_package(package.root)
        self.assertEqual(
            [(
                "semantic.implemented",
                "mod/mod.h.md",
                "mod",
                "consumer interface with implementation-required behavior has no explicit owning-body implementation",
            )],
            self.semantics(package),
        )

    def test_retired_pair_opener_and_its_stacked_ensures_read_as_one_pair(self) -> None:
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  thing    contract\n```\n',
                "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\nBody.\n## Structure\n```\n  impl [default]:\n  ensures:\n    thing    pair evidence\n```\n',
            }
        )
        self.assertEqual(
            [
                ("notation.retired-opener", "mod/mod.body.md", "impl [default]", 7),
                ("notation.retired-opener", "mod/mod.body.md", "ensures", 8),
            ],
            self.structured(package.findings),
        )
        body = package.module_map["mod"].body
        self.assertEqual([("thing", None, "default")], [(item.name, item.direction, item.impl) for item in body.items])
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        self_implemented, pair_interfaces, pair_targets = self.relations(package)
        self.assertEqual(set(), self_implemented)
        self.assertEqual({("mod/mod.body.md", "thing"): "mod"}, pair_interfaces)
        self.assertEqual({("mod/mod.body.md", "thing"): ["thing"]}, pair_targets)

    def test_retired_key_is_reported_once_and_read_as_self_implementation(self) -> None:
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained declaration\n  required    realization-required declaration\n```\n## Flow\n```\n  run    public algorithm\n```\n## Rules\n```\n  guarantee    public what and how\n```\n',
            }
        )
        self.assertEqual(
            [
                ("notation.retired-key", "mod/mod.h.md", "implementation", 3),
                ("notation.retired-opener", "mod/mod.h.md", "defines", 8),
            ],
            self.structured(package.findings),
        )
        items = package.module_map["mod"].header.items
        self.assertEqual(
            [("declared", None, "defines"), ("required", None, None), ("run", None, None), ("guarantee", None, None)],
            [(item.name, item.direction, item.opener) for item in items],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        self.assertEqual(({"mod/mod.h.md"}, {}, {}), self.relations(package))

        package = self.raw(
            {"mod/mod.h.md": '+++\nkind = "consumer"\nimplementation = "body"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained\n```\n'}
        )
        self.assertEqual(
            [("notation.retired-key", "mod/mod.h.md", "implementation", 3)],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))
        self.assertEqual((set(), {}, {}), self.relations(package))

        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n',
                "mod/mod.body.md": '+++\nimplementation = "self"\n+++\nBody.\n',
            }
        )
        self.assertEqual(
            [("notation.retired-key", "mod/mod.body.md", "implementation", 2)],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))

        package = self.raw({"mod/mod.h.md": '+++\nkind = "provider"\nimplementation = "self"\n+++\nProvider.\n'})
        self.assertEqual(
            [("notation.retired-key", "mod/mod.h.md", "implementation", 3)],
            self.structured(package.findings),
        )
        self.assertEqual(
            [(
                "semantic.implemented",
                "mod/mod.h.md",
                "mod",
                "a provider interface cannot declare self implementation",
            )],
            self.semantics(package),
        )

    def test_self_implementation_by_own_name_in_a_header_and_a_private_header(self) -> None:
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  thing    what and how\n```\n## Flow\n```\n  run    public algorithm\n```\n## Rules\n```\n  guarantee    public what and how\n```\n',
                "mod/api.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nNamed self interface.\n## Structure\n```\n  named    what and how\n```\n',
                "mod/secret.private.h.md": '+++\nkind = "consumer"\nimplements = ["secret"]\n+++\nPrivate self interface.\n## Structure\n```\n  hidden    what and how\n```\n',
                "mod/provider.h.md": '+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n  supplied    contract\n```\n',
                "mod/both.h.md": add_explicit_pairs('+++\nkind = "consumer"\nimplements = ["both", "provider"]\n+++\nSelf and provider.\n## Structure\n```\n  mapped    what and how\n```\n', "provider", "supplied"),
            }
        )
        self.assertEqual([], self.structured(package.findings))
        self.assertEqual([], self.semantics(package))
        self_implemented, _pair_interfaces, _pair_targets = self.relations(package)
        self.assertEqual(
            {"mod/mod.h.md", "mod/api.h.md", "mod/secret.private.h.md", "mod/both.h.md"},
            self_implemented,
        )
        checker = _SemanticChecker(package, ())
        checker.run()
        self.assertEqual(
            ["provider"],
            [interface.name for interface in checker.model.by_source["mod/both.h.md"].implements],
        )

    def test_implements_entries_that_name_another_consumer_or_repeat_are_errors(self) -> None:
        package = self.raw(
            {
                "mod/api.h.md": '+++\nkind = "consumer"\n+++\nAnother consumer.\n',
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nConsumer.\n',
            }
        )
        self.assertEqual([], self.structured(package.findings))
        self.assertEqual(
            [(
                "semantic.implementable",
                "mod/mod.h.md",
                "api",
                "an interface implements only a declared provider interface or itself",
            )],
            self.semantics(package),
        )
        self.assertEqual((set(), {}, {}), self.relations(package))

        package = self.raw(
            {"mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default", "default"]\n+++\nConsumer.\n'}
        )
        self.assertEqual(
            [(
                "semantic.implementable",
                "mod/mod.h.md",
                "default",
                "implements lists the same entry more than once",
            )],
            self.semantics(package),
        )
        self.assertEqual(({"mod/mod.h.md"}, {}, {}), self.relations(package))

        package = self.raw(
            {
                "mod/api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n  run    contract\n```\n',
                "mod/mod.h.md": '+++\nkind = "provider"\nimplements = ["api"]\n+++\nProvider.\n## Structure\n```\n  implements [api]:\n    run    mapping\n```\n',
            }
        )
        self.assertEqual(
            [
                ("semantic.provider-purity", "mod/mod.h.md", "api", "a provider interface cannot contain implementation pairs"),
                ("semantic.provider-purity", "mod/mod.h.md", "api", "a provider interface implements nothing"),
            ],
            self.semantics(package),
        )

        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  thing    what and how\n```\n',
                "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\nBody.\n',
            }
        )
        self.assertEqual(
            [(
                "semantic.implemented",
                "mod/mod.h.md",
                "mod",
                "self-implementing consumer interface also has an owning-body implementation",
            )],
            self.semantics(package),
        )

    def test_defines_stands_in_an_ordinary_interfaces_structure_alone(self) -> None:
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  thing    contract\n```\n',
                "mod/mod.body.md": add_explicit_pairs('+++\nimplements = ["default"]\n+++\nBody.\n## Structure\n```\n  defines:\n    local    implementation-local definition\n```\n', "default", "thing"),
            }
        )
        self.assertEqual(
            [("notation.retired-opener", "mod/mod.body.md", "defines", 7)],
            self.structured(package.findings),
        )
        self.assertEqual(
            [("local", None, "defines"), ("thing", None, None)],
            [(item.name, item.direction, item.opener) for item in package.module_map["mod"].body.items],
        )
        self.assertEqual([], self.semantics(package))

        package = self.raw(
            {"mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    invalid in a self interface\n```\n'}
        )
        self.assertEqual(
            [("notation.retired-opener", "mod/mod.h.md", "defines", 8)],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))
        self.assertEqual(
            [("declared", None, "defines")],
            [(item.name, item.direction, item.opener) for item in package.module_map["mod"].header.items],
        )

        package = self.raw(
            {"mod/mod.h.md": '+++\nkind = "provider"\n+++\nProvider.\n## Flow\n```\n  defines:\n    run    invalid declaration marker\n```\n'}
        )
        self.assertEqual(
            [("semantic.direction", "mod/mod.h.md", "run", "defines is not admitted in Flow")],
            self.semantics(package),
        )
        self.assertEqual(
            [("run", None, "defines")],
            [(item.name, item.direction, item.opener) for item in package.module_map["mod"].header.items],
        )

        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained declaration\n```\n',
                "mod/secret.private.h.md": '+++\nkind = "consumer"\n+++\nPrivate.\n## Structure\n```\n  defines:\n    hidden    self-contained declaration\n```\n',
            }
        )
        self.assertEqual([], self.structured(package.findings))
        self.assertEqual([], self.semantics(package))
        self.assertEqual(
            [("declared", "defines", None), ("hidden", "defines", None)],
            [
                (item.name, item.direction, item.opener)
                for module in package.modules
                if module.path == "mod"
                for source in module.files
                for item in source.items
            ],
        )

    def test_defines_in_a_self_interface_declared_by_implements_is_one_retired_opener(self) -> None:
        three = (
            "## Structure\n```\n  defines:\n"
            "    alpha    first declaration\n    beta     second declaration\n    gamma    third declaration\n```\n"
        )
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n' + three,
                "mod/api.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nNamed.\n' + three,
                "mod/secret.private.h.md": '+++\nkind = "consumer"\nimplements = ["secret"]\n+++\nPrivate.\n' + three,
                "mod/aliased.h.md": '+++\nkind = "consumer"\nimplements = ["me"]\n[aliases]\nme = "mod.aliased"\n+++\nAliased.\n' + three,
            }
        )
        paths = ["mod/aliased.h.md", "mod/api.h.md", "mod/mod.h.md", "mod/secret.private.h.md"]
        lines = {"mod/aliased.h.md": 10}
        self.assertEqual(
            [("notation.retired-opener", path, "defines", lines.get(path, 8)) for path in paths],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))
        self.assertEqual(
            {
                path: [("alpha", None, None, "defines"), ("beta", None, None, "defines"), ("gamma", None, None, "defines")]
                for path in paths
            },
            {
                source.path: [(item.name, item.direction, item.impl, item.opener) for item in source.items]
                for module in package.modules
                for source in module.files
                if source.path in paths
            },
        )
        self_implemented, pair_interfaces, pair_targets = self.relations(package)
        self.assertEqual(set(paths), self_implemented)
        self.assertEqual(({}, {}), (pair_interfaces, pair_targets))

        # A baseline in the same spelling is read as the default and contributes nothing.
        baseline = load_package(package.root, baseline=True)
        self.assertEqual([], self.structured(baseline.findings))
        self.assertEqual([], [str(finding) for finding in semantic_findings(baseline)])
        self.assertEqual(
            [("alpha", None, "defines"), ("beta", None, "defines"), ("gamma", None, "defines")],
            [(item.name, item.direction, item.opener) for item in baseline.module_map["mod"].header.items],
        )
        self.assertEqual(
            [("notation.retired-opener", path, "defines", lines.get(path, 8)) for path in paths],
            self.structured(check_package(package, baseline)),
        )

        # The retired key's spelling is reported the same way, once per line.
        package = self.raw(
            {"mod/mod.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n' + three}
        )
        self.assertEqual(
            [
                ("notation.retired-key", "mod/mod.h.md", "implementation", 3),
                ("notation.retired-opener", "mod/mod.h.md", "defines", 8),
            ],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))

    def test_defines_outside_structure_in_a_self_interface_is_one_retired_opener(self) -> None:
        blocks = {
            "Flow": "## Flow\n```\n  defines:\n    alpha    first action\n    beta     second action\n    gamma    third action\n```\n",
            "Rules": "## Rules\n```\n  defines:\n    alpha    first rule\n    beta     second rule\n    gamma    third rule\n```\n",
        }
        fronts = {
            "implements": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n',
            "retired key": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n',
        }
        retired_key = (
            "mod/mod.h.md:3: error notation.retired-key implementation: retired front-matter key; "
            "a header or private header declares self implementation by naming its own interface in implements"
        )
        retired_opener = (
            "mod/mod.h.md:8: error notation.retired-opener defines: line 8: retired opener in a self "
            "interface or a body; remove the line and leave its items unmarked"
        )
        for view, block in blocks.items():
            for spelling, front in fronts.items():
                with self.subTest(view=view, self_implementation=spelling):
                    package = self.raw({"mod/mod.h.md": front + block})
                    expected = [retired_key, retired_opener] if spelling == "retired key" else [retired_opener]
                    self.assertEqual(expected, [str(finding) for finding in package.findings])
                    self.assertEqual([], self.semantics(package))
                    self.assertEqual(expected, [str(finding) for finding in check_package(package)])
                    self.assertEqual(
                        [(name, None, None, "defines") for name in ("alpha", "beta", "gamma")],
                        [
                            (item.name, item.direction, item.impl, item.opener)
                            for item in package.module_map["mod"].header.items
                        ],
                    )
                    self.assertEqual(({"mod/mod.h.md"}, {}, {}), self.relations(package))

    def test_defines_outside_structure_is_retired_in_every_self_interface_and_in_a_dependency(self) -> None:
        flow = "## Flow\n```\n  defines:\n    alpha    first action\n    beta     second action\n    gamma    third action\n```\n"
        rules = "## Rules\n```\n  defines:\n    alpha    first rule\n    beta     second rule\n    gamma    third rule\n```\n"
        package = self.raw(
            {
                "demo.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nRoot.\n' + rules,
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["mod.default"]\n+++\nConsumer.\n' + flow,
                "mod/api.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nNamed.\n' + rules,
                "mod/secret.private.h.md": '+++\nkind = "consumer"\nimplements = ["me"]\n[aliases]\nme = "mod.secret"\n+++\nPrivate.\n' + flow,
                "mod/both.h.md": '+++\nkind = "consumer"\nimplementation = "self"\nimplements = ["both"]\n+++\nBoth.\n' + rules,
            }
        )
        paths = ["demo.h.md", "mod/api.h.md", "mod/both.h.md", "mod/mod.h.md", "mod/secret.private.h.md"]
        expected = [
            ("notation.retired-opener", "demo.h.md", "defines", 8),
            ("notation.retired-opener", "mod/api.h.md", "defines", 8),
            ("notation.retired-key", "mod/both.h.md", "implementation", 3),
            ("notation.retired-opener", "mod/both.h.md", "defines", 9),
            ("notation.retired-opener", "mod/mod.h.md", "defines", 8),
            ("notation.retired-opener", "mod/secret.private.h.md", "defines", 10),
        ]
        self.assertEqual(expected, self.structured(package.findings))
        self.assertEqual([], self.semantics(package))
        self.assertEqual(expected, self.structured(check_package(package)))
        self.assertEqual(
            {path: [(name, None, None, "defines") for name in ("alpha", "beta", "gamma")] for path in paths},
            {
                source.path: [(item.name, item.direction, item.impl, item.opener) for item in source.items]
                for module in package.modules
                for source in module.files
                if source.path in paths
            },
        )
        self_implemented, pair_interfaces, pair_targets = self.relations(package)
        self.assertEqual(set(paths), self_implemented)
        self.assertEqual(({}, {}), (pair_interfaces, pair_targets))

        # A supplied dependency's own self interface is read the same way.
        dependency = self.dependency(
            "base", {"self.h.md": '+++\nkind = "consumer"\nimplements = ["self"]\n+++\nSelf.\n' + flow}
        )
        self.write(
            "package.quoll.toml",
            f'id = "{PID}"\nedition = "0.8.0"\ndescription = "Demo."\n'
            'dependencies = ["pkg:quoll/example.com/base@v1.0.0"]\n',
            package.root,
        )
        package = load_package(package.root)
        self.assertEqual([], self.findings(package, dependency))
        self.assertEqual(
            [*expected, ("notation.retired-opener", "self.h.md", "defines", 8)],
            self.structured(check_package(package, dependency_packages=(dependency,))),
        )

    def test_defines_outside_structure_outside_a_self_interface_keeps_its_reading(self) -> None:
        blocks = {
            "Flow": "## Flow\n```\n  defines:\n    alpha    first action\n    beta     second action\n    gamma    third action\n```\n",
            "Rules": "## Rules\n```\n  defines:\n    alpha    first rule\n    beta     second rule\n    gamma    third rule\n```\n",
        }
        header = '+++\nkind = "consumer"\n+++\nConsumer.\n'
        body = '+++\nimplements = ["default"]\n+++\nBody.\n'
        default = [(name, None, None, "defines") for name in ("alpha", "beta", "gamma")]
        for view, block in blocks.items():
            with self.subTest(view=view, source="an interface that is not self"):
                package = self.raw({"mod/mod.h.md": header + block, "mod/mod.body.md": add_explicit_pairs(body, "default", "alpha", "beta", "gamma")})
                self.assertEqual([], self.structured(package.findings))
                self.assertEqual(
                    [
                        ("semantic.direction", "mod/mod.h.md", name, f"defines is not admitted in {view}")
                        for name in ("alpha", "beta", "gamma")
                    ],
                    self.semantics(package),
                )
                self.assertEqual(
                    default,
                    [
                        (item.name, item.direction, item.impl, item.opener)
                        for item in package.module_map["mod"].header.items
                    ],
                )
            with self.subTest(view=view, source="a body"):
                # In a body `defines:` is retired notation in every view: one error
                # per opener line, its items read as the default, and no per-item
                # finding.
                package = self.raw({"mod/mod.h.md": header, "mod/mod.body.md": body + block})
                self.assertEqual(
                    [("notation.retired-opener", "mod/mod.body.md", "defines", 7)],
                    self.structured(package.findings),
                )
                self.assertEqual([], self.semantics(package))
                self.assertEqual(
                    default,
                    [
                        (item.name, item.direction, item.impl, item.opener)
                        for item in package.module_map["mod"].body.items
                    ],
                )

        # Structure is unchanged: admitted in an ordinary interface, retired
        # notation in a self interface, in either spelling, and in a body.
        structure = "## Structure\n```\n  defines:\n    alpha    first declaration\n    beta     second declaration\n    gamma    third declaration\n```\n"
        package = self.raw({"mod/mod.h.md": header + structure})
        self.assertEqual([], self.structured(package.findings))
        self.assertEqual([], self.semantics(package))
        self.assertEqual(
            [(name, "defines", None, None) for name in ("alpha", "beta", "gamma")],
            [(item.name, item.direction, item.impl, item.opener) for item in package.module_map["mod"].header.items],
        )
        fronts = {
            "implements": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n',
            "retired key": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n',
        }
        for spelling, front in fronts.items():
            with self.subTest(view="Structure", self_implementation=spelling):
                package = self.raw({"mod/mod.h.md": front + structure})
                expected = [("notation.retired-opener", "mod/mod.h.md", "defines", 8)]
                if spelling == "retired key":
                    expected.insert(0, ("notation.retired-key", "mod/mod.h.md", "implementation", 3))
                self.assertEqual(expected, self.structured(package.findings))
                self.assertEqual([], self.semantics(package))
                self.assertEqual(
                    default,
                    [
                        (item.name, item.direction, item.impl, item.opener)
                        for item in package.module_map["mod"].header.items
                    ],
                )
        package = self.raw({"mod/mod.h.md": header, "mod/mod.body.md": body + structure})
        self.assertEqual(
            [("notation.retired-opener", "mod/mod.body.md", "defines", 7)],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))

    def test_an_ordinary_interface_including_a_self_interface_needs_no_owning_body(self) -> None:
        secret = '+++\nkind = "consumer"\nimplements = ["secret"]\n+++\nPrivate.\n## Structure\n```\n  hidden    what and how\n```\n'
        consumer = '+++\nkind = "consumer"\nincludes = ["secret"]\n+++\nConsumer.\n'
        body = '+++\nimplements = ["default"]\n+++\nBody.\n'
        no_body = "consumer interface with implementation-required behavior has no explicit owning-body implementation"
        cases = {
            "included items only": (consumer, [], []),
            "own defines item": (
                consumer + "## Structure\n```\n  defines:\n    own    a self-contained declaration of its own\n```\n",
                [],
                [],
            ),
            "own unmarked item": (
                consumer + "## Structure\n```\n  own    a declaration of its own that an implementation must supply\n```\n",
                [],
                [("semantic.implemented", "mod/mod.h.md", "mod", no_body)],
            ),
            "owning body": (consumer, [("mod/mod.body.md", body)], []),
        }
        for label, (header, extra, expected) in cases.items():
            with self.subTest(label=label):
                package = self.raw({"mod/mod.h.md": header, "mod/secret.private.h.md": secret, **dict(extra)})
                self.assertEqual([], self.structured(package.findings))
                self.assertEqual(expected, self.semantics(package))

        # An ordinary included interface with unmarked items is unaffected.
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nincludes = ["base"]\n+++\nConsumer.\n',
                "mod/base.h.md": '+++\nkind = "consumer"\n+++\nBase.\n## Structure\n```\n  shared    realization-required declaration\n```\n',
            }
        )
        self.assertEqual(
            [
                ("semantic.implemented", "mod/base.h.md", "base", no_body),
                ("semantic.implemented", "mod/mod.h.md", "mod", no_body),
            ],
            self.semantics(package),
        )

        # A self interface including a self interface is clean.
        package = self.raw(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\nincludes = ["secret"]\n+++\nConsumer.\n',
                "mod/secret.private.h.md": secret,
            }
        )
        self.assertEqual([], self.structured(package.findings))
        self.assertEqual([], self.semantics(package))

        # The retired spelling of the included self interface yields only its retired errors.
        package = self.raw(
            {
                "mod/mod.h.md": consumer,
                "mod/secret.private.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nPrivate.\n## Structure\n```\n  defines:\n    hidden    what and how\n```\n',
            }
        )
        self.assertEqual(
            [
                ("notation.retired-key", "mod/secret.private.h.md", "implementation", 3),
                ("notation.retired-opener", "mod/secret.private.h.md", "defines", 8),
            ],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))

    def test_a_retired_pair_opener_stacked_with_a_marker_reads_as_the_marker_alone(self) -> None:
        header = (
            '+++\nkind = "consumer"\n+++\nConsumer.\n'
            "## Structure\n```\n  open:\n    thing    contract\n```\n"
            "## Flow\n```\n  open:\n    run    action\n```\n"
            "## Rules\n```\n  open:\n    caller    consumer obligation\n```\n"
        )
        stacks = {
            "pair over requires": (
                "Rules",
                "  impl [default]:\n  requires:\n    caller    pair evidence\n",
                [("notation.retired-opener", "mod/mod.body.md", "impl [default]", 7)],
                ("requires", None, None),
            ),
            "requires over pair": (
                "Rules",
                "  requires:\n  impl [default]:\n    caller    pair evidence\n",
                [("notation.retired-opener", "mod/mod.body.md", "impl [default]", 8)],
                ("requires", None, None),
            ),
            "pair over open": (
                "Flow",
                "  impl [default]:\n  open:\n    run    pair evidence\n",
                [("notation.retired-opener", "mod/mod.body.md", "impl [default]", 7)],
                ("open", None, None),
            ),
            "open over pair": (
                "Flow",
                "  open:\n  impl [default]:\n    run    pair evidence\n",
                [("notation.retired-opener", "mod/mod.body.md", "impl [default]", 8)],
                ("open", None, None),
            ),
            "pair over defines": (
                "Structure",
                "  impl [default]:\n  defines:\n    thing    pair evidence\n",
                [
                    ("notation.retired-opener", "mod/mod.body.md", "impl [default]", 7),
                    ("notation.retired-opener", "mod/mod.body.md", "defines", 8),
                ],
                (None, None, "defines"),
            ),
        }
        for label, (view, block, retired, shape) in stacks.items():
            with self.subTest(stack=label):
                package = self.raw(
                    {
                        "mod/mod.h.md": header,
                        "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\nBody.\n'
                        + f"## {view}\n```\n{block}```\n",
                    }
                )
                self.assertEqual(retired, self.structured(package.findings))
                self.assertEqual([], self.semantics(package))
                item = package.module_map["mod"].body.items[0]
                self.assertEqual(shape, (item.direction, item.impl, item.opener))
                self.assertEqual((set(), {}, {}), self.relations(package))

        # A retired pair opener stacked with a retired marker still reads as the pair alone.
        package = self.raw(
            {
                "mod/mod.h.md": header,
                "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\nBody.\n'
                + "## Rules\n```\n  impl [default]:\n  ensures:\n    caller    pair evidence\n```\n",
            }
        )
        self.assertEqual(
            [
                ("notation.retired-opener", "mod/mod.body.md", "impl [default]", 7),
                ("notation.retired-opener", "mod/mod.body.md", "ensures", 8),
            ],
            self.structured(package.findings),
        )
        self.assertEqual([], self.semantics(package))
        self.assertEqual(
            [("caller", None, "default")],
            [(item.name, item.direction, item.impl) for item in package.module_map["mod"].body.items],
        )
        _self_implemented, pair_interfaces, pair_targets = self.relations(package)
        self.assertEqual({("mod/mod.body.md", "caller"): "mod"}, pair_interfaces)
        self.assertEqual({("mod/mod.body.md", "caller"): ["caller"]}, pair_targets)

        # A current pair opener stacked with a marker stays an error.
        package = self.raw(
            {
                "mod/api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n## Flow\n```\n  run    contract\n```\n',
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\nConsumer.\n'
                + "## Flow\n```\n  implements [api]:\n  open:\n    run    conflicting accounts\n```\n",
            }
        )
        self.assertEqual(
            [("semantic.responsibility", "mod/mod.h.md", "run", "an unsettled open item cannot also have a pair")],
            self.semantics(package),
        )
        item = next(
            item
            for source in package.module_map["mod"].files
            if source.path == "mod/mod.h.md"
            for item in source.items
        )
        self.assertEqual(("open", "api"), (item.direction, item.impl))

    def test_pair_opener_stands_in_every_view_of_a_body_and_a_public_header(self) -> None:
        for view in ("Structure", "Flow", "Rules"):
            with self.subTest(owner="body", view=view):
                package = self.raw(
                    {
                        "mod/mod.h.md": f'+++\nkind = "consumer"\n+++\nConsumer.\n## {view}\n```\n  run    contract\n```\n',
                        "mod/mod.body.md": f'+++\nimplements = ["default"]\n+++\nBody.\n## {view}\n```\n  implements [default]:\n    run    pair evidence\n```\n',
                    }
                )
                self.assertEqual([], self.structured(package.findings))
                self.assertEqual([], self.semantics(package))
                body = package.module_map["mod"].body
                self.assertEqual(
                    [("run", None, "default", view)],
                    [(item.name, item.direction, item.impl, item.view) for item in body.items],
                )
                self_implemented, pair_interfaces, pair_targets = self.relations(package)
                self.assertEqual(set(), self_implemented)
                self.assertEqual({("mod/mod.body.md", "run"): "mod"}, pair_interfaces)
                self.assertEqual({("mod/mod.body.md", "run"): ["run"]}, pair_targets)

            with self.subTest(owner="public header", view=view):
                package = self.raw(
                    {
                        "mod/api.h.md": f'+++\nkind = "provider"\n+++\nProvider.\n## {view}\n```\n  run    contract\n```\n',
                        "mod/mod.h.md": f'+++\nkind = "consumer"\nimplements = ["api"]\n+++\nConsumer.\n## {view}\n```\n  implements [api]:\n    run    mapping\n```\n',
                    }
                )
                self.assertEqual([], self.structured(package.findings))
                self.assertEqual([], self.semantics(package))
                source = next(source for source in package.module_map["mod"].files if source.path == "mod/mod.h.md")
                self.assertEqual(
                    [("run", None, "api", view)],
                    [(item.name, item.direction, item.impl, item.view) for item in source.items],
                )
                self_implemented, pair_interfaces, pair_targets = self.relations(package)
                self.assertEqual(set(), self_implemented)
                self.assertEqual({("mod/mod.h.md", "run"): "api"}, pair_interfaces)
                self.assertEqual({("mod/mod.h.md", "run"): ["run"]}, pair_targets)

    def test_a_baseline_in_the_retired_notation_contributes_no_finding(self) -> None:
        retired = {
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained declaration\n```\n## Flow\n```\n  run    public algorithm\n```\n',
            "mod/other.h.md": '+++\nkind = "consumer"\n+++\nOther.\n## Structure\n```\n  implements:\n    thing    realization required\n```\n## Rules\n```\n  ensures:\n    guarantee    implementation guarantee\n```\n',
            "mod/other.body.md": '+++\nimplements = ["other"]\n+++\nBody.\n## Structure\n```\n  impl [other]:\n    thing    pair evidence\n```\n## Rules\n```\n  impl [other]:\n  ensures:\n    guarantee    pair evidence\n```\n',
        }
        migrated = {
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  declared    self-contained declaration\n```\n## Flow\n```\n  run    public algorithm\n```\n',
            "mod/other.h.md": '+++\nkind = "consumer"\n+++\nOther.\n## Structure\n```\n  thing    realization required\n```\n## Rules\n```\n  guarantee    implementation guarantee\n```\n',
            "mod/other.body.md": '+++\nimplements = ["other"]\n+++\nBody.\n## Structure\n```\n  implements [other]:\n    thing    pair evidence\n```\n## Rules\n```\n  implements [other]:\n    guarantee    pair evidence\n```\n',
        }
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        baseline_root = Path(temporary.name)
        self.make(retired, root=baseline_root, modules=("mod",))
        for relative, source in retired.items():
            self.write(relative, source, baseline_root)
        baseline = load_package(baseline_root, baseline=True)
        self.assertEqual([], self.structured(baseline.findings))
        self.assertEqual([], [str(finding) for finding in semantic_findings(baseline)])

        current = self.raw(migrated)
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline)])

        # A current tree still in the retired notation is not silenced by it.
        unmigrated = self.raw(retired)
        self.assertEqual(
            [
                ("notation.retired-key", "mod/mod.h.md", "implementation", 3),
                ("notation.retired-opener", "mod/mod.h.md", "defines", 8),
                ("notation.retired-opener", "mod/other.body.md", "impl [other]", 7),
                ("notation.retired-opener", "mod/other.body.md", "impl [other]", 12),
                ("notation.retired-opener", "mod/other.body.md", "ensures", 13),
                ("notation.retired-opener", "mod/other.h.md", "implements", 7),
                ("notation.retired-opener", "mod/other.h.md", "ensures", 12),
            ],
            self.structured(check_package(unmigrated, baseline)),
        )


class RequiredPairCompletenessCase(PackageFixtures, unittest.TestCase):
    def test_owning_body_requires_every_unmarked_standard_item_but_not_exceptions(self) -> None:
        header = """\
            +++
            kind = "consumer"
            +++
            Consumer.
            ## Structure
            ```
              paired     explicitly accounted
              required   missing account
              defines:
                declared    self-contained
              open:
                pending    unsettled
            ```
            ## Flow
            ```
              run    missing action account
              open:
                possible    unsettled action
            ```
            ## Rules
            ```
              guaranteed    missing guarantee account
              requires:
                caller    consumer obligation
            ```
            ## Vendor View
            ```
              opaque    no standard pair responsibility
            ```
            """
        body = """\
            +++
            implements = ["default"]
            +++
            Body.
            ## Structure
            ```
              implements [default]:
                paired    explicit account
            ```
            """
        package = self.make({"mod/mod.h.md": header, "mod/mod.body.md": body})
        findings = self.findings(package)
        self.assertEqual(
            {"guaranteed", "required", "run"},
            {finding.subject for finding in findings if finding.rule == "semantic.paired"},
        )
        self.assertEqual(3, len(findings), [str(finding) for finding in findings])
        self.assertTrue(all("owning body of mod" in finding.detail for finding in findings))

        complete = body.replace(
            "                paired    explicit account\n",
            "                paired      explicit account\n"
            "                required    supplied account\n"
            "                run         supplied action account\n"
            "                guaranteed  supplied guarantee account\n",
        )
        package = self.make({"mod/mod.h.md": header, "mod/mod.body.md": complete})
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_public_consumer_requires_each_provider_item_across_distinct_providers(self) -> None:
        providers = {
            "mod/api.h.md": """\
                +++
                kind = "provider"
                +++
                API.
                ## Structure
                ```
                  run    required promise
                  defines:
                    declared    self-contained
                  open:
                    pending    unsettled
                ```
                ## Rules
                ```
                  requires:
                    caller    consumer obligation
                ```
                ## Vendor View
                ```
                  opaque    no standard pair responsibility
                ```
                """,
            "mod/other.h.md": '+++\nkind = "provider"\n+++\nOther.\n## Structure\n```\n  run    required promise\n```\n',
        }
        consumer = """\
            +++
            kind = "consumer"
            implements = ["api", "other"]
            +++
            Consumer.
            ## Structure
            ```
              implements [api]:
                run    explicit api account
            ```
            """
        package = self.make({**providers, "mod/mod.h.md": consumer})
        findings = self.findings(package)
        self.assertEqual(
            [("semantic.paired", "run")],
            [(finding.rule, finding.subject) for finding in findings],
            [str(finding) for finding in findings],
        )
        self.assertIn("consumer interface mod", findings[0].detail)

        complete = consumer.replace(
            "                run    explicit api account\n",
            "                run    explicit api account\n"
            "              implements [other]:\n"
            "                run    explicit other account\n",
        )
        package = self.make({**providers, "mod/mod.h.md": complete})
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_self_included_self_action_free_and_complete_qualified_pairs_need_none(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nSelf.\n## Flow\n```\n  run    self supplied algorithm\n```\n',
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        package = self.make({
            "mod/mod.h.md": '+++\nkind = "consumer"\nincludes = ["secret"]\n+++\nConsumer.\n',
            "mod/secret.private.h.md": '+++\nkind = "consumer"\nimplements = ["secret"]\n+++\nSelf secret.\n## Structure\n```\n  hidden    included self-supplied item\n```\n',
            "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\nBody with no required local items.\n',
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        package = self.make({
            "mod/mod.h.md": """\
                +++
                kind = "consumer"
                +++
                Action-free consumer.
                ## Structure
                ```
                  defines:
                    declared    self-contained
                  open:
                    pending    unsettled
                ```
                ## Rules
                ```
                  requires:
                    caller    consumer obligation
                ```
                ## Vendor View
                ```
                  opaque    no standard responsibility
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])


class RelationCase(PackageFixtures, unittest.TestCase):
    def test_inclusion_cycle(self) -> None:
        package = self.make(
            {
                "a/a.h.md": '+++\nincludes = ["b.default"]\n+++\nA.\n',
                "b/b.h.md": '+++\nincludes = ["a.default"]\n+++\nB.\n',
            },
            modules=("a", "b"),
        )
        self.assert_rule(self.findings(package), "semantic.includes-cycle", 2)

    def test_interface_reference_cycle(self) -> None:
        package = self.make(
            {
                "a/a.h.md": "## Structure\n```\n  x    [b.x]\n```\n",
                "b/b.h.md": "## Structure\n```\n  x    [a.x]\n```\n",
            },
            modules=("a", "b"),
        )
        self.assert_rule(self.findings(package), "semantic.interface-cycle", 2)

    def test_mixed_inclusion_reference_cycle_uses_one_diagnostic_per_interface(self) -> None:
        package = self.make(
            {
                "a/a.h.md": '+++\nincludes = ["b.default"]\n+++\nA.\n',
                "b/b.h.md": "## Structure\n```\n  x    [a.default]\n```\n",
            },
            modules=("a", "b"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.interface-cycle", 2)
        self.assertNotIn("semantic.includes-cycle", {finding.rule for finding in findings})

    def test_interface_self_reference_cycle_is_detected(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  x    [default]\n```\n",
        })
        self.assert_rule(self.findings(package), "semantic.interface-cycle", 1)

    def test_item_to_own_interface_edges_do_not_form_interface_cycles(self) -> None:
        package = self.make(
            {
                "demo.h.md": "## Structure\n```\n  root item    [root item]\n```\n",
                "api.h.md": "## Structure\n```\n  choice    meaning\n  choose    [choice]\n```\n",
                "mod/mod.h.md": "## Structure\n```\n  local    meaning\n  use    [local]\n```\n",
            }
        )
        findings = self.findings(package)
        self.assertNotIn("semantic.interface-cycle", {finding.rule for finding in findings})
        self.assertNotIn("semantic.includes-cycle", {finding.rule for finding in findings})

    def test_interface_self_inclusion_cycle_is_detected(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nincludes = ["default"]\n+++\nModule.\n',
        })
        self.assert_rule(self.findings(package), "semantic.includes-cycle", 1)

    def test_included_item_collision_is_ambiguous(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                includes = ["one", "two"]
                +++
                ## Structure
                ```
                  use    [thing]
                ```
                """,
            "mod/one.h.md": "## Structure\n```\n  thing    one\n```\n",
            "mod/two.h.md": "## Structure\n```\n  thing    two\n```\n",
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.ambiguous", 1)
        self.assert_rule(findings, "semantic.unique-names")

    def test_qualified_local_default_item_collision_is_ambiguous(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nincludes = ["one", "two"]\n+++\nModule.\n',
            "mod/one.h.md": "## Structure\n```\n  thing    one\n```\n",
            "mod/two.h.md": "## Structure\n```\n  thing    two\n```\n",
            "inspect.private.h.md": "A [mod.thing].\n",
        })
        self.assert_rule(self.findings(package), "semantic.ambiguous", 1)

    def test_qualified_dependency_default_item_collision_is_ambiguous(self) -> None:
        dependency = self.dependency("external", {
            "external.h.md": '+++\nincludes = ["one", "two"]\n[exposes]\ndefault = "default"\n+++\nPublic.\n',
            "one.h.md": "## Structure\n```\n  thing    one\n```\n",
            "two.h.md": "## Structure\n```\n  thing    two\n```\n",
        })
        package = self.make(
            {"mod/mod.h.md": "An [external.default.thing].\n"},
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assert_rule(self.findings(package, dependency), "semantic.ambiguous", 1)

    def test_impl_must_land_on_implemented_interface(self) -> None:
        package = self.make({
            "mod/api.h.md": "## Structure\n```\n  run    contract\n```\n",
            "mod/mod.body.md": """\
                ## Flow
                ```
                  implements [api]:
                    run    implementation
                ```
                """,
        })
        self.assert_rule(self.findings(package), "semantic.relations", 1)

    def test_pair_requires_same_named_interface_item(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  run    contract\n```\n",
            "mod/mod.body.md": """\
                ## Flow
                ```
                  implements [default]:
                    other    implementation
                ```
                """,
        })
        # The wrong-named pair does not account for the required run item.
        self.assert_rule(self.findings(package), "semantic.paired", 2)
    def test_duplicate_pairs_use_resolved_interface_identity(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  run    contract\n```\n",
            "mod/mod.body.md": """\
                ## Flow
                ```
                  implements [default]:
                    run    first
                  implements [mod.default]:
                    run    second
                ```
                """,
        })
        self.assert_rule(self.findings(package), "semantic.unique-names", 1)

    def test_pairs_with_genuinely_different_interfaces_remain_valid(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  run    default contract\n```\n",
            "mod/api.h.md": "## Structure\n```\n  run    api contract\n```\n",
            "mod/mod.body.md": """\
                +++
                implements = ["api"]
                +++
                ## Flow
                ```
                  implements [default]:
                    run    first
                  implements [api]:
                    run    second
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])


class ProviderImplementationCase(PackageFixtures, unittest.TestCase):
    def test_consumer_publicly_implements_provider_with_closed_change_evidence(self) -> None:
        package = self.make({
            "mod/api.h.md": """\
                +++
                kind = "provider"
                +++
                ## Structure
                ```
                  run    contract
                ```
                """,
            "mod/mod.h.md": """\
                +++
                kind = "consumer"
                                implements = ["api"]
                +++
                ## Structure
                ```
                  local    meaning
                  implements [api]:
                    run    [local]
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertTrue(evidence.complete)
        self.assertIn("implements", {site.context for site in evidence.sites})
        self.assertIn("impl", {site.context for site in evidence.sites})

    def test_public_pair_items_resolve_as_consumer_and_provider_halves(self) -> None:
        package = self.make({
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    contract\n```\n',
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\n## Structure\n```\n  implements [api]:\n    run    mapping\n```\n',
            "inspect/inspect.h.md": "A [mod.run].\n",
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nincludes = ["mod.default"]\n+++\nIncluded [consumer.run].\n',
        }, modules=("mod", "consumer", "inspect"))
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        targets = {site.target for site in evidence.sites if site.reference in {"mod.run", "consumer.run"}}
        self.assertEqual({
            f"{PID}:item:mod:mod:run",
            f"{PID}:item:mod:api:run",
        }, targets)

    def test_provider_implements_nothing_and_consumers_are_not_external_targets(self) -> None:
        cases = (
            ("provider", "provider", "provider-purity"),
            ("consumer", "consumer", "implementable"),
        )
        for owner_kind, target_kind, rule in cases:
            with self.subTest(owner_kind=owner_kind, target_kind=target_kind):
                package = self.make({
                    "mod/api.h.md": f'+++\nkind = "{target_kind}"\n+++\nAPI.\n',
                    "mod/other.h.md": '+++\nkind = "provider"\n+++\nOther.\n',
                    "mod/mod.h.md": f'+++\nkind = "{owner_kind}"\nimplements = ["api"]\n+++\nModule.\n',
                })
                self.assert_rule(self.findings(package), f"semantic.{rule}", 1)

        package = self.make({
            "mod/api.h.md": '+++\nkind = "consumer"\n+++\nAPI.\n',
            "consumer/consumer.body.md": '+++\nimplements = ["mod.api"]\n+++\nBody.\n',
        }, modules=("mod", "consumer"))
        self.assert_rule(self.findings(package), "semantic.implementable", 1)

    def test_includes_requires_matching_interface_kind(self) -> None:
        for owner_kind, target_kind in (("consumer", "provider"), ("provider", "consumer")):
            with self.subTest(owner_kind=owner_kind, target_kind=target_kind):
                package = self.make({
                    "mod/api.h.md": f'+++\nkind = "{target_kind}"\n+++\nAPI.\n',
                    "mod/mod.h.md": f'+++\nkind = "{owner_kind}"\nincludes = ["api"]\n+++\nModule.\n',
                })
                self.assert_rule(self.findings(package), "semantic.includable", 1)

        for kind in ("consumer", "provider"):
            with self.subTest(valid_kind=kind):
                package = self.make({
                    "mod/api.h.md": f'+++\nkind = "{kind}"\n+++\n## Structure\n```\n  run    contract\n```\n',
                    "mod/mod.h.md": f'+++\nkind = "{kind}"\nincludes = ["api"]\n+++\nModule.\n',
                })
                self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_public_pair_validation_and_duplicate_identity(self) -> None:
        base = {
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    contract\n```\n',
            "mod/other.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    other contract\n```\n',
        }
        package = self.make({
            **base,
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\n## Structure\n```\n  implements [other]:\n    run    mapping\n```\n',
        })
        self.assert_rule(self.findings(package), "semantic.relations", 1)

        package = self.make({
            **base,
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\n## Structure\n```\n  implements [api]:\n    other    mapping\n```\n',
        })
        # The mismatched pair and the still-missing required run pair are distinct.
        self.assert_rule(self.findings(package), "semantic.paired", 2)

        package = self.make({
            **base,
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api"]\n+++\n## Structure\n```\n  implements [api]:\n    run    first\n  implements [mod.api]:\n    run    second\n```\n',
        })
        self.assert_rule(self.findings(package), "semantic.unique-names", 1)

        package = self.make({
            **base,
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api", "other"]\n+++\n## Structure\n```\n  implements [api]:\n    run    first\n  implements [other]:\n    run    second\n```\n',
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_same_named_public_pairs_remain_distinct_and_unqualified_lookup_is_ambiguous(self) -> None:
        package = self.make({
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    contract\n```\n',
            "mod/other.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    other contract\n```\n',
            "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["api", "other"]\n+++\n## Structure\n```\n  implements [api]:\n    run    first\n  implements [other]:\n    run    second\n```\n',
            "inspect/inspect.h.md": "An ambiguous [mod.run].\n",
        }, modules=("mod", "inspect"))
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.ambiguous", 1)
        self.assertNotIn("semantic.unique-names", {finding.rule for finding in findings})

    def test_public_pair_does_not_legalize_an_unpaired_duplicate_name(self) -> None:
        package = self.make({
            "mod/api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n  run    contract\n```\n',
            "mod/mod.h.md": """\
                +++
                kind = "consumer"
                implements = ["api"]
                +++
                Consumer.
                ## Structure
                ```
                  open:
                    run    unsettled unpaired item
                  implements [api]:
                    run    pair mapping
                ```
                """,
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.unique-names", 1)
        self.assertIn("public pairs and unpaired items", findings[0].detail)

    def test_owning_module_may_implement_its_consumer_default(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\nkind = "consumer"\n+++\n## Structure\n```\n  run    contract\n```\n',
            "mod/mod.body.md": '+++\nimplements = ["default"]\n+++\n## Flow\n```\n  implements [default]:\n    run    implementation\n```\n',
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_provider_cannot_contain_public_pairs(self) -> None:
        package = self.make({
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  implements [api]:\n    run    invalid\n```\n',
        })
        self.assert_rule(self.findings(package), "semantic.provider-purity", 1)

    def test_public_openers_add_no_ordinary_use_but_mapping_references_do(self) -> None:
        for statement, expects_use in (("mapping", False), ("[provider.api.run]", True)):
            with self.subTest(statement=statement):
                package = self.make({
                    "demo.body.md": """\
                        ## Rules
                        ```
                          consumer alone    [module] providing [consumer.default] [uses] no [interface]
                        ```
                        """,
                    "model/model.h.md": "## Structure\n```\n  module    unit\n  uses    consumption\n  interface    contract\n```\n",
                    "provider/api.h.md": '+++\nkind = "provider"\n"module lead" = true\n+++\n## Structure\n```\n  run    contract\n```\n',
                    "consumer/consumer.h.md": f'+++\nkind = "consumer"\nimplements = ["provider.api"]\n+++\n## Structure\n```\n  implements [provider.api]:\n    run    {statement}\n```\n',
                }, modules=("model", "provider", "consumer"))
                findings = self.findings(package)
                if expects_use:
                    self.assert_rule(findings, "semantic.uses", 1)
                    self.assertIn("undeclared provider", next(finding.detail for finding in findings if finding.rule == "semantic.uses"))
                else:
                    self.assertEqual([], [str(finding) for finding in findings])

    def test_complete_uses_recognizes_explicit_current_edition_targets(self) -> None:
        package = self.make({
            "demo.body.md": """\
                ## Rules
                ```
                  consumer alone    [semantics.design.module] providing [consumer.default] [semantics.design.uses] no [semantics.design.interface]
                ```
                """,
            "semantics/semantics.h.md": "Semantics.\n",
            "semantics/design.h.md": "## Structure\n```\n  module    unit\n  interface  contract\n  item       meaning\n  uses       relation\n```\n",
            "provider/api.h.md": '+++\nkind = "provider"\n"module lead" = true\n+++\n## Structure\n```\n  run    contract\n```\n',
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nimplements = ["provider.api"]\n+++\n## Structure\n```\n  implements [provider.api]:\n    run    [provider.api.run]\n```\n',
        }, modules=("semantics", "provider", "consumer"), pid="pkg:quoll/quoll-lang.org/quoll/language")
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.uses", 1)
        self.assertIn("undeclared provider", next(finding.detail for finding in findings if finding.rule == "semantic.uses"))

    def test_exposed_public_pair_resolves_and_closes_over_both_halves(self) -> None:
        dependency = self.dependency("external", {
            "external.h.md": '+++\nkind = "provider"\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    public\n```\n',
        })
        package = self.make({
            "demo.h.md": '+++\nkind = "consumer"\nimplements = ["external.default"]\n[exposes]\ndefault = "default"\ninspect = "inspect"\n+++\n## Structure\n```\n  implements [external.default]:\n    open    mapping\n```\n',
            "inspect.h.md": '+++\nkind = "consumer"\n+++\nA public pair [demo.default.open], also collapsed as [demo.open].\n',
        }, modules=(), dependencies=["pkg:quoll/example.com/external@v1.0.0"])
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
        self.assertEqual(("demo.h.md", "inspect.h.md", "external.h.md"), public_reading(package, [dependency]).paths)
        targets = self.assert_same_site_targets(
            package, "demo.open", "demo.default.open", dependency
        )
        self.assertEqual({
            f"{PID}:item::demo:open",
            "pkg:quoll/example.com/external:item::external:open",
        }, targets)

    def test_supplied_consumer_pair_uses_its_own_model_and_provider_exposure(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        external = self.make({
            "external.h.md": '+++\nkind = "consumer"\nimplements = ["mod.api"]\n[exposes]\ndefault = "default"\napi = "mod.api"\n+++\n## Structure\n```\n  implements [mod.api]:\n    open    mapping\n```\n',
            "mod/api.h.md": '+++\nkind = "provider"\n"module lead" = true\n+++\n## Structure\n```\n  open    public\n```\n',
        }, modules=("mod",), root=Path(temporary.name), pid="pkg:quoll/example.com/external")
        package = self.make({
            "demo.h.md": '+++\nkind = "consumer"\n[exposes]\ndefault = "default"\n+++\nA foreign pair [external.default.open].\n',
        }, modules=(), dependencies=["pkg:quoll/example.com/external@v1.0.0"])
        self.assertEqual([], [str(finding) for finding in self.findings(package, external)])
        self.assertEqual(("demo.h.md", "external.h.md", "mod/api.h.md"), public_reading(package, [external]).paths)
        evidence = dependent_site_evidence(package, [external])
        targets = {site.target for site in evidence.sites if site.reference == "external.default.open"}
        self.assertEqual({
            "pkg:quoll/example.com/external:item::external:open",
            "pkg:quoll/example.com/external:item:mod:api:open",
        }, targets)

    def test_public_realization_does_not_expand_public_reading(self) -> None:
        dependency = self.dependency("external", {
            "external.h.md": '+++\nkind = "provider"\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  open    public\n```\n',
        })
        package = self.make({
            "demo.h.md": '+++\nkind = "consumer"\nimplements = ["external.default"]\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  implements [external.default]:\n    open    mapping\n```\n',
        }, modules=(), dependencies=["pkg:quoll/example.com/external@v1.0.0"])
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
        self.assertEqual(("demo.h.md",), public_reading(package, [dependency]).paths)
        evidence = dependent_site_evidence(package, [dependency])
        self.assertIn("implements", {site.context for site in evidence.sites})
        self.assertIn("impl", {site.context for site in evidence.sites})


class UseAndClosureCase(PackageFixtures, unittest.TestCase):
    def test_complete_uses_detects_added_grammar_model_reference(self) -> None:
        package = self.make(
            {
                "demo.body.md": """\
                    ## Rules
                    ```
                      layout alone     [module] providing [layout.default] [uses] no [interface]
                      model alone      [module] providing [model.default] [uses] no [interface]
                      grammar on one   [module] providing [grammar.default] [uses] the [interface]s of the [module]s providing [layout.default] alone
                    ```
                    """,
                "grammar/grammar.h.md": "## Structure\n```\n  added    [model.item]\n```\n",
                "model/model.h.md": "## Structure\n```\n  item    meaning\n  module    unit\n  uses    consumption\n  interface    contract\n```\n",
            },
            modules=("layout", "model", "grammar"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.uses", 1)
        self.assertIn("undeclared model", next(finding.detail for finding in findings if finding.rule == "semantic.uses"))

    def test_complete_uses_accepts_resolved_declared_direction(self) -> None:
        package = self.make(
            {
                "demo.body.md": """\
                    ## Rules
                    ```
                      layout alone     [module] providing [layout.default] [uses] no [interface]
                      model alone      [module] providing [model.default] [uses] no [interface]
                      grammar on one   [module] providing [grammar.default] [uses] the [interface]s of the [module]s providing [layout.default] alone
                    ```
                    """,
                "grammar/grammar.h.md": "## Structure\n```\n  uses    [layout.item]\n```\n",
                "layout/layout.h.md": "## Structure\n```\n  item    syntax\n```\n",
                "model/model.h.md": "## Structure\n```\n  module    unit\n  uses    consumption\n  interface    contract\n```\n",
            },
            modules=("layout", "model", "grammar"),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_complete_uses_accepts_named_interfaces_from_direct_parts(self) -> None:
        for include_other in (False, True):
            with self.subTest(include_other=include_other):
                declaration = "[one.api]" + (" and [two.other]" if include_other else "")
                package = self.make(
                    {
                        "demo.body.md": f"""\
                            ## Rules
                            ```
                              consumer on parts    [module] providing [consumer.default] [uses] the [interface]s of the [module]s {declaration} alone
                            ```
                            """,
                        "model/model.h.md": "## Structure\n```\n  module    unit\n  uses    consumption\n  interface    contract\n```\n",
                        "one/api.h.md": '+++\n"module lead" = true\n+++\n## Structure\n```\n  run    first\n```\n',
                        "two/other.h.md": '+++\n"module lead" = true\n+++\n## Structure\n```\n  run    second\n```\n',
                        "consumer/consumer.h.md": "Uses [one.api.run] and [two.other.run].\n",
                    },
                    modules=("model", "one", "two", "consumer"),
                )
                findings = self.findings(package)
                if include_other:
                    self.assertEqual([], [str(finding) for finding in findings])
                else:
                    self.assert_rule(findings, "semantic.uses", 1)
                    self.assertIn("undeclared two", next(finding.detail for finding in findings if finding.rule == "semantic.uses"))

    def test_recursive_public_closure_reports_exposed_and_included_sources(self) -> None:
        package = self.make({
            "demo.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot declarations.\n',
            "api.h.md": """\
                +++
                includes = ["mod.default"]
                +++
                A facade exposing [mod.internal.escape].
                ## Structure
                ```
                  open    [mod.shared]
                ```
                """,
            "mod/mod.h.md": """\
                ## Structure
                ```
                  shared    [mod.internal.escape]
                ```
                """,
            "mod/internal.h.md": "## Structure\n```\n  escape    hidden\n```\n",
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.public-closure", 2)
        self.assertEqual(
            {"api.h.md", "mod/mod.h.md"},
            {finding.path for finding in findings if finding.rule == "semantic.public-closure"},
        )

    def test_dependency_public_item_satisfies_public_closure(self) -> None:
        dependency = self.dependency("external")
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": "## Structure\n```\n  open    [external.default.open]\n```\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
    def test_dependency_included_item_satisfies_public_closure(self) -> None:
        dependency = self.dependency("external", {
            "external.h.md": '+++\nincludes = ["secret"]\n[exposes]\ndefault = "default"\n+++\nPublic.\n',
            "secret.private.h.md": "## Structure\n```\n  hidden    exposed by inclusion\n```\n",
        })
        package = self.make(
            {"api.h.md": "## Structure\n```\n  open    [external.default.hidden]\n```\n"},
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])


class AliasCase(PackageFixtures, unittest.TestCase):
    def test_same_major_ambiguity_and_selector_qualified_aliases(self) -> None:
        dependency = "pkg:quoll/example.com/shared"
        package = self.make(
            {
                "mod/mod.body.md": f"""\
                    +++
                    [aliases]
                    bad = "{dependency}"
                    one = "{dependency}@v1.0.0"
                    two = "{dependency}@v1.2.0"
                    first = "one.api"
                    second = "two.api.open"
                    +++
                    Aliases [first.open] and [second].
                    """
            },
            dependencies=[f"{dependency}@v1.0.0", f"{dependency}@v1.2.0"],
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.alias-ambiguous", 1)
        self.assertEqual("bad", next(finding.subject for finding in findings if finding.rule == "semantic.alias-ambiguous"))
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])

    def test_partial_alias_selects_stable_exact_releases_only(self) -> None:
        dependency = "pkg:quoll/example.com/external"
        package = self.make(
            {
                "mod/mod.body.md": f'+++\n[aliases]\ndep = "{dependency}@v1.2"\n+++\nBody.\n',
            },
            dependencies=[f"{dependency}@v1.2.3"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        cases = (
            ("v1.2", "v1.2.3-rc.1"),
            ("v0", "v0.0.0-20240102030405-abcdef123456"),
            ("v1.2", "v1.2.3-pre.0.20240102030405-abcdef123456"),
            ("v1.2", "v1.2.4-0.20240102030405-abcdef123456"),
        )
        for partial, declaration in cases:
            with self.subTest(declaration=declaration):
                package = self.make(
                    {
                        "mod/mod.body.md": f'+++\n[aliases]\ndep = "{dependency}@{partial}"\n+++\nBody.\n',
                    },
                    dependencies=[f"{dependency}@{declaration}"],
                )
                self.assert_rule(self.findings(package), "semantic.alias-target", 1)

    def test_alias_cycles_are_reported_at_each_alias(self) -> None:
        package = self.make({
            "mod/mod.body.md": """\
                +++
                [aliases]
                a = "b.api"
                b = "a.api"
                +++
                Body.
                """
        })
        self.assert_rule(self.findings(package), "semantic.alias-cycle", 2)

    def test_dependency_interface_item_aliases_and_landing(self) -> None:
        dependency = self.dependency("external", {
            "external.h.md": '+++\n[exposes]\ndefault = "default"\napi = "api"\n+++\nPublic.\n## Structure\n```\n  open    public\n```\n',
            "api.h.md": "## Structure\n```\n  run    contract\n```\n",
        })
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    dep = "pkg:quoll/example.com/external@v1.0.0"
                    api = "dep.api"
                    open = "dep.default.open"
                    +++
                    Land on [dep], [dep.default], [dep.api], [dep.api.run], [dep.default.open], [api.run], and [open].
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])

    def test_collapsed_default_dependency_aliases_and_use_preserve_identity(self) -> None:
        dependency = self.dependency("external")
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    explicit = "external.default.open"
                    collapsed = "external.open"
                    [use]
                    "external" = ["open"]
                    +++
                    Public [external.open], [external.default.open], [collapsed], [explicit], and [open].
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package, dependency)])
        targets = self.assert_same_site_targets(
            package, "external.open", "external.default.open", dependency
        )
        _evidence, sites = self.target_sites(package, dependency)
        for alias in ("collapsed", "explicit", "open"):
            self.assertEqual(targets, sites[alias])

    def test_workspace_collapsed_default_aliases_and_use_preserve_identity(self) -> None:
        package = self.workspace("""\
            +++
            [aliases]
            explicit = "member.default.open"
            [use]
            "member" = ["open"]
            +++
            **W-1. Collapsed public item**
            *Because* [member.open], [member.default.open], [open], and [explicit] identify one item, while [member.default] identifies its interface.
            """)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        targets = self.assert_same_site_targets(
            package, "member.open", "member.default.open"
        )
        _evidence, sites = self.target_sites(package)
        for alias in ("open", "explicit"):
            self.assertEqual(targets, sites[alias])
        self.assertEqual(1, len(sites["member.default"]))
        self.assertTrue(all(":interface:" in target for target in sites["member.default"]))
        self.assertNotEqual(targets, sites["member.default"])

    def test_invalid_alias_and_dependency_continuation(self) -> None:
        dependency = self.dependency("external")
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    dep = "pkg:quoll/example.com/external@v1.0.0"
                    open = "dep.default.open"
                    bad = "open.more"
                    +++
                    Invalid [dep.default.open.more] and [open.more].
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.reference-form", 2)
        self.assert_rule(findings, "semantic.alias-target", 1)

    def test_alias_collides_with_local_item(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    thing = "pkg:quoll/example.com/external@v1.0.0"
                    +++
                    ## Structure
                    ```
                      thing    local
                    ```
                    """
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)
    def test_alias_collides_with_included_local_item(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    includes = ["api"]
                    [aliases]
                    thing = "pkg:quoll/example.com/external@v1.0.0"
                    +++
                    Module.
                    """,
                "mod/api.h.md": "## Structure\n```\n  thing    included\n```\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

    def test_unresolved_alias_target(self) -> None:
        package = self.make({
            "mod/mod.body.md": """\
                +++
                [aliases]
                absent = "pkg:quoll/example.com/absent@v1.0.0"
                +++
                Body.
                """
        })
        self.assert_rule(self.findings(package), "semantic.alias-target", 1)
    def test_unused_alias_still_requires_a_visible_target(self) -> None:
        package = self.make(
            {
                "a/secret.private.h.md": "Secret.\n",
                "b/b.body.md": '+++\n[aliases]\nbad = "a.secret"\n+++\nUnused alias.\n',
            },
            modules=("a", "b"),
        )
        self.assert_rule(self.findings(package), "semantic.alias-target", 1)

    def test_interface_alias_cannot_use_forbidden_body_item_fallback(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                [aliases]
                bad = "hidden"
                +++
                Module.
                """,
            "mod/mod.body.md": """\
                +++
                [aliases]
                implementation = "hidden"
                +++
                ## Flow
                ```
                  hidden    implementation
                ```
                """,
            "mod/mod.decisions.md": """\
                +++
                [aliases]
                implementation = "hidden"
                +++
                **D-1. Body item alias**
                *Stated by* [implementation]
                """,
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.alias-target", 1)
        finding = next(finding for finding in findings if finding.rule == "semantic.alias-target")
        self.assertEqual("mod/mod.h.md", finding.path)
        self.assertEqual("bad", finding.subject)

    def test_unused_qualified_alias_rejects_same_leaf_wrong_package_id(self) -> None:
        files = {
            "mod/mod.body.md": '+++\n[aliases]\napi = "demo.default"\n+++\nUnused alias.\n',
        }
        dependencies = ["pkg:quoll/example.com/demo@v1.0.0"]
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        wrong = self.make(
            {"demo.h.md": "## Structure\n```\n  open    public\n```\n"},
            modules=(),
            root=Path(temporary.name),
            pid="pkg:quoll/other.example/demo",
        )
        package = self.make(files, dependencies=dependencies)
        self.assert_rule(self.findings(package, wrong), "semantic.alias-target", 1)

        correct = self.dependency("demo")
        package = self.make(files, dependencies=dependencies)
        self.assertEqual([], [str(finding) for finding in self.findings(package, correct)])

    def test_same_package_module_interface_and_item_aliases_in_body_and_decisions(self) -> None:
        package = self.make(
            {
                "demo.body.md": """\
                    +++
                    prelude = []
                    [aliases]
                    model_alias = "model"
                    kernel = "model.kernel"
                    uses = "model.kernel.uses"
                    short = "uses"
                    +++
                    Resolve [model_alias.kernel.uses], [kernel.uses], [uses], and [short].
                    """,
                "demo.decisions.md": """\
                    +++
                    prelude = []
                    [aliases]
                    uses = "model.kernel.uses"
                    +++
                    **D-1. Local alias**
                    *Stated by* [uses]
                    """,
                "model/model.h.md": "Model.\n",
                "model/kernel.h.md": "## Structure\n```\n  uses    relation\n```\n",
            },
            modules=("model",),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_decision_front_matter_accepts_only_aliases(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  thing    meaning\n```\n",
            "mod/mod.decisions.md": """\
                +++
                includes = ["default"]
                [aliases]
                thing = "default.thing"
                +++
                **D-1. Decision alias**
                *Stated by* [thing]
                """,
        })
        self.assert_rule(package.findings, "front.keys", 1)
        self.assertNotIn("semantic.alias-target", {finding.rule for finding in self.findings(package)})

    def test_aliases_remain_file_local(self) -> None:
        package = self.make(
            {
                "a/a.h.md": '+++\n[aliases]\nthing = "default.local"\n+++\nA [thing].\n## Structure\n```\n  local    meaning\n```\n',
                "b/b.h.md": "B [thing].\n",
            },
            modules=("a", "b"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assertEqual("b/b.h.md", next(finding.path for finding in findings if finding.rule == "semantic.resolved"))

    def test_same_package_item_alias_is_terminal(self) -> None:
        package = self.make(
            {
                "mod/mod.h.md": """\
                    +++
                    [aliases]
                    uses = "api.uses"
                    +++
                    Invalid [uses.more].
                    """,
                "mod/api.h.md": "## Structure\n```\n  uses    relation\n```\n",
            },
        )
        self.assert_rule(self.findings(package), "semantic.reference-form", 1)

    def test_alias_cycle_reports_participants_but_not_an_acyclic_prefix(self) -> None:
        package = self.make({
            "mod/mod.body.md": """\
                +++
                [aliases]
                prefix = "a.api"
                a = "b.api"
                b = "c.api"
                c = "b.api"
                +++
                Body.
                """
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.alias-cycle", 2)
        self.assertEqual(
            {"b", "c"},
            {finding.subject for finding in findings if finding.rule == "semantic.alias-cycle"},
        )

    def test_alias_collision_with_visible_dependency(self) -> None:
        package = self.make(
            {
                "mod/mod.body.md": '+++\n[aliases]\nexternal = "pkg:quoll/example.com/external@v1.0.0"\n+++\nBody.\n',
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

    def test_public_closure_uses_alias_target_identity(self) -> None:
        dependency = self.dependency("external")
        package = self.make(
            {
                "demo.h.md": '+++\n[exposes]\napi = "api"\n+++\nRoot.\n',
                "api.h.md": """\
                    +++
                    [aliases]
                    open = "external.default.open"
                    hidden = "mod.internal.escape"
                    +++
                    Public [open] but private [hidden].
                    """,
                "mod/mod.h.md": "Module.\n",
                "mod/internal.h.md": "## Structure\n```\n  escape    hidden\n```\n",
            },
            dependencies=["pkg:quoll/example.com/external@v1.0.0"],
        )
        findings = self.findings(package, dependency)
        self.assert_rule(findings, "semantic.public-closure", 1)
        self.assertEqual("hidden", next(finding.subject for finding in findings if finding.rule == "semantic.public-closure"))

    def workspace(self, decisions: str) -> Package:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write("workspace.decisions.md", decisions)
        self.make(
            {
                "member.h.md": '+++\n[exposes]\ndefault = "default"\napi = "api"\n+++\n## Structure\n```\n  open    public\n```\n',
                "api.h.md": "## Structure\n```\n  run    public\n  public surface    public\n```\n",
                "secret.private.h.md": "## Structure\n```\n  hidden    private\n```\n",
                "internal/internal.h.md": "## Structure\n```\n  hidden    internal\n```\n",
            },
            modules=("internal",),
            root=self.root / "member",
            pid="pkg:quoll/example.com/member",
        )
        return load_package(self.root)

    def test_workspace_decisions_have_no_bare_member_item_namespace(self) -> None:
        package = self.workspace("""\
            **W-1. Public paths only**
            *Because* [open] and [run] have no bare target, while [member.open], [member.default.open], and [member.api.run] retain their public targets.
            """)
        findings = self.findings(package)
        self.assertEqual(
            {"open", "run"},
            {
                finding.subject
                for finding in findings
                if finding.rule == "semantic.resolved"
            },
            [str(finding) for finding in findings],
        )
        evidence, targets = self.target_sites(package)
        self.assertFalse(evidence.complete)
        self.assertEqual(
            {"pkg:quoll/example.com/member:item::member:open"},
            targets["member.open"],
        )
        self.assertEqual(targets["member.open"], targets["member.default.open"])
        self.assertEqual(
            {"pkg:quoll/example.com/member:item::api:run"},
            targets["member.api.run"],
        )
        self.assertNotIn("open", targets)
        self.assertNotIn("run", targets)

    def test_workspace_decision_aliases_use_member_public_roots(self) -> None:
        package = self.workspace("""\
            +++
            [aliases]
            member_alias = "member"
            open = "member.default.open"
            api = "member.api"
            by_id = "pkg:quoll/example.com/member.api.run"
            by_id_multiword = "pkg:quoll/example.com/member.api.public surface"
            +++
            **W-1. Public member aliases**
            *Because* [member_alias.api.run], [open], [api.run], [by_id], and [by_id_multiword] are public.
            """)
        self.assertEqual([], [str(finding) for finding in package.findings if finding.rule == "front.alias"])
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_workspace_decision_aliases_do_not_add_member_sight(self) -> None:
        package = self.workspace("""\
            +++
            [aliases]
            internal = "member.internal.hidden"
            private = "member.secret.hidden"
            +++
            **W-1. Bounded member sight**
            *Because* [member.internal.hidden] and [member.secret.hidden] are not public roots.
            """)
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.alias-target", 2)
        self.assert_rule(findings, "semantic.resolved", 2)

    def test_workspace_alias_collides_with_member_name(self) -> None:
        package = self.workspace("""\
            +++
            [aliases]
            member = "member.default.open"
            +++
            **W-1. Member collision**
            *Because* The local spelling collides.
            """)
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

    def test_workspace_interface_alias_keeps_member_public_bounds(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            """\
            +++
            [aliases]
            m = "member.api"
            +++
            **W-1. Exposed member interface**
            *Because* [m.run] is public while [m.default], [m.secret], and [m.deep.default] are bounded.
            """,
        )
        self.make(
            {
                "member.h.md": '+++\n[exposes]\napi = "mod.named"\n+++\nMember.\n',
                "mod/mod.h.md": "Module.\n",
                "mod/named.h.md": "## Structure\n```\n  run    public\n```\n",
                "mod/secret.private.h.md": "Private.\n",
                "mod/deep/deep.h.md": "Nested.\n",
            },
            modules=("mod", "mod/deep"),
            root=self.root / "member",
            pid="pkg:quoll/example.com/member",
        )
        findings = self.findings(load_package(self.root))
        self.assert_rule(findings, "semantic.resolved", 3)
        self.assertEqual(
            {"m.default", "m.secret", "m.deep.default"},
            {finding.subject for finding in findings},
        )
        self.assertNotIn("semantic.alias-target", {finding.rule for finding in findings})

    def test_workspace_discovery_prunes_only_declared_member_roots(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["packages/member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.make(
            {"member.h.md": "Member.\n"},
            modules=(),
            root=self.root / "packages/member",
            pid="pkg:quoll/example.com/member",
        )
        self.write("packages/other/other.h.md", "A [missing].\n")
        package = load_package(self.root)
        placements = [finding for finding in package.findings if finding.rule == "source.placement"]
        self.assertEqual(["packages/other/other.h.md"], [finding.path for finding in placements])
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assertEqual(
            "packages/other/other.h.md",
            next(finding.path for finding in findings if finding.rule == "semantic.resolved"),
        )

    def test_current_and_baseline_keep_the_same_undeclared_sibling_package(self) -> None:
        current_root = self.root / "current"
        baseline_root = self.root / "baseline"
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
            current_root,
        )
        self.make(
            {"member.h.md": "Member.\n"},
            modules=(),
            root=current_root / "member",
            pid="pkg:quoll/example.com/member",
        )
        self.make(
            {"other.h.md": "Undeclared sibling.\n"},
            modules=(),
            root=current_root / "other",
            pid="pkg:quoll/example.com/other",
        )
        shutil.copytree(current_root, baseline_root)
        current = load_package(current_root)
        baseline = load_package(baseline_root, baseline=True)
        current_places = [finding.path for finding in current.findings if finding.rule == "source.placement"]
        baseline_places = [finding.path for finding in baseline.findings if finding.rule == "source.placement"]
        self.assertEqual(["other/other.h.md"], current_places)
        self.assertEqual(current_places, baseline_places)
        self.assertNotIn("member/member.h.md", current_places + baseline_places)


class FinalAliasMigrationCase(PackageFixtures, unittest.TestCase):
    BASE = "pkg:quoll/quoll-lang.org/quoll/profile_base"
    FULL = "pkg:quoll/quoll-lang.org/quoll/profile_full"
    LANGUAGE = "pkg:quoll/quoll-lang.org/quoll/language"
    CANONICAL = "pkg:quoll/quoll-lang.org/quoll/canonical"
    FINAL_TARGETS = {
        "edition:0.8.0:semantics.graph.workspace",
        "edition:0.8.0:semantics.graph.package",
        "edition:0.8.0:semantics.design.module",
        "edition:0.8.0:semantics.design.interface",
        "edition:0.8.0:semantics.design.item",
        "edition:0.8.0:semantics.decisions.decision",
        "edition:0.8.0:semantics.design.uses",
    }

    def test_all_seven_final_aliases_in_language_canonical_and_std_shapes(self) -> None:
        for name, pid in (
            ("language", self.LANGUAGE),
            ("canonical", self.CANONICAL),
            ("std", "pkg:quoll/quoll-lang.org/quoll/std"),
        ):
            with self.subTest(name=name):
                package = self.make({
                    "mod/mod.decisions.md": (
                        "**D-1. Final aliases**\n"
                        "*Stated by* [workspace], [package], [module], [interface], [item], [decision] and [uses].\n"
                    ),
                }, pid=pid)
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                evidence = dependent_site_evidence(package)
                self.assertTrue(evidence.complete, evidence.limits)
                self.assertEqual(
                    self.FINAL_TARGETS,
                    {site.target for site in evidence.sites if site.target.startswith("edition:")},
                )
                self.assertFalse(any("model.kernel" in site.target or "model.graph" in site.target for site in evidence.sites))

    def test_canonical_public_closure_full_provider_pairs_and_no_language_dependency(self) -> None:
        base = self.make(
            {
                "profile_base.h.md": """\
                    +++
                    [exposes]
                    default = "default"
                    "integration.references" = "integration.references"
                    "integration.structure" = "integration.structure"
                    "integration.packages" = "integration.packages"
                    +++
                    Base.
                    """,
                "integration/references.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  occurrence  contract\n```\n',
                "integration/structure.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  item mapping  contract\n```\n',
                "integration/packages.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  selected state  contract\n```\n',
            },
            modules=("integration",),
            root=self.root / "profile_base",
            pid=self.BASE,
        )
        full = self.make(
            {
                "profile_full.h.md": """\
                    +++
                    [exposes]
                    default = "default"
                    intent = "intent.default"
                    design = "design.default"
                    references = "references.default"
                    publication = "publication.default"
                    composition = "composition.default"
                    +++
                    Full.
                    """,
                "intent/intent.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  entry occurrence  contract\n```\n',
                "design/design.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  pair evidence  contract\n```\n',
                "references/references.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  selected bindings  contract\n```\n',
                "publication/publication.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  release evidence  contract\n```\n',
                "composition/composition.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  realization record  contract\n```\n',
            },
            dependencies=[self.BASE + "@v1.0.0"],
            modules=("intent", "design", "references", "publication", "composition"),
            root=self.root / "profile_full",
            pid=self.FULL,
        )
        language = self.make(
            {
                "language.h.md": """\
                    +++
                    [exposes]
                    "semantics.graph" = "semantics.graph"
                    "semantics.design" = "semantics.design"
                    "semantics.decisions" = "semantics.decisions"
                    +++
                    Language.
                    """,
                "semantics/semantics.h.md": "Semantics.\n",
                "semantics/graph.h.md": "## Structure\n```\n  workspace  coordinated unit\n  package    identified unit\n```\n",
                "semantics/design.h.md": "## Structure\n```\n  module    unit\n  interface  contract\n  item      meaning\n  uses      relation\n```\n",
                "semantics/decisions.h.md": "## Structure\n```\n  decision    history\n```\n",
            },
            dependencies=[self.BASE + "@v1.0.0", self.FULL + "@v1.0.0"],
            modules=("semantics",),
            root=self.root / "language",
            pid=self.LANGUAGE,
        )
        canonical = self.make(
            {
                "canonical.h.md": add_pair_inventory("""\
                    +++
                    kind = "consumer"
                                        implements = ["profile_base.integration.references", "profile_base.integration.structure", "profile_base.integration.packages", "profile_full.intent", "profile_full.design", "profile_full.references", "profile_full.publication", "profile_full.composition"]
                    [exposes]
                    default = "default"
                    +++
                    Canonical [profile_full.composition].
                    ## Structure
                    ```
                      implements [profile_base.integration.references]:
                        occurrence  evidence
                      implements [profile_full.composition]:
                        realization record  [profile_base.integration.references.occurrence]
                    ```
                    """, {
                    "profile_base.integration.structure": ("item mapping",),
                    "profile_base.integration.packages": ("selected state",),
                    "profile_full.intent": ("entry occurrence",),
                    "profile_full.design": ("pair evidence",),
                    "profile_full.references": ("selected bindings",),
                    "profile_full.publication": ("release evidence",),
                }),
            },
            dependencies=[self.BASE + "@v1.0.0", self.FULL + "@v1.0.0"],
            modules=(),
            root=self.root / "canonical",
            pid=self.CANONICAL,
        )
        self.assertEqual([self.BASE, self.FULL], [selector.id for selector in language.dependencies])
        self.assertEqual([self.BASE, self.FULL], [selector.id for selector in canonical.dependencies])
        self.assertNotIn(self.CANONICAL, [selector.id for selector in language.dependencies])
        self.assertEqual([], [str(finding) for finding in self.findings(language, base, full)])
        self.assertEqual([], [str(finding) for finding in self.findings(canonical, base, full)])
        reading = public_reading(canonical, (base, full))
        self.assertIn("canonical.h.md", reading.paths)
        self.assertIn("integration/references.h.md", reading.paths)
        self.assertIn("composition/composition.h.md", reading.paths)
        self.assertFalse(any(path.startswith("semantics/") for path in reading.paths))

    def test_all_seven_resolve_to_actual_language_items_without_public_closure(self) -> None:
        language = self.make(
            {
                "language.h.md": """\
                    +++
                    [exposes]
                    "semantics.graph" = "semantics.graph"
                    "semantics.design" = "semantics.design"
                    "semantics.decisions" = "semantics.decisions"
                    +++
                    Language.
                    """,
                "semantics/semantics.h.md": "Semantics.\n",
                "semantics/graph.h.md": "## Structure\n```\n  workspace  coordinated unit\n  package    identified unit\n```\n",
                "semantics/design.h.md": "## Structure\n```\n  module    unit\n  interface  contract\n  item      meaning\n  uses      relation\n```\n",
                "semantics/decisions.h.md": "## Structure\n```\n  decision    history\n```\n",
            },
            modules=("semantics",),
            root=self.root / "language",
            pid=self.LANGUAGE,
        )
        consumer = self.make(
            {
                "mod/mod.decisions.md": (
                    "**D-1. Final aliases**\n"
                    "*Stated by* [workspace], [package], [module], [interface], [item], [decision] and [uses].\n"
                ),
            },
            dependencies=[self.LANGUAGE + "@v1.0.0"],
            root=self.root / "consumer",
        )
        self.assertEqual([], [str(finding) for finding in self.findings(consumer, language)])
        evidence = dependent_site_evidence(consumer, (language,))
        self.assertTrue(evidence.complete, evidence.limits)
        expected = {
            f"{self.LANGUAGE}:item:semantics:graph:workspace",
            f"{self.LANGUAGE}:item:semantics:graph:package",
            f"{self.LANGUAGE}:item:semantics:design:module",
            f"{self.LANGUAGE}:item:semantics:design:interface",
            f"{self.LANGUAGE}:item:semantics:design:item",
            f"{self.LANGUAGE}:item:semantics:decisions:decision",
            f"{self.LANGUAGE}:item:semantics:design:uses",
        }
        self.assertEqual(expected, {site.target for site in evidence.sites if site.path == "mod/mod.decisions.md"})
        reading = public_reading(consumer, (language,))
        self.assertFalse(any(path.startswith("semantics/") for path in reading.paths))


class EditionPreludeCase(PackageFixtures, unittest.TestCase):
    def test_default_empty_selective_inflection_and_capitalization(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                [aliases]
                m = "module"
                +++
                Edition [module], inflected [module]s, and explicit [m].
                ## Structure
                ```
                  module    package-owned but reserved by the included prelude
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertTrue(evidence.complete, evidence.limits)
        module_targets = {site.target for site in evidence.sites if site.reference == "module"}
        self.assertEqual({"edition:0.8.0:semantics.design.module"}, module_targets)
        self.assertEqual(
            {"edition:0.8.0:semantics.design.module"},
            {site.target for site in evidence.sites if site.reference == "m"},
        )

        package = self.make({
            "mod/mod.h.md": """\
                +++
                prelude = ["uses"]
                +++
                Local [module], edition [uses], and a [module](https://example.com) link.
                ## Structure
                ```
                  module    package-owned meaning
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertTrue(any(
            site.reference == "module" and site.target.endswith(":mod:mod:module")
            for site in evidence.sites
        ))
        self.assertIn("edition:0.8.0:semantics.design.uses", {site.target for site in evidence.sites})

        package = self.make({
            "mod/mod.h.md": """\
                +++
                prelude = []
                +++
                Both [module] and [uses] are package-owned; `[module]` and [module](https://example.com) are literal or links.
                ## Structure
                ```
                  module    local
                  uses      local
                ```
                """,
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        empty_evidence = dependent_site_evidence(package)
        self.assertFalse(any(site.target.startswith("edition:") for site in empty_evidence.sites))
        package = self.make({"mod/mod.h.md": "Capitalized [Module] is not an edition alias.\n"})
        self.assert_rule(self.findings(package), "semantic.resolved", 1)

    def test_prelude_stated_by_needs_no_language_dependency(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": "**D-1. Edition item**\n*Stated by* [module].\n",
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_each_authoritative_target_is_selected_individually(self) -> None:
        expected = {
            "workspace": "semantics.graph.workspace",
            "package": "semantics.graph.package",
            "module": "semantics.design.module",
            "interface": "semantics.design.interface",
            "item": "semantics.design.item",
            "decision": "semantics.decisions.decision",
            "uses": "semantics.design.uses",
        }
        for name, target in expected.items():
            with self.subTest(name=name):
                package = self.make({
                    "mod/mod.decisions.md": f'+++\nprelude = ["{name}"]\n+++\n**D-1. Selected edition item**\n*Stated by* [{name}].\n',
                })
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                evidence = dependent_site_evidence(package)
                self.assertEqual(
                    {f"edition:0.8.0:{target}"},
                    {site.target for site in evidence.sites if site.path == "mod/mod.decisions.md"},
                )

    def test_unknown_duplicate_and_malformed_prelude_fail(self) -> None:
        cases = (
            ('prelude = true\n', "front.type"),
            ('prelude = "uses"\n', "front.type"),
            ('prelude = [1]\n', "front.type"),
            ('prelude = ["unknown"]\n', "front.prelude"),
            ('prelude = ["uses", "uses"]\n', "front.prelude"),
        )
        for declaration, rule in cases:
            with self.subTest(declaration=declaration):
                package = self.make({"mod/mod.h.md": f"+++\n{declaration}+++\nModule.\n"})
                self.assert_rule(package.findings, rule, 1)

    def test_same_and_distinct_target_collisions_and_excluded_rename(self) -> None:
        declarations = (
            '[aliases]\nuses = "model.kernel.uses"\n',
            '[aliases]\nuses = "default.local"\n',
            '[use]\n"model.kernel" = ["uses"]\n',
        )
        for declaration in declarations:
            with self.subTest(declaration=declaration):
                package = self.make({
                    "mod/mod.h.md": f"+++\n{declaration}+++\nModule.\n## Structure\n```\n  local    target\n```\n",
                    "model/model.h.md": "Model.\n",
                    "model/kernel.h.md": "## Structure\n```\n  uses    relation\n```\n",
                }, modules=("mod", "model"))
                self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

        package = self.make({
            "mod/mod.h.md": '+++\nprelude = []\n[aliases]\nuses = "model.kernel.uses"\n+++\nRenamed [uses].\n',
            "model/model.h.md": "Model.\n",
            "model/kernel.h.md": "## Structure\n```\n  uses    relation\n```\n",
        }, modules=("mod", "model"))
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_non_language_lookalikes_never_capture_prelude_targets(self) -> None:
        package = self.make({
            "model/model.h.md": "Consumer-owned model module.\n",
            "model/kernel.h.md": "## Structure\n```\n  module    consumer lookalike\n```\n",
            "model/graph.h.md": "## Structure\n```\n  package    consumer lookalike\n```\n",
            "other/other.h.md": "Fixed [module] and [package] references.\n",
        }, modules=("model", "other"))
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertEqual(
            {"edition:0.8.0:semantics.design.module", "edition:0.8.0:semantics.graph.package"},
            {site.target for site in evidence.sites if site.path == "other/other.h.md"},
        )

    def test_edition_references_add_no_public_or_uses_edge_but_keep_definition_cycles(self) -> None:
        package = self.make({
            "language.h.md": '+++\n[exposes]\nother = "other.default"\n+++\nRoot.\n',
            "language.body.md": """\
                ## Rules
                ```
                  other alone    [module] providing [other.default] [uses] no [interface]
                ```
                """,
            "model/model.h.md": "Model.\n",
            "model/kernel.h.md": "## Structure\n```\n  uses      relation\n  interface  contract\n```\n",
            "semantics/design.h.md": "## Structure\n```\n  module    edition item\n```\n",
            "other/other.h.md": "## Structure\n```\n  open    [module]\n```\n",
        }, modules=("semantics", "model", "other"), pid="pkg:quoll/quoll-lang.org/quoll/language")
        findings = self.findings(package)
        self.assertNotIn("semantic.public-closure", {finding.rule for finding in findings})
        self.assertNotIn("semantic.uses", {finding.rule for finding in findings})
        self.assertNotIn("model/kernel.h.md", public_reading(package).paths)

        package = self.make({
            "model/model.h.md": "Model.\n",
            "semantics/design.h.md": "## Structure\n```\n  module    [other.open]\n```\n",
            "other/other.h.md": "## Structure\n```\n  open    [module]\n```\n",
        }, modules=("semantics", "other"), pid="pkg:quoll/quoll-lang.org/quoll/language")
        self.assert_rule(self.findings(package), "semantic.definition-cycle", 2)

    def test_old_current_and_baseline_editions_are_rejected_without_old_semantics(self) -> None:
        self.make({
            "model/model.h.md": "Model.\n",
            "model/kernel.h.md": "## Structure\n```\n  module    item\n  decision  item\n```\n",
            "model/model.decisions.md": "**D-1. Old spelling**\n*Stated by* module and decision.\n",
        }, modules=("model",), edition="0.5.0")
        baseline = load_package(self.root, baseline=True)
        self.assert_rule(baseline.findings, "manifest.edition", 1)
        self.assertEqual([], baseline.files)
        current = load_package(self.root)
        self.assert_rule(current.findings, "manifest.edition", 1)
        self.assertEqual([], current.files)
    def test_unavailable_dependency_sites_relations_and_exposures_limit_evidence(self) -> None:
        package = self.make({
            "demo.h.md": '+++\n[exposes]\nselected = "external.api"\n+++\nRoot.\n',
            "mod/mod.h.md": '+++\nincludes = ["external.api"]\n+++\nA [external.api.run].\n',
        }, dependencies=["pkg:quoll/example.com/external@v1.0.0"])
        evidence = dependent_site_evidence(package)
        self.assertFalse(evidence.complete)
        limits = "\n".join(evidence.limits)
        self.assertIn("unavailable dependency surface", limits)
        self.assertIn("mod/mod.h.md:external.api.run", limits)
        self.assertIn("includes", limits)
        self.assertIn("exposes", limits)

    def test_malformed_front_binding_limits_evidence_without_a_reference(self) -> None:
        package = self.make({
            "mod/mod.h.md": '+++\n[use]\n"mod.api" = ["run"\n+++\nModule.\n',
        })
        self.assertIn("front.toml", {finding.rule for finding in package.findings})
        evidence = dependent_site_evidence(package)
        self.assertFalse(evidence.complete)
        self.assertIn("malformed or absent front bindings", "\n".join(evidence.limits))
    def test_body_pair_edition_binding_stays_fixed_and_exclusion_restores_item(self) -> None:
        for prelude, expected in (
            (None, "edition:0.8.0:semantics.design.module"),
            ("prelude = []\n", f"{PID}:item:mod:mod:module"),
        ):
            with self.subTest(prelude=prelude):
                front = f"+++\n{prelude or ''}+++\n"
                package = self.make({
                    "mod/mod.h.md": "## Structure\n```\n  pair      pair\n  module    interface item\n```\n",
                    "mod/mod.body.md": add_explicit_pairs(front + "## Flow\n```\n  implements [default]:\n    pair    [module]\n```\n", "default", "module"),
                })
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                evidence, targets = self.target_sites(package)
                self.assertTrue(evidence.complete, evidence.limits)
                self.assertEqual(
                    {expected, f"{PID}:body-item:mod:module"} if prelude is not None else {expected},
                    targets["module"],
                )


class UseAliasCase(PackageFixtures, unittest.TestCase):
    def test_derived_names_and_every_relation_consumer(self) -> None:
        package = self.make({
            "mod/mod.h.md": "Module.\n",
            "mod/api.h.md": """\
                ## Structure
                ```
                  run              contract
                  public surface   contract
                  Capitalized      contract
                ```
                """,
            "consumer/consumer.h.md": """\
                +++
                includes = ["api"]
                [use]
                "mod" = ["api"]
                [exposes]
                selected = "api"
                +++
                Included [api.run].
                """,
            "inspect/inspect.h.md": """\
                +++
                [use]
                "mod.api" = ["run", "public surface", "Capitalized"]
                +++
                Prose [run], [public surface], and [Capitalized].
                """,
            "consumer/consumer.body.md": """\
                +++
                implements = ["default"]
                [use]
                "mod" = ["api"]
                +++
                ## Flow
                ```
                  implements [default]:
                    run    implementation
                ```
                """,
            "decide/decide.h.md": "Decision module.\n",
            "decide/decide.decisions.md": """\
                +++
                [use]
                "mod.api" = ["run"]
                +++
                **C-1. Derived decision reference**
                *Stated by* [run]
                """,
        }, modules=("mod", "consumer", "decide", "inspect"))
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertTrue(
            {"includes", "implements", "impl", "exposes", "decision"}
            <= {site.context for site in evidence.sites}
        )

    def test_alias_resolved_prefix_no_prefix_alias_and_terminal_rejection(self) -> None:
        package = self.make({
            "mod/mod.h.md": "Module.\n",
            "mod/api.h.md": "## Structure\n```\n  run    contract\n```\n",
            "consumer/consumer.h.md": """\
                +++
                [aliases]
                m = "mod"
                bad = "run.more"
                [use]
                "m.api" = ["run"]
                +++
                Derived [run], missing prefix alias [api], and invalid [run.more].
                """,
        }, modules=("mod", "consumer"))
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.resolved", 1)
        self.assert_rule(findings, "semantic.reference-form", 1)
        self.assert_rule(findings, "semantic.alias-target", 1)

    def test_malformed_empty_and_duplicate_use_declarations_fail(self) -> None:
        cases = (
            ('use = "mod.api"\n', "front.type"),
            ('[use]\nmod.api = ["run"]\n', "front.type"),
            ('[use]\n"" = ["run"]\n', "front.use"),
            ('[use]\n"mod.api" = [""]\n', "front.use"),
            ('[use]\n"mod.api" = ["pkg:quoll/example.com/x"]\n', "front.use"),
            ('[use]\n"mod.api" = ["run", "run"]\n', "front.use"),
        )
        for declaration, rule in cases:
            with self.subTest(declaration=declaration):
                package = self.make({"mod/mod.h.md": f"+++\n{declaration}+++\nModule.\n"})
                self.assert_rule(package.findings, rule, 1)

    def test_cross_group_and_rename_collisions_are_order_independent(self) -> None:
        declarations = (
            '[use]\n"mod.api" = ["run", "other.run"]\n',
            '[aliases]\nrun = "mod.api.run"\n[use]\n"mod.api" = ["run"]\n',
            '[use]\n"mod.api" = ["run"]\n[aliases]\nrun = "mod.api.run"\n',
        )
        for declaration in declarations:
            with self.subTest(declaration=declaration):
                package = self.make({
                    "mod/mod.h.md": "Module.\n",
                    "mod/api.h.md": "## Structure\n```\n  run    contract\n```\n",
                    "mod/other.h.md": "## Structure\n```\n  run    contract\n```\n",
                    "consumer/consumer.h.md": f"+++\n{declaration}+++\nConsumer.\n",
                }, modules=("mod", "consumer"))
                self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

    def test_use_cycles_and_sight_are_not_exempted(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                [aliases]
                a = "run"
                [use]
                "a" = ["run"]
                +++
                Module.
                """,
        })
        self.assert_rule(self.findings(package), "semantic.alias-cycle", 2)
        package = self.make({
            "a/secret.private.h.md": "## Structure\n```\n  hidden    private\n```\n",
            "b/b.h.md": '+++\n[use]\n"a.secret" = ["hidden"]\n+++\nB.\n',
        }, modules=("a", "b"))
        self.assert_rule(self.findings(package), "semantic.alias-target", 1)


    def test_grouped_use_is_current_and_old_baselines_are_rejected(self) -> None:
        files = {
            "mod/mod.h.md": "Module.\n",
            "mod/api.h.md": "## Structure\n```\n  run    contract\n```\n",
            "consumer/consumer.h.md": '+++\n[use]\n"mod.api" = ["run"]\n+++\nCurrent [run].\n',
        }
        current = self.make(files, modules=("mod", "consumer"))
        self.assertEqual([], [str(finding) for finding in self.findings(current)])

        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        self.make(
            files,
            modules=("mod", "consumer"),
            root=Path(temporary.name),
            edition="0.5.0",
        )
        baseline = load_package(temporary.name, baseline=True)
        self.assert_rule(baseline.findings, "manifest.edition", 1)
        self.assertEqual([], baseline.files)

    def test_workspace_use_and_resolved_dependent_site_evidence(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            '+++\n[use]\n"member.api" = ["run"]\n+++\n**W-1. Derived member reference**\n*Because* [run] and [module] resolve publicly.\n',
        )
        self.make({
            "member.h.md": '+++\n[exposes]\napi = "api"\n+++\nMember.\n',
            "api.h.md": "## Structure\n```\n  run    public\n```\n",
        }, modules=(), root=self.root / "member", pid="pkg:quoll/example.com/member")
        workspace = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(workspace)])
        evidence = dependent_site_evidence(workspace)
        site = next(
            site
            for site in evidence.sites
            if site.path == "workspace.decisions.md" and site.reference == "run"
        )
        self.assertEqual("run", site.reference)
        self.assertIn("pkg:quoll/example.com/member:item:", site.target)
        self.assertIn(
            "edition:0.8.0:semantics.design.module",
            {site.target for site in evidence.sites if site.reference == "module"},
        )

        self.write(
            "workspace.decisions.md",
            '+++\nprelude = []\n+++\n**W-1. Disabled edition prelude**\n*Because* [member.api.run] stays ordinary while [module] has no local target.\n',
        )
        self.assert_rule(self.findings(load_package(self.root)), "semantic.resolved", 1)


class WorkspacePreludeCase(PackageFixtures, unittest.TestCase):
    def workspace(self, front: str, decision: str, *, member_edition: str = "0.8.0") -> Package:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write("workspace.decisions.md", front + decision)
        self.make({
            "member.h.md": '+++\n[exposes]\ndefault = "default"\napi = "api"\n+++\nMember.\n',
            "api.h.md": "## Structure\n```\n  run     public\n  module  public\n```\n",
        }, modules=(), root=self.root / "member", pid="pkg:quoll/example.com/member", edition=member_edition)
        return load_package(self.root)

    def test_workspace_omitted_empty_and_selective_prelude(self) -> None:
        package = self.workspace("", "**W-1. Omitted**\n*Because* [module] is fixed.\n")
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        evidence = dependent_site_evidence(package)
        self.assertIn(
            "edition:0.8.0:semantics.design.module",
            {site.target for site in evidence.sites if site.reference == "module"},
        )

        for selected in ([], ["uses"]):
            with self.subTest(selected=selected):
                front = (
                    "+++\n"
                    + "prelude = [" + ", ".join(f'\"{name}\"' for name in selected) + "]\n"
                    + '[aliases]\nmodule = "member"\n+++\n'
                )
                package = self.workspace(front, "**W-1. Selected**\n*Because* [module.api.run] is public.\n")
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                if selected:
                    self.write(
                        "workspace.decisions.md",
                        front + "**W-2. Fixed uses**\n*Because* [uses] is fixed.\n",
                    )
                    self.assertEqual([], [str(finding) for finding in self.findings(load_package(self.root))])

    def test_workspace_prelude_collision_and_invalid_entries(self) -> None:
        package = self.workspace(
            '+++\n[aliases]\nmodule = "member"\n+++\n',
            "**W-1. Reserved**\n*Because* [module] keeps its selected target and cannot be shadowed.\n",
        )
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)
        evidence = dependent_site_evidence(package)
        self.assertIn(
            "edition:0.8.0:semantics.design.module",
            {site.target for site in evidence.sites if site.reference == "module"},
        )
        package = self.workspace(
            '+++\n[use]\n"member.api" = ["module"]\n+++\n',
            "**W-1. Derived reserved**\n*Because* The derived spelling cannot shadow either.\n",
        )
        self.assert_rule(self.findings(package), "semantic.alias-unique", 1)

        for declaration, rule in (
            ('prelude = true\n', "front.type"),
            ('prelude = ["unknown"]\n', "front.prelude"),
            ('prelude = ["uses", "uses"]\n', "front.prelude"),
        ):
            with self.subTest(declaration=declaration):
                package = self.workspace(f"+++\n{declaration}+++\n", "**W-1. Invalid**\n")
                self.assert_rule(package.findings, rule, 1)

    def test_member_edition_is_mandatory_and_not_inherited(self) -> None:
        package = self.workspace("", "**W-1. Workspace edition**\n*Because* [module] is fixed.\n", member_edition="0.5.0")
        self.assertEqual("0.8.0", package.edition)
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        member = package.workspace_members[0]
        self.assert_rule(member.findings, "manifest.edition", 1)
        self.assertEqual([], member.files)


class RelatedWorkspaceCase(PackageFixtures, unittest.TestCase):
    def write_ancestor(self, edition: str | None) -> Path:
        ancestor = self.root / "ancestor"
        edition_line = f'edition = "{edition}"\n' if edition is not None else ""
        self.write(
            "workspace.quoll.toml",
            f'packages = ["member"]\n{edition_line}description = "Ancestor workspace."\n',
            ancestor,
        )
        self.write(
            "workspace.decisions.md",
            "+++\nunknown = true\n+++\n**W-1. Front must not be parsed without authority.**\n",
            ancestor,
        )
        return ancestor

    def test_nonmember_ignores_invalid_ancestor_workspace_edition(self) -> None:
        for edition in (None, "0.5.0"):
            with self.subTest(edition=edition):
                ancestor = self.write_ancestor(edition)
                package = self.make(root=ancestor / "nonmember")
                self.assertEqual("0.8.0", package.edition)
                self.assertEqual([], package.related_decisions)
                self.assertNotIn("workspace.edition", {finding.rule for finding in package.findings})
                self.assertNotIn("front.keys", {finding.rule for finding in package.findings})
                self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_member_requires_valid_ancestor_before_decision_front_parsing(self) -> None:
        for edition in (None, "0.5.0"):
            with self.subTest(edition=edition):
                ancestor = self.write_ancestor(edition)
                package = self.make(root=ancestor / "member")
                self.assertEqual("0.8.0", package.edition)
                self.assertEqual([], package.related_decisions)
                self.assert_rule(package.findings, "workspace.edition", 1)
                self.assertNotIn("front.keys", {finding.rule for finding in package.findings})


class DecisionStatementCase(PackageFixtures, unittest.TestCase):
    def test_active_decision_may_be_enacted_by_unit_structure_without_stated_by(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": "**D-1. Unit structure enacts the choice**\n*Because* no separate item states it.\n",
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_stated_by_when_present_must_be_first(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": "**D-1. Misplaced field**\n*Because* an item is named late.\n*Stated by* [mod.item]\n",
        })
        self.assert_rule(self.findings(package), "semantic.stated-by-form", 1)

    def test_stated_by_rejects_each_obsolete_join(self) -> None:
        for join in ("for", "by", "what waits", "the"):
            with self.subTest(join=join):
                package = self.make({
                    "mod/mod.h.md": "## Structure\n```\n  first    one\n  second   two\n```\n",
                    "mod/mod.decisions.md": f"""\
                        **D-1. Bad join**
                        *Stated by* [first] {join} [second]
                        """,
                })
                self.assert_rule(self.findings(package), "semantic.stated-by-form", 1)

    def test_stated_by_accepts_comma_and_and_item_landing(self) -> None:
        for stated_by in (
            "[first], [second]",
            "[first] and [second]",
            "[first], [second] and [third].",
        ):
            with self.subTest(stated_by=stated_by):
                package = self.make({
                    "mod/mod.h.md": "## Structure\n```\n  first    one\n  second   two\n  third    three\n```\n",
                    "mod/mod.decisions.md": f"""\
                        **D-1. Valid joins**
                        *Stated by* {stated_by}
                        """,
                })
                self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_stated_by_accepts_exactly_the_seven_bracketed_prelude_items(self) -> None:
        package = self.make(
            {
                "model/model.h.md": "Model.\n",
                "model/kernel.h.md": (
                    "## Structure\n```\n"
                    "  module     one\n  interface  one\n  item       one\n"
                    "  decision   one\n  uses       relation\n```\n"
                ),
                "model/graph.h.md": "## Structure\n```\n  workspace  one\n  package    one\n```\n",
                "model/model.decisions.md": (
                    "**D-1. Prelude items**\n"
                    "*Stated by* [workspace], [package], [module], [interface], [item], [decision] and [uses].\n"
                ),
            },
            modules=("model",),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        self.write(
            "model/model.decisions.md",
            "**D-1. Not a core word**\n*Stated by* module and uses.\n",
        )
        findings = self.findings(load_package(self.root))
        self.assert_rule(findings, "semantic.stated-by-form", 1)
        self.assertNotIn("semantic.stated-by-target", {finding.rule for finding in findings})

    def test_bracketed_prelude_items_resolve_to_edition_items_across_modules(self) -> None:
        package = self.make(
            {
                "model/model.h.md": "Model.\n",
                "semantics/design.h.md": "## Structure\n```\n  module  contains no local lookalike\n```\n",
                "model/graph.h.md": "## Structure\n```\n  package  edition meaning\n```\n",
                "other/other.h.md": "## Structure\n```\n  module  local lookalike\n  package  local lookalike\n```\n",
                "other/other.decisions.md": (
                    "**D-1. Edition items**\n*Stated by* [package] and [module].\n"
                ),
            },
            modules=("semantics", "model", "other"),
            pid="pkg:quoll/quoll-lang.org/quoll/language",
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        negative = next(
            finding
            for finding in prose_findings(package, review=True)
            if finding.rule == "prose.negative-definition" and finding.path == "semantics/design.h.md"
        )
        self.assertIn("D-1", negative.detail)

    def test_bare_core_word_and_bare_multiword_are_rejected_in_stated_by(self) -> None:
        for stated_by in ("decision", "full interface"):
            with self.subTest(stated_by=stated_by):
                package = self.make({
                    "mod/mod.decisions.md": f"**D-1. Required target**\n*Stated by* {stated_by}\n",
                })
                findings = self.findings(package)
                self.assert_rule(findings, "semantic.stated-by-form", 1)

    def test_stated_by_accepts_an_interface_unit_reference(self) -> None:
        package = self.make({
            "mod/api.h.md": '+++\n"module lead" = true\n+++\nAPI.\n',
            "mod/mod.decisions.md": "**D-1. Interface enactment**\n*Stated by* [api]\n",
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

    def test_every_stated_by_reference_lands_on_an_item(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": """\
                **D-1. Decision target**
                *Stated by* [D-1]
                """,
        })
        self.assert_rule(self.findings(package), "semantic.stated-by-target", 1)

    def test_structure_item_may_use_a_later_item(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                ## Structure
                ```
                  entry    [failure]
                  failure  definition
                ```
                """,
        })
        findings = self.findings(package)
        self.assertEqual([], [str(finding) for finding in findings])
        self.assertNotIn("semantic.definition-order", {finding.rule for finding in findings})

    def test_item_definition_cycles_are_detected_but_self_naming_is_allowed(self) -> None:
        package = self.make({
            "mod/mod.body.md": """\
                ## Flow
                ```
                  first    [second]
                  second   [first]
                  tree     [tree]
                ```
                """,
        })
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.definition-cycle", 2)
        self.assertEqual(
            {"first", "second"},
            {finding.subject for finding in findings if finding.rule == "semantic.definition-cycle"},
        )


class PointerStubLifetimeCase(PackageFixtures, unittest.TestCase):
    def baseline(self, files: dict[str, str]) -> Package:
        temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(temporary)
        return self.make(files, root=Path(temporary.name))

    def test_nested_copied_baseline_preserves_modules_decisions_and_lifetime(self) -> None:
        original_temporary = tempfile.TemporaryDirectory()
        working_temporary = tempfile.TemporaryDirectory()
        current_temporary = tempfile.TemporaryDirectory()
        self.extra_temporaries.extend((original_temporary, working_temporary, current_temporary))
        files = {
            "mod/mod.h.md": "## Structure\n```\n  run    meaning\n```\n",
            "mod/mod.decisions.md": "**D-1. Kept**\n*Stated by* [run]\n*Because* History persists.\n",
        }
        original = self.make(files, root=Path(original_temporary.name))
        self.assertIn("mod", original.module_map)
        nested = Path(working_temporary.name) / "copies/working/baseline"
        nested.parent.mkdir(parents=True)
        shutil.copytree(original.root, nested)
        shutil.copytree(original.root, nested / "language")
        self.write(
            "workspace.quoll.toml",
            'packages = ["mod"]\nedition = "0.8.0"\ndescription = "Not a member package root."\n',
            nested,
        )
        baseline = load_package(nested, baseline=True)
        self.assertIn("mod", baseline.module_map)
        self.assertEqual(["D-1"], [decision.id for decision in baseline.module_map["mod"].decisions.decisions])
        self.assertNotIn("source.placement", {finding.rule for finding in baseline.findings})
        current = self.make(files, root=Path(current_temporary.name))
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(current, baseline, review=True)])

    def test_full_entry_to_pointer_stub_is_valid_but_changed_successor_is_not(self) -> None:
        header = "## Structure\n```\n  run    meaning\n```\n"
        old_decisions = (
            "**D-1. Old choice**\n"
            "*Stated by* [missing]\n"
            "*Because* Withdrawn historical prose.\n"
            "*Superseded by* D-2\n\n"
            "**D-2. Current choice**\n"
            "*Stated by* [run]\n"
            "*Rejected* The old choice.\n"
        )
        new_decisions = (
            "**D-1.** *Superseded by* D-2\n\n"
            "**D-2. Current choice**\n"
            "*Stated by* [run]\n"
            "*Rejected* The old choice.\n"
        )
        baseline = self.baseline({"mod/mod.h.md": header, "mod/mod.decisions.md": old_decisions})
        current = self.make({"mod/mod.h.md": header, "mod/mod.decisions.md": new_decisions})
        self.assertEqual([], [str(finding) for finding in self.findings(current)])
        self.assertEqual(
            [],
            [str(finding) for finding in decision_lifetime_findings(current, baseline, review=True)],
        )

        self.write(
            "mod/mod.decisions.md",
            new_decisions.replace("D-2. Current choice", "D-2. Changed choice"),
        )
        changed = load_package(self.root)
        findings = decision_lifetime_findings(changed, baseline, review=True)
        self.assert_rule(findings, "lifetime.in-place-replacement", 1)
        finding = next(finding for finding in findings if finding.rule == "lifetime.in-place-replacement")
        self.assertEqual("D-2", finding.subject)
        self.assertEqual("review", finding.severity)

    def test_inactive_pointer_migrates_when_its_successor_is_superseded(self) -> None:
        header = "## Structure\n```\n  run    meaning\n```\n"
        baseline = self.baseline({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-2\n\n"
                "**D-2. Former active choice**\n*Stated by* [run]\n"
            ),
        })
        current = self.make({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-3\n\n"
                "**D-2.** *Superseded by* D-3\n\n"
                "**D-3. Current choice**\n*Stated by* [run]\n"
            ),
        })
        self.assertEqual(
            [],
            [
                str(finding)
                for finding in decision_lifetime_findings(current, baseline, review=True)
            ],
        )

    def test_inactive_pointer_cannot_retarget_while_former_successor_is_active(self) -> None:
        header = "## Structure\n```\n  run    meaning\n```\n"
        baseline = self.baseline({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-2\n\n"
                "**D-2. Still active**\n*Stated by* [run]\n\n"
                "**D-3. Unrelated active choice**\n*Stated by* [run]\n"
            ),
        })
        current = self.make({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-3\n\n"
                "**D-2. Still active**\n*Stated by* [run]\n\n"
                "**D-3. Unrelated active choice**\n*Stated by* [run]\n"
            ),
        })
        findings = decision_lifetime_findings(current, baseline, review=True)
        self.assert_rule(findings, "lifetime.successor-changed", 1)
        self.assertEqual("D-1", findings[0].subject)
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])

    def test_dependent_pointer_migration_still_requires_a_fresh_successor(self) -> None:
        header = "## Structure\n```\n  run    meaning\n```\n"
        baseline = self.baseline({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-2\n\n"
                "**D-2.** *Superseded by* D-3\n\n"
                "**D-3. Already committed**\n*Stated by* [run]\n"
            ),
        })
        current = self.make({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "**D-1.** *Superseded by* D-3\n\n"
                "**D-2.** *Superseded by* D-3\n\n"
                "**D-3. Already committed**\n*Stated by* [run]\n"
            ),
        })
        findings = decision_lifetime_findings(current, baseline, review=True)
        self.assert_rule(findings, "lifetime.successor-stale", 1)
        self.assertEqual("D-1", findings[0].subject)
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])

    def test_pointer_only_move_resolves_in_declared_parent_workspace(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            "**WS-3. Moved choice**\n*Formerly* D-1\n*Because* The choice moved.\n",
        )
        package = self.make(
            {
                "mod/mod.h.md": "## Structure\n```\n  run  meaning\n```\n",
                "mod/mod.decisions.md": "**D-1.** *Superseded by* WS-3\n",
            },
            root=self.root / "member",
            pid="pkg:quoll/example.com/member",
        )
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(package)])
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        self.write(
            "mod/mod.decisions.md",
            "**D-1. Full historical entry**\n*Stated by* [run]\n*Superseded by* WS-3\n",
            root=package.root,
        )
        full_entry = load_package(package.root)
        self.assert_rule(
            decision_lifetime_findings(full_entry),
            "lifetime.successor-missing",
            1,
        )

    def test_cross_module_pointer_chains_check_cycles_and_unique_ids(self) -> None:
        files = {
            "two/two.h.md": "## Structure\n```\n  run  meaning\n```\n",
            "one/one.decisions.md": "**D-1.** *Superseded by* D-2\n",
            "two/two.decisions.md": "**D-2. Current**\n*Stated by* [run]\n",
        }
        package = self.make(files, modules=("one", "two"))
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(package)])

        self.write(
            "two/two.decisions.md",
            "**D-2.** *Superseded by* D-1\n",
        )
        cyclic = load_package(self.root)
        findings = decision_lifetime_findings(cyclic)
        self.assert_rule(findings, "lifetime.successor-cycle", 2)
        self.assertNotIn("lifetime.successor-missing", {finding.rule for finding in findings})

    def test_cross_module_dependent_migration_remains_guarded(self) -> None:
        baseline_root = tempfile.TemporaryDirectory()
        self.extra_temporaries.append(baseline_root)
        old_files = {
            "two/two.h.md": "## Structure\n```\n  run  meaning\n```\n",
            "one/one.decisions.md": "**D-1.** *Superseded by* D-2\n",
            "two/two.decisions.md": (
                "**D-2.** *Superseded by* D-3\n\n"
                "**D-3. Former endpoint**\n*Stated by* [run]\n"
            ),
        }
        baseline = self.make(
            old_files,
            modules=("one", "two"),
            root=Path(baseline_root.name),
        )
        current = self.make(
            {
                "two/two.h.md": old_files["two/two.h.md"],
                "one/one.decisions.md": "**D-1.** *Superseded by* D-4\n",
                "two/two.decisions.md": (
                    "**D-2.** *Superseded by* D-4\n\n"
                    "**D-3.** *Superseded by* D-4\n\n"
                    "**D-4. Active endpoint**\n*Stated by* [run]\n"
                ),
            },
            modules=("one", "two"),
        )
        self.assertEqual(
            [],
            [str(finding) for finding in decision_lifetime_findings(current, baseline, review=True)],
        )

        arbitrary_baseline = self.make(
            {
                "two/two.h.md": old_files["two/two.h.md"],
                "one/one.decisions.md": "**D-1.** *Superseded by* D-2\n",
                "two/two.decisions.md": (
                    "**D-2. Still active**\n*Stated by* [run]\n\n"
                    "**D-4. Unrelated active choice**\n*Stated by* [run]\n"
                ),
            },
            modules=("one", "two"),
            root=Path(baseline_root.name),
        )
        self.write(
            "two/two.decisions.md",
            (
                "**D-2. Still active**\n*Stated by* [run]\n\n"
                "**D-4. Unrelated active choice**\n*Stated by* [run]\n"
            ),
        )
        arbitrary = load_package(self.root)
        findings = decision_lifetime_findings(arbitrary, arbitrary_baseline, review=True)
        self.assert_rule(findings, "lifetime.successor-changed", 1)
        self.assertEqual("D-1", findings[0].subject)

    def test_twelve_one_line_stub_migrations_keep_ids_but_true_withdrawal_is_reported(self) -> None:
        old_entries: list[str] = []
        new_entries: list[str] = []
        for number in range(1, 13):
            successor = 100 + number
            old_entries.extend((
                (
                    f"**D-{number}. Old choice**\n"
                    "*Stated by* [missing]\n"
                    f"*Superseded by* D-{successor}"
                ),
                f"**D-{successor}. Current choice**\n*Stated by* [run]",
            ))
            new_entries.extend((
                f"**D-{number}.** *Superseded by* D-{successor}",
                f"**D-{successor}. Current choice**\n*Stated by* [run]",
            ))
        header = "## Structure\n```\n  run    meaning\n```\n"
        baseline = self.baseline({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": (
                "\n\n".join(old_entries)
                + "\n\n**D-99. Actually withdrawn**\n*Stated by* [run]\n"
            ),
        })
        current = self.make({
            "mod/mod.h.md": header,
            "mod/mod.decisions.md": "\n\n".join(new_entries) + "\n",
        })
        decisions = current.module_map["mod"].decisions.decisions
        self.assertEqual(12, len([decision for decision in decisions if not decision.active and decision.id != "D-99"]))
        findings = decision_lifetime_findings(current, baseline, review=True)
        self.assert_rule(findings, "lifetime.withdrawn", 1)
        self.assertEqual("D-99", findings[0].subject)
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])

    def test_titleless_stubs_still_check_missing_cycles_and_duplicate_ids(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  run    meaning\n```\n",
            "mod/mod.decisions.md": (
                "**D-1.**\n*Superseded by* D-2\n\n"
                "**D-2.**\n*Superseded by* D-1\n\n"
                "**D-3.**\n*Superseded by* D-99\n\n"
                "**D-4.**\n*Superseded by* D-5\n\n"
                "**D-4.**\n*Superseded by* D-5\n\n"
                "**D-5. Current**\n*Stated by* [run]\n"
            ),
        })
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        findings = decision_lifetime_findings(package)
        self.assert_rule(findings, "lifetime.successor-missing", 1)
        self.assert_rule(findings, "lifetime.successor-cycle", 2)
        self.assert_rule(findings, "lifetime.duplicate-id", 1)
        self.assertNotIn("lifetime.successor-stale", {finding.rule for finding in findings})

    def test_titleless_stub_successor_must_be_fresh(self) -> None:
        files = {
            "mod/mod.h.md": "## Structure\n```\n  run    meaning\n```\n",
            "mod/mod.decisions.md": "**D-2. Current**\n*Stated by* [run]\n",
        }
        baseline = self.baseline(files)
        current = self.make({
            **files,
            "mod/mod.decisions.md": (
                "**D-1.**\n*Superseded by* D-2\n\n"
                "**D-2. Current**\n*Stated by* [run]\n"
            ),
        })
        findings = decision_lifetime_findings(current, baseline)
        self.assert_rule(findings, "lifetime.successor-stale", 1)
        self.assertEqual("D-1", next(finding for finding in findings if finding.rule == "lifetime.successor-stale").subject)


class ProseCase(PackageFixtures, unittest.TestCase):
    def test_bare_word_review_includes_resolved_reference_context(self) -> None:
        package = self.make({
            "mod/api.h.md": "## Structure\n```\n  run    contract\n```\n",
            "other/other.h.md": "A run in prose.\n",
        }, modules=("mod", "other"))
        finding = next(
            finding
            for finding in prose_findings(package, review=True)
            if finding.rule == "prose.bare-word" and finding.subject == "run"
        )
        self.assertIn("write [mod.api.run]", finding.detail)

    def test_language_reviews_all_seven_former_core_words_as_ordinary_bare_words(self) -> None:
        package = self.make(
            {
                "language.h.md": (
                    "A workspace package module interface item decision uses.\n"
                    "## Structure\n```\n"
                    "  workspace    one\n  package      one\n  module       one\n"
                    "  interface    one\n  item         one\n  decision     one\n  uses         relation\n"
                    "```\n"
                ),
            },
            modules=(),
            pid="pkg:quoll/example.com/language",
        )
        findings = [
            finding
            for finding in prose_findings(package, review=True)
            if finding.rule == "prose.bare-word"
        ]
        self.assertEqual(
            ["decision", "interface", "item", "module", "package", "uses", "workspace"],
            [finding.subject for finding in findings],
            [str(finding) for finding in findings],
        )

    def test_workspace_decisions_scan_member_public_item_vocabulary(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            "**W-1. Member vocabulary**\n*Because* The public surface may run a module.\n",
        )
        self.make(
            {
                "member.h.md": '+++\n[exposes]\ndefault = "default"\napi = "api"\n+++\n## Structure\n```\n  run    public\n  module    core word\n```\n',
                "api.h.md": "## Structure\n```\n  public surface    public\n```\n",
            },
            modules=(),
            root=self.root / "member",
            pid="pkg:quoll/example.com/member",
        )
        findings = prose_findings(load_package(self.root), review=True)
        compounds = [finding for finding in findings if finding.rule == "prose.bare-compound"]
        words = [finding for finding in findings if finding.rule == "prose.bare-word"]
        self.assertEqual(["public surface"], [finding.subject for finding in compounds])
        self.assertEqual(["member.api.public surface"], [finding.detail.split("write [", 1)[1].split("]", 1)[0] for finding in compounds])
        self.assertEqual(["module", "run"], [finding.subject for finding in words])
        self.assertEqual(
            ["member.default.module", "member.default.run"],
            [finding.detail.split("write [", 1)[1].split("]", 1)[0] for finding in words],
        )
        self.assertTrue(all(finding.path == "workspace.decisions.md" for finding in findings))

    def test_workspace_vocabulary_follows_nested_exposures_to_default_items(self) -> None:
        self.write(
            "workspace.quoll.toml",
            'packages = ["member"]\nedition = "0.8.0"\ndescription = "Workspace."\n',
        )
        self.write(
            "workspace.decisions.md",
            "**W-1. Nested vocabulary**\n*Because* The nested_single and nested compound are public.\n",
        )
        self.make(
            {
                "member.h.md": '+++\n[exposes]\napi = "branch.api"\n+++\nMember.\n',
                "branch/branch.h.md": '+++\n[exposes]\napi = "deep.default"\n+++\nBranch.\n',
                "branch/deep/deep.h.md": "## Structure\n```\n  nested_single    public\n  nested compound    public\n```\n",
            },
            modules=("branch", "branch/deep"),
            root=self.root / "member",
            pid="pkg:quoll/example.com/member",
        )
        findings = [
            finding
            for finding in prose_findings(load_package(self.root), review=True)
            if finding.path == "workspace.decisions.md"
        ]
        compounds = [finding for finding in findings if finding.rule == "prose.bare-compound"]
        words = [finding for finding in findings if finding.rule == "prose.bare-word"]
        self.assertEqual(["nested compound"], [finding.subject for finding in compounds])
        self.assertEqual(["nested_single"], [finding.subject for finding in words])
        self.assertIn("[member.api.nested compound]", compounds[0].detail)
        self.assertIn("[member.api.nested_single]", words[0].detail)

    def test_abstract_compounds_do_not_create_reverse_dependency_suggestions(self) -> None:
        package = self.make(
            {
                "demo.body.md": (
                    "## Rules\n```\n"
                    "  model alone    [module] providing [model.default] [uses] no [interface]\n"
                    "```\n"
                ),
                "model/model.h.md": (
                    "A content hash identifies content, while a public surface describes visibility.\n"
                    "## Structure\n```\n"
                    "  item    meaning\n"
                    "  module    unit\n"
                    "  uses    consumption\n"
                    "  interface    contract\n"
                    "```\n"
                ),
                "model/model.decisions.md": (
                    "**M-1. Abstract concepts**\n"
                    "*Stated by* [item]\n"
                    "*Because* A content hash and a public surface remain abstract here.\n"
                ),
                "layout/layout.h.md": (
                    "## Structure\n```\n"
                    "  content hash    syntax identity\n"
                    "```\n"
                ),
                "source/source.h.md": (
                    "## Structure\n```\n"
                    "  public surface    source identity\n"
                    "```\n"
                ),
            },
            modules=("model", "layout", "source"),
        )
        findings = [
            finding
            for finding in prose_findings(package)
            if finding.rule == "prose.bare-compound" and finding.path.startswith("model/")
        ]
        self.assertEqual([], [str(finding) for finding in findings])

    def test_genuine_local_bare_compound_is_still_an_error(self) -> None:
        package = self.make({
            "mod/mod.h.md": (
                "A content hash identifies content.\n"
                "## Structure\n```\n  content hash    identity\n```\n"
            ),
        })
        findings = [finding for finding in prose_findings(package) if finding.rule == "prose.bare-compound"]
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])
        self.assertEqual("mod/mod.h.md", findings[0].path)
        self.assertIn("[content hash]", findings[0].detail)

    def test_pair_visible_compound_uses_occurrence_scope(self) -> None:
        for occurrence, suggestion in (
            ("own", "shared thing"),
            ("outside", "one.shared thing"),
            ("other", "one.shared thing"),
        ):
            with self.subTest(occurrence=occurrence):
                statements = {
                    "outside": "nothing",
                    "own": "[shared thing]",
                    "other": "nothing",
                }
                statements[occurrence] = "mentions shared thing" + (
                    " and [shared thing]" if occurrence == "own" else ""
                )
                package = self.make({
                    "mod/one.h.md": "## Structure\n```\n  pair one      pair\n  open:\n    shared thing  shared\n```\n",
                    "mod/two.h.md": "## Structure\n```\n  pair two    pair\n```\n",
                    "mod/mod.body.md": f"""\
                        +++
                        implements = ["one", "two"]
                        +++
                        ## Flow
                        ```
                          outside item    {statements["outside"]}
                          implements [one]:
                            pair one    {statements["own"]}
                          implements [two]:
                            pair two    {statements["other"]}
                        ```
                        """,
                })
                self.assertEqual([], [str(finding) for finding in self.findings(package)])
                evidence, targets = self.target_sites(package)
                self.assertTrue(evidence.complete, evidence.limits)
                self.assertEqual(
                    {f"{PID}:item:mod:one:shared thing"},
                    targets["shared thing"],
                )
                findings = [
                    finding
                    for finding in prose_findings(package)
                    if finding.rule == "prose.bare-compound"
                ]
                self.assertEqual(1, len(findings), [str(finding) for finding in findings])
                finding = findings[0]
                self.assertEqual("error", finding.severity)
                self.assertEqual("shared thing", finding.subject)
                self.assertIn(f"write [{suggestion}]", finding.detail)
                self.assertIn("occurrence count 1", finding.detail)

                path = self.root / finding.path
                lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
                lines[finding.line - 1] = lines[finding.line - 1].replace(
                    "shared thing", f"[{suggestion}]", 1
                )
                path.write_text("".join(lines), encoding="utf-8")
                corrected = load_package(self.root)
                self.assertEqual([], [str(finding) for finding in self.findings(corrected)])
                evidence = dependent_site_evidence(corrected)
                self.assertTrue(evidence.complete, evidence.limits)
                sites = [
                    site
                    for site in evidence.sites
                    if site.path == finding.path
                    and site.line == finding.line
                    and site.reference == suggestion
                ]
                self.assertEqual(
                    {f"{PID}:item:mod:one:shared thing"},
                    {site.target for site in sites},
                )

    def test_sibling_item_review_suggests_resolvable_qualified_path(self) -> None:
        package = self.make({
            "mod/mod.h.md": "A named_item in prose.\n",
            "mod/api.h.md": "## Structure\n```\n  named_item    named\n```\n",
        })
        findings = [
            finding
            for finding in prose_findings(package, review=True)
            if finding.rule == "prose.bare-word" and finding.subject == "named_item"
        ]
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])
        finding = findings[0]
        self.assertEqual("review", finding.severity)
        self.assertEqual(
            "ambiguous bare item name; write [api.named_item] if this use names the item; occurrence count 1",
            finding.detail,
        )
        self.assertNotIn("write [named_item]", finding.detail)

        path = self.root / finding.path
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("named_item", "[api.named_item]", 1), encoding="utf-8")
        corrected = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in self.findings(corrected)])
        evidence, targets = self.target_sites(corrected)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual(
            {f"{PID}:item:mod:api:named_item"},
            targets["api.named_item"],
        )

    def test_foreign_bare_compound_uses_an_allowed_qualified_direction(self) -> None:
        package = self.make(
            {
                "model/model.h.md": (
                    "## Structure\n```\n  content hash    identity\n  item    meaning\n```\n"
                ),
                "layout/layout.h.md": (
                    "A content hash identifies syntax.\n"
                    "## Structure\n```\n  model use    [model.item]\n```\n"
                ),
            },
            modules=("model", "layout"),
        )
        findings = [
            finding
            for finding in prose_findings(package)
            if finding.rule == "prose.bare-compound" and finding.path == "layout/layout.h.md"
        ]
        self.assertEqual(1, len(findings), [str(finding) for finding in findings])
        self.assertIn("[model.content hash]", findings[0].detail)


class OpaqueViewSemanticsCase(PackageFixtures, unittest.TestCase):
    def test_opaque_items_have_no_standard_qualifier_or_implementation_responsibility(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                +++
                kind = "consumer"
                +++
                Consumer.
                ## Vendor Rules
                ```
                  run        closed but opaque
                  defines:
                    declared    marker without standard meaning
                  requires:
                    caller      another opaque marker
                  open:
                    pending     still opaque
                ```
                """,
        })
        header = package.module_map["mod"].header
        self.assertEqual(
            [("run", None), ("declared", None), ("caller", None), ("pending", None)],
            [(item.name, item.direction) for item in header.items],
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])

        package = self.make({
            "mod/mod.h.md": '+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  run    contract\n```\n',
            "mod/mod.body.md": """\
                +++
                implements = ["default"]
                +++
                Body.
                ## Vendor View
                ```
                  run    same spelling without an inferred pair
                ```
                """,
        })
        body = package.module_map["mod"].body
        self.assertEqual(["Vendor View"], [item.view for item in body.items])
        self.assertEqual([None], [item.impl for item in body.items])
        findings = self.findings(package)
        self.assertEqual(
            [("semantic.paired", "run")],
            [(finding.rule, finding.subject) for finding in findings],
            [str(finding) for finding in findings],
        )


class StructuralLocatorReferenceCase(PackageFixtures, unittest.TestCase):
    def test_structural_designations_preserve_identity_without_ordinary_graph_effects(self) -> None:
        package = self.make({
            "demo.h.md": """\
                +++
                kind = "consumer"
                [exposes]
                default = "default"
                other = "other"
                +++
                Ordinary [other].
                ## Structure
                ```
                  open    [demo@body.hidden]
                ```
                """,
            "other.h.md": '+++\nkind = "consumer"\n+++\nOther.\n',
            "demo.body.md": """\
                +++
                implements = ["default"]
                +++
                Body.
                ## Structure
                ```
                  implements [default]:
                    open    implementation
                  hidden    [demo@interface.open]
                ```
                """,
        }, modules=())
        self.assertEqual([], [str(finding) for finding in self.findings(package)])
        self.assertEqual(("demo.h.md", "other.h.md"), public_reading(package).paths)
        evidence, targets = self.target_sites(package)
        self.assertTrue(evidence.complete, evidence.limits)
        self.assertEqual({f"{PID}:body-item::hidden"}, targets["demo@body.hidden"])
        self.assertEqual({f"{PID}:item::demo:open"}, targets["demo@interface.open"])
        self.assertIn("other", targets)
        self.assertEqual(
            {"exposes", "interface", "structural"},
            {site.context for site in evidence.sites if site.path == "demo.h.md"},
        )
        self.assertNotIn("semantic.definition-cycle", {finding.rule for finding in self.findings(package)})

    def test_invalid_structural_designations_are_explicit_without_ordinary_fallback(self) -> None:
        package = self.make({
            "demo.h.md": '+++\nkind = "consumer"\n+++\nInvalid [demo@body.missing], [demo@generated], and [other@body].\n',
        }, modules=())
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.structural-locator", 3)
        self.assertEqual(
            {"demo@body.missing", "demo@generated", "other@body"},
            {finding.subject for finding in findings},
        )
        self.assertNotIn("semantic.resolved", {finding.rule for finding in findings})
        evidence = dependent_site_evidence(package)
        self.assertFalse(evidence.complete)


class StructuralCase(PackageFixtures, unittest.TestCase):
    def test_module_lead_cardinality(self) -> None:
        package = self.make(
            {
                "demo.h.md": "Root.\n",
                "missing/api.h.md": "No declaration.\n",
                "multiple/one.h.md": '+++\n"module lead" = true\n+++\nOne.\n',
                "multiple/two.h.md": '+++\n"module lead" = true\n+++\nTwo.\n',
            },
            modules=("missing", "multiple"),
            defaults=False,
        )
        findings = [finding for finding in self.findings(package) if finding.rule == "semantic.one-module-lead"]
        self.assertIn("missing", {finding.path for finding in findings})
        self.assertIn("multiple", {finding.path for finding in findings})

    def test_missing_same_named_source_join(self) -> None:
        package = self.make(
            {
                "model/model.h.md": "## Structure\n```\n  thing    meaning\n```\n",
                "grammar/grammar.h.md": "## Structure\n```\n  thing    syntax\n```\n",
                "source/source.h.md": "## Structure\n```\n  thing    [model.thing]\n```\n",
            },
            modules=("model", "grammar", "source"),
        )
        findings = self.findings(package)
        self.assert_rule(findings, "semantic.join", 1)
        self.assertIn("grammar.thing", next(finding.detail for finding in findings if finding.rule == "semantic.join"))

    def test_complete_same_named_source_join_is_valid(self) -> None:
        package = self.make(
            {
                "model/model.h.md": "## Structure\n```\n  thing    meaning\n```\n",
                "grammar/grammar.h.md": "## Structure\n```\n  thing    syntax\n```\n",
                "source/source.h.md": "## Structure\n```\n  thing    [model.thing] and [grammar.thing]\n```\n",
            },
            modules=("model", "grammar", "source"),
        )
        self.assertEqual([], [str(finding) for finding in self.findings(package)])


if __name__ == "__main__":
    unittest.main()
