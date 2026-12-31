import copy
import unittest
from procurement.scottish_bids import analyse_bids


def fixture(value=1, ocid="private-process", rid="r1", date="2024-02-01T00:00:00Z"):
    return {"ocid": ocid, "id": rid, "date": date,
            "tender": {"lots": [{"id": "private-lot"}]},
            "bids": {"statistics": [{"id": "private-stat", "relatedLot": "private-lot",
                                    "measure": "bids", "value": value}]}}


def analyse(*rows):
    return analyse_bids([{"releases": list(rows)}], "2024-04-30T23:59:59Z")


class BidTests(unittest.TestCase):
    def test_revision_and_process_scope(self):
        a = fixture()
        b = fixture(3.0, rid="r2", date="2024-03-01T00:00:00Z")
        c = fixture(0, ocid="other")
        result = analyse(a, b, c)
        self.assertEqual(result["bid_count_observations"], {"one": 1, "multiple": 1, "zero": 1})
        self.assertEqual(result["latest_lot_counts"], {"multiple": 1, "zero": 1})
        self.assertEqual(result["repeated_process_lot_keys"], 1)
        self.assertEqual(result, analyse(c, b, a))
        self.assertNotIn("private", str(result))

    def test_ties_and_duplicates_withheld(self):
        a = fixture()
        b = fixture(2, rid="r2")
        self.assertEqual(analyse(a, b)["latest_lot_counts"], {"ambiguous_or_malformed": 1})
        a["bids"]["statistics"].append(copy.deepcopy(a["bids"]["statistics"][0]))
        self.assertEqual(analyse(a)["latest_lot_counts"], {"ambiguous_or_malformed": 1})

    def test_later_invalid_count_not_replaced(self):
        for value in (True, "2", -1, 2.5, 2**53, None):
            with self.subTest(value=value):
                self.assertEqual(analyse(fixture(), fixture(value, rid="r2", date="2024-03-01T00:00:00Z"))["latest_lot_counts"], {"invalid_count": 1})

    def test_unique_lot_reference_required(self):
        r = fixture()
        r["tender"]["lots"].append({"id": "private-lot"})
        self.assertEqual(analyse(r)["latest_lot_counts"], {"nonunique_or_missing_tender_lot": 1})
        del r["bids"]["statistics"][0]["relatedLot"]
        result = analyse(r)
        self.assertEqual(result["bid_count_observations"], {"missing_lot_reference": 1})
        self.assertEqual(result["distinct_process_lot_keys"], 0)

    def test_missing_and_malformed_distinguished(self):
        a = fixture()
        b = fixture(rid="r2", date="2024-03-01T00:00:00Z")
        b["bids"] = None
        c = fixture(ocid="other")
        del c["bids"]
        result = analyse(a, b, c)
        self.assertEqual(result["accepted_release_coverage"], {"bid_count_measure_present": 1, "malformed_statistics": 1, "no_statistics": 1})
        self.assertEqual(result["latest_lot_counts"], {"ambiguous_or_malformed": 1})

    def test_conflicting_release_quarantine_and_cutoff(self):
        result = analyse(fixture(), fixture(2), fixture(5, ocid="future", date="2024-05-01T00:00:00Z"))
        self.assertEqual(result["distinct_process_lot_keys"], 0)
        self.assertEqual(result["inventory"]["quarantined_processes"], 1)
        self.assertEqual(result["inventory"]["after_cutoff"], 1)

    def test_non_bid_measures_not_counts(self):
        r = fixture()
        r["bids"]["statistics"][0]["measure"] = "lowestValidBidValue"
        result = analyse(r)
        self.assertEqual(result["accepted_release_coverage"], {"no_bid_count_measure": 1})
        self.assertEqual(result["distinct_process_lot_keys"], 0)
