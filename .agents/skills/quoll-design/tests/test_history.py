from __future__ import annotations

from pathlib import Path
import re
import subprocess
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
    _view_blocks,
    check_package,
    check_workspace,
    decision_lifetime_findings,
    load_lifetime_plan,
    load_package,
    prose_findings,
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


class PackageFixtures:
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name) / "current"
        self.baseline_root = Path(self.temporary.name) / "baseline"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write(self, root: Path, relative: str, text: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def make(
        self,
        files: dict[str, str] | None = None,
        *,
        baseline: bool = False,
        modules: tuple[str, ...] = ("mod",),
    ) -> Package:
        root = self.baseline_root if baseline else self.root
        self.write(
            root,
            "package.quoll.toml",
            f'id = "{PID}"\nedition = "0.8.0"\ndescription = "Demo."\ndependencies = []\n',
        )
        self.write(
            root,
            "modules.quoll.toml",
            module_mapping(modules),
        )
        self.write(root, "package.lock.quoll.toml", "dependencies = []\n")
        supplied = {
            relative: textwrap.dedent(text)
            for relative, text in (files or {}).items()
        }
        generated = {
            "demo.h.md",
            *(f"{module}/{module.rsplit('/', 1)[-1]}.h.md" for module in modules),
        }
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
            if front.get("kind") == "provider" or declares_self(front, own_interface_name(relative, "demo")):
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

        self.write(root, "demo.h.md", standalone_header("demo.h.md", "Root.\n") if "demo.h.md" not in implemented_headers else header_text("demo.h.md", "Root.\n"))
        for module in modules:
            leaf = module.rsplit("/", 1)[-1]
            header = f"{module}/{leaf}.h.md"
            self.write(root, header, standalone_header(header, "Module.\n") if header not in implemented_headers else header_text(header, "Module.\n"))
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
            self.write(root, relative, text)
        return load_package(root, baseline=baseline)

    def pair(
        self,
        current: dict[str, str],
        committed: dict[str, str],
    ) -> tuple[Package, Package]:
        return self.make(current), self.make(committed, baseline=True)

    def rules(self, findings: list[Finding]) -> list[str]:
        return [finding.rule for finding in findings]

    def assert_rule(self, findings: list[Finding], rule: str, count: int = 1) -> None:
        matching = [finding for finding in findings if finding.rule == rule]
        self.assertEqual(count, len(matching), [str(finding) for finding in findings])


class LifetimeCase(PackageFixtures, unittest.TestCase):
    def test_unchanged_reflowed_entry_and_fresh_successor_are_valid(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.h.md": "## Structure\n```\n  thing    current\n```\n",
                "mod/mod.decisions.md": """\
                    **D1. Original**
                    *Stated by* [thing]
                    *Superseded by* [D2]

                    **D2. Replacement**
                    *Stated by*   [thing]
                    """,
            },
            {
                "mod/mod.h.md": "## Structure\n```\n  thing    current\n```\n",
                "mod/mod.decisions.md": """\
                    **D1. Original**
                    *Stated by*   [thing]
                    """,
            },
        )
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(current, baseline)])

    def test_in_place_text_edit_is_review_only_without_supersession(self) -> None:
        current, baseline = self.pair(
            {"mod/mod.decisions.md": "**D1. Changed**\n*Rejected* new\n"},
            {"mod/mod.decisions.md": "**D1. Original**\n*Rejected* old\n"},
        )
        self.assertEqual([], decision_lifetime_findings(current, baseline))
        findings = decision_lifetime_findings(current, baseline, review=True)
        self.assert_rule(findings, "lifetime.in-place-replacement")
        self.assertEqual("review", findings[0].severity)
        self.assertEqual("mod/mod.decisions.md", findings[0].path)
        self.assertEqual(1, findings[0].line)
        self.assertEqual([], check_package(current, baseline))
        aggregated = check_package(current, baseline, review=True)
        self.assertEqual(["lifetime.in-place-replacement"], self.rules(aggregated))
        self.assertEqual("review", aggregated[0].severity)

    def test_altered_history_with_a_successor_is_an_error(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.h.md": "## Structure\n```\n  thing    current\n```\n",
                "mod/mod.decisions.md": """\
                    **D1. Altered**
                    *Superseded by* [D2]

                    **D2. Fresh successor**
                    *Stated by* [thing]
                    """,
            },
            {"mod/mod.decisions.md": "**D1. Original**\n"},
        )
        findings = check_package(current, baseline)
        self.assertEqual(["lifetime.in-place-replacement"], self.rules(findings))
        self.assertEqual("error", findings[0].severity)

    def test_altering_an_already_superseded_entry_is_an_error(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.decisions.md": """\
                    **D1. Altered**
                    *Superseded by* [D2]

                    **D2. Existing successor**
                    """,
            },
            {
                "mod/mod.decisions.md": """\
                    **D1. Original**
                    *Superseded by* [D2]

                    **D2. Existing successor**
                    """,
            },
        )
        findings = check_package(current, baseline)
        self.assertEqual(["lifetime.in-place-replacement"], self.rules(findings))
        self.assertEqual("error", findings[0].severity)

    def test_committed_id_cannot_be_withdrawn(self) -> None:
        current, baseline = self.pair(
            {"mod/mod.decisions.md": "# No entries.\n"},
            {"mod/mod.decisions.md": "**D1. Original**\n"},
        )
        finding = decision_lifetime_findings(current, baseline)[0]
        self.assertEqual("lifetime.withdrawn", finding.rule)
        self.assertEqual("D1", finding.subject)

    def test_duplicate_ids_within_one_module_with_and_without_baseline(self) -> None:
        files = {
            "a/one.decisions.md": "**D1. First**\n",
            "a/two.decisions.md": "**D1. Second**\n",
        }
        for with_baseline in (False, True):
            with self.subTest(with_baseline=with_baseline):
                package = self.make(files, modules=("a",))
                baseline = self.make(files, baseline=True, modules=("a",)) if with_baseline else None
                findings = decision_lifetime_findings(package, baseline)
                self.assert_rule(findings, "lifetime.duplicate-id")
                duplicate = next(finding for finding in findings if finding.rule == "lifetime.duplicate-id")
                self.assertIn("a/one.decisions.md:1", duplicate.detail)
                self.assertIn("a/two.decisions.md:1", duplicate.detail)

    def test_duplicate_ids_across_modules_with_and_without_baseline(self) -> None:
        files = {
            "a/a.decisions.md": "**D1. First**\n",
            "b/b.decisions.md": "**D1. Second**\n",
        }
        for with_baseline in (False, True):
            with self.subTest(with_baseline=with_baseline):
                package = self.make(files, modules=("a", "b"))
                baseline = self.make(files, baseline=True, modules=("a", "b")) if with_baseline else None
                findings = decision_lifetime_findings(package, baseline)
                self.assert_rule(findings, "lifetime.duplicate-id")
                duplicate = next(finding for finding in findings if finding.rule == "lifetime.duplicate-id")
                self.assertIn("a/a.decisions.md:1", duplicate.detail)
                self.assertIn("b/b.decisions.md:1", duplicate.detail)

    def test_missing_and_self_successors_are_errors_without_a_baseline(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": """\
                **D1. Missing**
                *Superseded by* [D2]

                **D3. Self**
                *Superseded by* [D3]
                """,
        })
        findings = decision_lifetime_findings(package)
        self.assert_rule(findings, "lifetime.successor-missing")
        self.assert_rule(findings, "lifetime.successor-self")

    def test_stale_successor_and_changed_committed_link(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.decisions.md": """\
                    **D1. Original**
                    *Superseded by* [D2]

                    **D2. Existing**
                    """,
            },
            {
                "mod/mod.decisions.md": """\
                    **D1. Original**

                    **D2. Existing**
                    """,
            },
        )
        self.assert_rule(decision_lifetime_findings(current, baseline), "lifetime.successor-stale")

        changed, committed = self.pair(
            {"mod/mod.decisions.md": "**D1. Original**\n"},
            {
                "mod/mod.decisions.md": """\
                    **D1. Original**
                    *Superseded by* [D2]

                    **D2. Existing**
                    """,
            },
        )
        findings = decision_lifetime_findings(changed, committed)
        self.assert_rule(findings, "lifetime.successor-changed")

    def test_successor_cycles_are_reported_at_each_member(self) -> None:
        package = self.make({
            "mod/mod.decisions.md": """\
                **D1. First**
                *Superseded by* [D2]

                **D2. Second**
                *Superseded by* [D1]
                """,
        })
        self.assert_rule(decision_lifetime_findings(package), "lifetime.successor-cycle", 2)

    def test_root_decisions_filename_rename_preserves_module_identity(self) -> None:
        current, baseline = self.pair(
            {"new.decisions.md": "**D1. Original**\n"},
            {"old.decisions.md": "**D1. Original**\n"},
        )
        self.assertEqual([], decision_lifetime_findings(current, baseline))

    def test_restored_history_retires_old_references_from_current_checks(self) -> None:
        package = self.make({
            "mod/mod.h.md": "## Structure\n```\n  thing    current\n```\n",
            "mod/mod.decisions.md": """\
                **D1. Historical**
                *Stated by* [retired]
                *Superseded by* [D2]

                **D2. Restored**
                *Stated by* [thing]
                """,
        })
        self.assertEqual([], semantic_findings(package))
        self.assertEqual([], prose_findings(package))
        self.assertEqual([], decision_lifetime_findings(package))


class WorkspacePlanFixtures(PackageFixtures):
    LANGUAGE = "pkg:quoll/quoll-lang.org/quoll/language"
    CANONICAL = "pkg:quoll/quoll-lang.org/quoll/canonical"
    STD = "pkg:quoll/quoll-lang.org/quoll/std"

    def package(
        self,
        root: Path,
        name: str,
        *,
        modules: tuple[str, ...] = (),
        decisions: dict[str, str] | None = None,
        pid: str | None = None,
        dependencies: tuple[str, ...] = (),
    ) -> None:
        package_id = pid or f"pkg:quoll/example.com/{name}"
        dependency_text = ", ".join(f'"{item}"' for item in dependencies)
        self.write(root / name, "package.quoll.toml", f'id = "{package_id}"\nedition = "0.8.0"\ndescription = "{name}."\ndependencies = [{dependency_text}]\n')
        self.write(root / name, "modules.quoll.toml", module_mapping(modules))
        self.write(root / name, "package.lock.quoll.toml", "dependencies = []\n")
        self.write(root / name, f"{name}.h.md", '+++\nkind = "consumer"\n+++\nRoot.\n')
        for module in modules:
            leaf = module.rsplit("/", 1)[-1]
            self.write(root / name, f"{module}/{leaf}.h.md", '+++\nkind = "consumer"\n+++\nModule.\n')
        for relative, text in (decisions or {}).items():
            self.write(root / name, relative, text)

    def workspace(self, root: Path, members: tuple[str, ...]) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = [' + ", ".join(f'"{member}"' for member in members) + ']\nedition = "0.8.0"\ndescription = "Workspace."\n')
        self.write(root, "workspace.decisions.md", "**WS-1. Shared version**\n*Because* Coordinated.\n")

    def plan(self, root: Path, text: str):
        path = root / "lifetime-plan.toml"
        self.write(root, path.name, text)
        return load_lifetime_plan(path)

    def workspace_findings(self, current: Path, baseline: Path, plan, **kwargs) -> list[Finding]:
        return check_workspace(
            load_package(current),
            load_package(baseline, baseline=True),
            lifetime_plan=plan,
            **kwargs,
        )


class PlannedLifetimeCase(WorkspacePlanFixtures, unittest.TestCase):
    def test_whole_moves_within_and_across_packages(self) -> None:
        current = self.make({
            "one/one.decisions.md": "# No active entry.\n",
            "two/two.decisions.md": "**D-10. Moved**\n*Formerly* D-1\n",
        }, modules=("one", "two"))
        baseline = self.make({
            "one/one.decisions.md": "**D-1. Original**\n",
        }, modules=("one", "two"), baseline=True)
        plan = self.plan(self.root.parent, '''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "whole"
            complete = true
            successors = [{ id = "D-10", package = "pkg:quoll/example.com/demo", module = "two" }]
        ''')
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

        case = self.root.parent / "cross"
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language",))
        self.workspace(new, ("language", "canonical"))
        self.package(old, "language", modules=("model",), decisions={"model/model.decisions.md": "**MODEL-1. Original**\n"}, pid=self.LANGUAGE)
        self.package(new, "language", modules=("semantics",), pid=self.LANGUAGE)
        self.package(new, "canonical", decisions={"canonical.decisions.md": "**SOURCE-29. Moved**\n*Formerly* MODEL-1\n"}, pid=self.CANONICAL)
        plan = self.plan(case, '''\
            version = 1
            [[move]]
            old = "MODEL-1"
            kind = "whole"
            complete = true
            successors = [{ id = "SOURCE-29", package = "pkg:quoll/quoll-lang.org/quoll/canonical", module = "" }]
        ''')
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])

    def test_relocated_pointer_only_stubs_and_fresh_quoll_13(self) -> None:
        case = self.root.parent / "stubs"
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.workspace(root, ("language",))
        self.package(old, "language", modules=("model",), decisions={
            "language.decisions.md": "**QUOLL-5. Old root**\n\n**QUOLL-6. Older root**\n",
            "model/model.decisions.md": "**MODEL-28. Layers**\n\n**MODEL-35. Interfaces**\n",
        }, pid=self.LANGUAGE)
        self.package(new, "language", modules=("semantics",), decisions={
            "language.decisions.md": "**QUOLL-5.** *Superseded by* QUOLL-13\n\n**QUOLL-6.** *Superseded by* QUOLL-13\n\n**QUOLL-13. Final architecture**\n*Rejected* The old choices.\n",
            "semantics/semantics.decisions.md": "**MODEL-28.** *Superseded by* QUOLL-13\n\n**MODEL-35.** *Superseded by* QUOLL-13\n",
        }, pid=self.LANGUAGE)
        records = "\n".join(
            f'[[stub]]\nid = "{identifier}"\nsuccessor = "QUOLL-13"\npackage = "{self.LANGUAGE}"\nmodule = "{module}"\n'
            for identifier, module in (("QUOLL-5", ""), ("QUOLL-6", ""), ("MODEL-28", "semantics"), ("MODEL-35", "semantics"))
        )
        plan = self.plan(case, "version = 1\n" + records)
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])

        self.write(old / "language", "language.decisions.md", "**QUOLL-5. Old root**\n\n**QUOLL-6. Older root**\n\n**QUOLL-13. Already committed**\n")
        stale_plan = self.plan(case, "version = 1\n" + records)
        findings = self.workspace_findings(new, old, stale_plan)
        self.assertGreaterEqual(self.rules(findings).count("lifetime.successor-stale"), 4)

    def test_relocated_committed_pointer_stub_retargets_to_fresh_successor(self) -> None:
        baseline = self.make({
            "one/one.decisions.md": "**D-1.** *Superseded by* D-2\n",
            "two/two.decisions.md": "**D-2. Former active**\n",
        }, modules=("one", "two"), baseline=True)
        current = self.make({
            "two/two.decisions.md": "**D-1.** *Superseded by* D-3\n\n**D-2.** *Superseded by* D-3\n\n**D-3. Fresh active**\n",
        }, modules=("two",))
        plan = self.plan(self.root.parent, '''\
            version = 1
            [[stub]]
            id = "D-1"
            successor = "D-3"
            package = "pkg:quoll/example.com/demo"
            module = "two"
            [[stub]]
            id = "D-2"
            successor = "D-3"
            package = "pkg:quoll/example.com/demo"
            module = "two"
        ''')
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

    def planned_stub_chain_fixture(self, name: str):
        case = self.root.parent / name
        baseline = self.make({
            "model/model.decisions.md": """\
                **MODEL-3.** *Superseded by* MODEL-44

                **MODEL-7.** *Superseded by* MODEL-29

                **MODEL-20.** *Superseded by* MODEL-27

                **MODEL-44.** *Superseded by* MODEL-45

                **MODEL-27. Former active**

                **MODEL-29. Former active**

                **MODEL-45. Split original**
                """,
        }, modules=("model", "semantics"), baseline=True)
        current = self.make({
            "model/model.decisions.md": "**MODEL-45. Split original**\n",
            "semantics/semantics.decisions.md": """\
                **MODEL-3.** *Superseded by* MODEL-44

                **MODEL-7.** *Superseded by* MODEL-65

                **MODEL-20.** *Superseded by* MODEL-64

                **MODEL-44.** *Superseded by* MODEL-69

                **MODEL-64. Moved active**
                *Formerly* MODEL-27

                **MODEL-65. Moved active**
                *Formerly* MODEL-29

                **MODEL-69. Present split portion**
                *Formerly* MODEL-45, in part
                """,
        }, modules=("model", "semantics"))
        plan = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "MODEL-27"
            kind = "whole"
            complete = true
            successors = [{{ id = "MODEL-64", package = "{PID}", module = "semantics" }}]
            [[move]]
            old = "MODEL-29"
            kind = "whole"
            complete = true
            successors = [{{ id = "MODEL-65", package = "{PID}", module = "semantics" }}]
            [[move]]
            old = "MODEL-45"
            kind = "split"
            complete = false
            successors = [{{ id = "MODEL-69", package = "{PID}", module = "semantics" }}, {{ id = "MODEL-70", package = "{PID}", module = "workflow" }}]
            [[stub]]
            id = "MODEL-3"
            successor = "MODEL-44"
            package = "{PID}"
            module = "semantics"
            [[stub]]
            id = "MODEL-7"
            successor = "MODEL-65"
            package = "{PID}"
            module = "semantics"
            [[stub]]
            id = "MODEL-20"
            successor = "MODEL-64"
            package = "{PID}"
            module = "semantics"
            [[stub]]
            id = "MODEL-44"
            successor = "MODEL-69"
            package = "{PID}"
            module = "semantics"
        ''')
        return current, baseline, plan

    def test_planned_moved_stub_chain_matches_a1_records(self) -> None:
        current, baseline, plan = self.planned_stub_chain_fixture("planned-stub-chain")
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

    def test_planned_stub_chain_rejects_unauthorized_and_stale_retargets(self) -> None:
        current, baseline, plan = self.planned_stub_chain_fixture("unauthorized-stub")
        self.write(self.root, "semantics/semantics.decisions.md", """\
            **MODEL-3.** *Superseded by* MODEL-44

            **MODEL-7.** *Superseded by* MODEL-64

            **MODEL-20.** *Superseded by* MODEL-64

            **MODEL-44.** *Superseded by* MODEL-69

            **MODEL-64. Moved active**
            *Formerly* MODEL-27

            **MODEL-65. Moved active**
            *Formerly* MODEL-29

            **MODEL-69. Present split portion**
            *Formerly* MODEL-45, in part
            """)
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assert_rule(findings, "lifetime.stub-shape")
        self.assertEqual("MODEL-7", next(finding for finding in findings if finding.rule == "lifetime.stub-shape").subject)

        current, baseline, plan = self.planned_stub_chain_fixture("stale-planned-stub")
        self.write(self.baseline_root, "semantics/semantics.decisions.md", "**MODEL-65. Already committed**\n")
        findings = check_package(current, load_package(self.baseline_root, baseline=True), lifetime_plan=plan)
        self.assertIn("lifetime.successor-stale", self.rules(findings))
        self.assertTrue(any(finding.rule == "lifetime.successor-stale" and finding.subject == "MODEL-65" for finding in findings))

    def test_changed_stub_follows_old_chain_then_explicit_move(self) -> None:
        baseline = self.make({
            "model/model.decisions.md": """\
                **D-1.** *Superseded by* D-2

                **D-2.** *Superseded by* D-3

                **D-3. Former active**
                """,
        }, modules=("model", "semantics"), baseline=True)
        current = self.make({
            "model/model.decisions.md": "**D-3. Former active**\n",
            "semantics/semantics.decisions.md": """\
                **D-1.** *Superseded by* D-4

                **D-2.** *Superseded by* D-3

                **D-4. Fresh moved active**
                *Formerly* D-3, in part
                """,
        }, modules=("model", "semantics"))
        plan = self.plan(self.root.parent, f'''\
            version = 1
            [[move]]
            old = "D-3"
            kind = "split"
            complete = false
            successors = [{{ id = "D-4", package = "{PID}", module = "semantics" }}, {{ id = "D-5", package = "{PID}", module = "workflow" }}]
            [[stub]]
            id = "D-1"
            successor = "D-4"
            package = "{PID}"
            module = "semantics"
            [[stub]]
            id = "D-2"
            successor = "D-3"
            package = "{PID}"
            module = "semantics"
        ''')
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

    def test_unplanned_same_module_stub_retarget_still_fails(self) -> None:
        baseline = self.make({
            "model/model.decisions.md": """\
                **D-1.** *Superseded by* D-2

                **D-2. Former active**
                """,
        }, modules=("model",), baseline=True)
        current = self.make({
            "model/model.decisions.md": """\
                **D-1.** *Superseded by* D-4

                **D-4. Fresh moved active**
                *Formerly* D-2
                """,
        }, modules=("model",))
        plan = self.plan(self.root.parent, f'''\
            version = 1
            [[move]]
            old = "D-2"
            kind = "whole"
            complete = true
            successors = [{{ id = "D-4", package = "{PID}", module = "model" }}]
        ''')
        findings = check_package(current, baseline, lifetime_plan=plan)
        self.assert_rule(findings, "lifetime.successor-changed")
        self.assertEqual("D-1", next(finding for finding in findings if finding.rule == "lifetime.successor-changed").subject)

    def test_single_portion_incomplete_split_is_not_a_complete_split(self) -> None:
        baseline = self.make({
            "model/model.decisions.md": "**D-1. Original**\n",
        }, modules=("model", "semantics"), baseline=True)
        current = self.make({
            "model/model.decisions.md": "**D-1. Original**\n",
            "semantics/semantics.decisions.md": "**D-2. Present portion**\n*Formerly* D-1, in part\n",
        }, modules=("model", "semantics"))
        incomplete = self.plan(self.root.parent, f'''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "split"
            complete = false
            successors = [{{ id = "D-2", package = "{PID}", module = "semantics" }}]
        ''')
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=incomplete)])
        with self.assertRaises(ValueError):
            self.plan(self.root.parent, f'''\
                version = 1
                [[move]]
                old = "D-1"
                kind = "split"
                complete = true
                successors = [{{ id = "D-2", package = "{PID}", module = "semantics" }}]
            ''')

    def test_incomplete_split_defers_future_and_out_of_scope_successors(self) -> None:
        case = self.root.parent / "deferred-split"
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.workspace(root, ("language",))
        self.package(old, "language", modules=("model",), decisions={"model/model.decisions.md": "**MODEL-11. Original**\n"}, pid=self.LANGUAGE)
        self.package(new, "language", modules=("model", "semantics"), decisions={
            "model/model.decisions.md": "**MODEL-11. Original**\n",
            "semantics/semantics.decisions.md": "**MODEL-57. Present portion**\n*Formerly* MODEL-11, in part\n",
        }, pid=self.LANGUAGE)
        deferred = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "MODEL-11"
            kind = "split"
            complete = false
            successors = [{{ id = "MODEL-57", package = "{self.LANGUAGE}", module = "semantics" }}, {{ id = "SOURCE-29", package = "{self.CANONICAL}", module = "" }}]
        ''')
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, deferred)])

        complete = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "MODEL-11"
            kind = "split"
            complete = true
            successors = [{{ id = "MODEL-57", package = "{self.LANGUAGE}", module = "semantics" }}, {{ id = "SOURCE-29", package = "{self.CANONICAL}", module = "" }}]
        ''')
        findings = self.workspace_findings(new, old, complete)
        self.assertIn("lifetime.plan-scope", self.rules(findings))
        self.assertIn("lifetime.successor-missing", self.rules(findings))
        self.assertIn("lifetime.move-old-present", self.rules(findings))
        self.write(new / "language", "semantics/semantics.decisions.md", """\
            **MODEL-57. Present portion**
            *Formerly* MODEL-11, in part

            **MODEL-99. Forged portion**
            *Formerly* MODEL-11, in part
            """)
        findings = self.workspace_findings(new, old, deferred)
        self.assert_rule(findings, "lifetime.successor-unexpected")
        self.assertEqual("MODEL-99", next(finding for finding in findings if finding.rule == "lifetime.successor-unexpected").subject)

    def test_incomplete_split_retains_original_and_is_not_complete_evidence(self) -> None:
        case = self.root.parent / "incomplete"
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.workspace(root, ("language", "canonical"))
        self.package(old, "language", modules=("model",), decisions={"model/model.decisions.md": "**MODEL-19. Edition and home**\n"}, pid=self.LANGUAGE)
        self.package(old, "canonical", pid=self.CANONICAL)
        self.package(new, "language", modules=("model", "semantics"), decisions={
            "model/model.decisions.md": "**MODEL-19. Edition and home**\n",
            "semantics/semantics.decisions.md": "**MODEL-47. Edition**\n*Formerly* MODEL-19, in part\n",
        }, pid=self.LANGUAGE)
        self.package(new, "canonical", pid=self.CANONICAL)
        successors = 'successors = [{ id = "MODEL-47", package = "pkg:quoll/quoll-lang.org/quoll/language", module = "semantics" }, { id = "SOURCE-24", package = "pkg:quoll/quoll-lang.org/quoll/canonical", module = "" }]'
        incomplete = self.plan(case, f'version = 1\n[[move]]\nold = "MODEL-19"\nkind = "split"\ncomplete = false\n{successors}\n')
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, incomplete)])
        complete = self.plan(case, f'version = 1\n[[move]]\nold = "MODEL-19"\nkind = "split"\ncomplete = true\n{successors}\n')
        findings = self.workspace_findings(new, old, complete)
        self.assert_rule(findings, "lifetime.successor-missing")
        self.assert_rule(findings, "lifetime.move-old-present")


class MixedStageSplitCase(WorkspacePlanFixtures, unittest.TestCase):
    EXISTING = """\
        **MODEL-53. Existing portion 53**
        *Formerly* MODEL-2, in part
        *Because* Reviewed by the preceding stage.

        **MODEL-66. Existing portion 66**
        *Formerly* MODEL-32, in part
        *Because* Reviewed by the preceding stage.

        **MODEL-67. Existing portion 67**
        *Formerly* MODEL-33, in part
        *Because* Reviewed by the preceding stage.

        **MODEL-69. Existing portion 69**
        *Formerly* MODEL-45, in part
        *Because* Reviewed by the preceding stage.
        """
    NEW = """\
        **MODEL-70. Fresh portion 70**
        *Formerly* MODEL-2, in part

        **MODEL-71. Fresh portion 71**
        *Formerly* MODEL-32, in part

        **MODEL-72. Fresh portion 72**
        *Formerly* MODEL-33, in part

        **MODEL-73. Fresh portion 73**
        *Formerly* MODEL-45, in part
        """

    def mixed_fixture(self, name: str):
        case = self.root.parent / name
        baseline = self.make({
            "model/model.decisions.md": """\
                **MODEL-2. Original 2**

                **MODEL-32. Original 32**

                **MODEL-33. Original 33**

                **MODEL-45. Original 45**
                """,
            "semantics/semantics.decisions.md": self.EXISTING,
        }, modules=("model", "semantics", "workflow"), baseline=True)
        current = self.make({
            "model/model.decisions.md": "**MODEL-45. Original 45**\n",
            "semantics/semantics.decisions.md": self.EXISTING,
            "workflow/workflow.decisions.md": self.NEW,
        }, modules=("model", "semantics", "workflow"))
        plan = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "MODEL-2"
            kind = "split"
            complete = true
            successors = [{{ id = "MODEL-53", package = "{PID}", module = "semantics" }}, {{ id = "MODEL-70", package = "{PID}", module = "workflow" }}]
            [[move]]
            old = "MODEL-32"
            kind = "split"
            complete = true
            successors = [{{ id = "MODEL-66", package = "{PID}", module = "semantics" }}, {{ id = "MODEL-71", package = "{PID}", module = "workflow" }}]
            [[move]]
            old = "MODEL-33"
            kind = "split"
            complete = true
            successors = [{{ id = "MODEL-67", package = "{PID}", module = "semantics" }}, {{ id = "MODEL-72", package = "{PID}", module = "workflow" }}]
            [[move]]
            old = "MODEL-45"
            kind = "split"
            complete = false
            successors = [{{ id = "MODEL-69", package = "{PID}", module = "semantics" }}, {{ id = "MODEL-73", package = "{PID}", module = "workflow" }}]
        ''')
        return current, baseline, plan

    def test_mixed_stage_complete_and_incomplete_splits(self) -> None:
        current, baseline, plan = self.mixed_fixture("mixed-positive")
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

    def test_mixed_stage_rejects_changed_forged_and_committed_stale_portions(self) -> None:
        _current, baseline, plan = self.mixed_fixture("mixed-changed")
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace("Existing portion 53", "Changed portion 53"))
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-stale" and finding.subject == "MODEL-53" for finding in findings))

        _current, baseline, plan = self.mixed_fixture("mixed-forged")
        path = self.root / "workflow/workflow.decisions.md"
        self.write(self.root, "workflow/workflow.decisions.md", path.read_text(encoding="utf-8").replace("*Formerly* MODEL-2, in part", "*Formerly* MODEL-99, in part"))
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-formerly" and finding.subject == "MODEL-70" for finding in findings))
        self.assertTrue(any(finding.rule == "lifetime.formerly-forged" and finding.subject == "MODEL-70" for finding in findings))

        _current, _baseline, plan = self.mixed_fixture("mixed-forged-existing")
        for root in (self.root, self.baseline_root):
            path = root / "semantics/semantics.decisions.md"
            self.write(root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace("*Formerly* MODEL-2, in part", "*Formerly* MODEL-99, in part"))
        findings = check_package(load_package(self.root), load_package(self.baseline_root, baseline=True), lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-formerly" and finding.subject == "MODEL-53" for finding in findings))
        self.assertTrue(any(finding.rule == "lifetime.successor-stale" and finding.subject == "MODEL-53" for finding in findings))

        _current, baseline, plan = self.mixed_fixture("mixed-duplicate")
        path = self.root / "semantics/semantics.decisions.md"
        duplicate = "**MODEL-53. Existing portion 53**\n*Formerly* MODEL-2, in part\n*Because* Reviewed by the preceding stage.\n"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8") + "\n" + duplicate)
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-ambiguous" and finding.subject == "MODEL-53" for finding in findings))

        _current, baseline, plan = self.mixed_fixture("mixed-misplaced")
        block = "**MODEL-53. Existing portion 53**\n*Formerly* MODEL-2, in part\n*Because* Reviewed by the preceding stage.\n\n"
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace(block, ""))
        path = self.root / "workflow/workflow.decisions.md"
        self.write(self.root, "workflow/workflow.decisions.md", path.read_text(encoding="utf-8") + "\n" + block)
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-destination" and finding.subject == "MODEL-53" for finding in findings))

        _current, _baseline, plan = self.mixed_fixture("mixed-committed-stale")
        self.write(self.baseline_root, "workflow/workflow.decisions.md", "**MODEL-70. Already committed**\n")
        findings = check_package(load_package(self.root), load_package(self.baseline_root, baseline=True), lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-stale" and finding.subject == "MODEL-70" for finding in findings))

    def mixed_whole_stub_fixture(self, name: str):
        case = self.root.parent / name
        whole = "**D-2. Existing whole destination**\n*Formerly* D-1\n*Because* Reviewed by the preceding stage.\n"
        baseline = self.make({
            "model/model.decisions.md": """\
                **D-1. Original whole predecessor**

                **D-3.** *Superseded by* D-4

                **D-4. Former pointer target**
                """,
            "semantics/semantics.decisions.md": whole + "\n**D-3.** *Superseded by* D-5\n\n**D-5. Current pointer target**\n",
        }, modules=("model", "semantics"), baseline=True)
        current = self.make({
            "model/model.decisions.md": "**D-4. Former pointer target**\n",
            "semantics/semantics.decisions.md": whole + "\n**D-3.** *Superseded by* D-5\n\n**D-5. Current pointer target**\n",
        }, modules=("model", "semantics"))
        plan = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "whole"
            complete = true
            successors = [{{ id = "D-2", package = "{PID}", module = "semantics" }}]
            [[stub]]
            id = "D-3"
            successor = "D-5"
            package = "{PID}"
            module = "semantics"
        ''')
        return current, baseline, plan

    def test_mixed_stage_whole_move_and_already_relocated_stub(self) -> None:
        current, baseline, plan = self.mixed_whole_stub_fixture("mixed-whole-stub-positive")
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=plan)])

    def test_mixed_stage_workspace_uses_staged_baseline_member_identity(self) -> None:
        case = self.root.parent / "mixed-staged-workspace"
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language",))
        self.workspace(new, ("language", "canonical"))
        whole = "**D-2. Existing whole destination**\n*Formerly* D-1\n*Because* Reviewed by the preceding stage.\n"
        for root in (old, new):
            self.package(root, "language", modules=("model",), decisions={
                "model/model.decisions.md": "**D-4. Former pointer target**\n" if root == new else "**D-1. Original whole predecessor**\n\n**D-3.** *Superseded by* D-4\n\n**D-4. Former pointer target**\n",
            }, pid=self.LANGUAGE)
            self.package(root, "canonical", modules=("semantics",), decisions={
                "semantics/semantics.decisions.md": whole + "\n**D-3.** *Superseded by* D-5\n\n**D-5. Current pointer target**\n",
            }, pid=self.CANONICAL)
        plan = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "whole"
            complete = true
            successors = [{{ id = "D-2", package = "{self.CANONICAL}", module = "semantics" }}]
            [[stub]]
            id = "D-3"
            successor = "D-5"
            package = "{self.CANONICAL}"
            module = "semantics"
        ''')
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])

    def test_mixed_stage_whole_and_stub_reject_changes_duplicates_and_misplacement(self) -> None:
        _current, baseline, plan = self.mixed_whole_stub_fixture("mixed-whole-changed")
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace("Existing whole destination", "Changed whole destination"))
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-stale" and finding.subject == "D-2" for finding in findings))

        _current, baseline, plan = self.mixed_whole_stub_fixture("mixed-whole-forged")
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace("*Formerly* D-1", "*Formerly* D-99"))
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-formerly" and finding.subject == "D-2" for finding in findings))
        self.assertTrue(any(finding.rule == "lifetime.formerly-forged" and finding.subject == "D-2" for finding in findings))

        _current, baseline, plan = self.mixed_whole_stub_fixture("mixed-whole-duplicate")
        path = self.root / "semantics/semantics.decisions.md"
        duplicate = "**D-2. Existing whole destination**\n*Formerly* D-1\n*Because* Reviewed by the preceding stage.\n"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8") + "\n" + duplicate)
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-ambiguous" and finding.subject == "D-2" for finding in findings))

        _current, baseline, plan = self.mixed_whole_stub_fixture("mixed-stub-altered")
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace("**D-3.** *Superseded by* D-5", "**D-3.** *Superseded by* D-4"))
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-changed" and finding.subject == "D-3" for finding in findings))

        _current, baseline, plan = self.mixed_whole_stub_fixture("mixed-whole-misplaced")
        block = "**D-2. Existing whole destination**\n*Formerly* D-1\n*Because* Reviewed by the preceding stage.\n\n"
        path = self.root / "semantics/semantics.decisions.md"
        self.write(self.root, "semantics/semantics.decisions.md", path.read_text(encoding="utf-8").replace(block, ""))
        path = self.root / "model/model.decisions.md"
        self.write(self.root, "model/model.decisions.md", path.read_text(encoding="utf-8") + "\n" + block)
        findings = check_package(load_package(self.root), baseline, lifetime_plan=plan)
        self.assertTrue(any(finding.rule == "lifetime.successor-destination" and finding.subject == "D-2" for finding in findings))


class SplitPlanCase(WorkspacePlanFixtures, unittest.TestCase):
    PAIRS = {
        "MODEL-19": ("MODEL-47", "SOURCE-24"),
        "MODEL-23": ("MODEL-48", "SOURCE-25"),
        "MODEL-24": ("MODEL-49", "SOURCE-26"),
        "MODEL-25": ("MODEL-50", "SOURCE-27"),
        "MODEL-26": ("MODEL-51", "SOURCE-28"),
    }

    def direct_fixture(
        self,
        name: str,
        *,
        omit: tuple[str, ...] = (),
        language_extra: str = "",
        canonical_extra: str = "",
        stale: bool = False,
        unplanned_stub: bool = False,
        omit_in_part: bool = False,
    ):
        case = self.root.parent / name
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language", "std"))
        self.workspace(new, ("language", "canonical", "std"))
        baseline_model = "\n".join(f"**{old_id}. Original {old_id}**\n" for old_id in self.PAIRS)
        self.package(old, "language", modules=("model", "source", "semantics") if stale else ("model", "source"), decisions={
            "model/model.decisions.md": baseline_model,
            "source/source.decisions.md": "**SOURCE-17. No separate canonical package**\n",
            **({"semantics/semantics.decisions.md": "**MODEL-47. Already committed**\n"} if stale else {}),
        }, pid=self.LANGUAGE)
        self.package(old, "std", pid=self.STD)
        language_entries = []
        canonical_entries = ["**SOURCE-17.** *Superseded by* SOURCE-24\n"]
        for old_id, (neutral, concrete) in self.PAIRS.items():
            if neutral not in omit:
                formerly = old_id if omit_in_part and neutral == "MODEL-47" else f"{old_id}, in part"
                language_entries.append(f"**{neutral}. Neutral portion**\n*Formerly* {formerly}\n")
            if concrete not in omit:
                rejected = "*Rejected* Language colocation and no separate package.\n" if concrete == "SOURCE-24" else ""
                canonical_entries.append(f"**{concrete}. Canonical portion**\n*Formerly* {old_id}, in part\n{rejected}")
        if unplanned_stub:
            language_entries.append("**MODEL-19.** *Superseded by* MODEL-47\n")
        self.package(new, "language", modules=("semantics",), decisions={
            "semantics/semantics.decisions.md": "\n".join(language_entries) + language_extra,
        }, pid=self.LANGUAGE)
        self.package(new, "canonical", decisions={"canonical.decisions.md": "\n".join(canonical_entries) + canonical_extra}, pid=self.CANONICAL)
        self.package(new, "std", pid=self.STD)
        move_text = ""
        for old_id, (neutral, concrete) in self.PAIRS.items():
            move_text += (
                f'[[move]]\nold = "{old_id}"\nkind = "split"\ncomplete = true\n'
                f'successors = [{{ id = "{neutral}", package = "{self.LANGUAGE}", module = "semantics" }}, '
                f'{{ id = "{concrete}", package = "{self.CANONICAL}", module = "" }}]\n'
            )
        move_text += f'[[stub]]\nid = "SOURCE-17"\nsuccessor = "SOURCE-24"\npackage = "{self.CANONICAL}"\nmodule = ""\n'
        return new, old, self.plan(case, "version = 1\n" + move_text)

    def test_direct_original_to_final_model_splits_and_source_17_stub(self) -> None:
        new, old, plan = self.direct_fixture("direct-positive")
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])
        language = load_package(new / "language")
        canonical = load_package(new / "canonical")
        language_decisions = {decision.id: decision for decision in language.module_map["semantics"].decisions.decisions}
        canonical_decisions = {decision.id: decision for decision in canonical.module_map[""].decisions.decisions}
        for old_id, (neutral, concrete) in self.PAIRS.items():
            self.assertEqual(f"{old_id}, in part", language_decisions[neutral].fields["Formerly"])
            self.assertEqual(f"{old_id}, in part", canonical_decisions[concrete].fields["Formerly"])
            self.assertNotIn(old_id, language_decisions)
            self.assertNotIn(old_id, canonical_decisions)
        self.assertIn("colocation", canonical_decisions["SOURCE-24"].fields["Rejected"])
        self.assertFalse(canonical_decisions["SOURCE-17"].active)
        self.assertEqual("SOURCE-24", canonical_decisions["SOURCE-17"].successor)
        self.assertEqual("", canonical_decisions["SOURCE-17"].title)

    def test_every_missing_required_split_portion_fails(self) -> None:
        for successor in (item for pair in self.PAIRS.values() for item in pair):
            with self.subTest(successor=successor):
                new, old, plan = self.direct_fixture(f"missing-{successor}", omit=(successor,))
                findings = self.workspace_findings(new, old, plan)
                self.assertIn("lifetime.successor-missing", self.rules(findings), [str(finding) for finding in findings])

    def test_unplanned_stub_unexpected_successor_omitted_part_forgery_and_stale_fail(self) -> None:
        cases = (
            ("unplanned-stub", {"unplanned_stub": True}, "lifetime.move-old-present"),
            ("unexpected", {"canonical_extra": "\n**SOURCE-29. Unexpected**\n*Formerly* MODEL-19, in part\n"}, "lifetime.successor-unexpected"),
            ("omitted-part", {"omit_in_part": True}, "lifetime.successor-formerly"),
            ("forged", {"language_extra": "\n**MODEL-99. Forged**\n*Formerly* MODEL-6, in part\n"}, "lifetime.formerly-forged"),
            ("stale", {"stale": True}, "lifetime.successor-stale"),
        )
        for name, kwargs, rule in cases:
            with self.subTest(name=name):
                new, old, plan = self.direct_fixture(name, **kwargs)
                self.assertIn(rule, self.rules(self.workspace_findings(new, old, plan)))

    def test_two_whole_claims_and_duplicate_destinations_fail(self) -> None:
        baseline = self.make({"one/one.decisions.md": "**D-1. Original**\n"}, modules=("one", "two"), baseline=True)
        current = self.make({"two/two.decisions.md": "**D-2. First**\n*Formerly* D-1\n\n**D-3. Second**\n*Formerly* D-1\n"}, modules=("two",))
        plan = self.plan(self.root.parent, '''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "whole"
            complete = true
            successors = [{ id = "D-2", package = "pkg:quoll/example.com/demo", module = "two" }]
        ''')
        self.assertIn("lifetime.successor-unexpected", self.rules(check_package(current, baseline, lifetime_plan=plan)))
        with self.assertRaises(ValueError):
            self.plan(self.root.parent, '''\
                version = 1
                [[move]]
                old = "D-1"
                kind = "split"
                complete = true
                successors = [{ id = "D-2", package = "pkg:quoll/example.com/demo", module = "two" }, { id = "D-3", package = "pkg:quoll/example.com/demo", module = "two" }]
            ''')

    def test_model_45_shaped_semantics_workflow_canonical_three_way_split(self) -> None:
        case = self.root.parent / "three-way"
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language",))
        self.workspace(new, ("language", "canonical"))
        self.package(old, "language", modules=("model",), decisions={"model/model.decisions.md": "**MODEL-45. Public surface**\n"}, pid=self.LANGUAGE)
        self.package(new, "language", modules=("semantics", "workflow"), decisions={
            "semantics/semantics.decisions.md": "**MODEL-47. Neutral closure**\n*Formerly* MODEL-45, in part\n",
            "workflow/workflow.decisions.md": "**MODEL-48. Mixed closure**\n*Formerly* MODEL-45, in part\n",
        }, pid=self.LANGUAGE)
        self.package(new, "canonical", decisions={"canonical.decisions.md": "**SOURCE-24. Canonical reading**\n*Formerly* MODEL-45, in part\n"}, pid=self.CANONICAL)
        plan = self.plan(case, f'''\
            version = 1
            [[move]]
            old = "MODEL-45"
            kind = "split"
            complete = true
            successors = [{{ id = "MODEL-47", package = "{self.LANGUAGE}", module = "semantics" }}, {{ id = "MODEL-48", package = "{self.LANGUAGE}", module = "workflow" }}, {{ id = "SOURCE-24", package = "{self.CANONICAL}", module = "" }}]
        ''')
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])


class CommittedRestorationCase(WorkspacePlanFixtures, unittest.TestCase):
    def git(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(root), *arguments],
            text=True,
            capture_output=True,
            check=True,
        )

    def fixture(self, name: str, *, restore: bool = True, committed_stub: bool = False, relocated: bool = True):
        case = self.root.parent / name
        repository = case / "git"
        committed_text = (
            "**MODEL-35.** *Superseded by* MODEL-46\n\n**MODEL-46. Uncommitted-looking amendment**\n"
            if committed_stub
            else "**MODEL-35. Serve five consumer interfaces**\n*Because* Committed active predecessor.\n"
        )
        self.write(repository, "language/model/model.decisions.md", committed_text)
        repository.mkdir(parents=True, exist_ok=True)
        self.git(repository, "init", "-q")
        self.git(repository, "config", "user.name", "Fixture")
        self.git(repository, "config", "user.email", "fixture@example.invalid")
        self.git(repository, "add", "language/model/model.decisions.md")
        self.git(repository, "commit", "-q", "-m", "fixture predecessor")
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.workspace(root, ("language",))
        self.package(old, "language", modules=("model",), decisions={
            "model/model.decisions.md": "**MODEL-35.** *Superseded by* MODEL-46\n\n**MODEL-46. Intermediate model split**\n",
        }, pid=self.LANGUAGE)
        destination = "semantics" if relocated else "model"
        self.package(new, "language", modules=(destination,), decisions={
            "language.decisions.md": "**QUOLL-13. Final architecture**\n*Rejected* The intermediate choice.\n",
            f"{destination}/{destination}.decisions.md": "**MODEL-35.** *Superseded by* QUOLL-13\n",
        }, pid=self.LANGUAGE)
        restoration = f'''\
            [[restore_committed]]
            id = "MODEL-35"
            package = "{self.LANGUAGE}"
            module = "model"
            source = "language/model/model.decisions.md"
            uncommitted_successor = "MODEL-46"
        ''' if restore else ""
        plan = self.plan(case, f'''\
            version = 1
            withdraw_uncommitted = ["MODEL-46"]
            [[stub]]
            id = "MODEL-35"
            successor = "QUOLL-13"
            package = "{self.LANGUAGE}"
            module = "{destination}"
            {restoration}
        ''')
        return new, old, plan, repository

    def test_exact_frozen_model_35_shape_passes_only_with_git_restoration(self) -> None:
        new, old, plan, repository = self.fixture("restored-positive")
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )
        new, old, without_restoration, repository = self.fixture("restored-missing-record", restore=False)
        findings = self.workspace_findings(new, old, without_restoration, lifetime_git_root=repository)
        self.assertIn("lifetime.successor-changed", self.rules(findings))
        new, old, plan, repository = self.fixture("restored-missing-git")
        findings = self.workspace_findings(new, old, plan)
        self.assertIn("lifetime.restoration-unproved", self.rules(findings))
        self.assertIn("lifetime.withdrawal-unproved", self.rules(findings))

    def test_committed_stub_alteration_is_not_restored(self) -> None:
        new, old, plan, repository = self.fixture("committed-stub", committed_stub=True)
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.restoration-unproved", self.rules(findings))
        self.assertIn("lifetime.withdrawal-unproved", self.rules(findings))

    def test_absence_proof_ignores_test_code_but_not_committed_decision_source(self) -> None:
        new, old, plan, repository = self.fixture("fixture-only-id")
        self.write(repository, "tests/test_history.py", "WITHDRAWN_ID = 'MODEL-46'\n")
        self.git(repository, "add", "tests/test_history.py")
        self.git(repository, "commit", "-q", "-m", "test-only identifier")
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )

        new, old, plan, repository = self.fixture("committed-decision-id")
        path = repository / "language/model/model.decisions.md"
        path.write_text(path.read_text(encoding="utf-8") + "\n**MODEL-46. Actually committed**\n", encoding="utf-8")
        self.git(repository, "add", "language/model/model.decisions.md")
        self.git(repository, "commit", "-q", "-m", "committed decision identifier")
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.restoration-unproved", self.rules(findings))
        self.assertIn("lifetime.withdrawal-unproved", self.rules(findings))

    def test_restoration_precedes_generic_history_without_rewriting_baseline(self) -> None:
        new, old, plan, repository = self.fixture("restored-generic", relocated=False)
        baseline_path = old / "language/model/model.decisions.md"
        before = baseline_path.read_bytes()
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )
        self.assertEqual(before, baseline_path.read_bytes())

    def test_altered_committed_stub_same_module_still_fails(self) -> None:
        new, old, plan, repository = self.fixture("committed-stub-generic", committed_stub=True, relocated=False)
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.restoration-unproved", self.rules(findings))
        self.assertIn("lifetime.successor-changed", self.rules(findings))


class RestoredActivePredecessorCase(WorkspacePlanFixtures, unittest.TestCase):
    """A proved restoration may also return the committed predecessor as an active entry."""

    def git(self, root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(root), *arguments],
            text=True,
            capture_output=True,
            check=True,
        )

    def fixture(
        self,
        name: str,
        *,
        committed: str = "**MODEL-58. Serve five consumer interfaces**\n*Formerly* MODEL-12\n",
        current: str = "**MODEL-58. Serve five consumer interfaces**\n*Formerly* MODEL-12\n",
        stub_successor: str = "MODEL-111",
        restore: bool = True,
        relocated: bool = False,
        cross_package: bool = False,
    ):
        case = self.root.parent / name
        repository = case / "git"
        self.write(repository, "language/model/model.decisions.md", committed)
        repository.mkdir(parents=True, exist_ok=True)
        self.git(repository, "init", "-q")
        self.git(repository, "config", "user.name", "Fixture")
        self.git(repository, "config", "user.email", "fixture@example.invalid")
        self.git(repository, "add", "language/model/model.decisions.md")
        self.git(repository, "commit", "-q", "-m", "fixture predecessor")
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.workspace(root, ("language",))
        self.package(old, "language", modules=("model",), decisions={
            "model/model.decisions.md": "**MODEL-58.** *Superseded by* MODEL-111\n\n**MODEL-111. Intermediate model amendment**\n",
        }, pid=self.LANGUAGE)
        destination = "semantics" if relocated else "model"
        if cross_package:
            self.workspace(new, ("language", "canonical"))
            self.package(new, "language", modules=("model",), decisions={}, pid=self.LANGUAGE)
            self.package(new, "canonical", modules=("grammar",), decisions={
                "grammar/grammar.decisions.md": current,
            }, pid=self.CANONICAL)
            stub_package, stub_module = self.CANONICAL, "grammar"
        else:
            self.package(new, "language", modules=(destination,), decisions={
                f"{destination}/{destination}.decisions.md": current,
            }, pid=self.LANGUAGE)
            stub_package, stub_module = self.LANGUAGE, destination
        restoration = f'''\
            [[restore_committed]]
            id = "MODEL-58"
            package = "{self.LANGUAGE}"
            module = "model"
            source = "language/model/model.decisions.md"
            uncommitted_successor = "MODEL-111"
        ''' if restore else ""
        plan = self.plan(case, f'''\
            version = 1
            withdraw_uncommitted = ["MODEL-111"]
            [[stub]]
            id = "MODEL-58"
            successor = "{stub_successor}"
            package = "{stub_package}"
            module = "{stub_module}"
            {restoration}
        ''')
        return new, old, plan, repository

    def test_restored_committed_predecessor_returns_as_the_active_entry(self) -> None:
        new, old, plan, repository = self.fixture("restored-active")
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )

    def test_restored_active_entry_may_move_to_its_planned_destination(self) -> None:
        new, old, plan, repository = self.fixture("restored-active-relocated", relocated=True)
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )

    def test_restored_active_entry_requires_its_planned_restoration_record(self) -> None:
        new, old, plan, repository = self.fixture("restored-active-unplanned", restore=False)
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.in-place-replacement", self.rules(findings))
        self.assertIn("lifetime.successor-changed", self.rules(findings))
        self.assertIn("lifetime.stub-shape", self.rules(findings))
        self.assertIn("lifetime.formerly-forged", self.rules(findings))

    def test_unproved_restoration_keeps_the_pointer_only_stub_shape(self) -> None:
        new, old, plan, repository = self.fixture(
            "restored-active-unproved",
            committed="**MODEL-58.** *Superseded by* MODEL-46\n\n**MODEL-46. Committed amendment**\n",
        )
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.restoration-unproved", self.rules(findings))
        self.assertIn("lifetime.stub-shape", self.rules(findings))

    def test_restored_active_entry_keeps_its_withdrawn_pointer_in_the_plan(self) -> None:
        new, old, plan, repository = self.fixture(
            "restored-active-pointer", stub_successor="MODEL-999"
        )
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.restoration-shape", self.rules(findings))

    def test_restored_active_entry_rejects_a_formerly_field_its_predecessor_lacks(self) -> None:
        new, old, plan, repository = self.fixture(
            "restored-active-forged",
            current="**MODEL-58. Serve five consumer interfaces**\n*Formerly* MODEL-77\n",
        )
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository)
        self.assertIn("lifetime.formerly-forged", self.rules(findings))

    def test_restored_active_entry_amended_after_head_is_review_only(self) -> None:
        new, old, plan, repository = self.fixture(
            "restored-active-amended",
            current="**MODEL-58. Serve five consumer interfaces, amended**\n*Formerly* MODEL-12\n",
        )
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )
        findings = self.workspace_findings(new, old, plan, lifetime_git_root=repository, review=True)
        self.assertEqual(
            [
                (
                    "lifetime.in-place-replacement",
                    "review",
                    "MODEL-58",
                    "committed entry text changed without supersession; review for possible choice replacement",
                )
            ],
            [(finding.rule, finding.severity, finding.subject, finding.detail) for finding in findings],
        )

    def test_new_shape_without_a_git_root_reports_exactly_its_unproved_errors(self) -> None:
        new, old, plan, _repository = self.fixture("restored-active-no-git-root")
        findings = self.workspace_findings(new, old, plan)
        self.assertEqual(
            [
                (
                    "lifetime.formerly-forged",
                    "error",
                    "MODEL-58",
                    "Formerly MODEL-12 is not an inherited field or planned successor link",
                ),
                (
                    "lifetime.in-place-replacement",
                    "error",
                    "MODEL-58",
                    "historical entry text changed despite supersession",
                ),
                (
                    "lifetime.restoration-unproved",
                    "error",
                    "MODEL-58",
                    "restoration requires --lifetime-git-root and read-only Git evidence",
                ),
                (
                    "lifetime.stub-shape",
                    "error",
                    "MODEL-58",
                    "stub must be pointer-only and name exactly MODEL-111",
                ),
                (
                    "lifetime.successor-changed",
                    "error",
                    "MODEL-58",
                    "committed successor link was changed or removed",
                ),
                (
                    "lifetime.withdrawal-unproved",
                    "error",
                    "MODEL-111",
                    "uncommitted withdrawal requires --lifetime-git-root evidence",
                ),
            ],
            [(finding.rule, finding.severity, finding.subject, finding.detail) for finding in findings],
        )

    def test_restored_active_entry_may_move_to_another_package(self) -> None:
        new, old, plan, repository = self.fixture(
            "restored-active-cross-package", cross_package=True
        )
        self.assertEqual(
            [],
            [str(finding) for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository)],
        )

    def test_restored_active_entry_stays_silent_in_review_mode(self) -> None:
        new, old, plan, repository = self.fixture("restored-active-review")
        self.assertEqual(
            [],
            [
                str(finding)
                for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository, review=True)
            ],
        )
        new, old, plan, repository = self.fixture("restored-active-relocated-review", relocated=True)
        self.assertEqual(
            [],
            [
                str(finding)
                for finding in self.workspace_findings(new, old, plan, lifetime_git_root=repository, review=True)
            ],
        )


class MappedLifetimeCase(PackageFixtures, unittest.TestCase):
    def test_080_mapped_decision_lifetime_keeps_identity_and_detects_real_edits(self) -> None:
        files = {
            "mod/mod.h.md": "## Structure\n```\n  thing    contract\n```\n",
            "mod/mod.decisions.md": "**D-1. Stable**\n*Stated by* [thing]\n",
        }
        self.make(files)
        self.make(files, baseline=True)
        for root, location in ((self.root, "src/config/mod"), (self.baseline_root, "old/mod")):
            destination = root / location
            destination.parent.mkdir(parents=True, exist_ok=True)
            (root / "mod").rename(destination)
            self.write(root, "modules.quoll.toml", f'[modules]\nmod = "{location}"\n')
        current = load_package(self.root)
        baseline = load_package(self.baseline_root, baseline=True)
        self.assertEqual([], current.findings)
        self.assertEqual([], baseline.findings)
        self.assertEqual([], decision_lifetime_findings(current, baseline, review=True))
        self.write(
            self.root,
            "src/config/mod/mod.decisions.md",
            "**D-1. Stable but edited**\n*Stated by* [thing]\n",
        )
        current = load_package(self.root)
        findings = decision_lifetime_findings(current, baseline, review=True)
        self.assert_rule(findings, "lifetime.in-place-replacement")
        self.assertNotIn("lifetime.withdrawn", self.rules(findings))
        self.assertEqual("src/config/mod/mod.decisions.md", findings[0].path)


class ProseCase(PackageFixtures, unittest.TestCase):
    def test_space_hyphen_plural_and_possessive_compounds(self) -> None:
        for variant in ("source locator", "source-locator", "source locators", "source locator's"):
            with self.subTest(variant=variant):
                package = self.make({
                    "mod/mod.h.md": f"""\
                        A {variant} in prose.
                        ## Structure
                        ```
                          source locator    defining name
                        ```
                        """,
                })
                findings = prose_findings(package)
                self.assert_rule(findings, "prose.bare-compound")
                self.assertTrue(all(finding.severity == "error" for finding in findings))

    def test_definitions_ordinary_words_literals_links_and_history_do_not_fire(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                An ordinary locator is not a default compound check.
                `source locator` and [source locator](https://example.com).
                ```text
                source-locator
                ```
                ## Structure
                ```
                  source locator    defining name
                  locator           ordinary single word
                ```
                """,
            "mod/mod.decisions.md": """\
                **D1. Historical source locator**
                *Superseded by* [D2]

                **D2. Current**
                """,
        })
        self.assertEqual([], [str(finding) for finding in prose_findings(package)])

    def test_qualified_unqualified_and_inflected_references_do_not_fire(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                [source locator], [mod.source locator], [source locator]s,
                [locator], [mod.locator], and [locator]s are already references.
                ## Structure
                ```
                  source locator    compound
                  locator           single
                ```
                """,
        })
        self.assertEqual([], prose_findings(package))
        self.assertEqual([], prose_findings(package, review=True))

    def test_own_and_one_ordinary_english_are_suppressed_but_locators_remain(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                An [item] of one name; in its own terms; reduced to one manifest;
                defines its own surface. A source locator and the source-locator remain.
                ## Structure
                ```
                  one name         ordinary determinative phrase
                  own terms        ordinary possessive phrase
                  one manifest     ordinary determinative phrase
                  own surface      ordinary possessive phrase
                  source locator   language item
                ```
                """,
        })
        findings = prose_findings(package)
        self.assert_rule(findings, "prose.bare-compound")
        self.assertEqual("source locator", findings[0].subject)
        self.assertIn("occurrence count 2", findings[0].detail)

    def test_own_and_one_guards_also_apply_to_review_words(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                Its own terms and one manifest.
                ## Structure
                ```
                  terms      ordinary word
                  manifest   ordinary word
                ```
                """,
        })
        self.assertEqual([], prose_findings(package, review=True))

    def test_single_words_are_review_only_and_core_words_are_excluded(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                A locator, locators, and an open question.
                ## Structure
                ```
                  locator    a thing
                  open       a core word
                ```
                """,
        })
        self.assertEqual([], prose_findings(package))
        findings = prose_findings(package, review=True)
        self.assert_rule(findings, "prose.bare-word")
        self.assertEqual({"locator"}, {finding.subject for finding in findings})
        self.assertTrue(all(finding.severity == "review" for finding in findings))

    def test_negative_definition_reports_rejected_evidence(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                ## Structure
                ```
                  manifest    does not contain generated files
                ```
                """,
            "mod/mod.decisions.md": """\
                **D1. Shape**
                *Stated by* [manifest]
                *Rejected* an exclusion inventory, because it repeats absence
                """,
        })
        finding = next(finding for finding in prose_findings(package) if finding.rule == "prose.negative-definition")
        self.assertEqual("review", finding.severity)
        self.assertIn("D1: Rejected present", finding.detail)

    def test_unqualified_stated_by_does_not_cross_module_identity(self) -> None:
        package = self.make(
            {
                "a/a.h.md": "## Structure\n```\n  manifest    does not contain generated files\n```\n",
                "b/b.h.md": "## Structure\n```\n  manifest    holds source files\n```\n",
                "b/b.decisions.md": """\
                    **B-1. Local shape**
                    *Stated by* [manifest]
                    *Rejected* generated files, because they are derived
                    """,
            },
            modules=("a", "b"),
        )
        finding = next(finding for finding in prose_findings(package) if finding.rule == "prose.negative-definition")
        self.assertEqual("a/a.h.md", finding.path)
        self.assertIn("no active Stated by decision", finding.detail)
        self.assertNotIn("B-1", finding.detail)

    def test_qualified_cross_module_stated_by_associates_the_same_item(self) -> None:
        package = self.make(
            {
                "a/a.h.md": "## Structure\n```\n  manifest    does not contain generated files\n```\n",
                "b/b.decisions.md": """\
                    **B-1. Cross-module shape**
                    *Stated by* [a.manifest]
                    *Rejected* generated files, because they are derived
                    """,
            },
            modules=("a", "b"),
        )
        finding = next(finding for finding in prose_findings(package) if finding.rule == "prose.negative-definition")
        self.assertEqual("a/a.h.md", finding.path)
        self.assertIn("B-1: Rejected present", finding.detail)

    def test_disappearing_negative_material_reminds_about_unchanged_rejected_text(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.h.md": "## Structure\n```\n  manifest    holds source files\n```\n",
                "mod/mod.decisions.md": """\
                    **D1. Shape**
                    *Stated by* [manifest]
                    *Rejected* generated files, because they are derived
                    """,
            },
            {
                "mod/mod.h.md": "## Structure\n```\n  manifest    does not contain generated files\n```\n",
                "mod/mod.decisions.md": """\
                    **D1. Shape**
                    *Stated by* [manifest]
                    *Rejected* generated files, because they are derived
                    """,
            },
        )
        findings = prose_findings(current, baseline=baseline)
        self.assert_rule(findings, "prose.rejected-preservation")
        self.assertIn("verify the alternatives were preserved", findings[0].detail)


class AggregationCase(PackageFixtures, unittest.TestCase):
    def test_unchanged_baseline_findings_are_suppressed(self) -> None:
        current, baseline = self.pair(
            {"mod/mod.h.md": "A [missing].\n"},
            {"mod/mod.h.md": "A [missing].\n"},
        )
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline)])

    def test_changed_finding_is_retained_without_printing_baseline(self) -> None:
        current, baseline = self.pair(
            {"mod/mod.h.md": "A [new missing].\n"},
            {"mod/mod.h.md": "A [old missing].\n"},
        )
        findings = check_package(current, baseline)
        self.assertEqual(["semantic.resolved"], self.rules(findings))
        self.assertEqual("new missing", findings[0].subject)

    def test_added_and_removed_identical_compound_occurrences_remain_visible(self) -> None:
        definition = "## Structure\n```\n  source locator    syntax\n```\n"
        current, baseline = self.pair(
            {"mod/mod.h.md": "A source locator. Another source locator.\n" + definition},
            {"mod/mod.h.md": "A source locator.\n" + definition},
        )
        findings = check_package(current, baseline)
        self.assertEqual(["prose.bare-compound"], self.rules(findings))
        self.assertIn("occurrence count 2", findings[0].detail)

        current, baseline = self.pair(
            {"mod/mod.h.md": "A source locator.\n" + definition},
            {"mod/mod.h.md": "A source locator. Another source locator.\n" + definition},
        )
        findings = check_package(current, baseline)
        self.assertEqual(["prose.bare-compound"], self.rules(findings))
        self.assertIn("occurrence count 1", findings[0].detail)

    def test_added_identical_review_word_occurrence_remains_visible(self) -> None:
        definition = "## Structure\n```\n  locator    a thing\n```\n"
        current, baseline = self.pair(
            {"mod/mod.h.md": "A locator. Another locator.\n" + definition},
            {"mod/mod.h.md": "A locator.\n" + definition},
        )
        findings = check_package(current, baseline, review=True)
        self.assertEqual(["prose.bare-word"], self.rules(findings))
        self.assertEqual("review", findings[0].severity)
        self.assertIn("occurrence count 2", findings[0].detail)

    def test_line_reflow_does_not_resurrect_a_finding(self) -> None:
        current, baseline = self.pair(
            {"mod/mod.h.md": "\n\nA [missing].\n"},
            {"mod/mod.h.md": "A [missing].\n"},
        )
        self.assertEqual([], check_package(current, baseline))

    def test_prose_reflow_is_suppressed_but_lifetime_is_not(self) -> None:
        current, baseline = self.pair(
            {
                "mod/mod.h.md": """\


                    A source locator.
                    ## Structure
                    ```
                      source locator    syntax
                    ```
                    """,
                "mod/mod.decisions.md": """\
                    **D1. Broken**
                    *Superseded by* [absent]
                    """,
            },
            {
                "mod/mod.h.md": """\
                    A source locator.
                    ## Structure
                    ```
                      source locator    syntax
                    ```
                    """,
                "mod/mod.decisions.md": """\
                    **D1. Broken**
                    *Superseded by* [absent]
                    """,
            },
        )
        findings = check_package(current, baseline)
        self.assertEqual(["lifetime.successor-missing"], self.rules(findings))

    def test_errors_precede_reviews_and_keys_are_deduplicated(self) -> None:
        package = self.make({
            "mod/mod.h.md": """\
                A source locator and [missing].
                ## Structure
                ```
                  source locator    does not contain generated files
                ```
                """,
        })
        findings = check_package(package, review=True)
        self.assertEqual(len(findings), len({finding.key for finding in findings}))
        severities = [finding.severity for finding in findings]
        self.assertEqual(sorted(severities, key={"error": 0, "review": 1}.get), severities)
        self.assertIn("prose.bare-compound", self.rules(findings))
        self.assertIn("prose.negative-definition", self.rules(findings))

    def test_end_to_end_combines_all_four_families(self) -> None:
        current, baseline = self.pair(
            {
                "package.lock.quoll.toml": "dependencies = [\n",
                "mod/mod.h.md": """\
                    A source locator and [missing].
                    ## Structure
                    ```
                      source locator    syntax
                    ```
                    """,
                "mod/mod.decisions.md": "# Empty.\n",
            },
            {"mod/mod.decisions.md": "**D1. Committed**\n"},
        )
        rules = set(self.rules(check_package(current, baseline)))
        self.assertTrue(
            {"toml.syntax", "semantic.resolved", "prose.bare-compound", "lifetime.withdrawn"} <= rules,
            sorted(rules),
        )


class RatifiedLifetimeFormsCase(WorkspacePlanFixtures, unittest.TestCase):
    BASE = "pkg:quoll/example.com/profile_base"
    FULL = "pkg:quoll/example.com/profile_full"

    def same_id_fixture(self, name: str):
        case = self.root.parent / name
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language",))
        self.workspace(new, ("language", "canonical"))
        self.package(old, "language", decisions={"language.decisions.md": "**D-1. Original**\n"}, pid=self.LANGUAGE)
        self.package(new, "language", pid=self.LANGUAGE)
        self.package(new, "canonical", decisions={"canonical.decisions.md": "**D-1. Moved**\n*Formerly* D-1\n*Rejected* The old place.\n"}, pid=self.CANONICAL)
        plan = self.plan(case, self.same_id_plan(self.CANONICAL))
        return new, old, plan

    @staticmethod
    def same_id_plan(destination: str, module: str = "") -> str:
        return f'''\
            version = 1
            [[move]]
            old = "D-1"
            kind = "whole"
            complete = true
            successors = [{{ id = "D-1", package = "{destination}", module = "{module}" }}]
        '''

    def test_same_id_whole_move_and_negative_identity_checks(self) -> None:
        new, old, plan = self.same_id_fixture("same-id-positive")
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])

        current = self.make({"two/two.decisions.md": "**D-1. Moved module**\n*Formerly* D-1\n"}, modules=("one", "two"))
        baseline = self.make({"one/one.decisions.md": "**D-1. Original module**\n"}, modules=("one", "two"), baseline=True)
        local = self.plan(self.root.parent, self.same_id_plan(PID, "two"))
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline, lifetime_plan=local)])

        self.package(new, "canonical", decisions={"canonical.decisions.md": "**D-1. Moved**\n"}, pid=self.CANONICAL)
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.successor-formerly")

        new, old, plan = self.same_id_fixture("same-id-forged")
        self.write(new / "canonical", "canonical.decisions.md", "**D-1. Moved**\n*Formerly* D-99\n")
        findings = self.workspace_findings(new, old, plan)
        self.assert_rule(findings, "lifetime.successor-formerly")
        self.assert_rule(findings, "lifetime.formerly-forged")

        new, old, plan = self.same_id_fixture("same-id-same-destination")
        self.package(new, "language", decisions={"language.decisions.md": "**D-1. Not moved**\n*Formerly* D-1\n"}, pid=self.LANGUAGE)
        same = self.plan(old.parent, self.same_id_plan(self.LANGUAGE))
        self.assert_rule(self.workspace_findings(new, old, same), "lifetime.same-id-destination")

        new, old, plan = self.same_id_fixture("same-id-old-active")
        self.package(new, "language", decisions={"language.decisions.md": "**D-1. Still active**\n"}, pid=self.LANGUAGE)
        findings = self.workspace_findings(new, old, plan)
        self.assert_rule(findings, "lifetime.move-old-present")
        self.assert_rule(findings, "lifetime.successor-destination")

        new, old, plan = self.same_id_fixture("same-id-duplicate-old")
        self.package(old, "language", modules=("model",), decisions={
            "language.decisions.md": "**D-1. Original**\n",
            "model/model.decisions.md": "**D-1. Duplicate**\n",
        }, pid=self.LANGUAGE)
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.plan-old")

        new, old, plan = self.same_id_fixture("same-id-duplicate-new")
        self.package(new, "canonical", modules=("semantics",), decisions={
            "canonical.decisions.md": "**D-1. Moved**\n*Formerly* D-1\n",
            "semantics/semantics.decisions.md": "**D-1. Duplicate**\n*Formerly* D-1\n",
        }, pid=self.CANONICAL)
        findings = self.workspace_findings(new, old, plan)
        self.assert_rule(findings, "lifetime.duplicate-id")
        self.assert_rule(findings, "lifetime.successor-destination")

        new, old, plan = self.same_id_fixture("same-id-stale")
        self.package(old, "canonical", decisions={"canonical.decisions.md": "**D-1. Already present**\n*Formerly* D-1\n"}, pid=self.CANONICAL)
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.plan-old")

    def split_plan(self, *, kind="split", successors=None, stub_target="QUOLL-14", include_stub=True) -> str:
        successors = successors or [
            ("QUOLL-14", self.LANGUAGE, ""),
            ("BASE-1", self.BASE, ""),
            ("FULL-1", self.FULL, ""),
        ]
        targets = ",\n".join(
            f'  {{ id = "{identifier}", package = "{package}", module = "{module}" }}'
            for identifier, package, module in successors
        )
        stub = f'''\
            [[stub]]
            id = "QUOLL-13"
            successor = "{stub_target}"
            package = "{self.LANGUAGE}"
            module = ""
        ''' if include_stub else ""
        return f'''\
            version = 1
            [[move]]
            old = "QUOLL-13"
            kind = "{kind}"
            complete = true
            successors = [
{targets}
            ]
        ''' + stub

    def split_fixture(self, name: str):
        case = self.root.parent / name
        old = case / "baseline"
        new = case / "current"
        self.workspace(old, ("language",))
        self.workspace(new, ("language", "profile_base", "profile_full"))
        self.package(old, "language", decisions={"language.decisions.md": "**QUOLL-13. Original composition**\n*Rejected* The old colocation.\n"}, pid=self.LANGUAGE)
        self.package(new, "language", decisions={"language.decisions.md": "**QUOLL-14. Consumer composition**\n*Formerly* QUOLL-13, in part\n*Rejected* The old colocation.\n\n**QUOLL-13.** *Superseded by* QUOLL-14\n"}, pid=self.LANGUAGE)
        self.package(new, "profile_base", decisions={"profile_base.decisions.md": "**BASE-1. Base boundary**\n*Formerly* QUOLL-13, in part\n*Rejected* Consumer-only placement.\n"}, pid=self.BASE)
        self.package(new, "profile_full", decisions={"profile_full.decisions.md": "**FULL-1. Full boundary**\n*Formerly* QUOLL-13, in part\n*Rejected* A single provider package.\n"}, pid=self.FULL)
        plan = self.plan(case, self.split_plan())
        return new, old, plan

    def test_complete_split_with_old_id_pointer_and_all_negative_checks(self) -> None:
        new, old, plan = self.split_fixture("split-pointer-positive")
        self.assertEqual([], [str(finding) for finding in self.workspace_findings(new, old, plan)])
        members = {member.name: member for member in load_package(new).workspace_members}
        for member, identifier in (("language", "QUOLL-14"), ("profile_base", "BASE-1"), ("profile_full", "FULL-1")):
            active = next(decision for decision in members[member].module_map[""].decisions.decisions if decision.id == identifier)
            self.assertEqual("QUOLL-13, in part", active.fields["Formerly"])
            self.assertIn("Rejected", active.fields)
        pointer = next(decision for decision in members["language"].module_map[""].decisions.decisions if decision.id == "QUOLL-13")
        self.assertFalse(pointer.active)
        self.assertEqual("QUOLL-14", pointer.successor)

        new, old, plan = self.split_fixture("split-whole-stub")
        self.write(old.parent, "invalid.toml", self.split_plan(kind="whole", successors=[("QUOLL-14", self.LANGUAGE, "")]))
        with self.assertRaisesRegex(ValueError, "whole move"):
            load_lifetime_plan(old.parent / "invalid.toml")

        new, old, plan = self.split_fixture("split-wrong-plan-pointer")
        self.write(old.parent, "invalid.toml", self.split_plan(stub_target="OTHER"))
        with self.assertRaisesRegex(ValueError, "declared active successor"):
            load_lifetime_plan(old.parent / "invalid.toml")

        new, old, plan = self.split_fixture("split-full-stub")
        self.write(new / "language", "language.decisions.md", "**QUOLL-14. Consumer composition**\n*Formerly* QUOLL-13, in part\n\n**QUOLL-13. Full old text**\n*Rejected* Not pointer-only.\n")
        findings = self.workspace_findings(new, old, plan)
        self.assert_rule(findings, "lifetime.stub-shape")
        self.assert_rule(findings, "lifetime.move-old-present")

        new, old, plan = self.split_fixture("split-missing-portion")
        self.write(new / "profile_base", "profile_base.decisions.md", "# No BASE-1.\n")
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.successor-missing")

        new, old, plan = self.split_fixture("split-old-active")
        self.write(new / "language", "language.decisions.md", "**QUOLL-14. Consumer composition**\n*Formerly* QUOLL-13, in part\n\n**QUOLL-13. Still active**\n")
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.move-old-present")

        new, old, plan = self.split_fixture("split-wrong-current-pointer")
        self.write(new / "language", "language.decisions.md", "**QUOLL-14. Consumer composition**\n*Formerly* QUOLL-13, in part\n\n**QUOLL-13.** *Superseded by* FULL-1\n")
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.stub-shape")

        new, old, plan = self.split_fixture("split-missing-stub")
        without_stub = self.plan(old.parent, self.split_plan(include_stub=False))
        self.assert_rule(self.workspace_findings(new, old, without_stub), "lifetime.stub-unplanned")

        new, old, plan = self.split_fixture("split-forged-formerly")
        self.write(new / "profile_base", "profile_base.decisions.md", "**BASE-1. Base boundary**\n*Formerly* QUOLL-99, in part\n")
        findings = self.workspace_findings(new, old, plan)
        self.assert_rule(findings, "lifetime.successor-formerly")
        self.assert_rule(findings, "lifetime.formerly-forged")

        new, old, plan = self.split_fixture("split-stale-successor")
        self.package(old, "language", decisions={"language.decisions.md": "**QUOLL-13. Original composition**\n\n**QUOLL-14. Already committed**\n"}, pid=self.LANGUAGE)
        self.assert_rule(self.workspace_findings(new, old, plan), "lifetime.successor-stale", 2)


class NotationLifetimeCase(PackageFixtures, unittest.TestCase):
    def test_a_retired_baseline_keeps_lifetime_and_diff_quiet(self) -> None:
        decisions = "**D-1. Declared**\n*Stated by* [declared]\n*Because* The declaration is self-contained.\n"
        current, baseline = self.pair(
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  declared    self-contained declaration\n```\n## Rules\n```\n  guarantee    public what and how\n```\n',
                "mod/mod.decisions.md": decisions,
            },
            {
                "mod/mod.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained declaration\n```\n## Rules\n```\n  ensures:\n    guarantee    public what and how\n```\n',
                "mod/mod.decisions.md": decisions,
            },
        )
        self.assertEqual([], baseline.findings)
        self.assertEqual([], [str(finding) for finding in semantic_findings(baseline)])
        self.assertEqual(
            [("declared", None, None), ("guarantee", None, None)],
            [(item.name, item.direction, item.opener) for item in current.module_map["mod"].header.items],
        )
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline)])
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(current, baseline)])


    def test_a_self_interface_declared_by_implements_keeps_a_retired_baseline_quiet(self) -> None:
        retired = (
            '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n'
            "## Structure\n```\n  defines:\n    declared    self-contained declaration\n    second      self-contained declaration\n```\n"
            "## Rules\n```\n  guarantee    public what and how\n```\n"
        )
        migrated = (
            '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n'
            "## Structure\n```\n  declared    self-contained declaration\n  second      self-contained declaration\n```\n"
            "## Rules\n```\n  guarantee    public what and how\n```\n"
        )
        current, baseline = self.pair({"mod/mod.h.md": migrated}, {"mod/mod.h.md": retired})
        self.assertEqual([], baseline.findings)
        self.assertEqual([], [str(finding) for finding in semantic_findings(baseline)])
        self.assertEqual(
            [("declared", None, "defines"), ("second", None, "defines"), ("guarantee", None, None)],
            [(item.name, item.direction, item.opener) for item in baseline.module_map["mod"].header.items],
        )
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline)])
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(current, baseline)])

        # A current tree still carrying the retired opener is not silenced by the baseline.
        unmigrated = self.make({"mod/mod.h.md": retired})
        self.assertEqual(
            ["notation.retired-opener"],
            [finding.rule for finding in check_package(unmigrated, baseline)],
        )

    def test_a_self_interface_with_defines_outside_structure_keeps_a_retired_baseline_quiet(self) -> None:
        retired = (
            '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n'
            "## Flow\n```\n  defines:\n    run    a public algorithm under a retired opener\n```\n"
            "## Rules\n```\n  defines:\n    kept    a public guarantee under a retired opener\n```\n"
        )
        migrated = (
            '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n'
            "## Flow\n```\n  run    a public algorithm under a retired opener\n```\n"
            "## Rules\n```\n  kept    a public guarantee under a retired opener\n```\n"
        )
        current, baseline = self.pair({"mod/mod.h.md": migrated}, {"mod/mod.h.md": retired})
        self.assertEqual([], baseline.findings)
        self.assertEqual([], [str(finding) for finding in semantic_findings(baseline)])
        self.assertEqual(
            [("run", None, "defines"), ("kept", None, "defines")],
            [(item.name, item.direction, item.opener) for item in baseline.module_map["mod"].header.items],
        )
        self.assertEqual([], [str(finding) for finding in check_package(current, baseline)])
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(current, baseline)])

        # A current tree still carrying the retired openers is not silenced by the baseline.
        unmigrated = self.make({"mod/mod.h.md": retired})
        self.assertEqual(
            ["notation.retired-opener", "notation.retired-opener"],
            [finding.rule for finding in check_package(unmigrated, baseline)],
        )


if __name__ == "__main__":
    unittest.main()
