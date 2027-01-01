import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from procurement.historical_cohorts import intake, month_start, MONTHS, YEARS
from procurement.predictive import extract

PRIVATE = "fictional-private-sentinel"

def tender(year, ocid, day=1):
    return {"ocid": ocid, "id": "t", "date": (month_start(year, 1)+timedelta(days=day-1)).isoformat(),
            "tag": ["tender"], "tender": {"procurementMethod": "open", "title": PRIVATE},
            "buyer": {"name": PRIVATE}}

def award(year, ocid, month=2, label=1):
    return {"ocid": ocid, "id": "a", "date": month_start(year, month).isoformat(),
            "tag": ["award"], "awards": [{"id": "a", "status": "active",
              "suppliers": [{"identifier": {"scheme": "DEMO", "id": PRIVATE}}] if label else [{"id": "unresolved"}]}]}

def fixture_documents():
    documents = {}
    for year in YEARS:
        tenders = [tender(year, f"{PRIVATE}-{year}-{i}") for i in range(40)]
        awards = [award(year, row["ocid"], label=i % 2) for i, row in enumerate(tenders)]
        tenders.append(tender(year, f"{PRIVATE}-late-{year}", day=31))
        awards.append(award(year, tenders[-1]["ocid"]))
        tenders.append(tender(year, f"{PRIVATE}-missing-{year}"))
        docs = {(year, 1, "tender"): tenders}
        for month in MONTHS:
            docs[year, month, "award"] = (awards if month == 2 else [
                award(year, f"{PRIVATE}-award-only-{year}-{month}", month=month)])
        for slot, releases in docs.items():
            documents[slot] = {"version": "1.1",
                "publishedDate": "2026-12-14T00:00:00Z",
                "publisher": {"name": PRIVATE}, "license": "https://example.invalid/fictional-license",
                "extensions": [], "releases": releases}
    return documents

class CohortTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.documents = fixture_documents()

    def write(self):
        slots = {}
        for (year, month, role), doc in self.documents.items():
            path = Path(self.folder.name) / f"{PRIVATE}-{year}-{month}-{role}.json"
            path.write_text(json.dumps(doc))
            slots[year, month, role] = path
        return slots

    def test_reconciled_cohorts_and_right_censoring(self):
        slots = self.write()
        with patch("urllib.request.urlopen", side_effect=AssertionError("Network forbidden")):
            report = intake(slots)
        a, b = report["cohorts"]["2024"], report["cohorts"]["2025"]
        self.assertEqual(a["tender_processes"], 42)
        self.assertEqual(b["tender_processes"], 42)
        self.assertEqual(a["exact_ocid_matches_before_quarantine"], 41)
        self.assertEqual(b["exact_ocid_matches_before_quarantine"], 41)
        self.assertEqual(a["labelled_processes"], 41)
        self.assertEqual(b["labelled_processes"], 40)
        self.assertEqual(a["class_counts"], {"0": 20, "1": 21})
        self.assertEqual(b["class_counts"], {"0": 20, "1": 20})
        self.assertEqual(a["excluded_processes"]["no_observed_active_award"], 1)
        self.assertEqual(b["excluded_processes"]["immature_horizon"], 1)
        self.assertEqual(a["last_fully_observable_january_day_utc"], "2024-01-31")
        self.assertEqual(b["last_fully_observable_january_day_utc"], "2025-01-30")
        self.assertEqual(a["award_only_processes"], 3)
        self.assertEqual(a["candidate_history_inventory"]["input_releases"], 83)
        self.assertEqual(a["candidate_history_inventory"]["accepted_releases"], 83)
        self.assertEqual(a["candidate_history_inventory"]["accepted_processes"], 42)
        self.assertTrue(report["minimum_label_support_met"])
        self.assertFalse(report["model_training_authorised"])
        self.assertFalse(report["source_coverage_verified"])
        for c in report["cohorts"].values():
            self.assertEqual(c["tender_processes"], c["labelled_processes"]+sum(c["excluded_processes"].values()))
        for entry in report["inputs"]:
            path = slots[entry["year"], entry["month"], entry["role"]]
            self.assertEqual(entry["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertNotIn(PRIVATE, json.dumps(report))
        self.assertNotIn(self.folder.name, json.dumps(report))

    def test_scottish_explicit_profile_and_separate_populations(self):
        for doc in self.documents.values():
            doc.update(publisher={"name": "The Scottish Government"},
                       license="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
                       extensions=["https://standard.open-contracting.org/profiles/eu/master/en/extension.json"])
        slots = self.write()
        with self.assertRaisesRegex(ValueError, "separate Scottish"):
            intake(slots)
        report = intake(slots, scottish=True)
        for cohort in report["cohorts"].values():
            self.assertEqual(cohort["scottish_award_list"]["bids"]["inventory"]["input_releases"], 44)
            self.assertEqual(cohort["scottish_candidate_award_bids"]["inventory"]["input_releases"], 41)
        self.assertFalse(report["model_training_authorised"])
        self.assertNotIn(PRIVATE, json.dumps(report))

    def test_scottish_mode_rejects_other_profile(self):
        with self.assertRaisesRegex(ValueError, "Scottish EU-extension"):
            intake(self.write(), scottish=True)

    def test_same_ocid_across_cohorts_withheld(self):
        a = self.documents[2024, 1, "tender"]["releases"][0]["ocid"]
        self.documents[2025, 1, "tender"]["releases"][0]["ocid"] = a
        report = intake(self.write())
        self.assertEqual(report["cross_cohort_processes"], 1)
        for year in YEARS:
            self.assertEqual(report["cohorts"][str(year)]["excluded_processes"]["cross_cohort_process"], 1)

    def test_conflicting_duplicate_is_quarantined(self):
        rows = self.documents[2024, 1, "tender"]["releases"]
        row = copy.deepcopy(rows[0])
        row["tender"]["procurementMethod"] = "limited"
        rows.append(row)
        report = intake(self.write())
        self.assertEqual(report["cohorts"]["2024"]["excluded_processes"]["conflicting_release_process"], 1)
        self.assertEqual(report["cohorts"]["2024"]["labelled_processes"], 40)
        self.assertEqual(report["cohorts"]["2024"]["candidate_history_inventory"]["quarantined_processes"],1)
        self.assertEqual(report["cohorts"]["2024"]["candidate_history_inventory"]["conflicting_release_keys"],1)

    def test_exact_duplicate_does_not_add_process_or_label(self):
        rows = self.documents[2024, 1, "tender"]["releases"]
        rows.append(copy.deepcopy(rows[0]))
        report = intake(self.write())
        self.assertEqual(report["cohorts"]["2024"]["tender_processes"], 42)
        self.assertEqual(report["cohorts"]["2024"]["labelled_processes"], 41)
        self.assertEqual(report["cohorts"]["2024"]["candidate_history_inventory"]["exact_duplicate"],1)

    def test_unmatched_award_not_a_training_observation(self):
        self.documents[2025, 2, "award"]["releases"][0]["ocid"] = "fiction-unmatched"
        report = intake(self.write())
        self.assertEqual(report["cohorts"]["2025"]["award_only_processes"], 4)
        self.assertEqual(report["cohorts"]["2025"]["excluded_processes"]["no_observed_active_award"], 2)
        self.assertEqual(report["cohorts"]["2025"]["labelled_processes"], 39)

    def test_empty_month_does_not_claim_complete_coverage(self):
        self.documents[2025, 4, "award"]["releases"] = []
        r = intake(self.write())
        self.assertEqual(r["empty_slots"], 1)
        self.assertTrue(r["minimum_label_support_met"])
        self.assertFalse(r["nonempty_slots_and_minimum_label_support"])

    def test_wrong_month_or_year_rejected(self):
        for date in ("2024-02-01T00:00:00Z", "2025-01-01T00:00:00Z", "2024-01-01T00:30:00+01:00"):
            self.documents[2024, 1, "tender"]["releases"][0]["date"] = date
            with self.subTest(date=date), self.assertRaisesRegex(ValueError, "publication month"):
                intake(self.write())

    def test_wrong_role_and_unknown_tags_rejected(self):
        target = self.documents[2024, 1, "tender"]["releases"][0]
        for tags in (["compiled"], ["award"], ["tender", "award"], ["tender", "tender"], ["unknown"]):
            target["tag"] = tags
            with self.subTest(tags=tags), self.assertRaises(ValueError):
                intake(self.write())

    def test_metadata_mismatch_and_nonrelease_package_rejected(self):
        doc = self.documents[2025, 4, "award"]
        for key, changed in (("publisher", {"name": "different"}), ("license", "different"),
                             ("extensions", ["different"]), ("version", "1.0"), ("records", [])):
            original = doc.get(key)
            doc[key] = changed
            with self.subTest(key=key), self.assertRaises(ValueError):
                intake(self.write())
            if original is None:
                del doc[key]
            else:
                doc[key] = original

    def test_partial_release_month_rejected(self):
        self.documents[2024, 4, "award"]["publishedDate"] = "2024-04-20T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "predates"):
            intake(self.write())

    def test_missing_slot_repeat_bytes_and_budget_rejected(self):
        slots = self.write()
        missing = dict(slots)
        del missing[2024, 4, "award"]
        with self.assertRaisesRegex(ValueError, "ten study slots"):
            intake(missing)
        slots[2024, 4, "award"] = slots[2024, 3, "award"]
        with self.assertRaisesRegex(ValueError, "repeated"):
            intake(slots)
        with patch("procurement.historical_cohorts.MAX_BYTES", 32), self.assertRaisesRegex(ValueError, "size"):
            intake(self.write())

    def test_minimum_class_support_not_claimed(self):
        for row in self.documents[2025, 2, "award"]["releases"]:
            row["awards"][0]["suppliers"] = [{"id": "unresolved"}]
        report = intake(self.write())
        self.assertFalse(report["minimum_label_support_met"])
        self.assertEqual(report["cohorts"]["2025"]["class_counts"], {"0": 40, "1": 0})

    def test_cli_success_and_privacy_preserving_error(self):
        slots = self.write()
        command = [sys.executable, "-m", "procurement.historical_cohorts"]
        for year in YEARS:
            command.extend([f"--tender-{year}", str(slots[year, 1, "tender"]),
                            f"--awards-{year}", *[str(slots[year, m, "award"]) for m in MONTHS]])
        run = subprocess.run(command, capture_output=True, text=True, check=True, timeout=10)
        self.assertEqual(json.loads(run.stdout), intake(slots))
        slots[2025, 4, "award"].write_text('{"releases": [], "releases": []}')
        run = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 2)
        self.assertNotIn(PRIVATE, run.stderr)
        self.assertEqual(run.stdout, "")

class ChronologyTests(unittest.TestCase):
    def test_previous_tender_revision_excludes_initial_claim(self):
        start = tender(2024, "p", day=2)
        previous = tender(2024, "p")
        previous.update(id="previous", tag=["tenderUpdate"])
        rows, excluded = extract([{"releases": [start, previous, award(2024, "p")]}],
                                 "2024-05-01T00:00:00Z")
        self.assertEqual(rows, [])
        self.assertEqual(excluded["prior_or_simultaneous_tender_revision"], 1)

    def test_mixed_tender_and_amendment_tag_excluded(self):
        start = tender(2024, "p")
        start["tag"].append("tenderAmendment")
        rows, excluded = extract([{"releases": [start, award(2024, "p")]}], "2024-05-01T00:00:00Z")
        self.assertEqual(rows, [])
        self.assertEqual(excluded["prior_or_simultaneous_tender_revision"], 1)

    def test_award_payload_without_award_tag_excluded(self):
        follow = award(2024, "p")
        follow["tag"] = ["tenderUpdate"]
        rows, excluded = extract([{"releases": [tender(2024, "p"), follow]}], "2024-05-01T00:00:00Z")
        self.assertEqual(rows, [])
        self.assertEqual(excluded["award_object_without_award_stage"], 1)

    def test_duplicate_stage_tag_excluded(self):
        start = tender(2024, "p")
        start["tag"] = ["tender", "tender"]
        rows, excluded = extract([{"releases": [start, award(2024, "p")]}], "2024-05-01T00:00:00Z")
        self.assertEqual(rows, [])
        self.assertEqual(excluded["unknown_or_compiled_release_type"], 1)
