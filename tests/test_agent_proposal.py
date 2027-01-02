from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

from scripts.package_agent_proposal import (
    ProposalError,
    package_patch,
    validate_patch,
    validate_repo_path,
)


class AgentProposalPackageTests(unittest.TestCase):
    def test_allowlist_accepts_documentation_and_code(self) -> None:
        self.assertEqual(validate_repo_path("docs/example.md"), "docs/example.md")
        self.assertEqual(validate_repo_path("science/terrain.py"), "science/terrain.py")
        self.assertEqual(validate_repo_path("index.html"), "index.html")

    def test_allowlist_rejects_data_workflows_traversal_and_protected_checks(self) -> None:
        for path in (
            "data/source_registry.json",
            ".github/workflows/ci.yml",
            "../outside.txt",
            "docs/../data/private.json",
            "scripts/validate_project.mjs",
            "scripts/package_agent_proposal.py",
            "tests/test_agent_proposal.py",
        ):
            with self.subTest(path=path):
                with self.assertRaises(ProposalError):
                    validate_repo_path(path)

    def test_valid_patch_is_limited_to_allowlisted_paths(self) -> None:
        patch = (
            "diff --git a/docs/example.md b/docs/example.md\n"
            "index 1234567..abcdef0 100644\n"
            "--- a/docs/example.md\n"
            "+++ b/docs/example.md\n"
            "@@ -1 +1 @@\n-old\n+new\n"
        ).encode()
        self.assertEqual(validate_patch(patch), ["docs/example.md"])

    def test_patch_rejects_private_data_workflows_deletions_and_symlinks(self) -> None:
        samples = (
            "diff --git a/data/secret.json b/data/secret.json\n--- a/data/secret.json\n+++ b/data/secret.json\n",
            "diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n--- a/.github/workflows/ci.yml\n+++ b/.github/workflows/ci.yml\n",
            "diff --git a/docs/remove.md b/docs/remove.md\n--- a/docs/remove.md\n+++ /dev/null\n",
            "diff --git a/docs/link b/docs/link\nnew file mode 120000\n--- /dev/null\n+++ b/docs/link\n",
        )
        for sample in samples:
            with self.subTest(sample=sample):
                with self.assertRaises(ProposalError):
                    validate_patch(sample.encode())

    def test_package_includes_modified_and_new_text_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "README.md").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=root, check=True, capture_output=True)
            (root / "README.md").write_text("updated\n", encoding="utf-8")
            (root / "docs").mkdir()
            (root / "docs" / "new.md").write_text("new note\n", encoding="utf-8")
            patch_path = Path(tmp) / "proposal.patch"
            changed = package_patch(root, patch_path)
            self.assertEqual(changed, ["README.md", "docs/new.md"])
            self.assertEqual(validate_patch(patch_path.read_bytes()), changed)

    def test_package_fails_closed_on_deletions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=root, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=root, check=True)
            (root / "README.md").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
            subprocess.run(["git", "commit", "-m", "base"], cwd=root, check=True, capture_output=True)
            (root / "README.md").unlink()
            with self.assertRaises(ProposalError):
                package_patch(root, Path(tmp) / "proposal.patch")


if __name__ == "__main__":
    unittest.main()
