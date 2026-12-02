from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest


TEST_DIR = Path(__file__).resolve().parent
SCRIPTS = TEST_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from quollcheck import check_workspace, load_package  # noqa: E402
from ref_sites import exposure_changes, public_interface_spellings  # noqa: E402

PID = "pkg:quoll/example.com/demo"


class CommandFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.temp = Path(self.temporary.name)
        self.current = self.temp / "current"
        self.baseline = self.temp / "baseline"

    def write(self, root: Path, relative: str, text: str) -> None:
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def make_current(
        self,
        root: Path,
        files: dict[str, str] | None = None,
        *,
        modules: tuple[str, ...] = ("mod",),
        dependencies: tuple[str, ...] = (),
        name: str = "demo",
        edition: str = "0.7.0",
    ) -> Path:
        package_id = PID if name == "demo" else f"pkg:quoll/example.com/{name}"
        dependency_text = ", ".join(f'"{dependency}"' for dependency in dependencies)
        self.write(
            root,
            "package.quoll.toml",
            f'id = "{package_id}"\nedition = "{edition}"\ndescription = "Demo."\ndependencies = [{dependency_text}]\n',
        )
        self.write(
            root,
            "modules.quoll.toml",
            "modules = [" + ", ".join(f'"{module}"' for module in modules) + "]\n",
        )
        self.write(root, "package.lock.quoll.toml", "dependencies = []\n")
        supplied = {
            relative: textwrap.dedent(text)
            for relative, text in (files or {}).items()
        }
        generated = {
            f"{name}.h.md",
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

        def self_header(text: str) -> str:
            text = with_kind(text)
            if (
                'kind = "provider"' in text
                or "kind = 'provider'" in text
                or "## Flow" in text
                or re.search(r"(?m)^implementation\s*=", text) is not None
            ):
                return text
            if text.startswith("+++\n"):
                return text.replace("+++\n", '+++\nimplementation = "self"\n', 1)
            return '+++\nimplementation = "self"\n+++\n' + text

        def explicit_default(text: str) -> str:
            implements_line = next((line for line in text.splitlines() if line.startswith("implements")), "")
            if '"default"' in implements_line or "'default'" in implements_line:
                return text
            if "implements = [" in text:
                return text.replace("implements = [", 'implements = ["default", ', 1)
            if text.startswith("+++\n"):
                return text.replace("+++\n", '+++\nimplements = ["default"]\n', 1)
            return '+++\nimplements = ["default"]\n+++\n' + text

        root_header = f"{name}.h.md"
        self.write(root, root_header, self_header("Root.\n") if root_header not in implemented_headers else with_kind("Root.\n"))
        for module in modules:
            leaf = module.rsplit("/", 1)[-1]
            header = f"{module}/{leaf}.h.md"
            self.write(root, header, self_header("Module.\n") if header not in implemented_headers else with_kind("Module.\n"))
        for relative, text in supplied.items():
            if relative.endswith(".h.md"):
                text = with_kind(text)
            if relative in body_defaults:
                default_text = supplied.get(body_defaults[relative], "")
                if 'kind = "provider"' not in default_text and "kind = 'provider'" not in default_text:
                    text = explicit_default(text)
            elif relative.endswith(".h.md") and relative not in implemented_headers:
                text = self_header(text)
            self.write(root, relative, text)
        return root

    def make_workspace(
        self,
        root: Path,
        decisions: str,
        *,
        workspace_edition: str = "0.7.0",
        member_edition: str = "0.7.0",
    ) -> Path:
        self.write(
            root,
            "workspace.quoll.toml",
            f'packages = ["member"]\nedition = "{workspace_edition}"\ndescription = "Workspace."\n',
        )
        self.write(root, "workspace.decisions.md", decisions)
        self.make_current(
            root / "member",
            {
                "member.h.md": '+++\n[exposes]\napi = "api"\n+++\nMember.\n',
                "api.h.md": "## Structure\n```\n  run    public\n```\n",
            },
            modules=(),
            name="member",
            edition=member_edition,
        )
        return root

    def run_command(self, script: str, *arguments: object) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / script), *(str(argument) for argument in arguments)],
            text=True,
            capture_output=True,
            check=False,
        )


class MainCommandCase(CommandFixtures):
    def test_exit_zero_one_and_two(self) -> None:
        self.make_current(self.current)
        clean = self.run_command("check_package.py", self.current)
        self.assertEqual(0, clean.returncode, clean.stderr)
        self.assertIn("errors: 0; reviews: 0", clean.stdout)

        self.write(self.current, "mod/mod.h.md", '+++\nkind = "consumer"\nimplementation = "self"\n+++\nA [missing].\n')
        broken = self.run_command("check_package.py", self.current)
        self.assertEqual(1, broken.returncode)
        self.assertIn("semantic.resolved", broken.stdout)
        self.assertIn("errors: 1; reviews: 0", broken.stdout)

        usage = self.run_command("check_package.py")
        self.assertEqual(2, usage.returncode)
        self.assertIn("usage:", usage.stderr)

    def test_interface_scoped_bare_item_is_a_command_diagnostic(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": "## Structure\n```\n  local    [named_item] [api.named_item]\n```\n",
                "mod/api.h.md": "## Structure\n```\n  named_item    named\n```\n",
            },
        )
        result = self.run_command("check_package.py", self.current)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("semantic.resolved named_item", result.stdout)
        self.assertNotIn("semantic.resolved api.named_item", result.stdout)
        self.assertIn("errors: 1; reviews: 0", result.stdout)
        self.assertEqual("", result.stderr)

    def test_default_hides_reviews_and_review_prints_them_without_failing(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": """\
                    A locator.
                    ## Structure
                    ```
                      locator    a thing
                    ```
                    """
            },
        )
        default = self.run_command("check_package.py", self.current)
        self.assertEqual(0, default.returncode, default.stdout + default.stderr)
        self.assertNotIn("prose.bare-word", default.stdout)
        self.assertIn("errors: 0; reviews: 0", default.stdout)

        review = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(0, review.returncode, review.stdout + review.stderr)
        self.assertIn("prose.bare-word", review.stdout)
        self.assertIn("errors: 0; reviews: 1", review.stdout)

    def test_default_item_path_is_review_only_and_suggests_the_named_path(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": "## Structure\n```\n  item    default meaning\n```\n",
                "mod/api.h.md": "A [default.item].\n",
            },
        )
        default = self.run_command("check_package.py", self.current)
        self.assertEqual(0, default.returncode, default.stdout + default.stderr)
        self.assertNotIn("semantic.default-item-path", default.stdout)
        self.assertIn("errors: 0; reviews: 0", default.stdout)
        self.assertEqual("", default.stderr)

        review = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(0, review.returncode, review.stdout + review.stderr)
        self.assertIn("review semantic.default-item-path default.item", review.stdout)
        self.assertIn("prefer module-named collapsed path [mod.item]", review.stdout)
        self.assertIn("errors: 0; reviews: 1", review.stdout)
        self.assertEqual("", review.stderr)

    def test_included_whitespace_default_item_path_is_review_only(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": '+++\nincludes = ["base"]\n+++\nDefault.\n',
                "mod/base.h.md": "## Structure\n```\n  item    included meaning\n```\n",
                "mod/api.h.md": "A [default . item].\n",
            },
        )
        default = self.run_command("check_package.py", self.current)
        self.assertEqual(0, default.returncode, default.stdout + default.stderr)
        self.assertNotIn("semantic.default-item-path", default.stdout)
        self.assertIn("errors: 0; reviews: 0", default.stdout)
        self.assertEqual("", default.stderr)

        review = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(0, review.returncode, review.stdout + review.stderr)
        self.assertIn("review semantic.default-item-path default . item", review.stdout)
        self.assertIn("prefer module-named collapsed path [mod.item]", review.stdout)
        self.assertIn("errors: 0; reviews: 1", review.stdout)
        self.assertEqual("", review.stderr)

    def test_baseline_suppresses_unchanged_and_never_prints_baseline_defects(self) -> None:
        files = {"mod/mod.h.md": "An [old absent].\n"}
        self.make_current(self.current, files)
        self.make_current(self.baseline, files)
        unchanged = self.run_command("check_package.py", self.current, "--base", self.baseline)
        self.assertEqual(0, unchanged.returncode, unchanged.stdout + unchanged.stderr)
        self.assertNotIn("old absent", unchanged.stdout)

        self.write(self.current, "mod/mod.h.md", "A [new absent].\n")
        changed = self.run_command("check_package.py", self.current, "--base", self.baseline)
        self.assertEqual(1, changed.returncode)
        self.assertIn("new absent", changed.stdout)
        self.assertNotIn("old absent", changed.stdout)

    def test_supplied_dependency_surface_resolves_current_references(self) -> None:
        dependency = self.make_current(
            self.temp / "dependency",
            {"dep.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  thing    provided\n```\n'},
            modules=(),
            name="dep",
        )
        self.make_current(
            self.current,
            {"mod/mod.h.md": "A [dep.default.thing] and a [dep.default.missing].\n"},
            dependencies=("pkg:quoll/example.com/dep@v0.1.0",),
        )
        without = self.run_command("check_package.py", self.current)
        self.assertNotIn("semantic.resolved", without.stdout)
        supplied = self.run_command(
            "check_package.py", self.current, "--dependency", dependency
        )
        self.assertIn("semantic.resolved dep.default.missing", supplied.stdout)
        self.assertNotIn("semantic.resolved dep.default.thing", supplied.stdout)
        self.assertNotIn("Traceback", supplied.stderr)

        self.make_current(
            self.baseline,
            {"mod/mod.h.md": "A [dep.default.thing] and a [dep.default.missing].\n"},
            dependencies=("pkg:quoll/example.com/dep@v0.1.0",),
        )
        filtered = self.run_command(
            "check_package.py",
            self.current,
            "--base",
            self.baseline,
            "--dependency",
            dependency,
            "--base-dependency",
            dependency,
        )
        self.assertNotIn("semantic.resolved", filtered.stdout)

    def test_collapsed_default_item_with_supplied_dependency(self) -> None:
        dependency = self.make_current(
            self.temp / "collapsed-dependency",
            {"dep.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  thing    provided\n```\n'},
            modules=(),
            name="dep",
        )
        self.make_current(
            self.current,
            {"mod/mod.h.md": "A collapsed [dep.thing], explicit [dep.default.thing], and missing [dep.missing].\n"},
            dependencies=("pkg:quoll/example.com/dep@v0.1.0",),
        )
        result = self.run_command(
            "check_package.py", self.current, "--dependency", dependency
        )
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual(1, result.stdout.count("semantic.resolved"), result.stdout)
        self.assertIn("semantic.resolved dep.missing", result.stdout)
        self.assertNotIn("semantic.resolved dep.thing", result.stdout)
        self.assertNotIn("semantic.resolved dep.default.thing", result.stdout)
        self.assertIn("errors: 1; reviews: 0", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_malformed_package_is_a_finding_not_a_traceback(self) -> None:
        self.make_current(self.current)
        self.write(self.current, "package.quoll.toml", "id = [\n")
        result = self.run_command("check_package.py", self.current)
        self.assertEqual(1, result.returncode)
        self.assertIn("toml.syntax", result.stdout)
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_current_edition_is_validated_before_front_or_source_discovery(self) -> None:
        declarations = (
            'id = "pkg:quoll/example.com/demo"\ndescription = "Demo."\ndependencies = []\n',
            'id = "pkg:quoll/example.com/demo"\nedition = 6\ndescription = "Demo."\ndependencies = []\n',
            'id = "pkg:quoll/example.com/demo"\nedition = "0.6"\ndescription = "Demo."\ndependencies = []\n',
            'id = "pkg:quoll/example.com/demo"\nedition = "0.6.0"\ndescription = "Demo."\ndependencies = []\n',
            'id = "pkg:quoll/example.com/demo"\nedition = "0.5.0"\ndescription = "Demo."\ndependencies = []\n',
            'id = "pkg:quoll/example.com/demo"\nedition = "0.4.0"\ndescription = "Demo."\ndependencies = []\n',
        )
        for declaration in declarations:
            with self.subTest(declaration=declaration):
                self.make_current(self.current)
                self.write(self.current, "package.quoll.toml", declaration)
                self.write(self.current, "mod/mod.h.md", "+++\nunknown = true\n+++\nA [missing].\n")
                result = self.run_command("check_package.py", self.current)
                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertIn("manifest.edition", result.stdout)
                self.assertNotIn("front.keys", result.stdout)
                self.assertNotIn("semantic.resolved", result.stdout)

    def test_old_baseline_is_rejected_in_base_role(self) -> None:
        self.make_current(self.current)
        self.make_current(self.baseline, edition="0.6.0")
        current_old = self.run_command("check_package.py", self.baseline)
        self.assertEqual(1, current_old.returncode)
        self.assertIn("manifest.edition", current_old.stdout)
        based = self.run_command("check_package.py", self.current, "--base", self.baseline)
        self.assertEqual(1, based.returncode, based.stdout + based.stderr)
        self.assertIn("manifest.edition", based.stdout)
        self.assertIn("unsupported baseline edition 0.6.0", based.stdout)

    def test_old_current_dependency_fails_without_reading_its_front(self) -> None:
        dependency = self.make_current(
            self.temp / "dependency",
            {"dep.h.md": "+++\nunknown = true\n+++\nOld dependency.\n"},
            modules=(),
            name="dep",
            edition="0.5.0",
        )
        self.make_current(
            self.current,
            dependencies=("pkg:quoll/example.com/dep@v1.0.0",),
        )
        result = self.run_command(
            "check_package.py", self.current, "--dependency", dependency
        )
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("manifest.edition", result.stdout)
        self.assertNotIn("front.keys", result.stdout)

    def test_workspace_cli_checks_members_decisions_use_and_same_edition_baseline(self) -> None:
        decisions = """\
            +++
            [use]
            "member.api" = ["run"]
            +++
            **W-1. Derived member reference**
            *Because* [run] resolves publicly.
            """
        self.make_workspace(self.current, decisions)
        self.make_workspace(self.baseline, decisions)
        result = self.run_command(
            "check_package.py", "--workspace", self.current, "--base", self.baseline, "--review"
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("errors: 0; reviews: 0", result.stdout)

    def test_old_workspace_and_member_editions_are_rejected_before_front_parsing(self) -> None:
        self.make_workspace(
            self.current,
            "+++\nunknown = true\n+++\n**W-1. Old workspace**\n",
            workspace_edition="0.5.0",
        )
        old_workspace = self.run_command("check_package.py", "--workspace", self.current)
        self.assertEqual(1, old_workspace.returncode, old_workspace.stdout + old_workspace.stderr)
        self.assertIn("workspace.edition", old_workspace.stdout)
        self.assertNotIn("front.keys", old_workspace.stdout)

        self.make_workspace(self.current, "**W-1. Old member**\n", member_edition="0.5.0")
        old_member = self.run_command("check_package.py", "--workspace", self.current)
        self.assertEqual(1, old_member.returncode, old_member.stdout + old_member.stderr)
        self.assertIn("manifest.edition", old_member.stdout)

        self.make_workspace(self.current, "**W-1. Current workspace**\n")
        self.make_workspace(self.baseline, "**W-1. Old workspace baseline**\n", workspace_edition="0.5.0")
        old_workspace_base = self.run_command(
            "check_package.py", "--workspace", self.current, "--base", self.baseline
        )
        self.assertEqual(1, old_workspace_base.returncode, old_workspace_base.stdout + old_workspace_base.stderr)
        self.assertIn("workspace.edition", old_workspace_base.stdout)

        self.make_workspace(self.baseline, "**W-1. Old member baseline**\n", member_edition="0.5.0")
        old_member_base = self.run_command(
            "check_package.py", "--workspace", self.current, "--base", self.baseline
        )
        self.assertEqual(1, old_member_base.returncode, old_member_base.stdout + old_member_base.stderr)
        self.assertIn("manifest.edition", old_member_base.stdout)

    def test_workspace_prelude_prose_and_lifetime(self) -> None:
        old = "**W-1. Original**\n*Because* [member.api.run] is public.\n"
        self.make_workspace(self.baseline, old)
        self.make_workspace(
            self.current,
            '+++\nprelude = []\n+++\n**W-1. Original**\n*Because* [member.api.run] is public.\n',
        )
        accepted = self.run_command("check_package.py", "--workspace", self.current)
        self.assertEqual(0, accepted.returncode, accepted.stdout + accepted.stderr)
        self.assertNotIn("front.keys", accepted.stdout)

        self.write(
            self.current,
            "workspace.decisions.md",
            "**W-1. Revised**\n*Because* run remains public.\n",
        )
        reviewed = self.run_command(
            "check_package.py", "--workspace", self.current, "--base", self.baseline, "--review"
        )
        self.assertEqual(0, reviewed.returncode, reviewed.stdout + reviewed.stderr)
        self.assertIn("prose.bare-word", reviewed.stdout)
        self.assertIn("lifetime.in-place-replacement", reviewed.stdout)

    def test_plain_root_command_is_not_the_workspace_check(self) -> None:
        self.make_workspace(self.current, "**W-1. Root only**\n*Because* Nothing changes.\n")
        self.write(self.current, "member/api.h.md", "A [missing].\n")
        plain = self.run_command("check_package.py", self.current)
        self.assertEqual(0, plain.returncode, plain.stdout + plain.stderr)
        self.assertNotIn("semantic.resolved", plain.stdout)
        workspace = self.run_command("check_package.py", "--workspace", self.current)
        self.assertEqual(1, workspace.returncode)
        self.assertIn("semantic.resolved", workspace.stdout)

    def test_bare_command_uses_pair_scope_and_qualified_corrections(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": "A named_item in prose.\n",
                "mod/api.h.md": "## Structure\n```\n  named_item    named\n```\n",
                "mod/one.h.md": "## Structure\n```\n  pair one      pair\n  shared thing  shared\n```\n",
                "mod/mod.body.md": """\
                    +++
                    implements = ["one"]
                    +++
                    ## Flow
                    ```
                      impl [one]:
                        pair one    mentions shared thing and [shared thing]
                    ```
                    """,
            },
        )
        default = self.run_command("check_bare.py", self.current)
        self.assertEqual(1, default.returncode, default.stdout + default.stderr)
        self.assertIn("prose.bare-compound shared thing", default.stdout)
        self.assertIn("write [shared thing] when this use names the item; occurrence count 1", default.stdout)
        self.assertNotIn("prose.bare-word", default.stdout)
        self.assertNotIn("semantic.resolved", default.stdout)
        self.assertEqual("", default.stderr)

        review = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(1, review.returncode, review.stdout + review.stderr)
        self.assertIn("prose.bare-compound shared thing", review.stdout)
        self.assertIn("write [shared thing] when this use names the item; occurrence count 1", review.stdout)
        self.assertIn("prose.bare-word named_item", review.stdout)
        self.assertIn("write [api.named_item] if this use names the item; occurrence count 1", review.stdout)
        self.assertNotIn("write [named_item]", review.stdout)
        self.assertNotIn("semantic.resolved", review.stdout)
        self.assertEqual("", review.stderr)

    def test_bare_command_filters_all_other_families(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": """\
                    A source locator and a locator and [missing].
                    ## Structure
                    ```
                      source locator    syntax
                      locator           a thing
                    ```
                    """
            },
        )
        default = self.run_command("check_bare.py", self.current)
        self.assertEqual(1, default.returncode)
        self.assertIn("prose.bare-compound", default.stdout)
        self.assertNotIn("prose.bare-word", default.stdout)
        self.assertNotIn("semantic.resolved", default.stdout)

        review = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(1, review.returncode)
        self.assertIn("prose.bare-compound", review.stdout)
        self.assertIn("prose.bare-word", review.stdout)
        self.assertNotIn("semantic.resolved", review.stdout)

    def test_noncanonical_heading_forms_are_ordinary_text(self) -> None:
        variants = (
            "  ## Structure",
            "##  Structure",
            "##\tStructure",
            "## Structure ##",
            "## Structure  ",
            "##",
        )
        ordinary = (
            "Setext one\n==========\nSetext two\n----------\n"
            + "\n".join(variants)
            + "\n"
        )
        self.make_current(self.current, {"mod/mod.h.md": ordinary})
        result = self.run_command("check_package.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("errors: 0; reviews: 0", result.stdout)
        self.assertNotIn("markdown.setext-heading", result.stdout)
        self.assertNotIn("markdown.atx-heading", result.stdout)

        valid = (
            "# Title\n## Structure\n```\n  item    valid\n```\n"
            "### Three\n#### Four\n##### Five\n###### Six\n"
            "~~~text\nSetext one\n==========\nSetext two\n----------\n"
            + "\n".join(variants)
            + "\n~~~\n"
        )
        self.write(self.current, "mod/mod.h.md", '+++\nkind = "consumer"\nimplementation = "self"\n+++\n' + valid)
        result = self.run_command("check_package.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

        self.write(self.current, "mod/mod.h.md", "Setext [missing]\n----------\n")
        unrelated = self.run_command("check_package.py", self.current)
        self.assertEqual(1, unrelated.returncode, unrelated.stdout + unrelated.stderr)
        self.assertIn("semantic.resolved", unrelated.stdout)
        self.assertNotIn("markdown.setext-heading", unrelated.stdout)
        self.assertNotIn("markdown.atx-heading", unrelated.stdout)

    def test_prior_gfm_recognition_cases_are_ordinary_text(self) -> None:
        cases = (
            "####### plain text\n",
            "######## also plain text\n",
            "####### Setext text\n----------\n",
            "***\n---\n",
            "* * *\n---\n",
            "___\n===\n",
            "    code\n---\n",
            "- item\n---\n",
            "> quote\n---\n",
            "Paragraph\ncontinued\n---\n",
            "    ```\nSetext\n------\n",
            "   ```text\nSetext\n------\n   ```\n",
            "Paragraph\n2. still paragraph\n---\n",
            "Paragraph\n2) still paragraph\n---\n",
            "Paragraph\n1. interrupts paragraph\n---\n",
            "Paragraph\n1) interrupts paragraph\n---\n",
            "2. outside paragraph\n---\n",
            "2) outside paragraph\n---\n",
            "Paragraph\n1.\n---\n",
            "Paragraph\n1)\n---\n",
            "1234567890. paragraph text\n---\n",
            "Paragraph\n0000000001. still paragraph\n---\n",
        )
        for source in cases:
            with self.subTest(source=source):
                self.make_current(self.current, {"mod/mod.h.md": source})
                result = self.run_command("check_package.py", self.current)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn("errors: 0; reviews: 0", result.stdout)
                self.assertNotIn("markdown.setext-heading", result.stdout)
                self.assertNotIn("markdown.atx-heading", result.stdout)

        self.make_current(
            self.current,
            {
                "mod/mod.h.md": (
                    "A source locator.\n## Structure\n    ```\n"
                    "  source locator    not a view\n"
                )
            },
        )
        bare = self.run_command("check_bare.py", self.current)
        self.assertEqual(0, bare.returncode, bare.stdout + bare.stderr)
        self.assertNotIn("prose.bare-compound", bare.stdout)

    def test_bare_command_uses_the_same_view_boundaries(self) -> None:
        invalid = (
            "Structure\n--------",
            "  ## Structure",
            "##  Structure",
            "##\tStructure",
            "## Structure ##",
            "## Structure  ",
            "##",
        )
        for heading in ("## Structure", *invalid):
            with self.subTest(heading=heading):
                self.make_current(
                    self.current,
                    {
                        "mod/mod.h.md": (
                            "A source locator.\n"
                            + heading
                            + "\n```\n  source locator    definition\n```\n"
                        )
                    },
                )
                result = self.run_command("check_bare.py", self.current)
                if heading == "## Structure":
                    self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                    self.assertIn("prose.bare-compound", result.stdout)
                else:
                    self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                    self.assertNotIn("prose.bare-compound", result.stdout)

    def test_check_part_is_always_a_migration_shim(self) -> None:
        for arguments in ((), ("header", "decisions", "MOD"), ("--help",)):
            with self.subTest(arguments=arguments):
                result = self.run_command("check_part.py", *arguments)
                self.assertEqual(2, result.returncode)
                self.assertIn(
                    "check_package.py CURRENT [--base BASELINE] [--review]",
                    result.stderr,
                )


class LifetimePlanCommandCase(CommandFixtures):
    def write_workspace(self, root: Path, members: tuple[str, ...]) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = [' + ", ".join(f'"{member}"' for member in members) + ']\nedition = "0.7.0"\ndescription = "Workspace."\n')
        self.write(root, "workspace.decisions.md", "**WS-1. Shared version**\n*Because* Coordinated.\n")

    def scoped_fixture(self, name: str):
        case = self.temp / name
        old = case / "baseline"
        new = case / "current"
        for root in (old, new):
            self.write_workspace(root, ("language", "canonical", "std"))
        self.make_current(old / "language", {"model/model.decisions.md": "**MODEL-19. Original**\n"}, modules=("model",), name="language")
        self.make_current(new / "language", {"semantics/semantics.decisions.md": "**MODEL-47. Edition**\n*Formerly* MODEL-19, in part\n"}, modules=("semantics",), name="language")
        dependency = "pkg:quoll/example.com/language@v1.0.0"
        self.make_current(old / "canonical", modules=(), dependencies=(dependency,), name="canonical")
        self.make_current(new / "canonical", {"canonical.decisions.md": "**SOURCE-24. Canonical home**\n*Formerly* MODEL-19, in part\n"}, modules=(), dependencies=(dependency,), name="canonical")
        for root in (old, new):
            self.make_current(root / "std", name="std")
        plan = case / "lifetime-plan.toml"
        self.write(case, plan.name, '''\
            version = 1
            [[move]]
            old = "MODEL-19"
            kind = "split"
            complete = true
            successors = [{ id = "MODEL-47", package = "pkg:quoll/example.com/language", module = "semantics" }, { id = "SOURCE-24", package = "pkg:quoll/example.com/canonical", module = "" }]
        ''')
        empty = case / "empty-plan.toml"
        self.write(case, empty.name, "version = 1\n")
        return new, old, plan, empty

    def test_language_std_canonical_and_workspace_plan_scoping(self) -> None:
        new, old, plan, empty = self.scoped_fixture("scoping")
        std = self.run_command("check_package.py", new / "std", "--base", old / "std", "--lifetime-plan", empty)
        self.assertEqual(0, std.returncode, std.stdout + std.stderr)
        canonical = self.run_command(
            "check_package.py", new / "canonical", "--base", old / "canonical",
            "--dependency", new / "language", "--base-dependency", old / "language",
            "--lifetime-plan", plan,
        )
        self.assertEqual(0, canonical.returncode, canonical.stdout + canonical.stderr)
        language = self.run_command(
            "check_package.py", new / "language", "--base", old / "language", "--lifetime-plan", plan
        )
        self.assertEqual(1, language.returncode, language.stdout + language.stderr)
        self.assertIn("lifetime.plan-scope", language.stdout)
        workspace = self.run_command(
            "check_package.py", "--workspace", new, "--base", old, "--lifetime-plan", plan
        )
        self.assertEqual(0, workspace.returncode, workspace.stdout + workspace.stderr)
        flagged = self.run_command(
            "check_package.py", "--workspace", new, "--base", old,
            "--dependency", new / "language", "--lifetime-plan", plan,
        )
        self.assertEqual(2, flagged.returncode)

    def test_package_scoped_incomplete_and_complete_error_results(self) -> None:
        case = self.temp / "incomplete-cli"
        old = case / "baseline"
        new = case / "current"
        self.make_current(old, {"model/model.decisions.md": "**MODEL-19. Original**\n"}, modules=("model",), name="language")
        self.make_current(new, {
            "model/model.decisions.md": "**MODEL-19. Original**\n",
            "semantics/semantics.decisions.md": "**MODEL-47. Edition**\n*Formerly* MODEL-19, in part\n",
        }, modules=("model", "semantics", "workflow"), name="language")
        successors = 'successors = [{ id = "MODEL-47", package = "pkg:quoll/example.com/language", module = "semantics" }, { id = "MODEL-48", package = "pkg:quoll/example.com/language", module = "workflow" }]'
        incomplete = case / "incomplete.toml"
        self.write(case, incomplete.name, f'version = 1\n[[move]]\nold = "MODEL-19"\nkind = "split"\ncomplete = false\n{successors}\n')
        accepted = self.run_command("check_package.py", new, "--base", old, "--lifetime-plan", incomplete)
        self.assertEqual(0, accepted.returncode, accepted.stdout + accepted.stderr)
        complete = case / "complete.toml"
        self.write(case, complete.name, f'version = 1\n[[move]]\nold = "MODEL-19"\nkind = "split"\ncomplete = true\n{successors}\n')
        rejected = self.run_command("check_package.py", new, "--base", old, "--lifetime-plan", complete)
        self.assertEqual(1, rejected.returncode)
        self.assertIn("lifetime.successor-missing", rejected.stdout)
        self.assertIn("lifetime.move-old-present", rejected.stdout)

    def test_repeated_current_and_base_dependencies_are_distinct(self) -> None:
        dependency_id = "pkg:quoll/example.com/dep"
        current_dependency = self.make_current(
            self.temp / "current-dependency",
            {"dep.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  new    current\n```\n'},
            modules=(), name="dep",
        )
        base_dependency = self.make_current(
            self.temp / "base-dependency",
            {"dep.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  old    baseline\n```\n'},
            modules=(), name="dep",
        )
        self.make_current(self.current, {"mod/mod.h.md": "A [dep.default.new].\n"}, dependencies=(dependency_id + "@v1.0.0",))
        self.make_current(self.baseline, {"mod/mod.h.md": "A [dep.default.old].\n"}, dependencies=(dependency_id + "@v1.0.0",))
        accepted = self.run_command(
            "check_package.py", self.current, "--base", self.baseline,
            "--dependency", current_dependency, "--dependency", current_dependency,
            "--base-dependency", base_dependency, "--base-dependency", base_dependency,
        )
        self.assertEqual(0, accepted.returncode, accepted.stdout + accepted.stderr)
        shared = self.run_command(
            "check_package.py", self.current, "--base", self.baseline,
            "--dependency", current_dependency,
        )
        self.assertEqual(1, shared.returncode)
        self.assertIn("declared baseline dependency surface is missing", shared.stdout)


class ReferenceSitesCase(CommandFixtures):
    def test_current_discovery_changed_and_gone_item_and_decision_sites(self) -> None:
        old_files = {
            "demo.h.md": "Before [D1].\n",
            "demo.decisions.md": "**D1. Original**\n\n**D2. Removed**\n",
            "mod/mod.h.md": "## Structure\n```\n  thing    old\n  gone    old\n```\n",
        }
        new_files = {
            "demo.h.md": "Now [mod.thing], [mod.gone], [D1] and [D2].\n",
            "demo.decisions.md": "**D1. Revised**\n",
            "mod/mod.h.md": """\
                A local [thing] and [gone].
                ## Structure
                ~~~
                  thing    new
                ~~~
                """,
        }
        self.make_current(self.baseline, old_files)
        self.make_current(self.current, new_files)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod.thing (changed)", result.stdout)
        self.assertIn("## mod.gone (gone)", result.stdout)
        self.assertIn("demo.h.md:5:", result.stdout)
        self.assertIn("mod/mod.h.md:5:", result.stdout)
        self.assertIn("## D1 (changed)", result.stdout)
        self.assertIn("## D2 (gone)", result.stdout)

    def test_toml_and_impl_relations_and_default_body_are_reported(self) -> None:
        self.make_current(
            self.baseline,
            {"mod/mod.h.md": "## Structure\n```\n  thing    old\n```\n"},
            modules=("mod", "consumer"),
        )
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": "## Structure\n```\n  thing    new\n```\n",
                "mod/mod.body.md": """\
                    ## Rules
                    ```
                      impl [default]:
                        thing    pairing
                    ```
                    """,
                "consumer/consumer.h.md": """\
                    +++
                    includes = ["mod.default"]
                    +++
                    Consumer.
                    """,
                "consumer/consumer.body.md": """\
                    +++
                    implements = ["mod.default"]
                    +++
                    ## Flow
                    ```
                      work    uses [mod.thing]
                    ```
                    """,
            },
            modules=("mod", "consumer"),
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod.thing (relations)", result.stdout)
        self.assertIn('consumer/consumer.h.md:3: includes = ["mod.default"]', result.stdout)
        self.assertIn('consumer/consumer.body.md:2: implements = ["default", "mod.default"]', result.stdout)
        self.assertIn("mod/mod.body.md:6: impl [default]:", result.stdout)
        self.assertIn(
            "mod/mod.body.md: the body of [mod], implementing its default",
            result.stdout,
        )

    def test_renamed_root_decisions_files_correspond_by_module(self) -> None:
        self.make_current(self.baseline, {"old.decisions.md": "**D1. Original**\n"})
        self.make_current(self.current, {"new.decisions.md": "**D1. Original**\n"})
        unchanged = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, unchanged.returncode, unchanged.stderr)
        self.assertNotIn("## D1", unchanged.stdout)

        self.write(self.current, "new.decisions.md", "**D1. Revised**\n")
        changed = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertIn("## D1 (changed)", changed.stdout)

    def test_superseded_entries_are_neither_current_edits_nor_sites(self) -> None:
        self.make_current(
            self.baseline,
            {
                "demo.decisions.md": "**D1. Original**\n",
                "mod/mod.h.md": "## Structure\n```\n  thing    old\n```\n",
            },
        )
        self.make_current(
            self.current,
            {
                "demo.decisions.md": """\
                    **D1. Original**
                    *Superseded by* [D2]

                    **D2. Replacement**

                    **D3. Historical [thing]**
                    *Superseded by* [D4]

                    **D4. Current**
                    """,
                "mod/mod.h.md": "## Structure\n```\n  thing    new\n```\n",
            },
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod.thing (changed)", result.stdout)
        self.assertNotIn("## D1", result.stdout)
        self.assertNotIn("demo.decisions.md:", result.stdout)

    def test_malformed_old_and_new_toml_fail_closed(self) -> None:
        for side in ("old", "new"):
            with self.subTest(side=side):
                old = self.make_current(self.temp / f"{side}-old")
                new = self.make_current(self.temp / f"{side}-new")
                broken = old if side == "old" else new
                self.write(broken, "package.quoll.toml", "id = [\n")
                result = self.run_command("ref_sites.py", old, new)
                self.assertEqual(2, result.returncode)
                self.assertEqual("", result.stdout)
                self.assertIn(f"{side.upper()}_DIR:", result.stderr)
                self.assertIn("package.quoll.toml", result.stderr)
                self.assertIn("toml.syntax", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_usage_errors_use_stderr_and_exit_two(self) -> None:
        result = self.run_command("ref_sites.py")
        self.assertEqual(2, result.returncode)
        self.assertIn("usage:", result.stderr)
        self.assertEqual("", result.stdout)

    def test_old_baseline_is_rejected_by_textual_comparison(self) -> None:
        self.make_current(
            self.baseline,
            {"mod/mod.h.md": "## Structure\n```\n  thing    old\n```\n"},
            edition="0.5.0",
        )
        self.make_current(
            self.current,
            {
                "demo.h.md": "Now [mod.thing].\n",
                "mod/mod.h.md": "## Structure\n```\n  thing    new\n```\n",
            },
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(2, result.returncode, result.stdout + result.stderr)
        self.assertIn("manifest.edition", result.stderr)
        self.assertEqual("", result.stdout)

    def test_root_default_self_exposure_has_only_finite_public_paths(self) -> None:
        self.make_current(
            self.current,
            {"language.h.md": '+++\n[exposes]\ndefault = "default"\n+++\nRoot.\n'},
            modules=(),
            name="language",
        )
        paths = public_interface_spellings(load_package(self.current))
        self.assertEqual(
            {("", "language"): {"language", "language.default"}},
            paths,
        )
        self.assertFalse(
            any(".default.default" in path for names in paths.values() for path in names),
            paths,
        )

    def test_exposure_cycle_records_finite_branch_without_recursing_again(self) -> None:
        self.make_current(
            self.current,
            {
                "language.h.md": '+++\n[exposes]\nfirst = "first"\n+++\nRoot.\n',
                "first.h.md": '+++\n[exposes]\nsecond = "second"\n+++\nFirst.\n',
                "second.h.md": '+++\n[exposes]\nfirst = "first"\nleaf = "leaf"\n+++\nSecond.\n',
                "leaf.h.md": "Leaf.\n",
            },
            modules=(),
            name="language",
        )
        paths = public_interface_spellings(load_package(self.current))
        self.assertEqual(
            {
                ("", "language"): {"language", "language.default"},
                ("", "first"): {
                    "language.first",
                    "language.first.second.first",
                    "language.second.first",
                },
                ("", "second"): {"language.first.second", "language.second"},
                ("", "leaf"): {
                    "language.first.second.leaf",
                    "language.leaf",
                    "language.second.leaf",
                },
            },
            paths,
        )
        self.assertNotIn("language.first.second.first.second", paths[("", "second")])

    def test_diamond_and_nested_exposures_retain_every_distinct_alias(self) -> None:
        self.make_current(
            self.current,
            {
                "language.h.md": '+++\n[exposes]\nleft = "left"\nright = "right"\n+++\nRoot.\n',
                "left.h.md": '+++\n[exposes]\nshared = "shared"\n+++\nLeft.\n',
                "right.h.md": '+++\n[exposes]\nshared = "shared"\n+++\nRight.\n',
                "shared.h.md": '+++\n[exposes]\nleaf = "leaf"\n+++\nShared.\n',
                "leaf.h.md": "Leaf.\n",
            },
            modules=(),
            name="language",
        )
        self.assertEqual(
            {
                ("", "language"): {"language", "language.default"},
                ("", "left"): {"language.left"},
                ("", "right"): {"language.right"},
                ("", "shared"): {
                    "language.left.shared",
                    "language.right.shared",
                    "language.shared",
                },
                ("", "leaf"): {
                    "language.left.shared.leaf",
                    "language.right.shared.leaf",
                    "language.leaf",
                    "language.shared.leaf",
                },
            },
            public_interface_spellings(load_package(self.current)),
        )

    def test_deep_acyclic_cross_module_exposures_do_not_use_python_recursion(self) -> None:
        edges = 1005
        self.assertGreater(edges, sys.getrecursionlimit())
        modules = tuple(f"m{index}" for index in range(edges))
        files = {
            "language.h.md": '+++\n[exposes]\nnext = "m0.default"\n+++\nRoot.\n',
        }
        for index in range(edges - 1):
            files[f"m{index}/m{index}.h.md"] = (
                f'+++\n[exposes]\nnext = "m{index + 1}.default"\n+++\nModule {index}.\n'
            )
        files[f"m{edges - 1}/m{edges - 1}.h.md"] = "Terminal.\n"
        self.make_current(
            self.current,
            files,
            modules=modules,
            name="language",
        )
        paths = public_interface_spellings(load_package(self.current))
        self.assertEqual(edges + 1, len(paths))
        terminal = "language" + ".next" * edges
        self.assertEqual(edges + 1, len(terminal.split(".")))
        self.assertEqual({terminal}, paths[(f"m{edges - 1}", f"m{edges - 1}")])


class WorkspaceDuplicateIdentityCase(CommandFixtures):
    LANGUAGE = "pkg:quoll/example.com/language"

    def duplicate_workspace(self, root: Path, order: tuple[str, str]) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = ["' + order[0] + '", "' + order[1] + '", "consumer"]\nedition = "0.7.0"\ndescription = "Workspace."\n')
        self.write(root, "workspace.decisions.md", "**WS-1. Shared version**\n*Because* Coordinated.\n")
        for name, item in (("one", "other"), ("two", "thing")):
            self.make_current(root / name, {
                "language.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  ' + item + '    public\n```\n',
            }, modules=(), name="language")
        self.make_current(root / "consumer", {
            "mod/mod.h.md": "A [language.default.thing].\n",
        }, dependencies=(self.LANGUAGE + "@v1.0.0",), name="consumer")

    def clean_workspace(self, root: Path) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = ["language", "consumer"]\nedition = "0.7.0"\ndescription = "Workspace."\n')
        self.write(root, "workspace.decisions.md", "**WS-1. Shared version**\n*Because* Coordinated.\n")
        self.make_current(root / "language", {
            "language.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  thing    public\n```\n',
        }, modules=(), name="language")
        self.make_current(root / "consumer", {
            "mod/mod.h.md": "A [language.default.thing].\n",
        }, dependencies=(self.LANGUAGE + "@v1.0.0",), name="consumer")

    def assert_duplicate_findings(self, findings, role: str) -> None:
        duplicates = [finding for finding in findings if finding.rule == "semantic.duplicate-package-id"]
        self.assertEqual(1, len(duplicates), [str(finding) for finding in findings])
        self.assertEqual(self.LANGUAGE, duplicates[0].subject)
        self.assertIn(role + " workspace", duplicates[0].detail)
        self.assertIn("one, two", duplicates[0].detail)
        ambiguous = [finding for finding in findings if finding.rule == "semantic.dependency-surface"]
        self.assertTrue(any("ambiguous" in finding.detail for finding in ambiguous), [str(finding) for finding in findings])

    def test_current_duplicate_ids_api_cli_and_reverse_order(self) -> None:
        duplicate_details = []
        for order in (("one", "two"), ("two", "one")):
            with self.subTest(order=order):
                root = self.temp / ("current-" + "-".join(order))
                self.duplicate_workspace(root, order)
                findings = check_workspace(load_package(root))
                self.assert_duplicate_findings(findings, "current")
                duplicate_details.append(tuple(finding.key for finding in findings if finding.rule == "semantic.duplicate-package-id"))
                result = self.run_command("check_package.py", "--workspace", root)
                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertIn("semantic.duplicate-package-id", result.stdout)
                self.assertIn("declared current dependency surface is ambiguous", result.stdout)
        self.assertEqual(duplicate_details[0], duplicate_details[1])

    def test_baseline_duplicate_ids_api_cli_and_reverse_order(self) -> None:
        duplicate_details = []
        for order in (("one", "two"), ("two", "one")):
            with self.subTest(order=order):
                case = self.temp / ("baseline-" + "-".join(order))
                current = case / "current"
                baseline = case / "baseline"
                self.clean_workspace(current)
                self.duplicate_workspace(baseline, order)
                findings = check_workspace(load_package(current), load_package(baseline, baseline=True))
                self.assert_duplicate_findings(findings, "baseline")
                duplicate_details.append(tuple(finding.key for finding in findings if finding.rule == "semantic.duplicate-package-id"))
                result = self.run_command("check_package.py", "--workspace", current, "--base", baseline)
                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertIn("semantic.duplicate-package-id", result.stdout)
                self.assertIn("declared baseline dependency surface is ambiguous", result.stdout)
        self.assertEqual(duplicate_details[0], duplicate_details[1])


class WorkspaceReferenceSitesCase(CommandFixtures):
    def exposure_fixture(
        self,
        name: str,
        *,
        new_alias: str | None = "renamed",
        new_target: str = "api",
    ):
        case = self.temp / name
        old = case / "baseline"
        new = case / "current"
        dependency = "pkg:quoll/example.com/language@v1.0.0"
        for root, alias, target in ((old, "public", "api"), (new, new_alias, new_target)):
            self.write(root, "workspace.quoll.toml", 'packages = ["language", "canonical", "std"]\nedition = "0.7.0"\ndescription = "Workspace."\n')
            self.write(root, "workspace.decisions.md", "**WS-1. Public dependent**\n*Because* [language.public.thing] is public.\n")
            exposures = "" if alias is None else f'[exposes]\n{alias} = "{target}"\n'
            self.make_current(root / "language", {
                "language.h.md": '+++\n' + exposures + '+++\nLanguage.\n',
                "api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  thing    contract\n```\n',
                "other.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  thing    other contract\n```\n',
            }, modules=(), name="language")
            self.make_current(root / "canonical", {
                "canonical.h.md": '''\
                    +++
                    kind = "consumer"
                    implementation = "self"
                    implements = ["language.public"]
                    +++
                    A [language.public.thing].
                    ## Structure
                    ```
                      impl [language.public]:
                        thing    [language.public.thing]
                    ```
                    ''',
            }, modules=(), dependencies=(dependency,), name="canonical")
            self.make_current(root / "std", name="std")
        return old, new

    def inherited_exposure_fixture(self, name: str, *, extended: bool = False):
        old, new = self.exposure_fixture(name)
        for root in (old, new):
            includes = 'includes = ["base", "branch"]' if extended else 'includes = ["base"]'
            self.write(root / "language", "api.h.md", f'+++\nkind = "provider"\n{includes}\n+++\n## Structure\n```\n  thing    direct\n```\n')
            self.write(root / "language", "base.h.md", '+++\nkind = "provider"\nincludes = ["deep"]\n+++\n## Structure\n```\n  inherited    base\n```\n' if extended else '+++\nkind = "provider"\n+++\n## Structure\n```\n  inherited    base\n```\n')
            self.retarget_exposure_dependents(root, "public", "inherited")
            if extended:
                self.write(root / "language", "branch.h.md", '+++\nkind = "provider"\nincludes = ["deep"]\n+++\n## Structure\n```\n  branched    branch\n```\n')
                self.write(root / "language", "deep.h.md", '+++\nkind = "provider"\nincludes = ["api"]\n+++\n## Structure\n```\n  deep    transitive\n```\n')
                self.write(root / "canonical", "canonical.h.md", '''\
                    +++
                    kind = "consumer"
                    implementation = "self"
                    implements = ["language.public"]
                    +++
                    Direct [language.public.thing].
                    Inherited [language.public.inherited].
                    Transitive [language.public.deep].
                    ## Structure
                    ```
                      impl [language.public]:
                        thing    [language.public.thing]
                    ```
                    ''')
                self.write(root, "workspace.decisions.md", '''\
                    **WS-1. Public dependents**
                    *Because* [language.public.thing] is direct.
                    *Accepting* [language.public.inherited] is inherited.
                    *Rejected* Losing [language.public.deep] through a transitive path.
                    ''')
        return old, new

    def retarget_exposure_dependents(self, root: Path, alias: str, item: str = "thing") -> None:
        self.write(root / "canonical", "canonical.h.md", f'''\
            +++
            kind = "consumer"
            implementation = "self"
            implements = ["language.{alias}"]
            +++
            A [language.{alias}.{item}].
            ## Structure
            ```
              impl [language.{alias}]:
                {item}    [language.{alias}.{item}]
            ```
        ''')
        self.write(root, "workspace.decisions.md", f"**WS-1. Public dependent**\n*Because* [language.{alias}.{item}] is public.\n")

    def fixture(self, name: str):
        case = self.temp / name
        old = case / "baseline"
        new = case / "current"
        dependency = "pkg:quoll/example.com/language@v1.0.0"
        for root, item in ((old, "old"), (new, "new")):
            self.write(root, "workspace.quoll.toml", 'packages = ["language", "canonical", "std"]\nedition = "0.7.0"\ndescription = "Workspace."\n')
            self.write(root, "workspace.decisions.md", f"**WS-1. Public dependent**\n*Because* [language.public.{item}] is public.\n")
            self.make_current(root / "language", {
                "language.h.md": '+++\n[exposes]\npublic = "api"\n+++\nLanguage.\n',
                "api.h.md": f'+++\nkind = "provider"\n+++\n## Structure\n```\n  {item}    contract\n```\n',
            }, modules=(), name="language")
            self.make_current(root / "canonical", {
                "canonical.h.md": f'''\
                    +++
                    kind = "consumer"
                    implementation = "self"
                    implements = ["language.public"]
                    +++
                    A [language.public.{item}].
                    ## Structure
                    ```
                      impl [language.public]:
                        {item}    [language.public.{item}]
                    ```
                    ''',
            }, modules=(), dependencies=(dependency,), name="canonical")
            self.make_current(root / "std", name="std")
        return old, new

    def test_stale_cross_package_dependent_then_retargeted_clean(self) -> None:
        old, new = self.fixture("workspace-refs")
        self.write(new / "canonical", "canonical.h.md", '''\
            +++
            kind = "consumer"
            implementation = "self"
            implements = ["language.public"]
            +++
            A [language.public.old].
            ## Structure
            ```
              impl [language.public]:
                old    [language.public.old]
            ```
        ''')
        self.write(new, "workspace.decisions.md", "**WS-1. Public dependent**\n*Because* [language.public.old] is public.\n")
        semantic = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(1, semantic.returncode, semantic.stdout + semantic.stderr)
        self.assertIn("language.public.old", semantic.stdout)
        sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, sites.returncode, sites.stderr)
        self.assertIn("canonical/canonical.h.md", sites.stdout)
        self.assertIn("workspace.decisions.md", sites.stdout)
        self.assertIn('implements = ["language.public"]', sites.stdout)
        self.assertIn("impl [language.public]:", sites.stdout)

        self.write(new / "canonical", "canonical.h.md", '''\
            +++
            kind = "consumer"
            implementation = "self"
            implements = ["language.public"]
            +++
            A [language.public.new].
            ## Structure
            ```
              impl [language.public]:
                new    [language.public.new]
            ```
        ''')
        self.write(new, "workspace.decisions.md", "**WS-1. Public dependent**\n*Because* [language.public.new] is public.\n")
        clean = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(0, clean.returncode, clean.stdout + clean.stderr)
        no_sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, no_sites.returncode, no_sites.stderr)
        self.assertEqual("", no_sites.stdout)

    def test_exposure_only_rename_reports_then_retarget_is_empty(self) -> None:
        old, new = self.exposure_fixture("exposure-only-rename")
        semantic = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(1, semantic.returncode, semantic.stdout + semantic.stderr)
        self.assertIn("language.public.thing", semantic.stdout)
        sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, sites.returncode, sites.stderr)
        self.assertIn("exposure changed", sites.stdout)
        self.assertIn("canonical/canonical.h.md", sites.stdout)
        self.assertIn("workspace.decisions.md", sites.stdout)
        self.assertIn("language.public.thing", sites.stdout)
        self.assertIn('implements = ["language.public"]', sites.stdout)
        self.assertIn("impl [language.public]:", sites.stdout)

        self.retarget_exposure_dependents(new, "renamed")
        clean = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(0, clean.returncode, clean.stdout + clean.stderr)
        no_sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, no_sites.returncode, no_sites.stderr)
        self.assertEqual("", no_sites.stdout)

    def test_exposure_only_inherited_item_reports_then_retarget_is_empty(self) -> None:
        old, new = self.inherited_exposure_fixture("exposure-only-inherited")
        old_clean = self.run_command("check_package.py", "--workspace", old)
        self.assertEqual(0, old_clean.returncode, old_clean.stdout + old_clean.stderr)
        semantic = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(1, semantic.returncode, semantic.stdout + semantic.stderr)
        self.assertEqual(2, semantic.stdout.count("semantic.resolved language.public.inherited"), semantic.stdout)
        sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, sites.returncode, sites.stderr)
        self.assertIn("exposure changed", sites.stdout)
        self.assertIn("canonical/canonical.h.md", sites.stdout)
        self.assertIn("workspace.decisions.md", sites.stdout)
        self.assertIn("language.public.inherited", sites.stdout)

        self.retarget_exposure_dependents(new, "renamed", "inherited")
        clean = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(0, clean.returncode, clean.stdout + clean.stderr)
        no_sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, no_sites.returncode, no_sites.stderr)
        self.assertEqual("", no_sites.stdout)

    def test_exposure_items_include_direct_transitive_cycles_and_deduplicate(self) -> None:
        old, new = self.inherited_exposure_fixture("exposure-include-closure", extended=True)
        sites = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, sites.returncode, sites.stderr)
        for item in ("thing", "inherited", "deep"):
            self.assertIn(f"language.public.{item}", sites.stdout)
        for path in ("canonical/canonical.h.md", "workspace.decisions.md"):
            deep_sites = [
                line for line in sites.stdout.splitlines()
                if line.startswith("  ") and path in line and "language.public.deep" in line
            ]
            self.assertEqual(1, len(deep_sites), sites.stdout)
            direct_sites = [
                line for line in sites.stdout.splitlines()
                if line.startswith("  ") and path in line and "language.public.thing" in line
            ]
            self.assertEqual(2 if path == "canonical/canonical.h.md" else 1, len(direct_sites), sites.stdout)

    def test_exposure_removal_retarget_and_added_inventory(self) -> None:
        old, new = self.exposure_fixture("exposure-only-remove", new_alias=None)
        removed = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, removed.returncode, removed.stderr)
        self.assertIn("exposure removed", removed.stdout)
        self.assertIn("language.public.thing", removed.stdout)

        old, new = self.exposure_fixture("exposure-only-retarget", new_alias="public", new_target="other")
        semantic = self.run_command("check_package.py", "--workspace", new, "--base", old)
        self.assertEqual(0, semantic.returncode, semantic.stdout + semantic.stderr)
        retargeted = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(0, retargeted.returncode, retargeted.stderr)
        self.assertIn("exposure removed", retargeted.stdout)
        self.assertIn("canonical/canonical.h.md", retargeted.stdout)

        old, new = self.exposure_fixture("exposure-only-add", new_alias="public")
        self.write(new / "language", "language.h.md", '+++\n[exposes]\npublic = "api"\nextra = "api"\n+++\nLanguage.\n')
        old_workspace = load_package(old, baseline=True)
        new_workspace = load_package(new)
        old_language = next(member for member in old_workspace.workspace_members if member.name == "language")
        new_language = next(member for member in new_workspace.workspace_members if member.name == "language")
        additions = [change for change in exposure_changes(old_language, new_language) if change.how == "added"]
        self.assertEqual(1, len(additions))
        self.assertEqual((), additions[0].old_paths)
        self.assertEqual(("language.extra",), additions[0].new_paths)

    def test_workspace_ref_sites_fails_closed_on_missing_dependency_surface(self) -> None:
        old, new = self.fixture("workspace-refs-missing")
        self.write(new, "workspace.quoll.toml", 'packages = ["canonical", "std"]\nedition = "0.7.0"\ndescription = "Workspace."\n')
        (new / "language").rename(new.parent / "hidden-language")
        result = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(2, result.returncode)
        self.assertIn("missing declared dependency surface", result.stderr)


class BodyPairChangesCase(CommandFixtures):
    def pair_files(self, default: str, api: str) -> dict[str, str]:
        return {
            "mod/mod.h.md": "## Structure\n```\n  run    requirement\n```\n",
            "mod/api.h.md": "## Structure\n```\n  run    requirement\n```\n",
            "mod/mod.body.md": f"""\
                +++
                implements = ["api"]
                +++
                ## Rules
                ```
                  impl [default]:
                    run    {default}
                  impl [api]:
                    run    {api}
                ```
                """,
        }

    def test_each_same_named_pair_is_compared_independently(self) -> None:
        for relation in ("default", "api"):
            with self.subTest(relation=relation):
                self.make_current(
                    self.baseline,
                    self.pair_files("old default", "unchanged api"),
                )
                changed = {
                    "default": "new default" if relation == "default" else "old default",
                    "api": "new api" if relation == "api" else "unchanged api",
                }
                self.make_current(
                    self.current,
                    self.pair_files(changed["default"], changed["api"]),
                )
                result = self.run_command("ref_sites.py", self.baseline, self.current)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(
                    1,
                    result.stdout.count("## mod body: run (changed)"),
                    result.stdout,
                )

    def test_equivalent_relation_spellings_preserve_pair_identity(self) -> None:
        self.make_current(
            self.baseline,
            self.pair_files("old default", "unchanged api"),
        )
        current_files = self.pair_files("new default", "unchanged api")
        current_files["mod/mod.body.md"] = (
            current_files["mod/mod.body.md"]
            .replace("impl [default]:", "impl [mod.default]:")
            .replace("impl [api]:", "impl [mod.api]:")
        )
        self.make_current(self.current, current_files)
        for package in (self.baseline, self.current):
            checked = self.run_command("check_package.py", package)
            self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, result.stdout.count("## mod body: run (changed)"), result.stdout)
        self.assertNotIn("## mod body: run (gone)", result.stdout)
        self.assertNotIn("## mod body: run (new)", result.stdout)

    def test_genuinely_different_interfaces_do_not_share_pair_identity(self) -> None:
        for root, relation in ((self.baseline, "default"), (self.current, "api")):
            files = self.pair_files("unused default", "unused api")
            files["mod/mod.body.md"] = f"""\
                +++
                implements = ["api"]
                +++
                ## Rules
                ```
                  impl [{relation}]:
                    run    same statements
                ```
                """
            self.make_current(root, files)
            checked = self.run_command("check_package.py", root)
            self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(1, result.stdout.count("## mod body: run (gone)"), result.stdout)
        self.assertEqual(1, result.stdout.count("## mod body: run (new)"), result.stdout)
        self.assertNotIn("## mod body: run (changed)", result.stdout)

    def test_unpaired_duplicates_retain_their_occurrence_identity(self) -> None:
        for occurrence in (0, 1):
            with self.subTest(occurrence=occurrence):
                old = ["old first", "old second"]
                new = list(old)
                new[occurrence] = f"new {occurrence}"

                def files(statements: list[str]) -> dict[str, str]:
                    return {
                        "mod/mod.body.md": (
                            "## Rules\n```\n"
                            f"  note    {statements[0]}\n"
                            f"  note    {statements[1]}\n"
                            "```\n"
                        )
                    }

                self.make_current(self.baseline, files(old))
                self.make_current(self.current, files(new))
                result = self.run_command("ref_sites.py", self.baseline, self.current)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertEqual(
                    1,
                    result.stdout.count("## mod body: note (changed)"),
                    result.stdout,
                )


class NamedRootFacadeCase(CommandFixtures):
    def test_reference_include_and_implements_sites_use_facade_name(self) -> None:
        consumer = {
            "consumer/consumer.h.md": """\
                +++
                includes = ["api"]
                +++
                A [api.thing].
                """,
            "consumer/consumer.body.md": """\
                +++
                implements = ["api"]
                +++
                ## Flow
                ```
                  work    uses [api.thing]
                ```
                """,
        }
        self.make_current(
            self.baseline,
            {
                "api.h.md": "## Structure\n```\n  thing    old\n```\n",
                **consumer,
            },
            modules=("consumer",),
        )
        self.make_current(
            self.current,
            {
                "api.h.md": "## Structure\n```\n  thing    new\n```\n",
                **consumer,
            },
            modules=("consumer",),
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## demo.api.thing (changed)", result.stdout)
        self.assertIn("consumer/consumer.h.md:5: A [api.thing].", result.stdout)
        self.assertIn('consumer/consumer.h.md:3: includes = ["api"]', result.stdout)
        self.assertIn('consumer/consumer.body.md:2: implements = ["default", "api"]', result.stdout)
        self.assertIn("## demo.api.thing (relations)", result.stdout)

    def test_internal_named_interface_keeps_module_qualified_spellings(self) -> None:
        consumer = {
            "consumer/consumer.h.md": """\
                +++
                includes = ["part.api"]
                +++
                A [part.api.thing].
                """,
            "consumer/consumer.body.md": """\
                +++
                implements = ["part.api"]
                +++
                Consumer.
                """,
        }
        self.make_current(
            self.baseline,
            {
                "part/api.h.md": "## Structure\n```\n  thing    old\n```\n",
                **consumer,
            },
            modules=("part", "consumer"),
        )
        self.make_current(
            self.current,
            {
                "part/api.h.md": "## Structure\n```\n  thing    new\n```\n",
                **consumer,
            },
            modules=("part", "consumer"),
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("consumer/consumer.h.md:5: A [part.api.thing].", result.stdout)
        self.assertIn('consumer/consumer.h.md:3: includes = ["part.api"]', result.stdout)
        self.assertIn(
            'consumer/consumer.body.md:2: implements = ["default", "part.api"]',
            result.stdout,
        )


class UnitChangeSitesCase(CommandFixtures):
    def test_interface_lead_and_new_item_produce_unit_change_and_reference_sites(self) -> None:
        old_files = {
            "mod/api.h.md": "Old contract.\n",
            "consumer/consumer.h.md": "Uses [mod.api].\n",
        }
        self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
        self.make_current(
            self.current,
            {**old_files, "mod/api.h.md": "New contract.\n## Structure\n```\n  run    implementation\n```\n"},
            modules=("mod", "consumer"),
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod.api (changed: lead, members)", result.stdout)
        self.assertIn("consumer/consumer.h.md:5: Uses [mod.api].", result.stdout)

    def test_existing_item_statement_edit_is_not_a_unit_statement_change(self) -> None:
        old_files = {"mod/api.h.md": "Contract.\n## Structure\n```\n  run    old statement\n```\n"}
        self.make_current(self.baseline, old_files)
        self.make_current(self.current, {"mod/api.h.md": "Contract.\n## Structure\n```\n  run    new statement\n```\n"})
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertIn("## mod.api.run (changed)", result.stdout)
        self.assertNotIn("## mod.api (changed:", result.stdout)

    def test_front_relation_and_module_membership_changes_are_unit_changes(self) -> None:
        old_files = {
            "mod/api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n',
            "mod/other.h.md": '+++\nkind = "provider"\n+++\nOther.\n',
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nimplements = ["mod.api"]\n+++\n## Structure\n```\n  impl [mod.api]:\n    run    mapping\n```\n',
        }
        self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
        current_files = dict(old_files)
        current_files["consumer/consumer.h.md"] = old_files["consumer/consumer.h.md"].replace('"mod.api"', '"mod.other"')
        self.make_current(self.current, current_files, modules=("mod", "consumer", "other"))
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## consumer.default (changed: relations)", result.stdout)
        self.assertIn("## demo (changed: members)", result.stdout)

    def test_existing_item_statement_edit_is_not_a_unit_statement_change(self) -> None:
        old_files = {"mod/api.h.md": "Contract.\n## Structure\n```\n  run    old statement\n```\n"}
        self.make_current(self.baseline, old_files)
        self.make_current(self.current, {"mod/api.h.md": "Contract.\n## Structure\n```\n  run    new statement\n```\n"})
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertIn("## mod.api.run (changed)", result.stdout)
        self.assertNotIn("## mod.api (changed:", result.stdout)
        self.assertNotIn("## mod (changed:", result.stdout)

    def test_body_implements_edit_produces_module_reference_sites(self) -> None:
        old_files = {
            "mod/api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n',
            "mod/other.h.md": '+++\nkind = "provider"\n+++\nOther.\n',
            "mod/mod.body.md": '+++\nimplements = ["api"]\n+++\nBody.\n',
            "consumer/consumer.h.md": "Uses [mod].\n",
        }
        self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
        current_files = dict(old_files)
        current_files["mod/mod.body.md"] = old_files["mod/mod.body.md"].replace('"api"', '"other"')
        self.make_current(self.current, current_files, modules=("mod", "consumer"))
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod (changed: relations)", result.stdout)
        self.assertIn("consumer/consumer.h.md:5: Uses [mod].", result.stdout)

    def test_exposure_edit_produces_module_reference_sites(self) -> None:
        old_files = {
            "mod/mod.h.md": '+++\n[exposes]\napi = "api"\n+++\nModule.\n',
            "mod/api.h.md": "API.\n",
            "mod/other.h.md": "Other.\n",
            "consumer/consumer.h.md": "Uses [mod].\n",
        }
        self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
        current_files = dict(old_files)
        current_files["mod/mod.h.md"] = old_files["mod/mod.h.md"].replace('api = "api"', 'api = "other"')
        self.make_current(self.current, current_files, modules=("mod", "consumer"))
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod (changed: relations)", result.stdout)
        self.assertIn("consumer/consumer.h.md:5: Uses [mod].", result.stdout)

    def test_provided_interface_and_body_additions_produce_module_changes(self) -> None:
        for relative in ("mod/other.h.md", "mod/mod.body.md"):
            with self.subTest(relative=relative):
                old_files = {
                    "mod/api.h.md": "API.\n",
                    "consumer/consumer.h.md": "Uses [mod].\n",
                }
                self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
                current_files = dict(old_files)
                current_files[relative] = "Other.\n" if relative.endswith(".h.md") else '+++\nimplements = ["api"]\n+++\nBody.\n'
                self.make_current(self.current, current_files, modules=("mod", "consumer"))
                result = self.run_command("ref_sites.py", self.baseline, self.current)
                self.assertEqual(0, result.returncode, result.stderr)
                self.assertRegex(result.stdout, r"## mod \(changed: [^)]*members\)")
                self.assertIn("consumer/consumer.h.md:5: Uses [mod].", result.stdout)

    def test_unchanged_tree_produces_no_unit_changes(self) -> None:
        self.make_current(self.baseline)
        self.make_current(self.current)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("", result.stdout)


class PublicPairSitesCase(CommandFixtures):
    def test_public_header_implements_and_impl_sites_are_reported(self) -> None:
        old_files = {
            "mod/api.h.md": '+++\nkind = "provider"\n+++\n## Structure\n```\n  run    old contract\n```\n',
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nimplements = ["mod.api"]\n+++\n## Structure\n```\n  impl [mod.api]:\n    run    mapping\n```\n',
        }
        self.make_current(self.baseline, old_files, modules=("mod", "consumer"))
        new_files = dict(old_files)
        new_files["mod/api.h.md"] = old_files["mod/api.h.md"].replace("old contract", "new contract")
        self.make_current(self.current, new_files, modules=("mod", "consumer"))
        checked = self.run_command("check_package.py", self.current)
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## mod.api.run (relations)", result.stdout)
        self.assertIn('consumer/consumer.h.md:4: implements = ["mod.api"]', result.stdout)
        self.assertIn("consumer/consumer.h.md:8: impl [mod.api]:", result.stdout)


class OverlayDiffCase(CommandFixtures):
    def diff(self, old: Path, new: Path, *flags: str) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            ["git", "diff", "--no-index", *flags, "--", str(old), str(new)],
            cwd=self.temp,
            text=True,
            capture_output=True,
            check=False,
        )
        # Git 2.56 returns raw 3 for diff-plus-whitespace diagnostics and raw 1
        # for some usage errors. Normalize those to the round's stable contract.
        if result.returncode == 3 and result.stdout:
            result.returncode = 1
        elif result.returncode == 1 and result.stderr:
            result.returncode = 2
        return result

    def inventory(self, result: subprocess.CompletedProcess[str], old: Path, new: Path) -> list[str]:
        paths = []
        for line in result.stdout.splitlines():
            path = Path(line)
            if path.is_absolute():
                path = path.relative_to(new if path.is_relative_to(new) else old)
            elif path.parts and path.parts[0] in {old.name, new.name}:
                path = Path(*path.parts[1:])
            paths.append(path.as_posix())
        return sorted(paths)

    def test_identical_trees_are_status_zero_and_empty(self) -> None:
        old = self.temp / "baseline"
        new = self.temp / "current"
        for root in (old, new):
            self.write(root, "a.txt", "same\n")
        result = self.diff(old, new, "--check")
        self.assertEqual(0, result.returncode)
        self.assertEqual("", result.stdout + result.stderr)
        names = self.diff(old, new, "--name-only")
        self.assertEqual(0, names.returncode)
        self.assertEqual([], self.inventory(names, old, new))

    def test_clean_content_change_is_status_one_empty_and_inventory_matches(self) -> None:
        old = self.temp / "baseline"
        new = self.temp / "current"
        self.write(old, "a.txt", "old\n")
        self.write(new, "a.txt", "new\n")
        self.write(new, "b.txt", "added\n")
        result = self.diff(old, new, "--check")
        self.assertEqual(1, result.returncode)
        self.assertEqual("", result.stdout + result.stderr)
        names = self.diff(old, new, "--name-only")
        self.assertEqual(1, names.returncode)
        self.assertEqual("", names.stderr)
        self.write(self.temp, "staged-files.txt", "a.txt\nb.txt\n")
        staged = sorted((self.temp / "staged-files.txt").read_text(encoding="utf-8").splitlines())
        self.assertEqual(staged, self.inventory(names, old, new))

    def test_trailing_whitespace_and_conflict_markers_are_nonempty_defects(self) -> None:
        for name, content, diagnostic in (
            ("whitespace", "new \n", "trailing whitespace"),
            ("conflict", "<<<<<<< old\n", "conflict marker"),
        ):
            with self.subTest(name=name):
                case = self.temp / name
                case.mkdir()
                old = case / "baseline"
                new = case / "current"
                self.write(old, "a.txt", "old\n")
                self.write(new, "a.txt", content)
                result = self.diff(old, new, "--check")
                self.assertEqual(1, result.returncode)
                self.assertNotEqual("", result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stdout + result.stderr)

    def test_invocation_failure_has_status_above_one(self) -> None:
        new = self.temp / "current"
        self.write(new, "a.txt", "content\n")
        result = self.diff(self.temp / "absent", new, "--check")
        self.assertGreater(result.returncode, 1)
        self.assertNotEqual("", result.stdout + result.stderr)


class FormatterCase(CommandFixtures):
    def setUp(self) -> None:
        super().setUp()
        self.make_current(self.current, modules=())

    def test_preserves_compliant_underfilled_statements_and_is_idempotent(self) -> None:
        original = (
            "Lead and [outside.reference] stay here.\n"
            "## Structure\n"
            "```\n"
            "  alpha  one two\n"
            "         three [four.five]\n"
            "  beta   already aligned\n"
            "```\n"
            "After the view.\n"
        )
        self.write(self.current, "mod.h.md", original)
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual("formatted: 0\n", first.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

        second = self.run_command("fmt.py", self.current)
        self.assertEqual(0, second.returncode, second.stdout + second.stderr)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_wraps_overflow_to_one_hundred_and_preserves_maximum_width_lines(self) -> None:
        prefix = "  alpha  "
        original = (
            "## Structure\n```\n"
            + prefix + "x" * 60 + " " + "y" * 60 + "\n"
            + "  beta   " + "z" * (100 - len("  beta   ")) + "\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            + prefix + "x" * 60 + "\n"
            + " " * len(prefix) + "y" * 60 + "\n"
            + "  beta   " + "z" * (100 - len("  beta   ")) + "\n"
            + "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", before.stdout)
        result = self.run_command("fmt.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        self.assertTrue(all(len(line) <= 100 for line in expected.splitlines()))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_preserves_code_spans_repeated_spaces_and_unbreakable_words(self) -> None:
        prefix = "  item  "
        original = (
            "## Structure\n```\n"
            + prefix + "before `code span`  after\n"
            + " " * len(prefix) + "[reference.name]\n"
            + "  long\n    " + "x" * 110 + "\n"
            + "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        result = self.run_command("fmt.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("formatted: 0\n", result.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_code_span_close_requires_an_exact_backtick_run(self) -> None:
        original_prefix = "  item    "
        expected_prefix = "  item  "
        span = "`before `` inside longer code`"
        original = (
            "## Structure\n```\n"
            + original_prefix + "x" * 70 + "\n"
            + " " * len(original_prefix) + span + " tail\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            + expected_prefix + "x" * 70 + "\n"
            + " " * len(expected_prefix) + span + " tail\n"
            + "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:3: statement starts at column 10; expected 8\n"
            "mod.h.md:4: continuation starts at column 10; expected 8\n"
            "problems: 2\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)

    def test_inline_link_destination_remains_atomic(self) -> None:
        original_prefix = "  item    "
        expected_prefix = "  item  "
        link = "[link](<foo) bar>)"
        original = (
            "## Structure\n```\n"
            + original_prefix + "x" * 75 + "\n"
            + " " * len(original_prefix) + link + " tail\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            + expected_prefix + "x" * 75 + "\n"
            + " " * len(expected_prefix) + link + " tail\n"
            + "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:3: statement starts at column 10; expected 8\n"
            "mod.h.md:4: continuation starts at column 10; expected 8\n"
            "problems: 2\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)

    def test_never_splits_a_multiword_reference(self) -> None:
        original_prefix = "  item    "
        expected_prefix = "  item  "
        original = (
            "## Structure\n```\n"
            + original_prefix + "x" * 70 + "\n"
            + " " * len(original_prefix) + "[multiword reference] after\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            + expected_prefix + "x" * 70 + " [multiword reference]\n"
            + " " * len(expected_prefix) + "after\n"
            + "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:3: statement starts at column 10; expected 8\n"
            "mod.h.md:4: continuation starts at column 10; expected 8\n"
            "problems: 2\n",
            before.stdout,
        )
        result = self.run_command("fmt.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_normalizes_fitting_name_alone_statements_inline_and_wraps(self) -> None:
        original = (
            "## Structure\n```\n"
            "  alpha\n"
            "      one two\n"
            "      three\n"
            "  beta\n"
            "      " + "word " * 24 + "end\n"
            "```\n"
        )
        expected = (
            "## Structure\n```\n"
            "  alpha  one two three\n"
            "  beta   " + "word " * 17 + "word\n"
            "         " + "word " * 5 + "word end\n"
            "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:4: statement starts name-alone at column 6; expected inline at line 3 column 9\n"
            "mod.h.md:5: continuation starts at column 6; expected 9\n"
            "mod.h.md:7: statement starts name-alone at column 6; expected inline at line 6 column 9\n"
            "problems: 3\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        actual = (self.current / "mod.h.md").read_text(encoding="utf-8")
        self.assertEqual(expected, actual)
        self.assertTrue(all(len(line) <= 100 for line in actual.splitlines()))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_changes_no_content_outside_the_grammar_defined_views(self) -> None:
        original = (
            "+++\r\nincludes = []\r\n+++\r\n"
            "Lead prose\r\n"
            "## Notes\r\n```\r\n  literal    do not join\r\n               these lines\r\n```\r\n"
            "## Structure\r\n~~~quoll\r\n  item  keep this\r\n~~~\r\n"
            "## Structure\r\n```\r\n  duplicate    not a view\r\n```\r\n"
            "Trailing prose without a final newline"
        )
        self.write(self.current, "mod.h.md", original)
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        non_sources = ("mod.decisions.md", "README.md", ".hidden/mod.h.md", ".hidden.h.md")
        for relative in non_sources:
            self.write(
                self.current,
                relative,
                "## Structure\n```\n  alpha    one two\n           three\n```\n",
            )
        result = self.run_command("fmt.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("formatted: 0", result.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_bytes().decode("utf-8"))
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        for relative in non_sources:
            self.assertEqual(
                "## Structure\n```\n  alpha    one two\n           three\n```\n",
                (self.current / relative).read_text(encoding="utf-8"),
            )

    def test_ignores_view_syntax_inside_an_outer_literal_fence(self) -> None:
        original = (
            "## Notes\n"
            "~~~\n"
            "## Structure\n"
            "```\n"
            "  alpha    one two\n"
            "           three\n"
            "```\n"
            "~~~\n"
            "## Structure\n"
            "```\n"
            "  beta     one two\n"
            "           three\n"
            "```\n"
        )
        expected = original.replace("  beta     one two\n           three", "  beta  one two three")
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:11: statement starts at column 11; expected 8\n"
            "mod.h.md:12: continuation starts at column 11; expected 8\n"
            "problems: 2\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)

    def test_only_plain_atx_named_headings_open_views(self) -> None:
        invalid = (
            "  ## Structure",
            "##  Structure",
            "##\tStructure",
            "## Structure ##",
            "## Structure  ",
            "##",
        )
        for heading in ("## Structure", *invalid):
            with self.subTest(heading=heading):
                original = (
                    heading + "\n"
                    "```\n"
                    "  alpha    one two\n"
                    "           three\n"
                    "```\n"
                )
                expected = (
                    original.replace("  alpha    one two\n           three", "  alpha  one two three")
                    if heading == "## Structure"
                    else original
                )
                self.write(self.current, "mod.h.md", original)
                before = self.run_command("check_blocks.py", self.current)
                expected_before = (
                    "mod.h.md:3: statement starts at column 11; expected 9\n"
                    "mod.h.md:4: continuation starts at column 11; expected 9\n"
                    "problems: 2\n"
                    if heading == "## Structure"
                    else "problems: 0\n"
                )
                self.assertEqual(expected_before, before.stdout)
                first = self.run_command("fmt.py", self.current)
                self.assertEqual(0, first.returncode, first.stdout + first.stderr)
                self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
                checked = self.run_command("check_blocks.py", self.current)
                self.assertEqual("problems: 0\n", checked.stdout)
                second = self.run_command("fmt.py", self.current)
                self.assertEqual("formatted: 0\n", second.stdout)

    def test_only_plain_atx_h1_and_h2_close_views(self) -> None:
        closing = ("# Outside", "## Outside")
        nonclosing = (
            "Outside\n--------",
            "  # Outside",
            "##  Outside",
            "#\tOutside",
            "## Outside ##",
            "## Outside  ",
            "##",
            "### Outside",
        )
        for heading in (*closing, *nonclosing):
            with self.subTest(heading=heading):
                original = (
                    "## Structure\n"
                    + heading
                    + "\n```\n  alpha    one two\n           three\n```\n"
                )
                expected = (
                    original.replace("  alpha    one two\n           three", "  alpha  one two three")
                    if heading in nonclosing
                    else original
                )
                self.write(self.current, "mod.h.md", original)
                before = self.run_command("check_blocks.py", self.current)
                statement_line = 4 + heading.count("\n")
                expected_before = (
                    f"mod.h.md:{statement_line}: statement starts at column 11; expected 9\n"
                    f"mod.h.md:{statement_line + 1}: continuation starts at column 11; expected 9\n"
                    "problems: 2\n"
                    if heading in nonclosing
                    else "problems: 0\n"
                )
                self.assertEqual(expected_before, before.stdout)
                first = self.run_command("fmt.py", self.current)
                self.assertEqual(0, first.returncode, first.stdout + first.stderr)
                self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
                checked = self.run_command("check_blocks.py", self.current)
                self.assertEqual("problems: 0\n", checked.stdout)
                second = self.run_command("fmt.py", self.current)
                self.assertEqual("formatted: 0\n", second.stdout)

    def test_four_space_fence_like_line_does_not_open_or_hide_content(self) -> None:
        original = (
            "## Structure\n"
            "    ```\n"
            "  alpha    one two\n"
            "           three\n"
        )
        self.write(self.current, "mod.h.md", original)
        result = self.run_command("fmt.py", self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("formatted: 0", result.stdout)
        self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_setext_heading_does_not_open_a_view(self) -> None:
        for underline in ("--------", "========"):
            with self.subTest(underline=underline):
                original = (
                    "Structure\n"
                    + underline
                    + "\n```\n  alpha    one two\n           three\n```\n"
                )
                self.write(self.current, "mod.h.md", original)
                result = self.run_command("fmt.py", self.current)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn("formatted: 0", result.stdout)
                self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_rewrapped_view_passes_structural_check_and_is_idempotent(self) -> None:
        original = (
            "A synthetic view with an [outside.reference].\n"
            "## Structure\n"
            "```\n"
            "  alpha    one two\n"
            "           three [four.five]\n"
            "  beta     already aligned\n"
            "```\n"
        )
        expected = (
            "A synthetic view with an [outside.reference].\n"
            "## Structure\n"
            "```\n"
            "  alpha  one two three [four.five]\n"
            "  beta   already aligned\n"
            "```\n"
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:4: statement starts at column 11; expected 9\n"
            "mod.h.md:5: continuation starts at column 11; expected 9\n"
            "mod.h.md:6: statement starts at column 11; expected 9\n"
            "problems: 3\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        formatted = (self.current / "mod.h.md").read_text(encoding="utf-8")
        self.assertEqual(expected, formatted)

        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        self.assertIn("problems: 0", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual(0, second.returncode, second.stdout + second.stderr)
        self.assertIn("formatted: 0", second.stdout)
        self.assertEqual(formatted, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_usage_errors_use_stderr_and_exit_two(self) -> None:
        for arguments in ((), (self.current / "missing",)):
            with self.subTest(arguments=arguments):
                result = self.run_command("fmt.py", *arguments)
                self.assertEqual(2, result.returncode)
                self.assertEqual("", result.stdout)
                self.assertIn("fmt.py", result.stderr)

    def test_previous_and_missing_editions_fail_without_rewriting(self) -> None:
        original = "## Structure\n```\n  alpha    one two\n           three\n```\n"
        for script in ("fmt.py", "check_blocks.py"):
            with self.subTest(script=script, edition="0.6.0"):
                self.make_current(self.current, modules=(), edition="0.6.0")
                self.write(self.current, "mod.h.md", original)
                result = self.run_command(script, self.current)
                self.assertEqual(2, result.returncode, result.stdout + result.stderr)
                self.assertIn("only 0.7.0 is supported", result.stderr)
                self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))
            with self.subTest(script=script, edition="missing"):
                (self.current / "package.quoll.toml").unlink()
                result = self.run_command(script, self.current)
                self.assertEqual(2, result.returncode, result.stdout + result.stderr)
                self.assertIn("readable package manifest", result.stderr)
                self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_public_header_malformed_impl_groups_are_diagnosed(self) -> None:
        cases = (
            ("## Structure\n```\n  impl [one]:\n  impl [two]:\n    run  mapping\n```\n", "two openers of one kind"),
            ("## Structure\n```\n  ensures:\n  impl [one]:\n    run  mapping\n```\n", "an impl line under another opener"),
            ("## Rules\n```\n  impl [one]:\n    run  mapping\n```\n", "a rule whose group has no direction"),
            ("## Structure\n```\n  impl [one]:\n    broken statement\n```\n", "no two spaces after the name"),
        )
        for text, diagnostic in cases:
            with self.subTest(diagnostic=diagnostic):
                self.write(self.current, "mod.h.md", text)
                result = self.run_command("check_blocks.py", self.current)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stdout)
                self.assertIn("problems: 1", result.stdout)

    def test_public_header_impl_groups_format_independently_and_pass_blocks(self) -> None:
        original = (
            "+++\nkind = \"consumer\"\nimplements = [\"one\", \"two\"]\n+++\n"
            "## Structure\n```\n"
            "  local    meaning\n"
            "  impl [one]:\n"
            "    run    first mapping\n"
            "             continued\n"
            "  impl [two]:\n"
            "    run    second mapping\n"
            "             continued\n"
            "```\n"
        )
        expected = (
            original.replace("  local    meaning", "  local  meaning")
            .replace("    run    first mapping\n             continued", "    run  first mapping continued")
            .replace("    run    second mapping\n             continued", "    run  second mapping continued")
        )
        self.write(self.current, "mod.h.md", original)
        before = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:7: statement starts at column 11; expected 9\n"
            "mod.h.md:9: statement starts at column 11; expected 9\n"
            "mod.h.md:10: continuation starts at column 13; expected 9\n"
            "mod.h.md:12: statement starts at column 11; expected 9\n"
            "mod.h.md:13: continuation starts at column 13; expected 9\n"
            "problems: 5\n",
            before.stdout,
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(expected, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", blocks.stdout)

        self.write(self.current, "mod.private.h.md", "## Structure\n```\n  impl [one]:\n    run  invalid\n```\n")
        private = self.run_command("check_blocks.py", self.current)
        self.assertIn("an impl line outside a body or public header", private.stdout)
        self.assertIn("problems: 1", private.stdout)


class AlignmentFormatterCase(CommandFixtures):
    def setUp(self) -> None:
        super().setUp()
        self.make_current(self.current, {"demo.h.md": "Root.\n"}, modules=())

    def assert_layout(self, original: str, expected: str, before: str) -> None:
        self.write(self.current, "demo.h.md", original)
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        self.assertEqual(before, checked.stdout)
        self.assertEqual("", checked.stderr)

        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(
            "demo.h.md\nformatted: 1\n" if original != expected else "formatted: 0\n",
            first.stdout,
        )
        self.assertEqual(expected, self.path.read_bytes().decode("utf-8"))

        aligned = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, aligned.returncode, aligned.stdout + aligned.stderr)
        self.assertEqual("problems: 0\n", aligned.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual(0, second.returncode, second.stdout + second.stderr)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(expected, self.path.read_bytes().decode("utf-8"))

    @property
    def path(self) -> Path:
        return self.current / "demo.h.md"

    def test_mixed_classes_padding_and_source_order(self) -> None:
        original = (
            "## Structure\n```\n"
            "  ninechars    two\n"
            "  foo    one\n"
            "  thirteenchars    three\n"
            "```\n"
        )
        expected = (
            "## Structure\n```\n"
            "  ninechars      two\n"
            "  foo  one\n"
            "  thirteenchars  three\n"
            "```\n"
        )
        before = (
            "demo.h.md:3: statement starts at column 15; expected 17\n"
            "demo.h.md:4: statement starts at column 9; expected 7\n"
            "demo.h.md:5: statement starts at column 19; expected 17\n"
            "problems: 3\n"
        )
        self.assert_layout(original, expected, before)

    def test_spread_six_blank_lines_and_ungrouped_group_scopes(self) -> None:
        original = (
            "## Structure\n```\n"
            "  foo  one\n\n"
            "  ninechars  two\n"
            "  open:\n"
            "    foo  independent\n"
            "```\n"
        )
        expected = original.replace("  foo  one", "  foo        one")
        before = (
            "demo.h.md:3: statement starts at column 7; expected 13\n"
            "problems: 1\n"
        )
        self.assert_layout(original, expected, before)

    def test_adjacent_direction_groups_select_independently(self) -> None:
        original = (
            "## Rules\n```\n"
            "  open:\n"
            "    foo  one\n"
            "    ninechars  two\n"
            "  ensures:\n"
            "    foo  independent\n"
            "```\n"
        )
        expected = original.replace("    foo  one", "    foo        one")
        before = (
            "demo.h.md:4: statement starts at column 9; expected 15\n"
            "problems: 1\n"
        )
        self.assert_layout(original, expected, before)

    def test_sequential_impl_stacks_select_independently(self) -> None:
        original = (
            "## Structure\n```\n"
            "  impl [one]:\n"
            "    foo  one\n"
            "    ninechars  two\n"
            "  impl [two]:\n"
            "  ensures:\n"
            "    foo  independent\n"
            "```\n"
        )
        expected = original.replace("    foo  one", "    foo        one")
        before = (
            "demo.h.md:4: statement starts at column 9; expected 15\n"
            "problems: 1\n"
        )
        self.assert_layout(original, expected, before)

    def test_name_alone_normalizes_inline_when_its_class_fits(self) -> None:
        original = (
            "## Structure\n```\n"
            "  alpha\n"
            "         one two\n"
            "         three\n"
            "```\n"
        )
        expected = "## Structure\n```\n  alpha  one two three\n```\n"
        before = (
            "demo.h.md:4: statement starts name-alone at column 9; expected inline at line 3 column 9\n"
            "problems: 1\n"
        )
        self.assert_layout(original, expected, before)

    def test_empty_trailing_separator_is_name_alone_and_normalizes_inline(self) -> None:
        original = (
            "Root.\n## Structure\n```\n"
            "  alpha  \n"
            "         one two\n"
            "```\n"
        )
        expected = "Root.\n## Structure\n```\n  alpha  one two\n```\n"
        before = (
            "demo.h.md:5: statement starts name-alone at column 9; expected inline at line 4 column 9\n"
            "problems: 1\n"
        )
        self.write(self.current, "demo.h.md", original)
        parsed_before = [
            (item.name, item.statements)
            for item in load_package(self.current).module_map[""].header.items
        ]
        self.assertEqual([("alpha", "one two")], parsed_before)
        self.assert_layout(original, expected, before)
        parsed_after = [
            (item.name, item.statements)
            for item in load_package(self.current).module_map[""].header.items
        ]
        self.assertEqual(parsed_before, parsed_after)

    def test_item_final_label_survives_forced_alignment_and_rewrap(self) -> None:
        original = (
            "Root.\n## Structure\n```\n"
            "  alpha    one two\n"
            "           three #focus\n"
            "  beta   already aligned\n"
            "```\n"
        )
        expected = (
            "Root.\n## Structure\n```\n"
            "  alpha  one two three #focus\n"
            "  beta   already aligned\n"
            "```\n"
        )
        before = (
            "demo.h.md:4: statement starts at column 11; expected 9\n"
            "demo.h.md:5: continuation starts at column 11; expected 9\n"
            "problems: 2\n"
        )

        def associations() -> list[tuple[str, str | None]]:
            items = load_package(self.current).module_map[""].header.items
            return [
                (
                    item.name,
                    match.group(1)
                    if (match := re.search(r"(?:^| )#([^\s]+)$", item.statements))
                    else None,
                )
                for item in items
            ]

        self.write(self.current, "demo.h.md", original)
        self.assertEqual([("alpha", "focus"), ("beta", None)], associations())
        self.assert_layout(original, expected, before)
        self.assertEqual([("alpha", "focus"), ("beta", None)], associations())
        self.assertTrue(expected.splitlines()[3].endswith("three #focus"))

    def test_extreme_name_uses_smallest_fitting_class_and_continuations(self) -> None:
        name = "n" * 26
        chunk = "x" * 90
        original = (
            "## Structure\n```\n"
            "  foo  short\n"
            f"  {name}  {chunk}\n"
            + " " * 30 + "tail\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            "  foo  short\n"
            f"  {name}\n"
            + " " * 7 + chunk + "\n"
            + " " * 7 + "tail\n"
            + "```\n"
        )
        before = (
            f"demo.h.md:4: statement starts inline at column 30; expected name-alone at line 5 column 7\n"
            "demo.h.md:5: continuation starts at column 30; expected 7\n"
            "problems: 2\n"
        )
        self.assert_layout(original, expected, before)

    def test_extreme_name_uses_indent_plus_two_when_no_class_fits(self) -> None:
        name = "n" * 20
        chunk = "x" * 100
        original = (
            "## Structure\n```\n"
            f"  {name}  {chunk}\n"
            + " " * 24 + "tail\n"
            + "```\n"
        )
        expected = (
            "## Structure\n```\n"
            f"  {name}\n"
            + "    " + chunk + "\n"
            + "    tail\n"
            + "```\n"
        )
        before = (
            "demo.h.md:3: statement starts inline at column 24; expected name-alone at line 4 column 4\n"
            "demo.h.md:4: continuation starts at column 24; expected 4\n"
            "problems: 2\n"
        )
        self.assert_layout(original, expected, before)

    def test_alignment_slips_keep_parsed_items_and_format_away_exactly(self) -> None:
        original = (
            "Root.\n## Structure\n```\n"
            "  alpha    one two\n"
            "           three [four.five]\n"
            "  beta   already aligned\n"
            "```\n"
        )
        expected = (
            "Root.\n## Structure\n```\n"
            "  alpha  one two three [four.five]\n"
            "  beta   already aligned\n"
            "```\n"
        )
        before = (
            "demo.h.md:4: statement starts at column 11; expected 9\n"
            "demo.h.md:5: continuation starts at column 11; expected 9\n"
            "problems: 2\n"
        )
        self.write(self.current, "demo.h.md", original)
        parsed_before = [
            (item.name, item.statements, item.direction, item.impl)
            for item in load_package(self.current).module_map[""].header.items
        ]
        self.assertEqual(
            [("alpha", "one two three [four.five]", None, None), ("beta", "already aligned", None, None)],
            parsed_before,
        )
        self.assert_layout(original, expected, before)
        parsed_after = [
            (item.name, item.statements, item.direction, item.impl)
            for item in load_package(self.current).module_map[""].header.items
        ]
        self.assertEqual(parsed_before, parsed_after)

    def test_crlf_and_non_view_text_survive_required_rewrapping(self) -> None:
        original = (
            "Lead and [outside.reference].\r\n"
            "## Notes\r\n```\r\n  literal    untouched\r\n```\r\n"
            "## Structure\r\n```\r\n"
            "  alpha    one two\r\n"
            "           three\r\n"
            "```\r\n"
            "Trailing prose without a final newline"
        )
        expected = (
            "Lead and [outside.reference].\r\n"
            "## Notes\r\n```\r\n  literal    untouched\r\n```\r\n"
            "## Structure\r\n```\r\n"
            "  alpha  one two three\r\n"
            "```\r\n"
            "Trailing prose without a final newline"
        )
        before = (
            "demo.h.md:8: statement starts at column 11; expected 9\n"
            "demo.h.md:9: continuation starts at column 11; expected 9\n"
            "problems: 2\n"
        )
        self.assert_layout(original, expected, before)

    def test_empty_views_blank_lines_and_tab_leading_text_are_preserved(self) -> None:
        original = (
            "## Flow\n```\n\n```\n"
            "## Structure\n```\n"
            "  item  before `code span`  after\n\n"
            "        [reference.name]\n"
            "  \tnot    a construct\n"
            "```\n"
        )
        self.assert_layout(original, original, "problems: 0\n")


if __name__ == "__main__":
    unittest.main()
