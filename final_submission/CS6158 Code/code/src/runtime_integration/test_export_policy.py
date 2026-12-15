import csv
import json
import tempfile
import unittest
from pathlib import Path

from export_policy import export_policy, stable_location
from export_manifest_policy import export_manifest


class ExportPolicyTest(unittest.TestCase):
    def test_stable_location_removes_identity_suffix(self):
        self.assertEqual("a.B(B.java:9)", stable_location("a.B.m(B.java:9)321"))

    def test_stable_location_preserves_inner_class_owner(self):
        self.assertEqual(
            "a.B$1(B.java:9)", stable_location("a.B$1(B.java:9)"),
        )

    def test_exports_selected_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile = root / "profile.csv"
            selections = root / "selections.csv"
            output = root / "policy.tsv"
            with profile.open("w", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["project", "monitor_specification", "source_location"],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "project": "demo",
                        "monitor_specification": "SpecMonitor",
                        "source_location": "a.B.m(B.java:9)321",
                    }
                )
            with selections.open("w", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["project", "budget_pct", "algorithm", "trial", "selected_ids"],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "project": "demo",
                        "budget_pct": 20,
                        "algorithm": "frequency",
                        "trial": 0,
                        "selected_ids": "demo:0000",
                    }
                )
            manifest = export_policy(profile, selections, output, "demo", 20, "frequency", 0)
            self.assertEqual(1, manifest["unique_runtime_keys"])
            self.assertIn("SpecMonitor\ta.B(B.java:9)", output.read_text())

    def test_full_manifest_emits_allow_all_directive(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "full.json"
            policy = root / "full.tsv"
            manifest.write_text(json.dumps({
                "config_id": "demo__full__100__0",
                "project": "demo",
                "algorithm": "full",
                "selected_ids": ["id-1"],
                "selected_candidates": [{
                    "id": "id-1", "spec": "SpecMonitor",
                    "location": "a.B.m(B.java:9)321",
                }],
            }))
            report = export_manifest(manifest, policy)
            self.assertTrue(report["one_to_one_mapping"])
            self.assertIn("*\t*", policy.read_text().splitlines())


if __name__ == "__main__":
    unittest.main()
