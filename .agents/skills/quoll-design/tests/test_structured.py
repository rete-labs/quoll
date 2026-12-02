from __future__ import annotations

import hashlib
import itertools
import os
from pathlib import Path
import re
import sys
import subprocess
import tempfile
import textwrap
import unittest


TEST_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TEST_DIR.parent / "scripts"))

from alignment import select_classes  # noqa: E402
from quollcheck import (  # noqa: E402
    Decision,
    FileRecord,
    Finding,
    ProviderOperation,
    _SemanticChecker,
    content_hash,
    check_package,
    check_workspace,
    decision_lifetime_findings,
    extract_refs,
    hash_directory,
    load_package,
    parse_locator,
    parse_selector,
    structured_findings,
    semantic_findings,
    validate_structured,
)


PID = "pkg:quoll/example.com/demo"
VALID_HASH = "1220" + "0" * 64
VALID_COMMIT = "a" * 40
VALID_DEV = f"{PID}@v0.0.0-20240102030405-abcdef123456"


class AlignmentSelectionCase(unittest.TestCase):
    def partition_oracle(self, values: tuple[int, ...]) -> tuple[tuple[int, ...], tuple[int, ...]]:
        """Enumerate every feasible partition independently of the implementation."""
        starts = sorted(values)
        count = len(starts)
        if not count:
            return (), ()
        candidates = []
        for mask in range(1 << (count - 1)):
            cuts = [0]
            cuts.extend(index + 1 for index in range(count - 1) if mask & (1 << index))
            cuts.append(count)
            classes = [starts[begin:end] for begin, end in zip(cuts, cuts[1:])]
            if any(group[-1] - group[0] > 6 for group in classes):
                continue
            columns = tuple(group[-1] for group in classes)
            sizes = tuple(len(group) for group in classes)
            separation = sum(
                max(0, 4 - (later - earlier))
                for earlier, later in zip(columns, columns[1:])
            )
            padding = sum(
                column - required
                for group, column in zip(classes, columns)
                for required in group
            )
            candidates.append(((len(classes), separation, padding, sizes), columns, sizes))
        _key, columns, sizes = min(candidates)
        return columns, sizes

    def test_exact_boundaries_repeated_starts_and_every_objective(self) -> None:
        cases = {
            (): ((), ()),
            (10,): ((10,), (1,)),
            (10, 16): ((16,), (2,)),
            (10, 17): ((10, 17), (1, 1)),
            (5, 5, 5, 11): ((11,), (4,)),
            (7, 13, 17): ((7, 17), (1, 2)),
            # Fewest classes wins even over the zero-padding three-way split.
            (2, 6, 10): ((2, 10), (1, 2)),
            # Separation wins before padding.
            (2, 6, 9): ((2, 9), (1, 2)),
            # Padding distinguishes equal class count and separation.
            (2, 3, 9): ((3, 9), (2, 1)),
        }
        for values, expected in cases.items():
            with self.subTest(values=values):
                selected = select_classes(values)
                self.assertEqual(expected, (selected.columns, selected.sizes))
                self.assertEqual(expected, self.partition_oracle(values))

        # Equal numeric objectives use the lexicographically smallest sizes.
        selected = select_classes((2, 6, 10))
        self.assertEqual((1, 2), selected.sizes)
        alternatives = [
            ((2, 10), (1, 2)),
            ((6, 10), (2, 1)),
        ]
        metrics = []
        for columns, sizes in alternatives:
            classes = ((2,), (6, 10)) if sizes == (1, 2) else ((2, 6), (10,))
            metrics.append((
                len(classes),
                sum(max(0, 4 - (b - a)) for a, b in zip(columns, columns[1:])),
                sum(column - value for group, column in zip(classes, columns) for value in group),
                sizes,
            ))
        self.assertEqual(metrics[0][:3], metrics[1][:3])
        self.assertLess(metrics[0][3], metrics[1][3])

    def test_source_order_never_changes_selection(self) -> None:
        expected = ((7, 17), (1, 2))
        for values in itertools.permutations((7, 13, 17)):
            with self.subTest(values=values):
                selected = select_classes(values)
                self.assertEqual(expected, (selected.columns, selected.sizes))

    def test_exhaustive_small_inventory_partition_oracle(self) -> None:
        checked = 0
        for count in range(1, 7):
            for values in itertools.combinations_with_replacement(
                (2, 3, 4, 8, 9, 14, 15), count
            ):
                with self.subTest(values=values):
                    selected = select_classes(values)
                    self.assertEqual(
                        self.partition_oracle(values),
                        (selected.columns, selected.sizes),
                    )
                checked += 1
        self.assertEqual(1715, checked)

    def test_deep_item_inventory_has_no_recursion_dependency(self) -> None:
        self.assertGreater(1100, sys.getrecursionlimit())
        selected = select_classes((5,) * 1100)
        self.assertEqual(((5,), (1100,)), (selected.columns, selected.sizes))


class PackageFixtures:
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def with_kind(self, text: str) -> str:
        if re.search(r"(?m)^kind\s*=", text) is not None:
            return text
        if text.startswith("+++\n"):
            return text.replace("+++\n", '+++\nkind = "consumer"\n', 1)
        return '+++\nkind = "consumer"\n+++\n' + text

    def current(
        self,
        *,
        dependencies: list[str] | None = None,
        lock: str = "dependencies = []\n",
        modules: str = 'modules = ["mod"]\n',
    ) -> None:
        dependency_text = ", ".join(repr(item).replace("'", '"') for item in (dependencies or []))
        self.write(
            "package.quoll.toml",
            f'id = "{PID}"\nedition = "0.7.0"\ndescription = "Demo."\n'
            f"dependencies = [{dependency_text}]\n",
        )
        self.write("modules.quoll.toml", modules)
        self.write("package.lock.quoll.toml", lock)
        self.write("mod/mod.h.md", '+++\nkind = "consumer"\nimplementation = "self"\n+++\nA module.\n')


class PackageCase(PackageFixtures, unittest.TestCase):
    def test_valid_current_package_and_relationships(self) -> None:
        self.current()
        self.write(
            "mod/mod.private.h.md",
            '+++\nincludes = ["other"]\n"module lead" = true\n+++\nPrivate.\n',
        )
        self.write("mod/mod.body.md", '+++\nimplements = ["mod.item"]\n+++\nBody.\n')
        self.write("mod/mod.decisions.md", "**D1. First**\n*Stated by* [mod.item]\n")
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in package.findings])
        self.assertEqual(["", "mod"], [module.path for module in package.modules])
        module = package.module_map["mod"]
        self.assertEqual("mod/mod.h.md", module.header.path)
        self.assertEqual("mod/mod.private.h.md", module.private_header.path)
        self.assertEqual("mod/mod.body.md", module.body.path)
        self.assertEqual("D1", module.decisions.decisions[0].id)
        self.assertTrue(module.decisions.decisions[0].active)
        self.assertEqual("mod", module.header.module)
        self.assertEqual([], validate_structured(package))

    def test_legacy_baseline_is_not_accepted(self) -> None:
        self.write(
            "package.md",
            "---\nname: legacy\nmodules:\n  - alpha\n---\n# Legacy\n\nSee [old.item].\n",
        )
        self.write("alpha/alpha.h.md", "Legacy header.\n")
        package = load_package(self.root, baseline=True)
        self.assertIn("manifest.required", {finding.rule for finding in package.findings})
        self.assertIn("manifest.edition", {finding.rule for finding in package.findings})
        self.assertNotIn("source.placement", {finding.rule for finding in package.findings})

    def test_baseline_flag_does_not_bypass_current_edition_gate(self) -> None:
        self.write("package.md", "---\nname: old\n---\n")
        package = load_package(self.root, baseline=True)
        self.assertIn("manifest.required", {finding.rule for finding in package.findings})

    def test_unlisted_module_source_is_discovered_and_diagnosed(self) -> None:
        self.current(modules="modules = []\n")
        (self.root / "mod/mod.h.md").unlink()
        self.write("orphan/orphan.h.md", "A [missing].\n")
        package = load_package(self.root)
        source = next(source for source in package.files if source.kind == "header")
        self.assertEqual(["orphan/orphan.h.md"], [source.path])
        self.assertEqual("orphan", source.module)
        self.assertEqual(["missing"], source.references)
        self.assertEqual(["source.placement"], [finding.rule for finding in package.findings])

    def test_obsolete_build_md_is_not_discovered_or_parsed(self) -> None:
        self.current()
        self.write(
            "build.md",
            "+++\nexposes = 1\n+++\n## Structure\n```\n  ignored    [missing]\n```\n",
        )
        package = load_package(self.root)
        self.assertNotIn("build.md", [source.path for source in package.files])
        self.assertEqual([], [str(finding) for finding in package.findings])

    def test_malformed_toml_becomes_findings(self) -> None:
        for filename in (
            "package.quoll.toml",
            "modules.quoll.toml",
            "package.lock.quoll.toml",
        ):
            with self.subTest(filename=filename):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    for other in (
                        "package.quoll.toml",
                        "modules.quoll.toml",
                        "package.lock.quoll.toml",
                    ):
                        text = "id = [" if other == filename else (
                            'id = "pkg:quoll/example.com/x"\nedition = "0.7.0"\n'
                            'description = "x"\ndependencies = []\n'
                            if other == "package.quoll.toml"
                            else "modules = []\n" if other == "modules.quoll.toml" else "dependencies = []\n"
                        )
                        (root / other).write_text(text, encoding="utf-8")
                    package = load_package(root)
                    self.assertIn("toml.syntax", {finding.rule for finding in package.findings})

    def test_required_files_and_exact_schemas(self) -> None:
        package = load_package(self.root)
        self.assertEqual(
            {"manifest.required", "manifest.edition", "modules.required", "lock.required"},
            {finding.rule for finding in package.findings},
        )
        self.write(
            "package.quoll.toml",
            f'id = "{PID}"\nedition = 4\ndescription = "Demo"\n'
            'dependencies = "none"\nextra = true\n',
        )
        self.write("modules.quoll.toml", 'modules = ["../escape"]\nother = []\n')
        self.write("package.lock.quoll.toml", "dependencies = {}\nother = []\n")
        early_rules = {finding.rule for finding in load_package(self.root).findings}
        self.assertIn("manifest.keys", early_rules)
        self.assertIn("manifest.type", early_rules)
        self.assertIn("manifest.edition", early_rules)
        self.write(
            "package.quoll.toml",
            f'id = "{PID}"\nedition = "0.7.0"\ndescription = "Demo"\ndependencies = []\n',
        )
        rules = {finding.rule for finding in load_package(self.root).findings}
        self.assertIn("modules.path", rules)
        self.assertIn("modules.keys", rules)
        self.assertIn("lock.type", rules)
        self.assertIn("lock.keys", rules)

    def test_same_major_duplicates_and_distinct_majors(self) -> None:
        self.current(dependencies=[f"{PID}@v1.0.0", f"{PID}@v1.2.0"])
        findings = load_package(self.root).findings
        self.assertEqual(["manifest.duplicate"], [finding.rule for finding in findings])
        self.current(dependencies=[f"{PID}@v1.0.0", f"{PID}@v2.0.0"])
        self.assertEqual([], load_package(self.root).findings)

    def test_front_schema_and_view_and_decision_parsing(self) -> None:
        self.current()
        self.write(
            "mod/mod.body.md",
            textwrap.dedent(
                """\
                +++
                implements = ["api.run"]
                [aliases]
                old = "pkg:quoll/example.com/old@v1.2.3"
                +++
                Body.

                ## Structure

                ```
                  impl [api.run]:
                  ensures:
                    first    joined
                             statement
                    second   next statement
                  open:
                    third    independent
                ```
                """
            ),
        )
        self.write(
            "mod/mod.decisions.md",
            "# Decisions\n\n**D1. Original**\n*Stated by* [first]\n*Superseded by* [D2]\n\n"
            "**D2. Replacement**\n*Stated by* [second]\n",
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in package.findings])
        body = package.module_map["mod"].body
        self.assertEqual(["api.run"], body.front["implements"])
        first = body.items[0]
        self.assertEqual("first", first.name)
        self.assertEqual("joined statement", first.statements)
        self.assertEqual("ensures", first.direction)
        self.assertEqual("api.run", first.impl)
        self.assertEqual(13, first.line)
        self.assertEqual("open", body.items[2].direction)
        self.assertIsNone(body.items[2].impl)
        decisions = package.module_map["mod"].decisions.decisions
        self.assertEqual(["D1", "D2"], [decision.id for decision in decisions])
        self.assertEqual(["Original", "Replacement"], [decision.title for decision in decisions])
        self.assertEqual([3, 7], [decision.line for decision in decisions])
        self.assertEqual([5, 8], [decision.end_line for decision in decisions])
        self.assertEqual("[first]", decisions[0].fields["Stated by"])
        self.assertFalse(decisions[0].active)
        self.assertEqual("D2", decisions[0].successor)
        self.assertTrue(decisions[1].active)
        self.assertIsNone(decisions[1].successor)

    def test_public_header_kind_implements_and_pair_parsing(self) -> None:
        self.current()
        self.write(
            "mod/mod.h.md",
            "+++\nkind = \"consumer\"\nimplements = [\"api\"]\n+++\n"
            "## Structure\n```\n  local    meaning\n  impl [api]:\n    run    [local]\n```\n",
        )
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in package.findings])
        header = package.module_map["mod"].header
        self.assertEqual("consumer", header.front["kind"])
        self.assertEqual(["api"], header.front["implements"])
        self.assertEqual(["local", "run"], [item.name for item in header.items])
        self.assertIsNone(header.items[0].impl)
        self.assertEqual("api", header.items[1].impl)
        self.assertEqual("[local]", header.items[1].statements)

    def test_kind_and_header_implements_front_validation(self) -> None:
        cases = (
            ("mod/mod.h.md", '+++\nkind = "abstract"\n+++\nModule.\n', "front.type"),
            ("mod/mod.private.h.md", '+++\nimplements = ["api"]\n+++\nPrivate.\n', "front.keys"),
            ("mod/mod.body.md", '+++\nkind = "consumer"\n+++\nBody.\n', "front.keys"),
            ("mod/mod.decisions.md", '+++\nkind = "consumer"\n+++\n', "front.keys"),
        )
        for relative, text, rule in cases:
            with self.subTest(relative=relative):
                self.current()
                self.write(relative, text)
                package = load_package(self.root)
                self.assertIn(rule, {finding.rule for finding in package.findings})
                (self.root / relative).unlink()

    def test_titleless_pointer_stub_preserves_id_and_successor(self) -> None:
        self.current()
        self.write(
            "mod/mod.decisions.md",
            "**D1.** *Superseded by* D2\n\n**D2. Current**\n*Stated by* [mod.item]\n",
        )
        package = load_package(self.root)
        decisions = package.module_map["mod"].decisions.decisions
        self.assertEqual(["D1", "D2"], [decision.id for decision in decisions])
        self.assertEqual("", decisions[0].title)
        self.assertFalse(decisions[0].active)
        self.assertEqual("D2", decisions[0].successor)
        self.assertEqual({"Superseded by": "D2"}, decisions[0].fields)
        self.assertTrue(decisions[1].active)
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(package)])

    def test_view_ignores_tab_opening_lines(self) -> None:
        self.current()
        self.write(
            "mod/mod.h.md",
            "## Structure\n\n```\n  first    one\n  \tbad    ignored\n  second   two\n```\n",
        )
        source = load_package(self.root).module_map["mod"].header
        self.assertEqual(["first", "second"], [item.name for item in source.items])
        self.assertEqual([4, 6], [item.line for item in source.items])

    def test_tilde_view_items_references_and_lines(self) -> None:
        self.current()
        self.write(
            "mod/mod.h.md",
            "Lead [before].\n## Structure\n~~~quoll\n  first    [inside]\n~~~\nAfter [after].\n",
        )
        source = load_package(self.root).module_map["mod"].header
        self.assertEqual(["first"], [item.name for item in source.items])
        self.assertEqual(4, source.items[0].line)
        self.assertEqual(["before", "inside", "after"], source.references)
        self.assertEqual(
            [("before", 1), ("inside", 4), ("after", 6)],
            extract_refs(source, with_lines=True),
        )

    def test_heading_subset_controls_parsing_and_reference_masking(self) -> None:
        invalid = (
            "Structure\n--------",
            "Structure\n========",
            "  ## Structure",
            "##  Structure",
            "##\tStructure",
            "## Structure ##",
            "## Structure  ",
            "##",
        )
        for heading in ("## Structure", *invalid):
            with self.subTest(opening=heading):
                self.current()
                self.write(
                    "mod/mod.h.md",
                    heading + "\n```\n  item    [inside]\n```\n",
                )
                source = load_package(self.root).module_map["mod"].header
                expected = ["item"] if heading == "## Structure" else []
                self.assertEqual(expected, [item.name for item in source.items])
                self.assertEqual(["inside"] if expected else [], source.references)

        nonclosing = (
            "Outside\n--------",
            "Outside\n========",
            "  ## Outside",
            "##  Outside",
            "##\tOutside",
            "## Outside ##",
            "## Outside  ",
            "##",
            "### Outside",
        )
        for heading in ("# Outside", "## Outside", *nonclosing):
            with self.subTest(closing=heading):
                self.current()
                self.write(
                    "mod/mod.h.md",
                    "## Structure\n" + heading + "\n```\n  item    [inside]\n```\n",
                )
                source = load_package(self.root).module_map["mod"].header
                closed = heading in {"# Outside", "## Outside"}
                self.assertEqual([] if closed else ["item"], [item.name for item in source.items])
                self.assertEqual([] if closed else ["inside"], source.references)

    def test_literal_heading_examples_and_duplicate_sections_stay_outside_views(self) -> None:
        self.current()
        self.write(
            "mod/mod.h.md",
            "~~~text\nStructure\n--------\nOther\n=====\n## Structure\n[literal]\n~~~\n"
            "## Structure\n```\n  first    [view]\n```\n"
            "## Structure\n```\n  duplicate    [not a view]\n```\n"
            "After [after].\n",
        )
        source = load_package(self.root).module_map["mod"].header
        self.assertEqual(["first"], [item.name for item in source.items])
        self.assertEqual(["view", "after"], source.references)

    def test_fence_recognition_uses_the_gfm_indentation_limit(self) -> None:
        self.assertEqual(["outside"], extract_refs("   ```\n[inside]\n   ```\n[outside]\n"))
        self.assertEqual(["outside"], extract_refs("    ```\n[outside]\n"))

        self.current()
        self.write(
            "mod/mod.h.md",
            "## Structure\n    ```\n  item    [outside]\n",
        )
        source = load_package(self.root).module_map["mod"].header
        self.assertEqual([], source.items)
        self.assertEqual(["outside"], source.references)

        script = TEST_DIR.parent / "scripts" / "check_blocks.py"
        result = subprocess.run(
            [sys.executable, "-I", str(script), str(self.root)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertIn("problems: 0", result.stdout)

    def test_longer_literal_fence_ignores_shorter_internal_fence(self) -> None:
        text = "````text\n```\n[inside]\n````\n[outside]\n"
        self.assertEqual(["outside"], extract_refs(text))
        self.assertEqual([("outside", 5)], extract_refs(text, with_lines=True))

    def test_block_command_checks_structure_and_longer_fences(self) -> None:
        self.current()
        self.write(
            "broken.h.md",
            "## Structure\n~~~quoll\n  broken statement\n  wide  valid\n~~~\n",
        )
        script = TEST_DIR.parent / "scripts" / "check_blocks.py"
        result = subprocess.run(
            [sys.executable, "-I", str(script), str(self.root)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertIn("no two spaces after the name", result.stdout)
        self.assertNotIn("columns", result.stdout)
        self.assertIn("problems: 1", result.stdout)

        (self.root / "broken.h.md").write_text(
            "## Structure\n~~~~quoll\n  first   valid\n~~~  not a closing fence\n  second  also valid\n~~~~\n",
            encoding="utf-8",
        )
        result = subprocess.run(
            [sys.executable, "-I", str(script), str(self.root)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertIn("continuation starts at column 2; expected 5", result.stdout)
        self.assertIn("problems: 1", result.stdout)

    def test_block_command_uses_only_plain_atx_view_boundaries(self) -> None:
        self.current()
        script = TEST_DIR.parent / "scripts" / "check_blocks.py"
        invalid = (
            "Structure\n--------",
            "Structure\n========",
            "  ## Structure",
            "##  Structure",
            "##\tStructure",
            "## Structure ##",
            "## Structure  ",
            "##",
        )
        for heading in ("## Structure", *invalid):
            with self.subTest(opening=heading):
                self.write(
                    "broken.h.md",
                    heading + "\n```\n  broken statement\n```\n",
                )
                result = subprocess.run(
                    [sys.executable, "-I", str(script), str(self.root)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                expected = "problems: 1" if heading == "## Structure" else "problems: 0"
                self.assertIn(expected, result.stdout)

        nonclosing = (
            "Outside\n--------",
            "Outside\n========",
            "  ## Outside",
            "##  Outside",
            "##\tOutside",
            "## Outside ##",
            "## Outside  ",
            "##",
            "### Outside",
        )
        for heading in ("# Outside", "## Outside", *nonclosing):
            with self.subTest(closing=heading):
                self.write(
                    "broken.h.md",
                    "## Structure\n" + heading + "\n```\n  broken statement\n```\n",
                )
                result = subprocess.run(
                    [sys.executable, "-I", str(script), str(self.root)],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                closed = heading in {"# Outside", "## Outside"}
                self.assertIn("problems: 0" if closed else "problems: 1", result.stdout)

    def test_block_command_ignores_fillable_lines_and_preserves_input(self) -> None:
        self.current()
        first = "  workspace  " + "x" * 40
        continuation = "             " + "y" * (100 - len(first) - 1)
        wide_first = "  release    " + "x" * 80
        wide_continuation = "             " + "y" * 20
        text = (
            "## Structure\n```\n"
            + first + "\n" + continuation + "\n"
            + wide_first + "\n" + wide_continuation + "\n"
            + "  depth      already filled\n"
            + "```\n"
        )
        self.write("fillable.h.md", text)
        script = TEST_DIR.parent / "scripts" / "check_blocks.py"
        result = subprocess.run(
            [sys.executable, "-I", str(script), str(self.root)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertNotIn("fillable", result.stdout)
        self.assertNotIn("columns", result.stdout)
        self.assertIn("problems: 0", result.stdout)
        self.assertEqual(text, (self.root / "fillable.h.md").read_text(encoding="utf-8"))

    def test_malformed_front_matter_is_safe(self) -> None:
        self.current()
        self.write("mod/mod.h.md", "+++\nincludes = [\n+++\nText [still.visible].\n")
        package = load_package(self.root)
        self.assertIn("front.toml", {finding.rule for finding in package.findings})
        self.assertIn("still.visible", package.module_map["mod"].header.references)

    def test_reference_masking_and_physical_lines(self) -> None:
        text = (
            "Before [one] and `[code]`.\n\n"
            "```text\n[literal]\n```\n"
            "## Structure\n```\n  impl [target]:\n    item    [two] `or [code]`\n```\n"
            "After [three].\n"
        )
        self.assertEqual(["one", "target", "two", "three"], extract_refs(text))
        self.assertEqual(
            [("one", 1), ("target", 8), ("two", 9), ("three", 11)],
            extract_refs(text, with_lines=True),
        )
        self.assertEqual(["x"], extract_refs("Plain [x].\n- [x] literal task\n"))
        self.assertEqual(
            ["real.item"],
            extract_refs("A [label](https://example.com) and [real.item]."),
        )

    def test_current_language_structured_files(self) -> None:
        repository = TEST_DIR.parents[3]
        self.assertEqual([], [str(finding) for finding in structured_findings(repository / "language")])

    def test_every_current_language_pointer_stub_chain(self) -> None:
        repository = TEST_DIR.parents[3]
        workspace = load_package(repository)
        members = {package.name: package for package in workspace.workspace_members}
        language = members["language"]
        canonical = members["canonical"]
        retired_language_paths = {
            "layout/layout.decisions.md",
            "grammar/grammar.decisions.md",
            "model/model.decisions.md",
            "source/source.decisions.md",
        }
        self.assertTrue(
            retired_language_paths.isdisjoint(source.path for source in language.files)
        )
        expected = {
            ("language", "language.decisions.md"): {
                "QUOLL-5": "QUOLL-13",
                "QUOLL-6": "QUOLL-13",
                "QUOLL-7": "QUOLL-12",
                "QUOLL-8": "WS-3",
                "QUOLL-9": "QUOLL-12",
                "QUOLL-13": "QUOLL-14",
            },
            ("language", "semantics/semantics.decisions.md"): {
                "MODEL-3": "MODEL-44",
                "MODEL-7": "MODEL-65",
                "MODEL-20": "MODEL-64",
                "MODEL-28": "QUOLL-13",
                "MODEL-35": "QUOLL-13",
                "MODEL-44": "MODEL-69",
            },
            ("language", "workflow/workflow.decisions.md"): {"MODEL-9": "MODEL-77"},
            ("language", "principles/principles.decisions.md"): {"PRINC-17": "PRINC-21"},
            ("canonical", "canonical.decisions.md"): {
                "SOURCE-4": "SOURCE-36",
                "SOURCE-5": "SOURCE-37",
                "SOURCE-6": "SOURCE-19",
                "SOURCE-7": "SOURCE-38",
                "SOURCE-10": "SOURCE-20",
                "SOURCE-13": "SOURCE-44",
                "SOURCE-17": "SOURCE-24",
                "SOURCE-19": "SOURCE-46",
                "SOURCE-20": "SOURCE-41",
                "SOURCE-41": "SOURCE-49",
            },
            ("canonical", "layout/layout.decisions.md"): {
                "LAYOUT-2": "LAYOUT-22",
                "LAYOUT-11": "LAYOUT-30",
            },
            ("canonical", "grammar/grammar.decisions.md"): {
                "GRAM-1": "GRAM-39",
                "GRAM-6": "GRAM-44",
                "GRAM-9": "GRAM-47",
                "GRAM-12": "GRAM-49",
                "GRAM-25": "GRAM-37",
                "GRAM-37": "GRAM-58",
                "GRAM-51": "GRAM-65",
            },
        }
        sources = {
            (package.name, source.path): source
            for package in (language, canonical)
            for source in package.files
            if source.kind == "decisions"
        }
        expected_pointers = {
            (package, path, old_id)
            for (package, path), chains in expected.items()
            for old_id in chains
        }
        actual_pointers = {
            (package, path, decision.id)
            for (package, path), source in sources.items()
            for decision in source.decisions
            if not decision.active
        }
        self.assertEqual(expected_pointers, actual_pointers)

        decisions: dict[str, Decision] = {}
        for source in [*language.files, *canonical.files, *workspace.files]:
            for decision in source.decisions:
                self.assertNotIn(decision.id, decisions)
                decisions[decision.id] = decision

        for (package, path), chains in expected.items():
            with self.subTest(package=package, path=path):
                for old_id, successor_id in chains.items():
                    with self.subTest(old_id=old_id, successor_id=successor_id):
                        stub = decisions[old_id]
                        self.assertFalse(stub.active)
                        self.assertEqual("", stub.title)
                        self.assertEqual(successor_id, stub.successor)
                        self.assertEqual({"superseded by"}, {key.casefold() for key in stub.fields})
                        self.assertEqual(1, len([line for line in stub.text.splitlines() if line.strip()]))

                        terminal = stub
                        seen: set[str] = set()
                        while not terminal.active:
                            self.assertNotIn(terminal.id, seen)
                            seen.add(terminal.id)
                            self.assertIsNotNone(terminal.successor)
                            self.assertIn(terminal.successor, decisions)
                            terminal = decisions[terminal.successor]
                        self.assertTrue(terminal.active)

        self.assertTrue(decisions["WS-3"].active)
        self.assertEqual("QUOLL-8", decisions["WS-3"].fields["Formerly"])
        for package in (language, canonical):
            with self.subTest(package=package.name, check="structural decision lifetime"):
                self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(package)])


class ImplementationCase(PackageFixtures, unittest.TestCase):
    def make(
        self,
        header: str,
        *,
        body: str | None = None,
        files: dict[str, str] | None = None,
        modules: tuple[str, ...] = ("mod",),
    ) -> tuple[object, _SemanticChecker]:
        self.current(modules="modules = [" + ", ".join(f'"{module}"' for module in modules) + "]\n")
        self.write("demo.h.md", self.with_kind('+++\nimplementation = "self"\n+++\nRoot.\n'))
        self.write("mod/mod.h.md", self.with_kind(header))
        if body is None and (self.root / "mod/mod.body.md").exists():
            (self.root / "mod/mod.body.md").unlink()
        if body is not None:
            self.write("mod/mod.body.md", body)
        for relative, text in (files or {}).items():
            self.write(relative, self.with_kind(text) if relative.endswith(".h.md") else text)
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        return package, checker

    def test_action_free_self_and_explicit_default_and_named_body(self) -> None:
        for kind in ('kind = "consumer"\n', ""):
            with self.subTest(implicit=not kind):
                package, checker = self.make(f'+++\n{kind}implementation = "self"\n+++\nModule.\n')
                self.assertEqual([], [str(finding) for finding in package.findings])
                self.assertEqual([], [str(finding) for finding in checker.run()])
                interface = checker.model.by_source["mod/mod.h.md"]
                self.assertEqual({"demo.h.md", "mod/mod.h.md"}, {item.source.path for item in checker.model.self_implemented})
                self.assertEqual([], checker.model.body_implementations.get(interface, []))
                self.assertEqual(set(), checker.model.implemented["mod"])

        package, checker = self.make(
            '+++\nkind = "consumer"\n+++\n## Flow\n```\n  run    action\n```\n',
            body='+++\nimplements = ["default"]\n+++\nBody.\n',
        )
        self.assertEqual([], [str(finding) for finding in checker.run()])
        default = checker.model.by_source["mod/mod.h.md"]
        self.assertEqual({"demo.h.md"}, {item.source.path for item in checker.model.self_implemented})
        self.assertEqual([("mod", "default")], [(module.path, reference) for module, reference in checker.model.body_implementations[default]])
        self.assertEqual({default}, checker.model.implemented["mod"])

        package, checker = self.make(
            '+++\nimplementation = "self"\n+++\nModule.\n',
            body='+++\nimplements = ["api"]\n+++\nBody.\n',
            files={
                "mod/api.h.md": '+++\nkind = "consumer"\n+++\nNamed contract.\n',
                "mod/secret.private.h.md": '+++\nimplementation = "self"\n+++\nPrivate contract.\n',
            },
        )
        self.assertEqual([], [str(finding) for finding in checker.run()])
        default = checker.model.by_source["mod/mod.h.md"]
        named = checker.model.by_source["mod/api.h.md"]
        self.assertEqual({"demo.h.md", "mod/mod.h.md", "mod/secret.private.h.md"}, {item.source.path for item in checker.model.self_implemented})
        self.assertEqual([("mod", "api")], [(module.path, reference) for module, reference in checker.model.body_implementations[named]])
        self.assertNotIn(named, checker.model.self_implemented)
        self.assertNotIn(default, checker.model.body_implementations)

    def test_missing_kind_is_rejected_and_explicit_controls_pass(self) -> None:
        for header in (
            "Module.\n",
            '## Flow\n```\n  run    action\n```\n',
        ):
            with self.subTest(flow=bool(header.startswith("## Flow"))):
                package, _checker = self.make(
                    '+++\nkind = "consumer"\n+++\nModule.\n',
                    body='+++\nimplements = ["default"]\n+++\nBody.\n',
                )
                self.write("mod/mod.h.md", header)
                package = load_package(self.root)
                checker = _SemanticChecker(package, ())
                self.assertEqual(
                    ["mod/mod.h.md: error semantic.interface-kind mod: interface must declare kind = \"consumer\" or \"provider\""],
                    [str(finding) for finding in checker.run()],
                )
                self.assertEqual({checker.model.by_source["mod/mod.h.md"]}, checker.model.implemented["mod"])

        package, checker = self.make('+++\nkind = "provider"\n+++\nProvider.\n')
        self.assertEqual([], [str(finding) for finding in checker.run()])

        package, checker = self.make('+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n')
        self.assertEqual([], [str(finding) for finding in checker.run()])

        package, checker = self.make(
            '+++\nkind = "consumer"\n+++\n## Flow\n```\n  run    action\n```\n',
            body='+++\nimplements = ["default"]\n+++\nBody.\n',
        )
        self.assertEqual([], [str(finding) for finding in checker.run()])

        package, checker = self.make('+++\nkind = "abstract"\n+++\nUnknown.\n')
        self.assertEqual(
            ["mod/mod.h.md: error front.type kind: value must be consumer or provider"],
            [str(finding) for finding in package.findings],
        )
        self.assertEqual([], [str(finding) for finding in checker.run()])

    def test_missing_flow_provider_and_wrong_self_fail_exactly(self) -> None:
        package, checker = self.make("Module.\n")
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: consumer interface has no explicit self or owning-body implementation"],
            [str(finding) for finding in checker.run()],
        )

        package, checker = self.make('+++\nkind = "provider"\nimplementation = "self"\n+++\nProvider.\n')
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: a provider interface cannot declare self implementation"],
            [str(finding) for finding in checker.run()],
        )

        package, checker = self.make('+++\nimplementation = "self"\n+++\n## Flow\n```\n  run    action\n```\n')
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: a self-implementing consumer interface cannot promise Flow actions"],
            [str(finding) for finding in checker.run()],
        )

        package, checker = self.make('+++\nimplementation = "body"\n+++\nModule.\n')
        self.assertIn(
            "mod/mod.h.md: error front.type implementation: value must be self",
            [str(finding) for finding in package.findings],
        )
        self.assertIn(
            "mod/mod.h.md: error semantic.implemented mod: consumer interface has no explicit self or owning-body implementation",
            [str(finding) for finding in checker.run()],
        )

    def test_implicit_duplicate_self_body_and_external_backing_fail(self) -> None:
        package, checker = self.make(
            '+++\nkind = "consumer"\n+++\nModule.\n',
            body="Body.\n",
        )
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: consumer interface has no explicit self or owning-body implementation"],
            [str(finding) for finding in checker.run()],
        )
        self.assertEqual(set(), checker.model.implemented["mod"])

        package, checker = self.make(
            '+++\nimplementation = "self"\n+++\nModule.\n',
            body='+++\nimplements = ["default"]\n+++\nBody.\n',
        )
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: self-implementing consumer interface also has an owning-body implementation"],
            [str(finding) for finding in checker.run()],
        )

        package, checker = self.make(
            "Module.\n",
            body='+++\nimplements = ["default", "default"]\n+++\nBody.\n',
        )
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: consumer interface has duplicate owning-body implementations"],
            [str(finding) for finding in checker.run()],
        )
        default = checker.model.by_source["mod/mod.h.md"]
        self.assertEqual(2, len(checker.model.body_implementations[default]))

        package, checker = self.make(
            '+++\nimplementation = "self"\n+++\nModule.\n',
            files={
                "mod/api.h.md": '+++\nimplementation = "self"\n+++\nNamed consumer.\n',
                "consumer/consumer.h.md": '+++\nimplementation = "self"\n+++\nConsumer.\n',
                "consumer/consumer.body.md": '+++\nimplements = ["mod.api"]\n+++\nBody.\n',
            },
            modules=("mod", "consumer"),
        )
        self.assertEqual(
            ["consumer/consumer.body.md: error semantic.implementable mod.api: an external module cannot implement a consumer interface"],
            [str(finding) for finding in checker.run()],
        )
        named = checker.model.by_source["mod/api.h.md"]
        self.assertNotIn(named, checker.model.body_implementations)

        package, checker = self.make(
            '+++\nimplementation = "self"\n+++\nModule.\n',
            files={
                "mod/api.h.md": '+++\nkind = "consumer"\nimplementation = "self"\n+++\nExplicit consumer.\n',
                "consumer/consumer.h.md": '+++\nimplementation = "self"\n+++\nConsumer.\n',
                "consumer/consumer.body.md": '+++\nimplements = ["mod.api"]\n+++\nBody.\n',
            },
            modules=("mod", "consumer"),
        )
        self.assertEqual(
            ["consumer/consumer.body.md: error semantic.implementable mod.api: an external module cannot implement a consumer interface"],
            [str(finding) for finding in checker.run()],
        )

    def test_inherited_flow_action_also_excludes_self(self) -> None:
        package, checker = self.make(
            '+++\nimplementation = "self"\nincludes = ["api"]\n+++\nModule.\n',
            body='+++\nimplements = ["api"]\n+++\nBody.\n',
            files={"mod/api.h.md": "## Flow\n```\n  run    action\n```\n"},
        )
        self.assertEqual(
            ["mod/mod.h.md: error semantic.implemented mod: a self-implementing consumer interface cannot promise Flow actions"],
            [str(finding) for finding in checker.run()],
        )
        named = checker.model.by_source["mod/api.h.md"]
        self.assertEqual([("mod", "api")], [(module.path, reference) for module, reference in checker.model.body_implementations[named]])

    def provider_dependency(self, name: str, pid: str | None = None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        package_id = pid or f"pkg:quoll/example.com/{name}"
        files = {
            "package.quoll.toml": f'id = "{package_id}"\nedition = "0.7.0"\ndescription = "Dependency."\ndependencies = []\n',
            "modules.quoll.toml": "modules = []\n",
            "package.lock.quoll.toml": "dependencies = []\n",
            f"{name}.h.md": self.with_kind('+++\nimplementation = "self"\n[exposes]\napi = "api"\n+++\nRoot.\n'),
            "api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n',
        }
        for relative, text in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return load_package(root)

    def declare_dependencies(self, dependencies: list[object]) -> None:
        selectors = ", ".join(f'"{dependency.id}@v1.0.0"' for dependency in dependencies)
        path = self.root / "package.quoll.toml"
        path.write_text(path.read_text().replace("dependencies = []", f"dependencies = [{selectors}]"), encoding="utf-8")

    def test_unknown_provider_reference_fails_exactly(self) -> None:
        package, checker = self.provider_package()
        package.provider_operations = [ProviderOperation("missing", "reference")]
        self.assertEqual(
            ["missing: error semantic.provider-reference missing: provider contract reference must resolve to exactly one provider interface; no target bears this name"],
            [str(finding) for finding in checker.run()],
        )
        self.assertEqual({}, checker.provider_backing)

    def test_consumer_and_malformed_provider_references_fail_exactly(self) -> None:
        package, checker = self.provider_package()
        package.provider_operations = [ProviderOperation("mod.consumer", "reference")]
        self.assertEqual(
            ["mod.consumer: error semantic.provider-reference mod.consumer: provider contract reference must resolve to exactly one provider interface"],
            [str(finding) for finding in checker.run()],
        )

        package, checker = self.provider_package()
        package.provider_operations = [ProviderOperation("mod..api", "reference")]
        self.assertEqual(
            ["mod..api: error semantic.provider-reference mod..api: provider contract reference must resolve to exactly one provider interface; reference has an empty name segment"],
            [str(finding) for finding in checker.run()],
        )

    def test_provider_reference_without_root_context_fails_closed(self) -> None:
        self.current()
        self.write("demo.body.md", "Root body.\n")
        self.write("mod/mod.h.md", '+++\nkind = "provider"\n+++\nProvider.\n')
        package = load_package(self.root)
        package.provider_operations = [ProviderOperation("mod.default", "reference")]
        checker = _SemanticChecker(package, ())
        findings = checker.run()
        self.assertIn(
            "mod.default: error semantic.provider-reference mod.default: provider contract reference has no root resolution context",
            [str(finding) for finding in findings],
        )
        self.assertEqual({}, checker.provider_backing)

    def test_ambiguous_provider_reference_fails_exactly(self) -> None:
        first = self.provider_dependency("shared", "pkg:quoll/one.example/shared")
        second = self.provider_dependency("shared", "pkg:quoll/two.example/shared")
        package, _checker = self.provider_package()
        self.declare_dependencies([first, second])
        package = load_package(self.root)
        package.provider_operations = [ProviderOperation("shared.api", "reference")]
        checker = _SemanticChecker(package, (first, second))
        self.assertEqual(
            ["shared.api: error semantic.provider-reference shared.api: provider contract reference must resolve to exactly one provider interface; name identifies multiple targets at one precedence"],
            [str(finding) for finding in checker.run()],
        )
        self.assertEqual({}, checker.provider_backing)

    def test_dependency_alias_and_cross_package_provider_references_are_valid(self) -> None:
        external = self.provider_dependency("external")
        package, _checker = self.provider_package()
        self.declare_dependencies([external])
        self.write(
            "demo.h.md",
            self.with_kind(f'+++\nimplementation = "self"\n[aliases]\next = "{external.id}@v1.0.0"\n+++\nRoot.\n'),
        )
        package = load_package(self.root)
        operations = [
            ProviderOperation("ext.api", "reference"),
            ProviderOperation("external.api", "reference"),
        ]
        package.provider_operations = operations
        checker = _SemanticChecker(package, (external,))
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual({}, checker.provider_backing)
        root = package.module_map[""]
        resolver = checker.resolver_for(root.header, root)
        for operation in operations:
            resolution = resolver.resolve(operation.interface, relation=True)
            self.assertEqual("ok", resolution.status)
            self.assertEqual(1, len(resolution.targets))
            self.assertEqual("api.h.md", resolution.targets[0].source.path)
            self.assertEqual(external.id, resolution.targets[0].package.id)
            self.assertEqual("provider", resolution.targets[0].interface.kind)

    def provider_package(self) -> tuple[object, _SemanticChecker]:
        return self.make(
            '+++\nimplementation = "self"\nimplements = ["api"]\n+++\nModule.\n',
            files={
                "mod/api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n',
                "mod/other.h.md": '+++\nkind = "provider"\n+++\nOther.\n',
                "mod/consumer.h.md": '+++\nimplementation = "self"\nimplements = ["other"]\n+++\nOther consumer.\n',
            },
        )

    def test_provider_reference_needs_no_selection_and_operation_backing_is_exact(self) -> None:
        package, checker = self.provider_package()
        reference = ProviderOperation("mod.api", "reference")
        package.provider_operations = [reference]
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual({}, checker.provider_backing)

        package, checker = self.provider_package()
        operation = ProviderOperation("mod.api", "occurrence discovery")
        package.provider_operations = [operation]
        self.assertEqual(
            ["mod.api: error semantic.provider-backed occurrence discovery: operational use requires a selected implementation supplying this provider capability"],
            [str(finding) for finding in checker.run()],
        )
        self.assertEqual({}, checker.provider_backing)

        package, checker = self.provider_package()
        package.provider_operations = [operation]
        package.provider_selections = {"mod.api": "mod.consumer"}
        self.assertEqual(
            ["mod.api: error semantic.provider-backed occurrence discovery: selected implementation does not supply the operation's provider capability"],
            [str(finding) for finding in checker.run()],
        )
        self.assertEqual({}, checker.provider_backing)

        package, checker = self.provider_package()
        operations = [
            ProviderOperation("mod.api", capability)
            for capability in ("occurrence discovery", "target resolution", "structural mapping", "publication mapping", "another supplied capability")
        ]
        package.provider_operations = operations
        package.provider_selections = {"mod.api": "mod.default"}
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual(set(operations), set(checker.provider_backing))
        self.assertEqual({"mod/mod.h.md"}, {target.source.path for target in checker.provider_backing.values()})

    def test_owning_module_can_supply_selected_provider_capability(self) -> None:
        package, checker = self.make(
            '+++\nkind = "consumer"\n+++\nModule.\n',
            body='+++\nimplements = ["default", "api"]\n+++\nBody.\n',
            files={"mod/api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n'},
        )
        operation = ProviderOperation("mod.api", "target resolution")
        package.provider_operations = [operation]
        package.provider_selections = {"mod.api": "mod"}
        self.assertEqual([], [str(finding) for finding in checker.run()])
        backed = checker.provider_backing[operation]
        self.assertEqual("module", backed.kind)
        self.assertEqual("mod", backed.module.path)


class GraphTraversalCase(PackageFixtures, unittest.TestCase):
    def package(self, modules: tuple[str, ...] = ()) -> None:
        self.current(modules="modules = [" + ", ".join(f'"{module}"' for module in modules) + "]\n")
        (self.root / "mod/mod.h.md").unlink()
        self.write("demo.h.md", self.with_kind('+++\nimplementation = "self"\n+++\nRoot.\n'))

    def test_deep_exposure_chain_and_default_self_exposure_are_complete(self) -> None:
        depth = sys.getrecursionlimit() + 50
        self.package()
        declarations = [
            "+++",
            'implementation = "self"',
            "[exposes]",
            'default = "default"',
            *(f'a{index} = "demo.a{index + 1}"' for index in range(depth - 1)),
            f'a{depth - 1} = "default"',
            "+++",
            "Root.",
        ]
        self.write("demo.h.md", self.with_kind("\n".join(declarations) + "\n"))
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        self.assertEqual([], [str(finding) for finding in package.findings])
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual(depth + 1, len(checker.model.exposures))
        self.assertEqual({"ok"}, {exposure.resolution.status for exposure in checker.model.exposures})
        self.assertEqual({"demo.h.md"}, {exposure.target.source.path for exposure in checker.model.exposures})
        self.assertEqual(("demo.h.md",), checker.public_reading.paths)

    def test_multi_node_exposure_cycle_has_exact_members(self) -> None:
        self.package()
        self.write(
            "demo.h.md",
            self.with_kind('+++\nimplementation = "self"\n[exposes]\ndefault = "default"\na = "demo.b"\nb = "demo.c"\nc = "demo.a"\n+++\nRoot.\n'),
        )
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        findings = checker.run()
        self.assertEqual(
            [
                ("semantic.exposure-cycle", name, "exposure declarations form a cycle")
                for name in ("a", "b", "c")
            ],
            [(finding.rule, finding.subject, finding.detail) for finding in findings],
        )
        default = next(exposure for exposure in checker.model.exposures if exposure.name == "default")
        self.assertEqual("ok", default.resolution.status)

    def test_deep_alias_chain_diamond_and_repeated_references_resolve_identically(self) -> None:
        depth = sys.getrecursionlimit() + 50
        self.package()
        aliases = [f'a{index} = "a{index + 1}"' for index in range(depth - 1)]
        aliases.extend([
            f'a{depth - 1} = "shared"',
            'shared = "api"',
            'left = "shared"',
            'right = "shared"',
            'left_again = "shared"',
            'right_again = "shared"',
        ])
        self.write(
            "demo.h.md",
            self.with_kind('+++\nimplementation = "self"\n[aliases]\n' + "\n".join(aliases) + '\n+++\nResolve [a0], [left], [right], [left], and [left_again].\n'),
        )
        self.write("api.h.md", self.with_kind('+++\nimplementation = "self"\n+++\nTarget.\n'))
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        self.assertEqual([], [str(finding) for finding in checker.run()])
        root = package.module_map[""]
        source = next(source for source in root.files if source.path == "demo.h.md")
        resolver = checker.resolver_for(source, root)
        resolutions = {name: resolver.resolve(name) for name in ("a0", "left", "right", "left_again", "right_again")}
        self.assertEqual({"ok"}, {resolution.status for resolution in resolutions.values()})
        identities = {
            checker._target_key(resolution.targets[0])
            for resolution in resolutions.values()
        }
        self.assertEqual(1, len(identities))
        for resolution in resolutions.values():
            self.assertEqual(1, len(resolution.targets))
            self.assertEqual("api", resolution.targets[0].name)
            self.assertEqual("api.h.md", resolution.targets[0].source.path)
            self.assertEqual("interface", resolution.targets[0].kind)
        left_sites = [resolution for site, resolution in checker.resolved_sites if site.reference == "left"]
        self.assertEqual(2, len(left_sites))
        self.assertEqual(1, len({checker._target_key(resolution.targets[0]) for resolution in left_sites}))

    def test_deep_included_items_are_direct_inherited_and_transitive_without_recursion(self) -> None:
        depth = sys.getrecursionlimit() + 25
        modules = tuple(f"m{index}" for index in range(depth))
        self.package(modules)
        self.write("demo.h.md", self.with_kind(f'+++\nimplementation = "self"\n+++\nLeaf [m{depth - 1}.leaf].\n'))
        for index, module in enumerate(modules):
            includes = self.with_kind(f'+++\nimplementation = "self"\nincludes = ["m{index - 1}.default"]\n+++\n' if index else '+++\nimplementation = "self"\n+++\n')
            item = "leaf" if index == 0 else f"item{index}"
            self.write(f"{module}/{module}.h.md", includes + f'## Structure\n```\n  {item}    contract\n```\n')
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        self.assertEqual([], [str(finding) for finding in checker.run()])
        last = checker.model.by_source[f"m{depth - 1}/m{depth - 1}.h.md"]
        items = checker.model.interface_items(last)
        self.assertEqual(depth, len(items))
        self.assertEqual({"leaf", *(f"item{index}" for index in range(1, depth))}, {item.name for item in items})
        middle = checker.model.by_source[f"m{depth // 2}/m{depth // 2}.h.md"]
        self.assertEqual(depth // 2 + 1, len(checker.model.interface_items(middle)))


    def test_deep_definition_chain_resolves_without_recursive_scc(self) -> None:
        depth = sys.getrecursionlimit() + 25
        self.package()
        items = ["  item0    terminal"]
        items.extend(f"  item{index}    [item{index - 1}]" for index in range(1, depth))
        self.write(
            "demo.h.md",
            self.with_kind('+++\nimplementation = "self"\n+++\n## Structure\n```\n' + "\n".join(reversed(items)) + "\n```\n"),
        )
        package = load_package(self.root)
        checker = _SemanticChecker(package, ())
        self.assertEqual([], [str(finding) for finding in checker.run()])
        definition_sites = [resolution for site, resolution in checker.resolved_sites if site.in_item]
        self.assertEqual(depth - 1, len(definition_sites))
        self.assertEqual({"ok"}, {resolution.status for resolution in definition_sites})
        self.assertEqual({"demo.h.md"}, {resolution.targets[0].source.path for resolution in definition_sites})
        source = package.module_map[""].header
        actual_edges = {}
        for site, resolution in checker.resolved_sites:
            if not site.in_item:
                continue
            origin = next(item for item in source.items if item.line <= site.line <= item.end_line)
            self.assertEqual(1, len(resolution.targets))
            target = resolution.targets[0]
            actual_edges[origin.name] = (site.reference, target.item.name, target.source.path)
        expected_edges = {
            f"item{index}": (f"item{index - 1}", f"item{index - 1}", "demo.h.md")
            for index in range(1, depth)
        }
        self.assertEqual(expected_edges, actual_edges)

    def test_deep_successor_chain_terminates_without_recursive_scc(self) -> None:
        depth = sys.getrecursionlimit() + 25
        self.package(("mod",))
        self.write("mod/mod.h.md", self.with_kind('+++\nimplementation = "self"\n+++\nModule.\n'))
        entries = [
            f"**D-{index}.** *Superseded by* D-{index + 1}"
            for index in range(depth - 1)
        ]
        entries.append(f"**D-{depth - 1}. Current**")
        self.write("mod/mod.decisions.md", "\n\n".join(entries) + "\n")
        package = load_package(self.root)
        self.assertEqual([], [str(finding) for finding in decision_lifetime_findings(package)])
        decisions = package.module_map["mod"].decisions.decisions
        self.assertEqual(depth, len(decisions))
        self.assertEqual(depth - 1, sum(not decision.active for decision in decisions))
        self.assertTrue(decisions[-1].active)


class CrossPackageGraphCase(PackageFixtures, unittest.TestCase):
    def assert_parsed_chain(self, depth: int) -> None:
        packages = []
        for index in range(depth):
            name = f"p{index}"
            package_id = f"pkg:quoll/example.com/{name}"
            root = self.root / name
            next_selector = f"pkg:quoll/example.com/p{index + 1}@v1.0.0"
            dependency_text = f'"{next_selector}"' if index + 1 < depth else ""
            target = f"p{index + 1}.api" if index + 1 < depth else "default"
            direct = "terminal" if index + 1 == depth else f"direct{index}"
            files = {
                "package.quoll.toml": (
                    f'id = "{package_id}"\nedition = "0.7.0"\ndescription = "Chain package."\n'
                    f'dependencies = [{dependency_text}]\n'
                ),
                "modules.quoll.toml": "modules = []\n",
                "package.lock.quoll.toml": "dependencies = []\n",
                f"{name}.h.md": self.with_kind('+++\nimplementation = "self"\nincludes = ["base"]\n[exposes]\n' + f'api = "{target}"\n' + '+++\n## Structure\n```\n' + f'  {direct}    direct contract\n' + '```\n' + ('Local [default.terminal].\n' if index + 1 == depth else '')),
                "base.h.md": self.with_kind(f'+++\nimplementation = "self"\n+++\n## Structure\n```\n  inherited{index}    inherited contract\n```\n'),
            }
            for relative, text in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            packages.append(load_package(root))

        checker = _SemanticChecker(packages[0], packages[1:])
        self.assertEqual([], [str(finding) for finding in checker.run()])
        reading = checker.public_reading
        expected_identities = {
            f"{package.id}:source:{package.name}.h.md"
            for package in packages
        }
        expected_identities.add(f"{packages[-1].id}:source:base.h.md")
        self.assertEqual(expected_identities, set(reading.identities))
        self.assertEqual(depth + 1, len(reading.units))
        self.assertEqual((packages[0].dependencies[0].raw,), reading.dependencies)
        for unit in reading.units:
            if unit.path == "base.h.md":
                self.assertEqual((), unit.exposures)
            else:
                self.assertEqual(("api",), unit.exposures)

        terminal_package = packages[-1]
        terminal_identity = f"{terminal_package.id}:source:{terminal_package.name}.h.md"
        terminal_unit = next(unit for unit in reading.units if unit.identity == terminal_identity)
        self.assertIn("terminal    direct contract", terminal_unit.text)
        self.assertIn(f"inherited{depth - 1}    inherited contract", next(unit.text for unit in reading.units if unit.identity == f"{terminal_package.id}:source:base.h.md"))

        for index in (0, depth // 2, depth - 1):
            model = checker.models[id(packages[index])]
            default = model.default_interface(packages[index].module_map[""])
            direct = "terminal" if index == depth - 1 else f"direct{index}"
            self.assertEqual({direct, f"inherited{index}"}, {item.name for item in model.interface_items(default)})

        for package in packages:
            model = checker.models[id(package)]
            exposure = model.exposures[0]
            self.assertEqual("api", exposure.name)
            self.assertIs(terminal_package, exposure.target.package)
            self.assertEqual(f"{terminal_package.name}.h.md", exposure.target.source.path)
        terminal_root = terminal_package.module_map[""]
        terminal_checker = _SemanticChecker(terminal_package, ())
        terminal_findings = terminal_checker.run()
        self.assertEqual([], [str(finding) for finding in terminal_findings])
        self.assertNotIn("semantic.default-item-path", {finding.rule for finding in terminal_findings})
        terminal_resolver = terminal_checker.resolver_for(terminal_root.header, terminal_root)
        terminal_resolution = terminal_resolver.resolve("default.terminal")
        self.assertEqual("ok", terminal_resolution.status)
        self.assertEqual("terminal", terminal_resolution.targets[0].name)
        self.assertEqual(terminal_identity, f"{terminal_package.id}:source:{terminal_resolution.targets[0].source.path}")
        named_resolution = terminal_resolver.resolve(f"{terminal_package.name}.terminal")
        self.assertEqual("unresolved", named_resolution.status)
        terminal_sites = [
            resolution
            for site, resolution in terminal_checker.resolved_sites
            if site.reference == "default.terminal"
        ]
        self.assertEqual(1, len(terminal_sites))
        self.assertEqual(
            {terminal_checker._target_key(target) for target in terminal_resolution.targets},
            {terminal_checker._target_key(target) for target in terminal_sites[0].targets},
        )

    def test_same_name_alias_diamond_preserves_exact_public_unit_branches(self) -> None:
        variants = (
            ("forward", False, False, False),
            ("reversed", True, False, False),
            ("deep-tail", False, True, False),
            ("cycle", False, True, True),
        )
        for label, reversed_order, deep_tail, cycle in variants:
            with self.subTest(label=label):
                case_root = self.root / label
                root = case_root / "demo"

                def write(package_root: Path, relative: str, text: str) -> None:
                    path = package_root / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(self.with_kind(text) if relative.endswith(".h.md") else text, encoding="utf-8")

                def control(package_root: Path, package_id: str, dependencies: list[str]) -> None:
                    write(package_root, "package.quoll.toml", f'id = "{package_id}"\nedition = "0.7.0"\ndescription = "Alias graph."\ndependencies = [{", ".join(f'"{item}"' for item in dependencies)}]\n')
                    write(package_root, "modules.quoll.toml", "modules = []\n")
                    write(package_root, "package.lock.quoll.toml", "dependencies = []\n")

                one_id = "pkg:quoll/one.example/shared"
                two_id = "pkg:quoll/two.example/shared"
                terminal_id = "pkg:quoll/example.com/terminal"
                tail_id = "pkg:quoll/example.com/tail"
                dependencies = [f"{one_id}@v1.0.0", f"{two_id}@v1.0.0"]
                if reversed_order:
                    dependencies.reverse()
                control(root, "pkg:quoll/example.com/demo", dependencies)
                aliases = [
                    f'left = "{one_id}@v1.0.0"',
                    f'right = "{two_id}@v1.0.0"',
                    f'left_again = "{one_id}@v1.0.0"',
                ]
                exposures = ['leftapi = "left.api"', 'rightapi = "right.api"', 'leftagain = "left_again.api"']
                if reversed_order:
                    aliases.reverse()
                    exposures.reverse()
                write(
                    root,
                    "demo.h.md",
                    '+++\nimplementation = "self"\n[aliases]\n' + "\n".join(aliases) + '\n[exposes]\n' + "\n".join(exposures) + '\n+++\n## Structure\n```\n  root    root contract\n```\n',
                )
                shared = []
                for package_id in (one_id, two_id):
                    package_root = case_root / ("one" if package_id == one_id else "two")
                    target = "tail.api" if deep_tail else "terminal.api"
                    control(package_root, package_id, [f"{'pkg:quoll/example.com/tail' if deep_tail else terminal_id}@v1.0.0"])
                    write(package_root, "shared.h.md", f'+++\nimplementation = "self"\n[exposes]\napi = "{target}"\n+++\n## Structure\n```\n  shared    shared contract\n```\n')
                    shared.append(load_package(package_root))

                tail = None
                if deep_tail:
                    tail_root = case_root / "tail"
                    control(tail_root, tail_id, [f"{terminal_id}@v1.0.0"])
                    loop = ""
                    write(tail_root, "tail.h.md", f'+++\nimplementation = "self"\n[exposes]\napi = "terminal.api"\n{loop}+++\n## Structure\n```\n  tail    tail contract\n```\n')
                    tail = load_package(tail_root)

                terminal_root = case_root / "terminal"
                control(terminal_root, terminal_id, [])
                loop = 'loop_a = "terminal.loop_b"\nloop_b = "terminal.loop_a"\n' if cycle else ""
                write(terminal_root, "terminal.h.md", f'+++\nimplementation = "self"\n[exposes]\napi = "default"\n{loop}+++\n## Structure\n```\n  terminal    terminal contract\n```\n')
                terminal = load_package(terminal_root)
                demo = load_package(root)
                supplied = (*shared, *([tail] if tail is not None else []), terminal)
                checker = _SemanticChecker(demo, supplied)
                root_findings = checker.run()
                findings = semantic_findings(demo, supplied) if cycle else root_findings
                if cycle:
                    self.assertEqual(
                        [
                            ("semantic.exposure-cycle", "terminal.h.md", "loop_a", "exposure declarations form a cycle"),
                            ("semantic.exposure-cycle", "terminal.h.md", "loop_b", "exposure declarations form a cycle"),
                        ],
                        [(finding.rule, finding.path, finding.subject, finding.detail) for finding in findings],
                    )
                else:
                    self.assertEqual([], [str(finding) for finding in findings])
                reading = checker.public_reading
                expected = {
                    "pkg:quoll/example.com/demo:source:demo.h.md",
                    f"{one_id}:source:shared.h.md",
                    f"{two_id}:source:shared.h.md",
                    f"{terminal_id}:source:terminal.h.md",
                }
                if deep_tail:
                    expected.add(f"{tail_id}:source:tail.h.md")
                self.assertEqual(expected, set(reading.identities))
                self.assertEqual(tuple(sorted(dependencies)), reading.dependencies)
                root_unit = next(unit for unit in reading.units if unit.identity == "pkg:quoll/example.com/demo:source:demo.h.md")
                self.assertEqual(("leftagain", "leftapi", "rightapi"), root_unit.exposures)
                for package_id in (one_id, two_id):
                    unit = next(unit for unit in reading.units if unit.identity == f"{package_id}:source:shared.h.md")
                    self.assertIn("shared    shared contract", unit.text)
                    self.assertEqual(("api",), unit.exposures)

                resolver = checker.resolver_for(demo.module_map[""].header, demo.module_map[""])
                left = resolver.resolve("left.api")
                right = resolver.resolve("right.api")
                self.assertEqual("ok", left.status)
                self.assertEqual("ok", right.status)
                self.assertEqual(checker._target_key(left.targets[0]), checker._target_key(right.targets[0]))
                self.assertEqual(terminal_id, left.targets[0].package.id)
                self.assertEqual("terminal.h.md", left.targets[0].source.path)

    def test_1005_parsed_package_public_reading_has_exact_terminal_and_items(self) -> None:
        self.assert_parsed_chain(max(1005, sys.getrecursionlimit() + 5))


class RealOverlayProviderCase(unittest.TestCase):
    def test_current_providers_and_canonical_realization_backing(self) -> None:
        repository = TEST_DIR.parents[3]
        workspace = load_package(repository)
        packages = {package.name: package for package in workspace.workspace_members}
        base = packages["profile_base"]
        full = packages["profile_full"]
        canonical = packages["canonical"]

        reference = ProviderOperation("profile_base.integration.references", "reference")
        canonical.provider_operations = [reference]
        checker = _SemanticChecker(canonical, (base, full))
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual({}, checker.provider_backing)

        operations = [
            ProviderOperation("profile_base.integration.references", "occurrence discovery"),
            ProviderOperation("profile_base.integration.structure", "structural mappings"),
            ProviderOperation("profile_base.integration.packages", "surface evidence"),
            ProviderOperation("profile_full.intent", "intent occurrence discovery"),
            ProviderOperation("profile_full.design", "relation completeness"),
            ProviderOperation("profile_full.references", "selection completeness"),
            ProviderOperation("profile_full.publication", "publication authority"),
            ProviderOperation("profile_full.composition", "selection evidence"),
        ]
        canonical.provider_operations = operations
        canonical.provider_selections = {}
        checker = _SemanticChecker(canonical, (base, full))
        self.assertEqual(
            [
                f"{operation.interface}: error semantic.provider-backed {operation.capability}: operational use requires a selected implementation supplying this provider capability"
                for operation in sorted(operations, key=lambda operation: (operation.interface, operation.capability))
            ],
            [str(finding) for finding in checker.run()],
        )

        canonical.provider_selections = {operation.interface: "layout.default" for operation in operations}
        checker = _SemanticChecker(canonical, (base, full))
        self.assertEqual(
            [
                f"{operation.interface}: error semantic.provider-backed {operation.capability}: selected implementation does not supply the operation's provider capability"
                for operation in sorted(operations, key=lambda operation: (operation.interface, operation.capability))
            ],
            [str(finding) for finding in checker.run()],
        )

        canonical.provider_selections = {operation.interface: "default" for operation in operations}
        checker = _SemanticChecker(canonical, (base, full))
        self.assertEqual([], [str(finding) for finding in checker.run()])
        self.assertEqual(set(operations), set(checker.provider_backing))
        self.assertEqual({"canonical.h.md"}, {target.source.path for target in checker.provider_backing.values()})


class WorkspaceDependencyCase(PackageFixtures, unittest.TestCase):
    LANGUAGE = "pkg:quoll/quoll-lang.org/quoll/language"
    CANONICAL = "pkg:quoll/quoll-lang.org/quoll/canonical"
    STD = "pkg:quoll/quoll-lang.org/quoll/std"

    def package(self, root: Path, name: str, pid: str, *, dependencies: list[str] | None = None, body: str = "Root.\n") -> None:
        dependency_text = ", ".join(f'"{item}"' for item in (dependencies or []))
        package_root = root / name
        if body.startswith("+++\n"):
            body = self.with_kind(body)
        else:
            body = '+++\nimplementation = "self"\n+++\n' + body
        if re.search(r"(?m)^implementation\s*=", body) is None:
            body = body.replace("+++\n", '+++\nimplementation = "self"\n', 1)
        body = self.with_kind(body)
        for relative, text in {
            "package.quoll.toml": f'id = "{pid}"\nedition = "0.7.0"\ndescription = "{name}."\ndependencies = [{dependency_text}]\n',
            "modules.quoll.toml": "modules = []\n",
            "package.lock.quoll.toml": "dependencies = []\n",
            f"{name}.h.md": body,
        }.items():
            path = package_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def workspace(self, root: Path, *, current_item: str, canonical_item: str, members: tuple[str, ...] = ("language", "canonical", "std")) -> None:
        (root / "workspace.quoll.toml").parent.mkdir(parents=True, exist_ok=True)
        (root / "workspace.quoll.toml").write_text(
            'packages = [' + ", ".join(f'"{name}"' for name in members) + ']\nedition = "0.7.0"\ndescription = "Workspace."\n',
            encoding="utf-8",
        )
        (root / "workspace.decisions.md").write_text("**WS-1. Shared version**\n*Because* Coordinated.\n", encoding="utf-8")
        self.package(
            root,
            "language",
            self.LANGUAGE,
            body='+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  ' + current_item + '    public\n```\n',
        )
        self.package(
            root,
            "canonical",
            self.CANONICAL,
            dependencies=[self.LANGUAGE + "@v1.0.0"],
            body=f'A [language.default.{canonical_item}].\n',
        )
        self.package(root, "std", self.STD)

    def test_three_member_current_and_matching_baseline_surfaces_at_head(self) -> None:
        current = self.root / "current"
        baseline = self.root / "baseline"
        self.workspace(current, current_item="new", canonical_item="new")
        self.workspace(baseline, current_item="old", canonical_item="old")
        findings = check_workspace(load_package(current), load_package(baseline, baseline=True))
        self.assertEqual([], [str(finding) for finding in findings])
        self.assertEqual([], [str(finding) for finding in check_workspace(load_package(current))])

    def test_missing_declared_language_surface_fails_closed(self) -> None:
        current = self.root / "current"
        self.workspace(current, current_item="thing", canonical_item="thing", members=("canonical", "std"))
        findings = check_workspace(load_package(current))
        self.assertIn("semantic.dependency-surface", {finding.rule for finding in findings})
        self.assertTrue(any(finding.subject == self.LANGUAGE for finding in findings))

    def test_standalone_canonical_lock_is_deterministic_and_offline(self) -> None:
        language_root = self.root / "standalone/language"
        canonical_root = self.root / "standalone/canonical"
        self.package(
            language_root.parent,
            "language",
            self.LANGUAGE,
            body='+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  thing    public\n```\n',
        )
        self.package(
            canonical_root.parent,
            "canonical",
            self.CANONICAL,
            dependencies=[self.LANGUAGE + "@v1.0.0"],
            body="A [language.default.thing].\n",
        )
        lock = (
            "[[dependencies]]\n"
            f'id = "{self.LANGUAGE}@v1.0.0"\nhash = "{VALID_HASH}"\n'
            "[[dependencies.sources]]\n"
            'locator = "github.com/rete-labs/quoll/language@v1.0.0"\n'
            f'commit = "{VALID_COMMIT}"\ntag = "language/v1.0.0"\n'
        )
        (canonical_root / "package.lock.quoll.toml").write_text(lock, encoding="utf-8")
        language = load_package(language_root)
        canonical = load_package(canonical_root)
        self.assertEqual([], [str(finding) for finding in canonical.findings])
        self.assertEqual([], [str(finding) for finding in check_package(canonical, dependency_packages=(language,))])
        locked = canonical.lock["dependencies"][0]
        self.assertEqual(VALID_HASH, locked["hash"])
        self.assertEqual(VALID_COMMIT, locked["sources"][0]["commit"])
        self.assertEqual("language/v1.0.0", locked["sources"][0]["tag"])


class SelectorCase(unittest.TestCase):
    def test_every_selector_family(self) -> None:
        cases = {
            f"{PID}@v1": ("partial", 1, None, None),
            f"{PID}@v1.2": ("partial", 1, 2, None),
            f"{PID}@v1.2.3": ("stable", 1, 2, 3),
            f"{PID}@v1.2.3-alpha.1": ("prerelease", 1, 2, 3),
            f"{PID}@v0.0.0-20240102030405-abcdef123456": ("development", 0, 0, 0),
            f"{PID}@v1.2.3-pre.0.20240102030405-abcdef123456": ("development", 1, 2, 3),
            f"{PID}@v1.2.4-0.20240102030405-abcdef123456": ("development", 1, 2, 4),
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                selector = parse_selector(raw)
                self.assertEqual(expected, (selector.kind, selector.major, selector.minor, selector.patch))
                self.assertEqual(PID, selector.unversioned_id)
        self.assertEqual("20240102030405", parse_selector(VALID_DEV).timestamp)
        self.assertEqual("abcdef123456", parse_selector(VALID_DEV).revision)

    def test_malformed_selectors(self) -> None:
        values = [
            "quoll/example.com/demo@v1.2.3",
            "pkg:quoll/demo@v1.2.3",
            "pkg:quoll/example.com/Demo@v1.2.3",
            f"{PID}@1.2.3",
            f"{PID}@v1.2",
            f"{PID}@v1.2.3.4",
            f"{PID}@v01.2.3",
            f"{PID}@v1.2.3-alpha.01",
            f"{PID}@v0.0.0-20241302030405-abcdef123456",
            f"{PID}@v0.0.0-20240102250405-abcdef123456",
            f"{PID}@v0.0.0-20240102030405-ABCDEF123456",
            f"{PID}@v1.2.3-pre.0.20240102030405-abcdef12345",
            f"{PID}@v1.2.4-0.20240102030405-abcdef1234567",
        ]
        # v1.2 is a valid partial; use a genuinely malformed partial in its place.
        values[4] = f"{PID}@v1.2.x"
        for raw in values:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_selector(raw)

    def test_pseudo_version_timestamp_and_revision_shape_boundaries(self) -> None:
        families = (
            "v0.0.0-{stamp}-abcdef123456",
            "v1.2.3-pre.0.{stamp}-abcdef123456",
            "v1.2.4-0.{stamp}-abcdef123456",
        )
        timestamps = (
            "20240102030",
            "2024010203040",
            "202401020304051",
            "2024010203040512",
            "notnumeric",
            "2024010203040x",
            "",
        )
        for family in families:
            for timestamp in timestamps:
                raw = f"{PID}@{family.format(stamp=timestamp)}"
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    parse_selector(raw)
            for revision in ("abcdef12345", "abcdef1234567", "ABCDEF123456", "ghijkl123456", "", "abcdef.123456"):
                version = family.format(stamp="20240102030405")[:-12] + revision
                raw = f"{PID}@{version}"
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    parse_selector(raw)


class LockCase(PackageFixtures, unittest.TestCase):
    def lock_entry(self, selector: str, locator: str, tag: str | None = None) -> str:
        tag_line = f'tag = "{tag}"\n' if tag is not None else ""
        return (
            "[[dependencies]]\n"
            f'id = "{selector}"\nhash = "{VALID_HASH}"\n'
            "[[dependencies.sources]]\n"
            f'locator = "{locator}"\ncommit = "{VALID_COMMIT}"\n{tag_line}'
        )

    def test_root_nested_and_development_sources(self) -> None:
        entries = [
            self.lock_entry(f"{PID}@v1.2.3", "acme/repo@v1.2.3", "v1.2.3"),
            self.lock_entry(
                "pkg:quoll/example.com/nested@v2.0.0-rc.1",
                "https://github.com/acme/repo.git/lib/nested@v2.0.0-rc.1",
                "lib/nested/v2.0.0-rc.1",
            ),
            self.lock_entry(VALID_DEV, "http://github.com/acme/demo@abcdef123456"),
        ]
        self.current(lock="".join(entries))
        self.assertEqual([], [str(finding) for finding in load_package(self.root).findings])
        shorthand = parse_locator("github.com/acme/repo/lib/demo@main")
        self.assertEqual("github.com/acme/repo", shorthand.repository)
        self.assertEqual("lib/demo", shorthand.package_path)
        self.assertEqual("main", shorthand.request)
        hostless = parse_locator("acme/repo/lib/demo@main")
        self.assertEqual(
            (shorthand.repository, shorthand.package_path, shorthand.request),
            (hostless.repository, hostless.package_path, hostless.request),
        )
        self.assertEqual("github.com/acme/repo", hostless.repository)
        self.assertEqual("lib/demo", hostless.package_path)
        self.assertEqual("main", hostless.request)
        hostless_root = parse_locator("acme/repo@v1.2.3")
        self.assertEqual("github.com/acme/repo", hostless_root.repository)
        self.assertEqual("", hostless_root.package_path)
        explicit = parse_locator("https://example.org/a/repo.git/nested/p@v1.0.0")
        self.assertEqual("https://example.org/a/repo.git", explicit.repository)
        self.assertEqual("nested/p", explicit.package_path)
        rooted = parse_locator("https://example.org/repo.git/pkg@v1.0.0")
        self.assertEqual("https://example.org/repo.git", rooted.repository)
        self.assertEqual("pkg", rooted.package_path)

    def test_lock_hash_commit_sources_and_tags(self) -> None:
        bad_hash = "1220" + "A" * 64
        bad_commit = "a" * 39
        self.current(
            lock=(
                "[[dependencies]]\n"
                f'id = "{PID}@v1.2.3"\nhash = "{bad_hash}"\n'
                "[[dependencies.sources]]\n"
                f'locator = "github.com/acme/repo@v1"\ncommit = "{bad_commit}"\ntag = "wrong"\n'
            )
        )
        rules = {finding.rule for finding in load_package(self.root).findings}
        self.assertTrue({"lock.hash", "lock.commit", "lock.tag"} <= rules)
        self.current(lock=self.lock_entry(f"{PID}@v1", "github.com/acme/repo@v1", "v1"))
        self.assertIn("lock.selector", {finding.rule for finding in load_package(self.root).findings})
        self.current(lock=f'[[dependencies]]\nid = "{PID}@v1.2.3"\nhash = "{VALID_HASH}"\nsources = []\n')
        self.assertIn("lock.sources", {finding.rule for finding in load_package(self.root).findings})
        self.current(lock=self.lock_entry(VALID_DEV, "github.com/acme/repo@abcdef123456", "v0.0.0"))
        self.assertIn("lock.tag", {finding.rule for finding in load_package(self.root).findings})

    def test_invalid_locators(self) -> None:
        for locator in (
            "gitlab.com/acme/repo@v1.0.0",
            "github.com/acme/repo",
            "ftp://github.com/acme/repo@v1.0.0",
            "github.com/acme/repo/../demo@v1.0.0",
            "github.com/acme/repo@",
        ):
            with self.subTest(locator=locator):
                with self.assertRaises(ValueError):
                    parse_locator(locator)


class HashCase(unittest.TestCase):
    def test_fixed_independent_hash_vector_and_filename_regression(self) -> None:
        record = FileRecord("a.txt", b"hello\n")
        self.assertEqual(
            "1220c542ecfa5e23acccadeb4188670608c3b6e16f3c0adc2911d49c936e84197ac9",
            content_hash([record]),
        )
        # An omitted filename would instead hash only the bare inner digest.
        inner = hashlib.sha256(b"hello\n").hexdigest().encode("ascii")
        omitted = "1220" + hashlib.sha256(inner).hexdigest()
        self.assertNotEqual(omitted, content_hash([record]))

    def test_same_content_different_names_and_sorting(self) -> None:
        first = FileRecord("b.txt", b"same")
        second = FileRecord("a.txt", b"same")
        self.assertNotEqual(content_hash([first]), content_hash([second]))
        self.assertEqual(content_hash([first, second]), content_hash([second, first]))

    def test_raw_crlf_bytes_are_not_normalized(self) -> None:
        crlf = FileRecord("a.txt", b"one\r\ntwo\r\n")
        lf = FileRecord("a.txt", b"one\ntwo\n")
        expected_row = hashlib.sha256(b"one\r\ntwo\r\n").hexdigest().encode() + b"  a.txt\n"
        self.assertEqual("1220" + hashlib.sha256(expected_row).hexdigest(), content_hash([crlf]))
        self.assertNotEqual(content_hash([crlf]), content_hash([lf]))

    def test_simulated_mode_and_path_failures(self) -> None:
        bad_modes = [0o100755, 0o120777, 0o040755, 0o160000, 0o104755]
        for mode in bad_modes:
            with self.subTest(mode=oct(mode)), self.assertRaises(ValueError):
                content_hash([FileRecord("a", b"x", mode)])
        bad_paths = [
            "/absolute", "./a", "a/../b", "a//b", "a\\b", "a:b", "a?.txt",
            "dir./a", "dir /a", "CON", "con.txt", "nested/LPT1.md", "bad\nname",
        ]
        for path in bad_paths:
            with self.subTest(path=path), self.assertRaises(ValueError):
                content_hash([FileRecord(path, b"x")])
        with self.assertRaisesRegex(ValueError, "collision"):
            content_hash([FileRecord("Readme", b"x"), FileRecord("readme", b"y")])

    def test_directory_adaptation_dot_exclusion_and_real_modes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.txt").write_bytes(b"a")
            (root / ".hidden").write_bytes(b"hidden")
            (root / ".git").mkdir()
            (root / ".git" / "config").write_bytes(b"hidden")
            (root / "sub").mkdir()
            (root / "sub" / "b.txt").write_bytes(b"b")
            expected = content_hash([
                FileRecord("a.txt", b"a"),
                FileRecord("sub/b.txt", b"b"),
            ])
            self.assertEqual(expected, hash_directory(root))
            (root / "run").write_bytes(b"x")
            (root / "run").chmod(0o755)
            with self.assertRaisesRegex(ValueError, "executable"):
                hash_directory(root)
            (root / "run").unlink()
            if hasattr(os, "symlink"):
                (root / "link").symlink_to(root / "a.txt")
                with self.assertRaisesRegex(ValueError, "symlink"):
                    hash_directory(root)


class FindingCase(unittest.TestCase):
    def test_comparison_key_ignores_line_and_format_is_one_line(self) -> None:
        first = Finding("rule", "error", "a.md", "item", "detail", 2)
        second = Finding("rule", "error", "a.md", "item", "detail", 99)
        self.assertEqual(first, second)
        self.assertEqual(first.key, second.key)
        rendered = str(first)
        self.assertNotIn("\n", rendered)
        self.assertIn("a.md:2", rendered)
        self.assertIn("rule", rendered)


if __name__ == "__main__":
    unittest.main()
