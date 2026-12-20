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
SCRIPTS = TEST_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from quollcheck import _opener, _parse_view, _view_blocks, check_workspace, load_package  # noqa: E402
from ref_sites import exposure_changes, item_changes, public_interface_spellings, unit_changes  # noqa: E402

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
        edition: str = "0.8.0",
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
            module_mapping(modules),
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

        root_header = f"{name}.h.md"
        self.write(root, root_header, standalone_header(root_header, "Root.\n") if root_header not in implemented_headers else header_text(root_header, "Root.\n"))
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
        return root

    def make_workspace(
        self,
        root: Path,
        decisions: str,
        *,
        workspace_edition: str = "0.8.0",
        member_edition: str = "0.8.0",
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

        self.write(self.current, "mod/mod.h.md", '+++\nkind = "consumer"\n+++\nA [missing].\n')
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
                      implements [one]:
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

    def test_bare_review_excludes_opener_syntax_and_keeps_ordinary_candidates(self) -> None:
        self.make_current(self.current, modules=())
        openers = """\
            +++
            kind = "provider"
            +++
            Provider.
            ## Structure
            ```
              defines:
                defines    declaration responsibility
                ordinary    self-contained declaration
              implements [default]:
                implements    pair responsibility
            ```
            ## Rules
            ```
              requires:
                requires    consumer obligation
              open:
                open    unsettled rule
            ```
            """
        self.write(self.current, "demo.h.md", openers)
        result = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("errors: 0; reviews: 0\n", result.stdout)

        ordinary = openers.replace("Provider.\n", "Provider names ordinary in prose.\n")
        self.write(self.current, "demo.h.md", ordinary)
        result = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            "demo.h.md:4: review prose.bare-word ordinary: ambiguous bare item name; "
            "write [ordinary] if this use names the item; occurrence count 1\n"
            "errors: 0; reviews: 1\n",
            result.stdout,
        )
        self.assertNotIn("prose.bare-word defines", result.stdout)
        self.assertNotIn("prose.bare-word implements", result.stdout)

        # `ensures` and `impl` are retired notation: an item so named is an
        # ordinary word now.
        former = openers.replace(
            "                ordinary    self-contained declaration\n",
            "                ordinary    self-contained declaration\n                ensures    former core word\n",
        ).replace("Provider.\n", "Provider names ensures and impl in prose.\n")
        self.write(self.current, "demo.h.md", former)
        result = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            "demo.h.md:4: review prose.bare-word ensures: ambiguous bare item name; "
            "write [ensures] if this use names the item; occurrence count 1\n"
            "errors: 0; reviews: 1\n",
            result.stdout,
        )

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
            "# Title\n## Structure\n```\n  defines:\n    item    valid\n```\n"
            "### Three\n#### Four\n##### Five\n###### Six\n"
            "~~~text\nSetext one\n==========\nSetext two\n----------\n"
            + "\n".join(variants)
            + "\n~~~\n"
        )
        self.write(self.current, "mod/mod.h.md", '+++\nkind = "consumer"\n+++\n' + valid)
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

    def test_bare_command_scans_opaque_views_but_not_their_later_literal_blocks(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": """\
                    +++
                    kind = "provider"
                    +++
                    Provider.
                    ## Vendor View
                    ```
                      source locator    definition
                      use               mentions source locator
                    ```
                    ```
                      source locator    later literal must not add an occurrence
                    ```
                    """
            },
        )
        result = self.run_command("check_bare.py", self.current)
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("prose.bare-compound source locator", result.stdout)
        self.assertIn("occurrence count 1", result.stdout)
        self.assertIn("write [source locator]", result.stdout)

    def test_080_bare_command_fails_closed_on_previous_current_and_baseline(self) -> None:
        self.make_current(self.current, edition="0.7.0")
        previous = self.run_command("check_bare.py", self.current, "--review")
        self.assertEqual(1, previous.returncode, previous.stdout + previous.stderr)
        self.assertIn("manifest.edition", previous.stdout)
        self.assertIn("only 0.8.0 is supported", previous.stdout)
        self.make_current(self.current)
        self.make_current(self.baseline, edition="0.7.0")
        baseline = self.run_command("check_bare.py", self.current, "--base", self.baseline)
        self.assertEqual(1, baseline.returncode, baseline.stdout + baseline.stderr)
        self.assertIn("unsupported baseline edition 0.7.0", baseline.stdout)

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
        self.write(root, "workspace.quoll.toml", 'packages = [' + ", ".join(f'"{member}"' for member in members) + ']\nedition = "0.8.0"\ndescription = "Workspace."\n')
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
                      implements [default]:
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
        self.assertIn("mod/mod.body.md:6: implements [default]:", result.stdout)
        self.assertIn(
            "mod/mod.body.md: the body of [mod], implementing its default",
            result.stdout,
        )

    def test_dependent_inventory_uses_opaque_and_literal_view_boundaries(self) -> None:
        for root, statement in ((self.baseline, "old"), (self.current, "new")):
            self.make_current(
                root,
                {
                    "mod/mod.h.md": f'+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n  thing    {statement}\n```\n',
                },
                modules=("mod", "consumer"),
            )
        self.write(
            self.current,
            "consumer/consumer.h.md",
            """\
                +++
                kind = "provider"
                +++
                Consumer.
                ```text
                [mod.thing] leading literal
                ```
                ## Vendor View
                ```
                  opaque    [mod.thing]
                ```
                ```
                  repeated    [mod.thing]
                ```
                ## Structure
                ```
                  standard    [mod.thing]
                ```
                ## Structure
                ```
                  duplicate    [mod.thing]
                ```
                ## No Block
                Prose [mod.thing].
                """,
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(3, result.stdout.count("consumer/consumer.h.md:"), result.stdout)
        self.assertIn("opaque    [mod.thing]", result.stdout)
        self.assertIn("standard    [mod.thing]", result.stdout)
        self.assertIn("Prose [mod.thing]", result.stdout)
        self.assertNotIn("repeated", result.stdout)
        self.assertNotIn("duplicate", result.stdout)
        self.assertNotIn("leading literal", result.stdout)

    def test_body_presence_without_default_relation_is_not_a_default_implementation_site(self) -> None:
        for root, statement in ((self.baseline, "old"), (self.current, "new")):
            self.make_current(
                root,
                {
                    "mod/mod.h.md": f'+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  thing    {statement}\n```\n',
                    "mod/api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n',
                },
            )
            self.write(root, "mod/mod.body.md", '+++\nimplements = ["api"]\n+++\nBody without a default relation.\n')
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("## mod.thing (changed)", result.stdout)
        self.assertNotIn("the body of [mod]", result.stdout)

    def test_alias_qualified_default_body_relation_is_retained(self) -> None:
        for root, statement in ((self.baseline, "old"), (self.current, "new")):
            self.make_current(
                root,
                {
                    "mod/mod.h.md": f'+++\nkind = "consumer"\n+++\nConsumer.\n## Structure\n```\n  thing    {statement}\n```\n',
                },
            )
            self.write(
                root,
                "mod/mod.body.md",
                '+++\nimplements = ["me"]\n[aliases]\nme = "mod.default"\n+++\nAliased owning body.\n',
            )
            checked = self.run_command("check_package.py", root, "--review")
            self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("## mod.thing (changed)", result.stdout)
        self.assertIn(
            "  mod/mod.body.md: the body of [mod], implementing its default\n",
            result.stdout,
        )

    def test_alias_to_another_interface_is_not_a_default_body_site(self) -> None:
        for root, statement in ((self.baseline, "old"), (self.current, "new")):
            self.make_current(
                root,
                {
                    "mod/mod.h.md": f'+++\nkind = "consumer"\nimplements = ["default"]\n+++\nSelf consumer.\n## Structure\n```\n  thing    {statement}\n```\n',
                    "mod/api.h.md": '+++\nkind = "provider"\n+++\nProvider.\n',
                },
            )
            self.write(
                root,
                "mod/mod.body.md",
                '+++\nimplements = ["me"]\n[aliases]\nme = "api"\n+++\nBody for another provider.\n',
            )
            checked = self.run_command("check_package.py", root, "--review")
            self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("## mod.thing (changed)", result.stdout)
        self.assertNotIn("the body of [mod]", result.stdout)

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


class MappedLayoutCommandCase(CommandFixtures):
    def mapped_package(self, root: Path, location: str, statement: str, *, target_map: bool = False) -> None:
        self.make_current(
            root,
            {
                "artifact/artifact.h.md": '+++\nkind = "consumer"\n+++\nContract.\n## Structure\n```\n  thing    contract\n```\n',
                "artifact/artifact.body.md": f'+++\nimplements = ["default"]\n+++\nBody.\n## Structure\n```\n  thing    {statement}\n```\n',
            },
            modules=("artifact",),
        )
        destination = root / location
        destination.parent.mkdir(parents=True, exist_ok=True)
        (root / "artifact").rename(destination)
        self.write(root, "modules.quoll.toml", f'[modules]\nartifact = "{location}"\n')
        manifest = (root / "package.quoll.toml").read_text(encoding="utf-8")
        self.write(
            root,
            "package.quoll.toml",
            manifest + '[realizations]\nrust = { root = "pkg:cargo/demo", members = [{ native = "pkg:cargo/demo", profile = "rust", path = "." }] }\n',
        )
        if target_map:
            self.write(
                root,
                f"{location}/target-map.quoll.toml",
                '[[mappings]]\nid = "body_change"\nsources = ["demo.artifact@body.thing"]\ntargets = ["artifact::thing@body"]\n',
            )

    def test_080_physical_remapping_preserves_item_module_and_public_identity(self) -> None:
        self.mapped_package(self.baseline, "old/artifact", "same")
        self.mapped_package(self.current, "src/config/artifact", "same")
        old = load_package(self.baseline, baseline=True)
        new = load_package(self.current)
        self.assertEqual([], old.findings)
        self.assertEqual([], new.findings)
        self.assertEqual([], item_changes(old, new))
        self.assertEqual([], unit_changes(old, new, []))
        self.assertEqual(public_interface_spellings(old), public_interface_spellings(new))
        self.assertEqual("artifact", new.module_map["artifact"].path)
        self.assertEqual("src/config/artifact", new.module_map["artifact"].location)

    def test_080_ref_sites_reports_mapped_module_local_target_map(self) -> None:
        self.mapped_package(self.baseline, "src/config/artifact", "old", target_map=True)
        self.mapped_package(self.current, "src/config/artifact", "new", target_map=True)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("artifact body: thing (target maps)", result.stdout)
        self.assertIn("src/config/artifact/target-map.quoll.toml: mapping body_change: demo.artifact@body.thing", result.stdout)


    def closure_fixture(
        self,
        root: Path,
        contract: str,
        generated: str,
        *,
        mapping: bool = True,
        relation: bool = False,
        external: bool = False,
    ) -> None:
        dependencies = ("pkg:quoll/example.com/dep@v1.0.0",) if external else ()
        self.make_current(
            root,
            {
                "contract/contract.h.md": f'+++\nkind = "provider"\n+++\n## Structure\n```\n  run    {contract}\n```\n',
                "generated/generated.h.md": '+++\nkind = "consumer"\n' + ("" if relation else '') + '+++\nGenerated.\n',
                "generated/generated.body.md": f'{("+++\nimplements = [\"contract\"]\n+++\n") if relation else ""}## Structure\n```\n  run    {generated} [contract.run]{(" [dep.api.run]" if external else "")}\n```\n',
            },
            modules=("contract", "generated"),
            dependencies=dependencies,
        )
        for logical, location in (("contract", "design/contract"), ("generated", "src/generated")):
            destination = root / location
            destination.parent.mkdir(parents=True, exist_ok=True)
            (root / logical).rename(destination)
        self.write(root, "modules.quoll.toml", '[modules]\ncontract = "design/contract"\ngenerated = "src/generated"\n')
        manifest = (root / "package.quoll.toml").read_text(encoding="utf-8")
        self.write(root, "package.quoll.toml", manifest + '[realizations]\nrust = { root = "pkg:cargo/demo", members = [{ native = "pkg:cargo/demo", profile = "rust", path = "." }] }\n')
        if mapping:
            self.write(root, "src/generated/target-map.quoll.toml", '[[mappings]]\nid = "generated"\nsources = ["demo.generated@body"]\ntargets = ["generated::run@body"]\n')

    def test_structural_locator_dependents_cover_units_items_and_selections(self) -> None:
        self.mapped_package(self.baseline, "src/config/artifact", "old")
        self.mapped_package(self.current, "src/config/artifact", "new")
        for root, statement in ((self.baseline, "old"), (self.current, "new")):
            self.write(
                root,
                "src/config/artifact/contract.private.h.md",
                f'+++\nkind = "consumer"\n+++\nPrivate.\n## Structure\n```\n  hidden    {statement}\n```\n',
            )
        header = self.current / "src/config/artifact/artifact.h.md"
        header.write_text(
            header.read_text(encoding="utf-8")
            .replace("Contract.", "Current contract.")
            .replace("thing    contract", "thing    changed"),
            encoding="utf-8",
        )
        body = self.current / "src/config/artifact/artifact.body.md"
        body.write_text(body.read_text(encoding="utf-8").replace("Body.", "Current body."), encoding="utf-8")
        self.write(
            self.current,
            "inspect.h.md",
            """\
                +++
                kind = "consumer"
                +++
                Structural [demo.artifact], [demo.artifact@interface], [demo.artifact@body],
                [demo.artifact@interface.thing], [demo.artifact@body.thing], and
                [demo.artifact.contract.hidden].
                """,
        )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        for text in (
            "demo.artifact]",
            "demo.artifact@interface]",
            "demo.artifact@body]",
            "demo.artifact@interface.thing]",
            "demo.artifact@body.thing]",
            "demo.artifact.contract.hidden]",
        ):
            with self.subTest(text=text):
                self.assertIn(text, result.stdout)
        self.assertIn("## artifact body: thing (changed)", result.stdout)
        self.assertIn("## artifact.contract.hidden (changed)", result.stdout)

    def test_r2_f1_reference_closure_and_removed_old_mapping(self) -> None:
        removed = self.temp / "removed"
        self.closure_fixture(self.baseline, "old contract", "old implementation")
        self.closure_fixture(self.current, "new contract", "new implementation")
        self.closure_fixture(removed, "new contract", "new implementation", mapping=False)
        self.write(removed, "src/generated/target-map.quoll.toml", "mappings = []\n")
        transitive = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, transitive.returncode, transitive.stderr)
        self.assertIn("## contract.run (target maps)\n  src/generated/target-map.quoll.toml: mapping generated: demo.generated@body\n", transitive.stdout)
        self.assertIn("## generated body: run (target maps)\n  src/generated/target-map.quoll.toml: mapping generated: demo.generated@body\n", transitive.stdout)
        erased = self.run_command("ref_sites.py", self.baseline, removed)
        self.assertEqual(0, erased.returncode, erased.stderr)
        self.assertIn("## generated body: run (target maps)\n  src/generated/target-map.quoll.toml: mapping generated: demo.generated@body [removed old mapping]\n", erased.stdout)

    def test_r2_f1_implements_closure_reaches_target_map(self) -> None:
        self.closure_fixture(self.baseline, "old contract", "same implementation", relation=True)
        self.closure_fixture(self.current, "new contract", "same implementation", relation=True)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## contract.run (target maps)\n  src/generated/target-map.quoll.toml: mapping generated: demo.generated@body\n", result.stdout)

    def test_structural_designation_adds_no_target_map_reference_closure(self) -> None:
        self.closure_fixture(self.baseline, "old contract", "same implementation")
        self.closure_fixture(self.current, "new contract", "same implementation")
        for root in (self.baseline, self.current):
            path = root / "src/generated/generated.body.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "[contract.run]", "[demo.contract@interface.run]"
                ),
                encoding="utf-8",
            )
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("demo.contract@interface.run", result.stdout)
        self.assertNotIn("## contract.run (target maps)", result.stdout)

    def test_r2_f1_unavailable_reference_closure_is_explicit(self) -> None:
        self.closure_fixture(self.baseline, "old contract", "same implementation", external=True)
        self.closure_fixture(self.current, "new contract", "same implementation", external=True)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("## Target-map closure limits\n", result.stdout)
        self.assertIn("unavailable dependency surface omits body site src/generated/generated.body.md:dep.api.run", result.stdout)
        self.assertIn("## contract.run (target maps)\n  src/generated/target-map.quoll.toml: mapping generated: demo.generated@body\n", result.stdout)


    def cross_package_closure_workspace(
        self,
        root: Path,
        intermediate: str,
        terminal: str,
        *,
        unresolved: bool = False,
        unrelated: bool = False,
    ) -> None:
        members = '"demo", "dep", "base"' + (', "other"' if unrelated else "")
        self.write(root, "workspace.quoll.toml", f'packages = [{members}]\nedition = "0.8.0"\ndescription = "Workspace."\n')
        demo = self.make_current(
            root / "demo",
            {
                "generated/generated.h.md": '+++\nkind = "consumer"\n+++\nGenerated.\n',
                "generated/generated.body.md": "Body [dep.api.run].\n",
            },
            modules=("generated",),
            dependencies=("pkg:quoll/example.com/dep@v1.0.0", "pkg:quoll/example.com/base@v1.0.0"),
            name="demo",
        )
        manifest = (demo / "package.quoll.toml").read_text(encoding="utf-8")
        self.write(demo, "package.quoll.toml", manifest + '[realizations]\nrust = { root = "pkg:cargo/demo", members = [{ native = "pkg:cargo/demo", profile = "rust", path = "." }] }\n')
        self.write(demo, "generated/target-map.quoll.toml", '[[mappings]]\nid = "generated"\nsources = ["demo.generated@body"]\ntargets = ["generated::run@body"]\n')
        self.make_current(
            root / "dep",
            {
                "dep.h.md": '+++\nkind = "consumer"\n[exposes]\napi = "api"\n+++\nDep.\n',
                "api.h.md": f'+++\nkind = "provider"\n+++\n## Structure\n```\n  run    {intermediate} [base.api.deep]{" [base.api.absent]" if unresolved else ""}\n```\n',
            },
            modules=(),
            dependencies=("pkg:quoll/example.com/base@v1.0.0",),
            name="dep",
        )
        self.make_current(
            root / "base",
            {
                "base.h.md": '+++\nkind = "consumer"\n[exposes]\napi = "api"\n+++\nBase.\n',
                "api.h.md": f'+++\nkind = "provider"\n+++\n## Structure\n```\n  deep    {terminal}\n```\n',
            },
            modules=(),
            name="base",
        )
        if unrelated:
            self.make_current(
                root / "other",
                {"other.h.md": '+++\nkind = "consumer"\n+++\nUnvisited [base.api.absent].\n'},
                modules=(),
                dependencies=("pkg:quoll/example.com/base@v1.0.0",),
                name="other",
            )

    def test_r3_f1_multihop_cross_package_target_map_closure(self) -> None:
        self.cross_package_closure_workspace(self.baseline, "old intermediate", "old terminal")
        self.cross_package_closure_workspace(self.current, "new intermediate", "new terminal")
        result = self.run_command("ref_sites.py", "--workspace", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        expected_line = "demo/generated/target-map.quoll.toml: mapping generated: demo.generated@body"
        self.assertIn(f"## dep.dep.api.run (target maps)\n  {expected_line}\n", result.stdout)
        self.assertIn(f"## base.base.api.deep (target maps)\n  {expected_line}\n", result.stdout)
        self.assertNotIn("Target-map closure limits", result.stdout)


    def test_r4_f1_traversed_dependency_limits_are_exact_and_scoped(self) -> None:
        self.cross_package_closure_workspace(
            self.baseline,
            "old intermediate",
            "old terminal",
            unresolved=True,
            unrelated=True,
        )
        self.cross_package_closure_workspace(
            self.current,
            "new intermediate",
            "new terminal",
            unresolved=True,
            unrelated=True,
        )
        result = self.run_command("ref_sites.py", "--workspace", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        expected_line = "demo/generated/target-map.quoll.toml: mapping generated: demo.generated@body"
        self.assertIn(f"## dep.dep.api.run (target maps)\n  {expected_line}\n", result.stdout)
        self.assertIn(f"## base.base.api.deep (target maps)\n  {expected_line}\n", result.stdout)
        self.assertIn("## Target-map closure limits\n", result.stdout)
        self.assertIn("current pkg:quoll/example.com/dep: sites with unresolved or invalid references are absent from mechanical evidence", result.stdout)
        self.assertIn("old pkg:quoll/example.com/dep: sites with unresolved or invalid references are absent from mechanical evidence", result.stdout)
        self.assertNotIn("current pkg:quoll/example.com/demo:", result.stdout)
        self.assertNotIn("old pkg:quoll/example.com/demo:", result.stdout)
        self.assertNotIn("current pkg:quoll/example.com/other:", result.stdout)
        self.assertNotIn("old pkg:quoll/example.com/other:", result.stdout)


    def same_leaf_limit_workspace(self, root: Path, one_text: str, two_text: str) -> None:
        one_id = "pkg:quoll/one.example/dep"
        two_id = "pkg:quoll/two.example/dep"
        self.write(root, "workspace.quoll.toml", 'packages = ["demo", "one", "two", "other"]\nedition = "0.8.0"\ndescription = "Same-leaf workspace."\n')
        demo = root / "demo"
        self.write(demo, "package.quoll.toml", f'id = "pkg:quoll/example.com/demo"\nedition = "0.8.0"\ndescription = "Demo."\ndependencies = ["{one_id}@v1.0.0", "{two_id}@v1.0.0"]\n[realizations]\nrust = {{ root = "pkg:cargo/demo", members = [{{ native = "pkg:cargo/demo", profile = "rust", path = "." }}] }}\n')
        self.write(demo, "modules.quoll.toml", '[modules]\ngenerated = "generated"\n')
        self.write(demo, "package.lock.quoll.toml", "dependencies = []\n")
        self.write(demo, "demo.h.md", '+++\nkind = "consumer"\n+++\nDemo.\n')
        self.write(demo, "generated/generated.h.md", '+++\nkind = "consumer"\n+++\nGenerated.\n')
        self.write(demo, "generated/generated.body.md", f'+++\n[aliases]\nleft = "{one_id}@v1.0.0"\nright = "{two_id}@v1.0.0"\n+++\nBody [left.api.run] and [right.api.run].\n')
        self.write(demo, "generated/target-map.quoll.toml", '[[mappings]]\nid = "generated"\nsources = ["demo.generated@body"]\ntargets = ["generated::run@body"]\n')
        for directory, identity, text in (("one", one_id, one_text), ("two", two_id, two_text)):
            package = root / directory
            self.write(package, "package.quoll.toml", f'id = "{identity}"\nedition = "0.8.0"\ndescription = "Dependency."\ndependencies = []\n')
            self.write(package, "package.lock.quoll.toml", "dependencies = []\n")
            self.write(package, "dep.h.md", '+++\nkind = "consumer"\n[exposes]\napi = "api"\n+++\nDep.\n')
            self.write(package, "api.h.md", f'+++\nkind = "provider"\n+++\n## Structure\n```\n  run    {text} [missing]\n```\n')
        other = root / "other"
        self.write(other, "package.quoll.toml", 'id = "pkg:quoll/example.com/other"\nedition = "0.8.0"\ndescription = "Other."\ndependencies = []\n')
        self.write(other, "package.lock.quoll.toml", "dependencies = []\n")
        self.write(other, "other.h.md", '+++\nkind = "consumer"\n+++\nUnvisited [missing].\n')

    def test_r5_f1_same_leaf_limits_retain_four_full_owner_records(self) -> None:
        self.same_leaf_limit_workspace(self.baseline, "old one", "old two")
        self.same_leaf_limit_workspace(self.current, "new one", "new two")
        result = self.run_command("ref_sites.py", "--workspace", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stderr)
        limit = "sites with unresolved or invalid references are absent from mechanical evidence"
        expected = [
            f"{role} {identity}: {limit}"
            for role in ("current", "old")
            for identity in ("pkg:quoll/one.example/dep", "pkg:quoll/two.example/dep")
        ]
        for record in expected:
            self.assertIn(record, result.stdout)
        self.assertNotIn("current dep:", result.stdout)
        self.assertNotIn("old dep:", result.stdout)
        self.assertNotIn("pkg:quoll/example.com/other:", result.stdout)
        self.assertIn("demo/generated/target-map.quoll.toml: mapping generated: demo.generated@body", result.stdout)


class WorkspaceDuplicateIdentityCase(CommandFixtures):
    LANGUAGE = "pkg:quoll/example.com/language"

    def duplicate_workspace(self, root: Path, order: tuple[str, str]) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = ["' + order[0] + '", "' + order[1] + '", "consumer"]\nedition = "0.8.0"\ndescription = "Workspace."\n')
        self.write(root, "workspace.decisions.md", "**WS-1. Shared version**\n*Because* Coordinated.\n")
        for name, item in (("one", "other"), ("two", "thing")):
            self.make_current(root / name, {
                "language.h.md": '+++\n[exposes]\ndefault = "default"\n+++\n## Structure\n```\n  ' + item + '    public\n```\n',
            }, modules=(), name="language")
        self.make_current(root / "consumer", {
            "mod/mod.h.md": "A [language.default.thing].\n",
        }, dependencies=(self.LANGUAGE + "@v1.0.0",), name="consumer")

    def clean_workspace(self, root: Path) -> None:
        self.write(root, "workspace.quoll.toml", 'packages = ["language", "consumer"]\nedition = "0.8.0"\ndescription = "Workspace."\n')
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
            self.write(root, "workspace.quoll.toml", 'packages = ["language", "canonical", "std"]\nedition = "0.8.0"\ndescription = "Workspace."\n')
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
                                        implements = ["language.public"]
                    +++
                    A [language.public.thing].
                    ## Structure
                    ```
                      implements [language.public]:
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
            self.write(root / "language", "api.h.md", f'+++\nkind = "provider"\n{includes}\n+++\n## Structure\n```\n  defines:\n    thing    direct\n```\n')
            self.write(root / "language", "base.h.md", '+++\nkind = "provider"\nincludes = ["deep"]\n+++\n## Structure\n```\n  defines:\n    inherited    base\n```\n' if extended else '+++\nkind = "provider"\n+++\n## Structure\n```\n  defines:\n    inherited    base\n```\n')
            self.retarget_exposure_dependents(root, "public", "inherited")
            if extended:
                self.write(root / "language", "branch.h.md", '+++\nkind = "provider"\nincludes = ["deep"]\n+++\n## Structure\n```\n  defines:\n    branched    branch\n```\n')
                self.write(root / "language", "deep.h.md", '+++\nkind = "provider"\nincludes = ["api"]\n+++\n## Structure\n```\n  defines:\n    deep    transitive\n```\n')
                self.write(root / "canonical", "canonical.h.md", '''\
                    +++
                    kind = "consumer"
                                        implements = ["language.public"]
                    +++
                    Direct [language.public.thing].
                    Inherited [language.public.inherited].
                    Transitive [language.public.deep].
                    ## Structure
                    ```
                      implements [language.public]:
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
                        implements = ["language.{alias}"]
            +++
            A [language.{alias}.{item}].
            ## Structure
            ```
              implements [language.{alias}]:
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
            self.write(root, "workspace.quoll.toml", 'packages = ["language", "canonical", "std"]\nedition = "0.8.0"\ndescription = "Workspace."\n')
            self.write(root, "workspace.decisions.md", f"**WS-1. Public dependent**\n*Because* [language.public.{item}] is public.\n")
            self.make_current(root / "language", {
                "language.h.md": '+++\n[exposes]\npublic = "api"\n+++\nLanguage.\n',
                "api.h.md": f'+++\nkind = "provider"\n+++\n## Structure\n```\n  {item}    contract\n```\n',
            }, modules=(), name="language")
            self.make_current(root / "canonical", {
                "canonical.h.md": f'''\
                    +++
                    kind = "consumer"
                                        implements = ["language.public"]
                    +++
                    A [language.public.{item}].
                    ## Structure
                    ```
                      implements [language.public]:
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
                        implements = ["language.public"]
            +++
            A [language.public.old].
            ## Structure
            ```
              implements [language.public]:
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
        self.assertIn("implements [language.public]:", sites.stdout)

        self.write(new / "canonical", "canonical.h.md", '''\
            +++
            kind = "consumer"
                        implements = ["language.public"]
            +++
            A [language.public.new].
            ## Structure
            ```
              implements [language.public]:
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
        self.assertIn("implements [language.public]:", sites.stdout)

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
        self.write(new, "workspace.quoll.toml", 'packages = ["canonical", "std"]\nedition = "0.8.0"\ndescription = "Workspace."\n')
        (new / "language").rename(new.parent / "hidden-language")
        result = self.run_command("ref_sites.py", "--workspace", old, new)
        self.assertEqual(2, result.returncode)
        self.assertIn("missing declared dependency surface", result.stderr)


class ResponsibilitySitesCase(CommandFixtures):
    def test_direction_only_change_reports_item_and_dependent_reference(self) -> None:
        for root, block in (
            (self.baseline, "  defines:\n    thing    unchanged statement\n"),
            (self.current, "  thing    unchanged statement\n"),
        ):
            self.make_current(
                root,
                {
                    "demo.h.md": '+++\nkind = "consumer"\n+++\nUse [mod.api.thing].\n',
                    "mod/api.h.md": (
                        '+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n'
                        f'{block}```\n'
                    ),
                },
            )
            checked = self.run_command("check_package.py", root)
            self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        old = load_package(self.baseline)
        new = load_package(self.current)
        changes = item_changes(old, new)
        self.assertEqual(1, len(changes))
        self.assertEqual(("api", "thing", "changed"), (changes[0].stem, changes[0].item, changes[0].how))
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("## mod.api.thing (changed)", result.stdout)
        self.assertIn("demo.h.md:", result.stdout)
        self.assertIn("Use [mod.api.thing].", result.stdout)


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
                  implements [default]:
                    run    {default}
                  implements [api]:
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
            .replace("implements [default]:", "implements [mod.default]:")
            .replace("implements [api]:", "implements [mod.api]:")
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
                  implements [{relation}]:
                    run    same statements
                ```
                """
            other_header = "mod/api.h.md" if relation == "default" else "mod/mod.h.md"
            files[other_header] = files[other_header].replace(
                "  run    requirement",
                "  open:\n    run    requirement",
            )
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
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nimplements = ["mod.api"]\n+++\n## Structure\n```\n  implements [mod.api]:\n    run    mapping\n```\n',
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
            "consumer/consumer.h.md": '+++\nkind = "consumer"\nimplements = ["mod.api"]\n+++\n## Structure\n```\n  implements [mod.api]:\n    run    mapping\n```\n',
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
        self.assertIn("consumer/consumer.h.md:8: implements [mod.api]:", result.stdout)
    def test_alias_qualified_public_pair_relation_is_reported(self) -> None:
        old_files = {
            "api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n## Structure\n```\n  run    old contract\n```\n',
            "consumer.h.md": '+++\nkind = "consumer"\nimplements = ["me"]\n[aliases]\nme = "api"\n+++\nConsumer.\n## Structure\n```\n  implements [me]:\n    run    mapping\n```\n',
        }
        new_files = dict(old_files)
        new_files["api.h.md"] = old_files["api.h.md"].replace("old contract", "new contract")
        self.make_current(self.baseline, old_files, modules=())
        self.make_current(self.current, new_files, modules=())
        checked = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            "## demo.api.run (changed)\n"
            "## demo.api.run (relations)\n"
            "  consumer.h.md:4: implements = [\"me\"]\n"
            "  consumer.h.md:11: implements [me]:\n",
            result.stdout,
        )
    def test_distinct_provider_pair_openers_are_associated_by_opener_line(self) -> None:
        old_files = {
            "demo.h.md": '+++\nkind = "provider"\n+++\nRoot.\n',
            "api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n## Structure\n```\n  run    old contract\n```\n',
            "other.h.md": '+++\nkind = "provider"\n+++\nOther.\n## Structure\n```\n  run    unchanged\n```\n',
        }
        new_files = dict(old_files)
        new_files["api.h.md"] = old_files["api.h.md"].replace("old contract", "new contract")
        self.make_current(self.baseline, old_files, modules=())
        self.make_current(self.current, new_files, modules=())
        consumer = (
            '+++\nkind = "consumer"\nimplements = ["api", "other"]\n+++\nConsumer.\n'
            "## Structure\n```\n"
            "  implements [api]:\n    run    api pair\n"
            "  implements [other]:\n    run    other pair\n```\n"
        )
        for root in (self.baseline, self.current):
            self.write(root, "consumer.h.md", consumer)
        checked = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(0, checked.returncode, checked.stdout + checked.stderr)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            "## demo.api.run (changed)\n"
            "## demo.api.run (relations)\n"
            "  consumer.h.md:3: implements = [\"api\", \"other\"]\n"
            "  consumer.h.md:8: implements [api]:\n",
            result.stdout,
        )
        self.assertNotIn("implements [other]:", result.stdout)
    def test_unresolved_literal_pair_fallback_remains_opener_specific(self) -> None:
        old_files = {
            "demo.h.md": '+++\nkind = "provider"\n+++\nRoot.\n',
            "api.h.md": '+++\nkind = "provider"\n+++\nAPI.\n## Structure\n```\n  run    old contract\n```\n',
        }
        new_files = dict(old_files)
        new_files["api.h.md"] = old_files["api.h.md"].replace("old contract", "new contract")
        self.make_current(self.baseline, old_files, modules=())
        self.make_current(self.current, new_files, modules=())
        consumer = (
            '+++\nkind = "consumer"\nimplements = ["api"]\n[aliases]\napi = "missing"\n+++\nConsumer.\n'
            "## Structure\n```\n  implements [api]:\n    run    unresolved semantic but literal fallback\n```\n"
        )
        for root in (self.baseline, self.current):
            self.write(root, "consumer.h.md", consumer)
        checked = self.run_command("check_package.py", self.current, "--review")
        self.assertEqual(1, checked.returncode, checked.stdout + checked.stderr)
        for rule in ("semantic.alias-target", "semantic.alias-unique", "semantic.implementable", "semantic.relations"):
            self.assertIn(rule, checked.stdout)
        result = self.run_command("ref_sites.py", self.baseline, self.current)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            "## demo.api.run (changed)\n"
            "## demo.api.run (relations)\n"
            "  consumer.h.md:3: implements = [\"api\"]\n"
            "  consumer.h.md:10: implements [api]:\n",
            result.stdout,
        )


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
            "# Notes\r\n```\r\n  literal    do not join\r\n               these lines\r\n```\r\n"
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
            "# Notes\n"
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
                view_opens = heading in nonclosing or heading == "## Outside"
                expected = (
                    original.replace("  alpha    one two\n           three", "  alpha  one two three")
                    if view_opens
                    else original
                )
                self.write(self.current, "mod.h.md", original)
                before = self.run_command("check_blocks.py", self.current)
                statement_line = 4 + heading.count("\n")
                expected_before = (
                    f"mod.h.md:{statement_line}: statement starts at column 11; expected 9\n"
                    f"mod.h.md:{statement_line + 1}: continuation starts at column 11; expected 9\n"
                    "problems: 2\n"
                    if view_opens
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

    def test_opaque_view_formats_first_block_only_and_is_idempotent(self) -> None:
        long = "x" * 60 + " " + "y" * 60
        original = (
            '+++\nkind = "provider"\n+++\nProvider.\n'
            "## Vendor View\n```\n  alpha    one two\n           three #focus\n"
            + f"  beta  {long}\n```\n"
            "```\n  repeated    left unchanged\n```\n"
            "## Prose Only\n  prose    no fence and no view\n"
        )
        expected = original.replace(
            "  alpha    one two\n           three #focus",
            "  alpha  one two three #focus",
        ).replace(
            f"  beta  {long}",
            "  beta   " + "x" * 60 + "\n" + " " * 9 + "y" * 60,
        )
        self.write(self.current, "custom.h.md", original)
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual("custom.h.md\nformatted: 1\n", first.stdout)
        self.assertEqual(expected, (self.current / "custom.h.md").read_text(encoding="utf-8"))
        self.assertTrue(all(len(line) <= 100 for line in expected.splitlines()))
        checked = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", checked.stdout)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(expected, (self.current / "custom.h.md").read_text(encoding="utf-8"))
        source = next(source for source in load_package(self.current).files if source.path == "custom.h.md")
        self.assertEqual(
            [("alpha", "one two three #focus", None), ("beta", long, None)],
            [(item.name, item.statements, item.direction) for item in source.items],
        )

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
                self.assertIn("only 0.8.0 is supported", result.stderr)
                self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))
            with self.subTest(script=script, edition="missing"):
                (self.current / "package.quoll.toml").unlink()
                result = self.run_command(script, self.current)
                self.assertEqual(2, result.returncode, result.stdout + result.stderr)
                self.assertIn("readable package manifest", result.stderr)
                self.assertEqual(original, (self.current / "mod.h.md").read_text(encoding="utf-8"))

    def test_080_native_forms_format_idempotently_and_pass_blocks(self) -> None:
        self.make_current(
            self.current,
            {
                "mod/mod.h.md": """\
+++
kind = "consumer"
+++
## Structure
```
  local       ordinary target
  envelope    [local] with [n:artifact::Envelope] and [n(rust):artifact::Envelope@interface] plus enough ordinary words to exercise wrapping without changing either native occurrence #n=artifact::Envelope #n(rust)=artifact::Envelope@interface
```
""",
            },
        )
        manifest = (self.current / "package.quoll.toml").read_text(encoding="utf-8")
        self.write(
            self.current,
            "package.quoll.toml",
            manifest + '[realizations]\nrust = { root = "pkg:cargo/demo", members = [{ native = "pkg:cargo/demo", profile = "rust", path = "." }] }\n',
        )
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stderr)
        formatted = (self.current / "mod/mod.h.md").read_bytes()
        second = self.run_command("fmt.py", self.current)
        self.assertEqual(0, second.returncode, second.stderr)
        self.assertEqual(formatted, (self.current / "mod/mod.h.md").read_bytes())
        text = formatted.decode("utf-8")
        self.assertIn("[local]", text)
        self.assertIn("[n:artifact::Envelope]", text)
        self.assertIn("[n(rust):artifact::Envelope@interface]", text)
        self.assertIn("#n=artifact::Envelope", text)
        self.assertIn("#n(rust)=artifact::Envelope@interface", text)
        self.assertTrue(all(len(line) <= 100 for line in text.splitlines()))
        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, blocks.returncode, blocks.stderr)
        self.assertIn("problems: 0", blocks.stdout)
        semantic = self.run_command("check_package.py", self.current)
        self.assertEqual(0, semantic.returncode, semantic.stdout + semantic.stderr)
        self.assertIn("errors: 0; reviews: 0", semantic.stdout)

    def test_responsibility_openers_format_idempotently_and_pass_blocks(self) -> None:
        original = textwrap.dedent("""\
            +++
            kind = "provider"
            +++
            Provider.
            ## Structure
            ```
              defines:
                alpha    self-contained declaration
              beta      realization-required declaration
              open:
                pending    unresolved declaration
            ```
            ## Flow
            ```
              gamma    implementation-guaranteed action
              open:
                epsilon    unsettled action
            ```
            ## Rules
            ```
              requires:
                caller    consumer obligation
              guarantee    implementation guarantee
              open:
                question    unsettled rule
            ```
            """
        )
        self.write(self.current, "mod.h.md", original)
        first = self.run_command("fmt.py", self.current)
        self.assertEqual("mod.h.md\nformatted: 1\n", first.stdout)
        formatted = (self.current / "mod.h.md").read_text(encoding="utf-8")
        self.assertIn("  beta  realization-required declaration\n", formatted)
        self.assertNotIn("  beta      ", formatted)
        second = self.run_command("fmt.py", self.current)
        self.assertEqual("formatted: 0\n", second.stdout)
        self.assertEqual(formatted, (self.current / "mod.h.md").read_text(encoding="utf-8"))
        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual("problems: 0\n", blocks.stdout)
        semantic = self.run_command("check_package.py", self.current)
        self.assertEqual(0, semantic.returncode, semantic.stdout + semantic.stderr)
        header = next(source for source in load_package(self.current).files if source.path == "mod.h.md")
        self.assertEqual(
            ["defines", None, "open", None, "open", "requires", None, "open"],
            [item.direction for item in header.items],
        )

    def test_public_header_malformed_impl_groups_are_diagnosed(self) -> None:
        cases = (
            ("## Structure\n```\n  defines:\n  open:\n    run  conflicting accounts\n```\n", "two openers over a group", 1),
            ("## Structure\n```\n  implements [one]:\n  implements [two]:\n    run  mapping\n```\n", "two openers over a group", 1),
            ("## Structure\n```\n  open:\n  implements [one]:\n    run  mapping\n```\n", "two openers over a group", 1),
            ("## Rules\n```\n  implements [one]:\n  requires:\n    run  mapping\n```\n", "two openers over a group", 1),
            ("## Structure\n```\n  implements [one]:\n    broken statement\n```\n", "no two spaces after the name", 1),
            ("## Rules\n```\n  plain  an unmarked rule is the default\n```\n", "", 0),
            ("## Rules\n```\n  ensures:\n    run  retired marker\n```\n", "a retired opener: ensures:", 1),
            ("## Structure\n```\n  impl [one]:\n    run  retired pair\n```\n", "a retired opener: impl [one]:", 1),
            ("## Rules\n```\n  impl [one]:\n  ensures:\n    run  retired stack\n```\n", "a retired opener: ensures:", 2),
        )
        for text, diagnostic, problems in cases:
            with self.subTest(diagnostic=diagnostic, text=text):
                self.write(self.current, "mod.h.md", text)
                result = self.run_command("check_blocks.py", self.current)
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stdout)
                self.assertIn(f"problems: {problems}", result.stdout)
                if diagnostic != "two openers over a group":
                    self.assertNotIn("two openers over a group", result.stdout)
        self.write(self.current, "mod.h.md", "## Rules\n```\n  impl [one]:\n  ensures:\n    run  retired stack\n```\n")
        stacked = self.run_command("check_blocks.py", self.current)
        self.assertEqual(
            "mod.h.md:3: a retired opener: impl [one]:\n"
            "mod.h.md:4: a retired opener: ensures:\n"
            "problems: 2\n",
            stacked.stdout,
        )

    def test_public_header_impl_groups_format_independently_and_pass_blocks(self) -> None:
        original = (
            "+++\nkind = \"consumer\"\nimplements = [\"one\", \"two\"]\n+++\n"
            "## Structure\n```\n"
            "  local    meaning\n"
            "  implements [one]:\n"
            "    run    first mapping\n"
            "             continued\n"
            "  implements [two]:\n"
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

        self.write(self.current, "mod.private.h.md", "## Structure\n```\n  implements [one]:\n    run  invalid\n```\n")
        private = self.run_command("check_blocks.py", self.current)
        self.assertIn("a pair opener outside a body or public header", private.stdout)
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
            "  requires:\n"
            "    foo  independent\n"
            "```\n"
        )
        expected = original.replace("    foo  one", "    foo        one")
        before = (
            "demo.h.md:4: statement starts at column 9; expected 15\n"
            "problems: 1\n"
        )
        self.assert_layout(original, expected, before)

    def test_sequential_pair_groups_select_independently(self) -> None:
        original = (
            "## Structure\n```\n"
            "  implements [one]:\n"
            "    foo  one\n"
            "    ninechars  two\n"
            "  implements [two]:\n"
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
            "# Notes\r\n```\r\n  literal    untouched\r\n```\r\n"
            "## Structure\r\n```\r\n"
            "  alpha    one two\r\n"
            "           three\r\n"
            "```\r\n"
            "Trailing prose without a final newline"
        )
        expected = (
            "Lead and [outside.reference].\r\n"
            "# Notes\r\n```\r\n  literal    untouched\r\n```\r\n"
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


class NotationCommandCase(CommandFixtures):
    def test_a_self_interface_declared_by_implements_makes_its_defines_a_retired_opener(self) -> None:
        self.make_current(self.current, modules=("mod",))
        header = (
            "+++\nkind = \"consumer\"\nimplements = [\"default\"]\n+++\nSelf.\n"
            "## Structure\n```\n  defines:\n"
            "    alpha  first declaration\n    beta   second declaration\n    gamma  third declaration\n```\n"
        )
        long_statement = "a statement long enough that the formatter would wrap it onto a second line, " * 2
        private = (
            "+++\nkind = \"consumer\"\nimplements = [\"secret\"]\n+++\nPrivate.\n"
            "## Structure\n```\n  defines:\n    hidden  " + long_statement + "\n```\n"
        )
        self.write(self.current, "mod/mod.h.md", header)
        self.write(self.current, "mod/secret.private.h.md", private)

        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, blocks.returncode, blocks.stdout + blocks.stderr)
        self.assertEqual(
            "mod/mod.h.md:8: a retired opener: defines:\n"
            "mod/secret.private.h.md:8: a retired opener: defines:\n"
            "problems: 2\n",
            blocks.stdout,
        )
        formatted = self.run_command("fmt.py", self.current)
        self.assertEqual(0, formatted.returncode, formatted.stdout + formatted.stderr)
        self.assertEqual(
            "mod/mod.h.md: retired notation; left unchanged (1 retired opener line)\n"
            "mod/secret.private.h.md: retired notation; left unchanged (1 retired opener line)\n"
            "formatted: 0\n"
            "retired notation left unchanged: 2\n",
            formatted.stdout,
        )
        self.assertEqual(header, (self.current / "mod/mod.h.md").read_text(encoding="utf-8"))
        self.assertEqual(private, (self.current / "mod/secret.private.h.md").read_text(encoding="utf-8"))

        checked = self.run_command("check_package.py", self.current)
        self.assertEqual(1, checked.returncode, checked.stdout + checked.stderr)
        detail = (
            "error notation.retired-opener defines: line 8: retired opener in a self interface "
            "or a body; remove the line and leave its items unmarked"
        )
        self.assertEqual(
            f"mod/mod.h.md:8: {detail}\n"
            f"mod/secret.private.h.md:8: {detail}\n"
            "errors: 2; reviews: 0\n",
            checked.stdout,
        )

    def test_defines_outside_structure_in_a_self_interface_is_one_retired_opener(self) -> None:
        self.make_current(self.current, modules=("mod",))
        block = "## Flow\n```\n  defines:\n    alpha  first action\n    beta   second action\n    gamma  third action\n```\n"
        opener = (
            "mod/mod.h.md:8: error notation.retired-opener defines: line 8: retired opener in a self "
            "interface or a body; remove the line and leave its items unmarked\n"
        )
        spellings = {
            "implements": (
                "+++\nkind = \"consumer\"\nimplements = [\"default\"]\n+++\nSelf.\n",
                opener + "errors: 1; reviews: 0\n",
                "mod/mod.h.md: retired notation; left unchanged (1 retired opener line)\n",
            ),
            "retired key": (
                "+++\nkind = \"consumer\"\nimplementation = \"self\"\n+++\nSelf.\n",
                "mod/mod.h.md:3: error notation.retired-key implementation: retired front-matter key; "
                "a header or private header declares self implementation by naming its own interface "
                "in implements\n" + opener + "errors: 2; reviews: 0\n",
                "mod/mod.h.md: retired notation; left unchanged (1 retired opener line; retired key implementation)\n",
            ),
        }
        for spelling, (front, checked, formatted_line) in spellings.items():
            with self.subTest(self_implementation=spelling):
                header = front + block
                self.write(self.current, "mod/mod.h.md", header)

                checked_run = self.run_command("check_package.py", self.current)
                self.assertEqual(1, checked_run.returncode, checked_run.stdout + checked_run.stderr)
                self.assertEqual(checked, checked_run.stdout)

                blocks = self.run_command("check_blocks.py", self.current)
                self.assertEqual(0, blocks.returncode, blocks.stdout + blocks.stderr)
                self.assertEqual("mod/mod.h.md:8: a retired opener: defines:\nproblems: 1\n", blocks.stdout)

                formatted = self.run_command("fmt.py", self.current)
                self.assertEqual(0, formatted.returncode, formatted.stdout + formatted.stderr)
                self.assertEqual(
                    formatted_line + "formatted: 0\nretired notation left unchanged: 1\n",
                    formatted.stdout,
                )
                self.assertEqual(header, (self.current / "mod/mod.h.md").read_text(encoding="utf-8"))

    def test_a_retired_pair_opener_stacked_with_a_marker_is_only_a_retired_opener(self) -> None:
        self.make_current(self.current, modules=("mod",))
        self.write(
            self.current,
            "mod/mod.h.md",
            '+++\nkind = "consumer"\n+++\nConsumer.\n'
            "## Structure\n```\n  open:\n    thing  contract\n```\n"
            "## Flow\n```\n  open:\n    run  action\n```\n"
            "## Rules\n```\n  open:\n    caller  consumer obligation\n```\n",
        )
        self.write(
            self.current,
            "mod/mod.body.md",
            '+++\nimplements = ["default"]\n+++\nBody.\n'
            "## Structure\n```\n  impl [default]:\n    thing  pair evidence\n```\n"
            "## Rules\n```\n  impl [default]:\n  requires:\n    caller  pair evidence\n```\n"
            "## Flow\n```\n  open:\n  impl [default]:\n    run  pair evidence\n```\n",
        )
        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, blocks.returncode, blocks.stdout + blocks.stderr)
        self.assertEqual(
            "mod/mod.body.md:7: a retired opener: impl [default]:\n"
            "mod/mod.body.md:12: a retired opener: impl [default]:\n"
            "mod/mod.body.md:19: a retired opener: impl [default]:\n"
            "problems: 3\n",
            blocks.stdout,
        )
        checked = self.run_command("check_package.py", self.current)
        self.assertEqual(1, checked.returncode, checked.stdout + checked.stderr)
        pair = "error notation.retired-opener impl [default]: line {line}: retired pair opener; a pair group opens with `implements [interface]:`"
        # The checker prints its findings in its own sort order, by detail text.
        self.assertEqual(
            f"mod/mod.body.md:12: {pair.format(line=12)}\n"
            f"mod/mod.body.md:19: {pair.format(line=19)}\n"
            f"mod/mod.body.md:7: {pair.format(line=7)}\n"
            "errors: 3; reviews: 0\n",
            checked.stdout,
        )

    def test_each_retired_opener_line_is_one_block_problem(self) -> None:
        self.make_current(self.current, modules=())
        retired = (
            "+++\nkind = \"consumer\"\nimplementation = \"self\"\nimplements = [\"one\"]\n+++\nRetired.\n"
            "## Structure\n```\n  defines:\n    declared  self-contained declaration\n"
            "  impl [one]:\n    run  pair evidence\n```\n"
            "## Rules\n```\n  ensures:\n    first  implementation guarantee\n"
            "  ensures:\n    second  implementation guarantee\n```\n"
        )
        self.write(self.current, "one.h.md", '+++\nkind = "provider"\n+++\nProvider.\n## Structure\n```\n  run  contract\n```\n')
        self.write(self.current, "mod.h.md", retired)
        blocks = self.run_command("check_blocks.py", self.current)
        self.assertEqual(0, blocks.returncode, blocks.stdout + blocks.stderr)
        self.assertEqual(
            "mod.h.md:9: a retired opener: defines:\n"
            "mod.h.md:11: a retired opener: impl [one]:\n"
            "mod.h.md:16: a retired opener: ensures:\n"
            "mod.h.md:18: a retired opener: ensures:\n"
            "problems: 4\n",
            blocks.stdout,
        )
        checked = self.run_command("check_package.py", self.current)
        self.assertEqual(1, checked.returncode, checked.stdout + checked.stderr)
        self.assertEqual(
            "mod.h.md:3: error notation.retired-key implementation: retired front-matter key; "
            "a header or private header declares self implementation by naming its own interface in implements\n"
            "mod.h.md:9: error notation.retired-opener defines: line 9: retired opener in a self interface "
            "or a body; remove the line and leave its items unmarked\n"
            "mod.h.md:16: error notation.retired-opener ensures: line 16: retired opener; "
            "remove the line and leave its items unmarked\n"
            "mod.h.md:18: error notation.retired-opener ensures: line 18: retired opener; "
            "remove the line and leave its items unmarked\n"
            "mod.h.md:11: error notation.retired-opener impl [one]: line 11: retired pair opener; "
            "a pair group opens with `implements [interface]:`\n"
            "errors: 5; reviews: 0\n",
            checked.stdout,
        )

    def test_formatter_leaves_a_retired_file_unchanged_and_reports_it(self) -> None:
        self.make_current(self.current, modules=())
        retired = (
            "+++\nkind = \"consumer\"\nimplementation = \"self\"\n+++\nRetired.\n"
            "## Structure\n```\n  defines:\n    declared    self-contained declaration\n"
            "  required      realization-required declaration\n```\n"
            "## Rules\n```\n  ensures:\n    guarantee    implementation guarantee\n```\n"
        )
        current = (
            "+++\nkind = \"provider\"\n+++\nProvider.\n"
            "## Structure\n```\n  required      realization-required declaration\n```\n"
        )
        self.write(self.current, "retired.h.md", retired)
        self.write(self.current, "mod.h.md", current)
        first = self.run_command("fmt.py", self.current)
        self.assertEqual(0, first.returncode, first.stdout + first.stderr)
        self.assertEqual(
            "mod.h.md\n"
            "retired.h.md: retired notation; left unchanged (2 retired opener lines; retired key implementation)\n"
            "formatted: 1\n"
            "retired notation left unchanged: 1\n",
            first.stdout,
        )
        self.assertEqual(retired, (self.current / "retired.h.md").read_text(encoding="utf-8"))
        self.assertEqual(
            current.replace("  required      ", "  required  "),
            (self.current / "mod.h.md").read_text(encoding="utf-8"),
        )
        second = self.run_command("fmt.py", self.current)
        self.assertEqual(
            "retired.h.md: retired notation; left unchanged (2 retired opener lines; retired key implementation)\n"
            "formatted: 0\n"
            "retired notation left unchanged: 1\n",
            second.stdout,
        )

    def test_check_package_accepts_a_retired_baseline_for_a_migrated_current(self) -> None:
        for root, header, body in (
            (
                self.baseline,
                '+++\nkind = "consumer"\nimplementation = "self"\n+++\nConsumer.\n## Structure\n```\n  defines:\n    declared    self-contained declaration\n```\n## Flow\n```\n  run    public algorithm\n```\n',
                '+++\nimplements = ["api"]\n+++\nBody.\n## Structure\n```\n  impl [api]:\n    thing    pair evidence\n```\n',
            ),
            (
                self.current,
                '+++\nkind = "consumer"\nimplements = ["default"]\n+++\nConsumer.\n## Structure\n```\n  declared    self-contained declaration\n```\n## Flow\n```\n  run    public algorithm\n```\n',
                '+++\nimplements = ["api"]\n+++\nBody.\n## Structure\n```\n  implements [api]:\n    thing    pair evidence\n```\n',
            ),
        ):
            self.make_current(
                root,
                {
                    "api.h.md": '+++\nkind = "consumer"\n+++\nAPI.\n## Structure\n```\n  thing    realization required\n```\n',
                    "api.body.md": body,
                },
                modules=(),
            )
            self.write(root, "demo.h.md", header)
        current = self.run_command("check_package.py", self.current, "--base", self.baseline)
        self.assertEqual(0, current.returncode, current.stdout + current.stderr)
        self.assertEqual("errors: 0; reviews: 0\n", current.stdout)

        # The retired baseline alone is not a finding either.
        baseline = self.run_command("check_package.py", self.baseline, "--base", self.baseline)
        self.assertEqual(1, baseline.returncode, baseline.stdout + baseline.stderr)
        self.assertEqual(3, baseline.stdout.count("error notation.retired-"))


if __name__ == "__main__":
    unittest.main()
