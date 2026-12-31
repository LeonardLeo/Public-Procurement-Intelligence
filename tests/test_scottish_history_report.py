"""Aggregate-only regression for the preserved sample; original bytes stay private."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ScottishReportTests(unittest.TestCase):
    def test_preserved_population_and_values(self):
        r = json.loads((ROOT / "docs/research/scottish-history-2024-2025.json").read_text())
        self.assertEqual(len(r["inputs"]), 10)
        self.assertEqual(len({i["sha256"] for i in r["inputs"]}), 10)
        self.assertEqual(sum(i["release_count"] for i in r["inputs"]), 1207)
        self.assertEqual(r["cross_cohort_processes"], 7)
        self.assertFalse(r["model_training_authorised"])
        self.assertFalse(r["source_coverage_verified"])
        self.assertFalse(r["minimum_label_support_met"])
        for year, expected in {"2024": (80, 542, 891, 884, 40, 892, 210, 675, 7, "6344802661.64"),
                               "2025": (97, 487, 920, 916, 0, 924, 205, 716, 3, "7620371482.93")}.items():
            t, award_releases, keys, linked, missing, lot_keys, one, multiple, withheld, gbp = expected
            c = r["cohorts"][year]
            self.assertEqual(c["tender_processes"], t)
            self.assertEqual(c["exact_ocid_matches_after_cross_cohort_exclusion"], 30)
            self.assertEqual(c["labelled_processes"], 0)
            self.assertEqual(sum(c["excluded_processes"].values()), t)
            contract = c["scottish_award_list"]["contracts"]
            self.assertEqual(contract["inventory"]["accepted_releases"], award_releases)
            self.assertEqual(contract["distinct_contract_keys"], keys)
            self.assertEqual(contract["counts"]["active_with_unique_same_release_award"], linked)
            self.assertEqual(sum(v["contract_count"] for v in contract["currency_summary"].values()) + missing, linked)
            self.assertEqual(Decimal(contract["currency_summary"]["GBP"]["observed_contract_value"]), Decimal(gbp))
            bids = c["scottish_award_list"]["bids"]
            self.assertEqual(sum(bids["accepted_release_coverage"].values()), award_releases)
            self.assertEqual(bids["distinct_process_lot_keys"], lot_keys)
            self.assertEqual(bids["latest_lot_counts"], {"one": one, "multiple": multiple, "ambiguous_or_malformed": withheld})
            self.assertEqual(one + multiple + withheld, lot_keys)
