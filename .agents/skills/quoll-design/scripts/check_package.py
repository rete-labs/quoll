"""Check a current 0.7.0 package or workspace against an optional baseline."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import sys
from typing import Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quollcheck import (  # noqa: E402
    Finding,
    LifetimePlan,
    Package,
    check_package,
    check_workspace,
    load_lifetime_plan,
    load_package,
)


DESCRIPTION = "Print current or newly introduced package findings."
EPILOG = (
    "Dependencies are already-materialized semantic inputs, not a resolution request. "
    "The own/one ambiguity guard can suppress a genuine lexical use; no general NLP is intended."
)


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=DESCRIPTION, epilog=EPILOG)
    result.add_argument("current", metavar="CURRENT", nargs="?", help="current 0.7.0 package directory")
    result.add_argument("--workspace", metavar="WORKSPACE", help="check a workspace and each current member independently")
    result.add_argument("--base", metavar="BASELINE", help="same-0.7.0 diff/lifetime baseline")
    result.add_argument(
        "--dependency",
        metavar="DEPENDENCY",
        action="append",
        default=[],
        help="materialized current dependency package; repeat as needed",
    )
    result.add_argument(
        "--base-dependency",
        metavar="BASE_DEPENDENCY",
        action="append",
        default=[],
        help="materialized baseline dependency package; repeat as needed",
    )
    result.add_argument("--lifetime-plan", metavar="PLAN", help="explicit version-1 whole/split/stub lifetime plan")
    result.add_argument(
        "--lifetime-git-root",
        metavar="GIT_ROOT",
        help="read-only Git repository proving planned restorations and uncommitted withdrawals",
    )
    result.add_argument("--review", action="store_true", help="also print review findings")
    return result


def load_inputs(
    current: str,
    baseline: str | None = None,
    dependencies: Iterable[str] = (),
) -> tuple[Package, Package | None, list[Package]]:
    """Compatibility API for the bare checker: one surface set for both roles."""

    loaded_current, loaded_baseline, loaded_dependencies, _ = load_command_inputs(
        current, baseline, dependencies
    )
    return loaded_current, loaded_baseline, loaded_dependencies


def load_command_inputs(
    current: str,
    baseline: str | None = None,
    dependencies: Iterable[str] = (),
    baseline_dependencies: Iterable[str] = (),
) -> tuple[Package, Package | None, list[Package], list[Package]]:
    """Load current and baseline surfaces independently, each path once per role."""

    loaded_current = load_package(current)
    loaded_baseline = load_package(baseline, baseline=True) if baseline else None
    unique_dependencies = dict.fromkeys(os.path.abspath(os.fspath(path)) for path in dependencies)
    unique_baseline_dependencies = dict.fromkeys(
        os.path.abspath(os.fspath(path)) for path in baseline_dependencies
    )
    loaded_dependencies = [load_package(path) for path in unique_dependencies]
    loaded_baseline_dependencies = [
        load_package(path, baseline=True) for path in unique_baseline_dependencies
    ]
    return loaded_current, loaded_baseline, loaded_dependencies, loaded_baseline_dependencies


def gather(
    current: Package,
    baseline: Package | None,
    dependencies: Iterable[Package] = (),
    review: bool = False,
    workspace: bool = False,
    baseline_dependencies: Iterable[Package] | None = None,
    lifetime_plan: LifetimePlan | None = None,
    lifetime_git_root: str | None = None,
) -> list[Finding]:
    if workspace:
        if tuple(dependencies) or tuple(baseline_dependencies or ()):
            raise ValueError("workspace checks load member dependency surfaces automatically")
        return check_workspace(
            current,
            baseline,
            review=review,
            lifetime_plan=lifetime_plan,
            lifetime_git_root=lifetime_git_root,
        )
    return check_package(
        current,
        baseline,
        dependency_packages=dependencies,
        baseline_dependency_packages=dependencies if baseline_dependencies is None else baseline_dependencies,
        review=review,
        lifetime_plan=lifetime_plan,
        lifetime_git_root=lifetime_git_root,
    )


def emit(findings: Iterable[Finding]) -> int:
    """Print deterministic findings and counts, returning the process status."""

    ordered = sorted(
        findings,
        key=lambda finding: (
            {"error": 0, "review": 1}[finding.severity],
            finding.sort_key,
            finding.line,
        ),
    )
    for finding in ordered:
        print(finding)
    errors = sum(finding.severity == "error" for finding in ordered)
    reviews = sum(finding.severity == "review" for finding in ordered)
    print(f"errors: {errors}; reviews: {reviews}")
    return 1 if errors else 0


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if bool(args.current) == bool(args.workspace):
        parser().error("name exactly one CURRENT package or --workspace WORKSPACE")
    if args.workspace and (args.dependency or args.base_dependency):
        parser().error("dependency flags are not part of the bounded workspace check")
    if args.lifetime_git_root and not args.lifetime_plan:
        parser().error("--lifetime-git-root requires --lifetime-plan")
    try:
        current, baseline, dependencies, baseline_dependencies = load_command_inputs(
            args.workspace or args.current,
            args.base,
            args.dependency,
            args.base_dependency,
        )
        lifetime_plan = load_lifetime_plan(args.lifetime_plan) if args.lifetime_plan else None
        findings = gather(
            current,
            baseline,
            dependencies,
            review=args.review,
            workspace=bool(args.workspace),
            baseline_dependencies=baseline_dependencies,
            lifetime_plan=lifetime_plan,
            lifetime_git_root=args.lifetime_git_root,
        )
    except (OSError, ValueError) as error:
        print(f"check_package.py: {error}", file=sys.stderr)
        return 2
    if not args.review:
        findings = [finding for finding in findings if finding.severity == "error"]
    return emit(findings)


if __name__ == "__main__":
    raise SystemExit(main())
