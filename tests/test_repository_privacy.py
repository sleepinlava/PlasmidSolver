"""Regression tests for the local privacy check. Fixtures contain synthetic data."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_repository_privacy as privacy


class PrivacyTests(unittest.TestCase):
    def test_network_account_paths_and_credentials(self):
        for value in (
            ".".join(("10", "20", "30", "40")),
            ".".join(("172", "16", "0", "2")),
            ".".join(("192", "168", "0", "3")),
            "/" + "home" + "/example/work",
            "/" + "data9" + "/team/member",
            "qstat " + "-u example",
            "ssh " + "example" + "@example.invalid",
            "-----BEGIN " + "PRIVATE KEY-----",
            "ghp_" + "x" * 36,
            "password" + '="synthetic-only"',
        ):
            issues = list(privacy.findings("script.txt", value.encode()))
            self.assertTrue(issues)
            self.assertNotIn(value, str(issues))

    def test_raw_data_and_case_records(self):
        for filename in (
            ".key", "run/.env", "hidden/id_ed25519", "samples.tsv", "docs/inner/notes.md",
            "run/file.fastq.gz", "run/file.bam", "cohorts.json", "output/client.pem",
            "benchmark/table.tsv", "cohort_wrapup.nf",
        ):
            self.assertTrue(list(privacy.findings(filename, b"")))
        self.assertTrue(list(privacy.findings("metadata.tsv", b"sample_id\tgroup\n")))
        self.assertTrue(list(privacy.findings("info.json", b'{"sample_id":"demo"}')))
        self.assertFalse(list(privacy.findings("assets/samplesheet_example.tsv", b"sample_id\tgroup\n")))
        self.assertFalse(list(privacy.findings("src/main.py", b"print('example')")))

    def test_accessions_in_filenames_and_examples(self):
        for prefix in ("SAMN", "ERR", "SRR", "PRJEB"):
            value = prefix + "1234567"
            issues = list(privacy.findings(value + "_R1.txt", b""))
            self.assertTrue(issues)
            self.assertNotIn(value, str(issues))
            self.assertTrue(list(privacy.findings("tests/nf-test/fixtures/demo.tsv", value.encode())))

    def test_staged_blob_and_redacted_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tool = base / "tools" / "check_repository_privacy.py"
            tool.parent.mkdir()
            shutil.copyfile(privacy.__file__, tool)
            # A surrounding Git hook may set variables for the original checkout.
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            def run(*args):
                return subprocess.run(args, cwd=base, env=env, capture_output=True, text=True)

            self.assertEqual(run("git", "init", "-q").returncode, 0)
            fixture = base / "example.md"
            marker = "ERR" + "900000001"
            fixture.write_text("example\n" + marker)
            self.assertEqual(run("git", "add", "example.md").returncode, 0)
            fixture.write_text("safe")
            check = [sys.executable, "-B", str(tool)]
            result = run(*check, "--staged")
            self.assertEqual(result.returncode, 1)
            self.assertIn("example.md:2", result.stderr)
            self.assertNotIn(marker, result.stdout + result.stderr)
            self.assertEqual(run(*check).returncode, 0)
            self.assertEqual(run("git", "add", "example.md").returncode, 0)
            fixture.write_text(marker)
            self.assertEqual(run(*check, "--staged").returncode, 0)
            self.assertEqual(run(*check).returncode, 1)

    def test_private_workspace_and_replays_are_never_release_inputs(self):
        for name in ("internal/bin/tool.py", "tests/nf-test/history/log.md",
                     "tests/nextflow/replay/legacy.nf", ".local-dev/notes.md"):
            self.assertTrue(list(privacy.findings(name, b"")))


if __name__ == "__main__":
    unittest.main()
