from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_qa_inventory as inventory  # noqa: E402


class QAInventoryValidatorTests(unittest.TestCase):
    def _workspace(self, schema_version: object = 1, *, project_symlink_loop: bool = False):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)

        project_dir = root / "sample"
        if project_symlink_loop:
            project_dir.symlink_to(project_dir, target_is_directory=True)
        else:
            project_dir.mkdir()
            (project_dir / "README.md").write_text("# Sample project\n", encoding="utf-8")
            (project_dir / "requirements.txt").write_text("# no third-party dependencies\n", encoding="utf-8")

        workflow_dir = root / ".github" / "workflows"
        workflow_dir.mkdir(parents=True)
        (workflow_dir / "sample.yml").write_text(
            "name: Sample\non:\n  push:\n    paths:\n      - sample/**\n",
            encoding="utf-8",
        )
        (root / "README.md").write_text("Sample\n", encoding="utf-8")
        evidence_index = root / "docs" / "qa-engineering-evidence-index.md"
        evidence_index.parent.mkdir(parents=True)
        evidence_index.write_text("Sample\n", encoding="utf-8")

        manifest = {
            "schema_version": schema_version,
            "repository": "blvxx/qa-engineering-labs",
            "execution_policy": {
                "child_projects_are_isolated": True,
                "run_all_child_suites_from_repository_root": False,
                "install_shared_child_dependencies": False,
                "synthetic_or_demo_data_only": True,
            },
            "projects": [
                {
                    "id": "sample",
                    "kind": "local",
                    "path": "sample",
                    "readme": "sample/README.md",
                    "requirements_file": "sample/requirements.txt",
                    "workflow": ".github/workflows/sample.yml",
                    "python_versions": ["3.12"],
                    "services": [],
                    "test_commands": ["pytest -q"],
                    "evidence_summary": None,
                    "scope": "Synthetic fixture only.",
                }
            ],
            "supporting_repositories": [],
        }
        manifest_path = root / "qa-project-inventory.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        return root, manifest_path, evidence_index

    def _validate_fixture(self, root: Path, manifest_path: Path, evidence_index: Path) -> None:
        with (
            patch.object(inventory, "ROOT", root),
            patch.object(inventory, "MANIFEST_PATH", manifest_path),
            patch.object(inventory, "ROOT_README", root / "README.md"),
            patch.object(inventory, "EVIDENCE_INDEX", evidence_index),
        ):
            inventory.validate_inventory()

    def test_repository_inventory_is_valid(self) -> None:
        local_projects, supporting_repositories = inventory.validate_inventory()
        self.assertEqual(local_projects, 5)
        self.assertEqual(supporting_repositories, 1)

    def test_schema_version_rejects_boolean_and_float_values(self) -> None:
        for schema_version in (True, 1.0):
            with self.subTest(schema_version=schema_version):
                root, manifest_path, evidence_index = self._workspace(schema_version)
                with self.assertRaisesRegex(inventory.InventoryError, "Unsupported schema_version"):
                    self._validate_fixture(root, manifest_path, evidence_index)

    def test_symlink_loop_in_project_directory_is_reported(self) -> None:
        root, manifest_path, evidence_index = self._workspace(project_symlink_loop=True)
        with self.assertRaisesRegex(
            inventory.InventoryError,
            "missing or unresolvable project directory",
        ):
            self._validate_fixture(root, manifest_path, evidence_index)

    def test_symlink_loop_in_declared_file_is_reported(self) -> None:
        root, manifest_path, evidence_index = self._workspace()
        readme = root / "sample" / "README.md"
        readme.unlink()
        readme.symlink_to(readme)
        with self.assertRaises(inventory.InventoryError) as error:
            self._validate_fixture(root, manifest_path, evidence_index)
        self.assertIn(
            "projects[0].readme: missing or unresolvable path",
            str(error.exception),
        )


if __name__ == "__main__":
    unittest.main()
