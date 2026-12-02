"""Regression tests for safe publication of generated repository data.

These tests use local bare Git remotes; they make no network calls and never
write to the project's actual origin.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLISHER = ROOT / "scripts" / "commit_generated_data.sh"


def git(cwd, *args, check=True):
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=check,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout.strip()


class CommitGeneratedDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.origin = self.root / "origin.git"
        git(self.root, "init", "--bare", "--initial-branch=main", str(self.origin))

        seed = self.root / "seed"
        seed.mkdir()
        git(seed, "init", "--initial-branch=main")
        git(seed, "config", "user.name", "ANALOG-X test")
        git(seed, "config", "user.email", "analogx-test@example.invalid")
        (seed / "scratch.txt").write_text("baseline scratch\n", encoding="utf-8")
        (seed / "data").mkdir()
        (seed / "data" / "baseline.json").write_text("{}\n", encoding="utf-8")
        git(seed, "add", ".")
        git(seed, "commit", "-m", "seed")
        git(seed, "remote", "add", "origin", str(self.origin))
        git(seed, "push", "-u", "origin", "main")

        self.local = self.root / "local"
        git(self.root, "clone", str(self.origin), str(self.local))
        git(self.local, "config", "user.name", "ANALOG-X test")
        git(self.local, "config", "user.email", "analogx-test@example.invalid")

    def tearDown(self):
        self.temp.cleanup()

    def clone_concurrent_writer(self):
        other = self.root / "concurrent"
        git(self.root, "clone", str(self.origin), str(other))
        git(other, "config", "user.name", "Concurrent writer")
        git(other, "config", "user.email", "concurrent@example.invalid")
        return other

    def run_publisher(self, *allowlisted_paths):
        return subprocess.run(
            ["bash", str(PUBLISHER), "Publish generated test outputs", *allowlisted_paths],
            cwd=self.local,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def test_stashes_non_allowlisted_files_rebases_and_publishes_allowlist_only(self):
        other = self.clone_concurrent_writer()
        (other / "remote.txt").write_text("concurrent main update\n", encoding="utf-8")
        git(other, "add", "remote.txt")
        git(other, "commit", "-m", "concurrent main update")
        git(other, "push", "origin", "main")

        (self.local / "data" / "enrichment.json").write_text('{"status":"complete"}\n', encoding="utf-8")
        (self.local / "scratch.txt").write_text("local scratch by-product\n", encoding="utf-8")
        (self.local / "debug-preview.geojson").write_text('{"type":"FeatureCollection","features":[]}\n', encoding="utf-8")

        result = self.run_publisher("data/enrichment.json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # A push advances the remote but not necessarily the local tracking ref.
        git(self.local, "fetch", "origin", "main")

        self.assertEqual(git(self.local, "show", "origin/main:data/enrichment.json"), '{"status":"complete"}')
        self.assertEqual(git(self.local, "show", "origin/main:remote.txt"), "concurrent main update")
        self.assertEqual(git(self.local, "show", "origin/main:scratch.txt"), "baseline scratch")
        self.assertNotEqual(
            subprocess.run(
                ["git", "cat-file", "-e", "origin/main:debug-preview.geojson"],
                cwd=self.local,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            ).returncode,
            0,
            "a non-allowlisted by-product must never be published",
        )
        self.assertTrue((self.local / "debug-preview.geojson").exists())
        self.assertEqual((self.local / "scratch.txt").read_text(encoding="utf-8"), "local scratch by-product\n")

    def test_real_allowlisted_conflict_fails_closed_without_overwriting_main(self):
        (self.local / "data" / "baseline.json").write_text('{"writer":"local"}\n', encoding="utf-8")
        other = self.clone_concurrent_writer()
        (other / "data" / "baseline.json").write_text('{"writer":"remote"}\n', encoding="utf-8")
        git(other, "add", "data/baseline.json")
        git(other, "commit", "-m", "concurrent scientific-data update")
        git(other, "push", "origin", "main")

        result = self.run_publisher("data/baseline.json")
        self.assertNotEqual(result.returncode, 0, "a genuine scientific-data conflict must stop publication")
        self.assertIn("Refusing an automatic conflict resolution", result.stdout + result.stderr)
        self.assertEqual(git(self.local, "show", "origin/main:data/baseline.json"), '{"writer":"remote"}')
        self.assertEqual(git(self.local, "show", "HEAD:data/baseline.json"), '{"writer":"local"}')


if __name__ == "__main__":
    unittest.main()
