"""Numerical and export checks for the plotting layer. No upstream tools are run."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/statistical_figures"
FIXTURES = EXAMPLES / "atlas/fixtures"
REPORT = ROOT / "bin/plot_report.py"


class ReportPlotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {**os.environ, "MPLCONFIGDIR": str(self.root / "mpl")}
        self.out = self.root / "figures"
        self.report = self.root / "report_data.json"
        self.report.write_text(
            json.dumps(
                {
                    "samples": [
                        {"sample_id": "001", "consensus_plasmids": 0, "circular": 0},
                        {"sample_id": "Sample B", "consensus_plasmids": 2, "circular": 1},
                    ]
                }
            )
        )

    def run_plot(self, *args, script=REPORT, success=True):
        proc = subprocess.run(
            [sys.executable, "-B", script, *args],
            env=self.env,
            cwd=self.root,
            capture_output=True,
            check=False,
            text=True,
        )
        if success:
            self.assertEqual(proc.returncode, 0, proc.stderr)
        else:
            self.assertNotEqual(proc.returncode, 0)
        return proc

    def render(self, *args):
        self.run_plot("--report-data", self.report, "--output", self.out, *args)
        return json.loads((self.out / "index.json").read_text())

    def test_all_numeric_branches_and_offline_html(self):
        self.report = FIXTURES / "report/report_data.json"
        diversity = FIXTURES / "11_diversity/candidate_plasmid_contigs"
        html = self.root / "report.html"
        html.write_text("<html><body><!-- PLASMIDSOLVER_FIGURES --><p>original</p></body></html>")
        data = self.render(
            "--html",
            html,
            "--abundance",
            FIXTURES / "tables/plasmid_abundance.tsv",
            "--alpha",
            diversity / "diversity_metrics.tsv",
            "--beta",
            diversity / "bray_curtis_matrix.tsv",
            "--welch",
            diversity / "differential_abundance.tsv",
            "--deseq2",
            FIXTURES / "11_diversity/differential_plasmids.tsv",
            "--correlation",
            FIXTURES / "12_network/correlation.tsv",
            "--covariance",
            FIXTURES / "12_network/covariance.tsv",
        )
        self.assertTrue(data["simulated"])
        self.assertEqual(data["notes"], [])
        self.assertEqual(
            {item["id"] for item in data["figures"]},
            {
                "sample_counts",
                "alpha_diversity",
                "beta_diversity",
                "welch_1",
                "deseq2_1",
                "correlation",
                "covariance",
                "accumulation",
                "rank",
                "effects_1",
                "dispersion",
                "heatmap",
                "paired",
            },
        )
        from PIL import Image

        page = html.read_text()
        self.assertIn("<p>original</p>", page)
        self.assertIn("Simulated data", page)
        self.assertEqual(page.count("data:image/png;base64,"), 13)
        for item in data["figures"]:
            for name in item["files"]:
                self.assertTrue((self.out / name).is_file())
                self.assertIn(f'href="figures/{name}"', page)
            name = item["id"]
            with Image.open(self.out / (name + ".png")) as im:
                self.assertEqual(im.mode, "RGB")
                self.assertAlmostEqual(im.info["dpi"][0], 600, places=1)
                self.assertLess(abs(im.width - item["width_mm"] * 600 / 25.4), 1.1)
            svg = (self.out / (name + ".svg")).read_text()
            self.assertIn("<text", svg)
            self.assertNotIn("<image", svg)
            self.assertNotIn("mathdefault", svg)
        with (self.out / "accumulation.tsv").open() as fp:
            discovery = list(csv.DictReader(fp, delimiter="\t"))
        self.assertEqual(len(discovery), 24)
        self.assertAlmostEqual(float(discovery[-1]["expected_features"]), 120)
        self.assertEqual(len((self.out / "heatmap.tsv").read_text().splitlines()), 31)

    def test_no_discovery_from_old_directories_or_evidence_strings(self):
        (self.root / "plasmid_abundance.tsv").write_text("stale")
        manifest = self.root / "report_inputs.json"
        manifest.write_text(
            json.dumps(
                {
                    "records": [
                        {
                            "producer": "STATISTICS_INPUTS",
                            "output": "plasmids",
                            "kind": "evidence",
                            "files": [],
                            "evidence": "plasmid_abundance.tsv",
                        }
                    ]
                }
            )
        )
        html = self.root / "fallback.html"
        html.write_text("<html><body><pre>original</pre></body></html>")
        data = self.render("--manifest", manifest, "--html", html)
        self.assertFalse(data["simulated"])
        self.assertEqual([r["id"] for r in data["figures"]], ["sample_counts"])
        self.assertNotIn("Simulated data", html.read_text())
        self.assertIn('id="statistical-figures"', html.read_text())
        self.assertIn("001", (self.out / "samples.tsv").read_text())

    def test_missing_measurements_do_not_become_zeros(self):
        path = self.root / "incomplete.tsv"
        path.write_text("sample_id\tplasmid_id\tcoverage\n001\tA\t1\n")
        beta = self.root / "beta.tsv"
        beta.write_text("sample_id\t001\tSample B\n001\tNA\tNA\nSample B\tNA\t0\n")
        data = self.render("--abundance", path, "--beta", beta)
        self.assertEqual([r["id"] for r in data["figures"]], ["sample_counts"])
        self.assertIn("Incomplete shared", str(data["notes"]))
        self.assertIn("Missing distances", str(data["notes"]))

    def test_no_positive_totals(self):
        path = self.root / "zeros.tsv"
        path.write_text("sample_id\tplasmid_id\tcoverage\n001\tA\t0\nSample B\tA\t0\n")
        data = self.render("--abundance", path)
        self.assertEqual([r["id"] for r in data["figures"]], ["sample_counts", "paired"])
        self.assertIn("zero", str(data["notes"]))

    def test_table_compatibility_entry_and_reversed_intervals(self):
        self.run_plot(
            "forest",
            EXAMPLES / "source/F20_effects.tsv",
            self.root / "effect",
            script=EXAMPLES / "plot_table.py",
        )
        self.assertIn("confidence interval", (self.root / "effect.svg").read_text())
        path = self.root / "invalid.tsv"
        path.write_text("feature\tg\tci_low\tci_high\nA\t0\t1\t-1\n")
        proc = self.run_plot(
            "forest", path, self.root / "bad", script=ROOT / "bin/plot_table.py", success=False
        )
        self.assertIn("reversed endpoints", proc.stderr)
        self.assertFalse((self.root / "bad.pdf").exists())


if __name__ == "__main__":
    unittest.main()
