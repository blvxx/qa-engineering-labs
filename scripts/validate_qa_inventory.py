#!/usr/bin/env python3
"""Validate the QA monorepo inventory without installing child project dependencies."""

from __future__ import annotations

import json
import sys
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "qa-project-inventory.json"
ROOT_README = ROOT / "README.md"
EVIDENCE_INDEX = ROOT / "docs" / "qa-engineering-evidence-index.md"


class InventoryError(ValueError):
    """Raised when the declared project inventory is inconsistent."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise InventoryError(message)


def resolve_repo_file(value: Any, label: str) -> Path:
    require(isinstance(value, str) and bool(value.strip()), f"{label}: expected a non-empty path")
    relative = PurePosixPath(value)
    require(not relative.is_absolute() and ".." not in relative.parts, f"{label}: unsafe path {value!r}")
    candidate = ROOT.joinpath(*relative.parts)
    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise InventoryError(f"{label}: missing or unresolvable path {value!r}") from exc
    require(resolved == ROOT or ROOT in resolved.parents, f"{label}: path escapes repository: {value!r}")
    require(resolved.is_file(), f"{label}: expected a file, got {value!r}")
    return resolved


def validate_inventory() -> tuple[int, int]:
    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        root_readme = ROOT_README.read_text(encoding="utf-8")
        evidence_index = EVIDENCE_INDEX.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InventoryError(f"Unable to read inventory inputs: {exc}") from exc

    require(isinstance(manifest, dict), "Manifest root must be a JSON object")
    require(
        type(manifest.get("schema_version")) is int and manifest["schema_version"] == 1,
        "Unsupported schema_version",
    )
    require(manifest.get("repository") == "blvxx/qa-engineering-labs", "Unexpected repository identity")

    policy = manifest.get("execution_policy")
    require(isinstance(policy, dict), "execution_policy must be an object")
    require(policy.get("child_projects_are_isolated") is True, "Child project isolation must remain enabled")
    require(policy.get("run_all_child_suites_from_repository_root") is False,
            "Do not introduce a combined root test runner")
    require(policy.get("install_shared_child_dependencies") is False,
            "Child dependencies must not be installed into one shared environment")
    require(policy.get("synthetic_or_demo_data_only") is True,
            "Portfolio test data boundary must remain explicit")

    projects = manifest.get("projects")
    require(isinstance(projects, list) and bool(projects), "projects must be a non-empty array")
    ids: set[str] = set()
    project_paths: set[str] = set()
    requirements_paths: set[str] = set()
    workflow_paths: set[str] = set()

    for index, project in enumerate(projects):
        label = f"projects[{index}]"
        require(isinstance(project, dict), f"{label}: expected an object")
        project_id = project.get("id")
        require(isinstance(project_id, str) and project_id, f"{label}: missing id")
        require(project_id not in ids, f"{label}: duplicate id {project_id!r}")
        ids.add(project_id)
        require(project.get("kind") == "local", f"{label}: only local projects belong in projects[]")

        project_path = project.get("path")
        require(isinstance(project_path, str) and project_path, f"{label}: missing path")
        require(project_path not in project_paths, f"{label}: duplicate project path {project_path!r}")
        project_paths.add(project_path)
        project_dir = ROOT / project_path
        try:
            resolved_dir = project_dir.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise InventoryError(
                f"{label}: missing or unresolvable project directory {project_path!r}"
            ) from exc
        require(resolved_dir.is_dir() and (resolved_dir == ROOT or ROOT in resolved_dir.parents),
                f"{label}: invalid project directory {project_path!r}")

        readme = resolve_repo_file(project.get("readme"), f"{label}.readme")
        requirements = resolve_repo_file(project.get("requirements_file"), f"{label}.requirements_file")
        workflow = resolve_repo_file(project.get("workflow"), f"{label}.workflow")
        require(project_path in readme.relative_to(ROOT).as_posix(),
                f"{label}: README must belong to its declared project")
        require(project_path in requirements.relative_to(ROOT).as_posix(),
                f"{label}: requirements file must belong to its declared project")
        require(workflow.relative_to(ROOT).as_posix().startswith(".github/workflows/"),
                f"{label}: workflow must live in .github/workflows/")
        workflow_rel = workflow.relative_to(ROOT).as_posix()
        require(workflow_rel not in workflow_paths, f"{label}: workflow reused by another project")
        workflow_paths.add(workflow_rel)
        workflow_text = workflow.read_text(encoding="utf-8")
        require(f"{project_path}/**" in workflow_text,
                f"{label}: workflow push/PR paths do not include {project_path!r}")

        commands = project.get("test_commands")
        require(isinstance(commands, list) and bool(commands), f"{label}: test_commands must be non-empty")
        require(all(isinstance(command, str) and command.strip() for command in commands),
                f"{label}: each test command must be a non-empty string")
        versions = project.get("python_versions")
        require(isinstance(versions, list) and bool(versions), f"{label}: python_versions must be non-empty")
        require(all(isinstance(version, str) and version for version in versions),
                f"{label}: invalid Python version declaration")
        require(isinstance(project.get("services"), list), f"{label}: services must be an array")
        require(isinstance(project.get("scope"), str) and project["scope"].strip(),
                f"{label}: scope boundary must be documented")

        evidence_summary = project.get("evidence_summary")
        if evidence_summary is not None:
            require(isinstance(evidence_summary, str) and evidence_summary.strip(),
                    f"{label}: evidence_summary must be null or a non-empty string")
            require(evidence_summary in root_readme,
                    f"{label}: root README is missing evidence summary {evidence_summary!r}")
            require(evidence_summary in evidence_index,
                    f"{label}: evidence index is missing evidence summary {evidence_summary!r}")

    support = manifest.get("supporting_repositories")
    require(isinstance(support, list), "supporting_repositories must be an array")
    external_ids: set[str] = set()
    for index, project in enumerate(support):
        label = f"supporting_repositories[{index}]"
        require(isinstance(project, dict), f"{label}: expected an object")
        project_id = project.get("id")
        require(isinstance(project_id, str) and project_id not in ids | external_ids,
                f"{label}: missing or duplicate id")
        external_ids.add(project_id)
        repository = project.get("repository")
        require(isinstance(repository, str) and repository.startswith("blvxx/"),
                f"{label}: expected a public blvxx repository reference")
        readme_url = project.get("readme_url")
        require(isinstance(readme_url, str) and readme_url.startswith("https://github.com/"),
                f"{label}: expected a GitHub README URL")
        workflows = project.get("workflows")
        require(isinstance(workflows, list) and bool(workflows), f"{label}: workflows must be non-empty")
        require(all(
            isinstance(url, str)
            and url.startswith(f"https://github.com/{repository}/actions/workflows/")
            for url in workflows
        ), f"{label}: workflow URLs must point to the declared repository")
        summaries = project.get("evidence_summaries")
        require(isinstance(summaries, list) and bool(summaries),
                f"{label}: evidence_summaries must be non-empty")
        for summary in summaries:
            require(isinstance(summary, str) and summary in root_readme and summary in evidence_index,
                    f"{label}: evidence summary {summary!r} is not synchronized")
        require(isinstance(project.get("scope"), str) and project["scope"].strip(),
                f"{label}: scope boundary must be documented")

    return len(projects), len(support)


def main() -> int:
    try:
        local_count, external_count = validate_inventory()
    except InventoryError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(
        "OK: "
        f"{local_count} isolated local QA projects and {external_count} external supporting repositories; "
        "README evidence, child paths, requirements, workflow paths and scope boundaries validated. "
        "Child suites were not combined or executed by this inventory check."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
