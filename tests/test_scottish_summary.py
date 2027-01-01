import copy,json,unittest
from pathlib import Path
from procurement.scottish_summary import summarise,ratio

class ScottishDescriptiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=json.loads(Path("docs/research/scottish-history-2024-2025.json").read_text())
    def test_exact_independent_expected_indicators(self):
        rows=summarise(self.report)["cohorts"]
        expected={
            ("2024","full"):("89.67","23.73","76.27","95.48"),
            ("2025","full"):("89.32","22.26","77.74","100.00"),
            ("2024","candidate"):("63.33","23.81","76.19","88.10"),
            ("2025","candidate"):("83.33","23.08","76.92","100.00")}
        for (year,mode),values in expected.items():
            row=rows[year]["descriptive"][mode]
            self.assertEqual(tuple(row[k]["percent"] for k in ("bid_measure_coverage","one_bid_share","multiple_bid_share","valid_contract_value_coverage")),values)
        self.assertEqual(rows["2024"]["match_coverage"],{"numerator":30,"denominator":75,"percent":"40.00"})
        self.assertEqual(rows["2025"]["match_coverage"],{"numerator":30,"denominator":97,"percent":"30.93"})
        self.assertNotIn("labelled_processes",rows["2025"])
    def test_missing_is_not_zero_and_half_up(self):
        self.assertIsNone(ratio(0,0))
        self.assertEqual(ratio(0,10),"0.00")
        self.assertEqual(ratio(1,32),"3.13")
        for a,b in ((1,0),(-1,1),(True,1),(1,False),(1.0,1),(2,1)):
            with self.subTest(a=a,b=b),self.assertRaises(ValueError):ratio(a,b)
    def test_partition_rejects_mutations(self):
        for branch,key,new in (
            ("bids","distinct_process_lot_keys",2),
            ("bids","repeated_process_lot_keys",9999),
            ("contracts","distinct_contract_keys",1),
            ("bids","accepted_release_coverage",{"bid_count_measure_present":541}),
            ("contracts","linked_award_status",{"missing_or_other":0}),
            ("contracts","currency_summary",{"GBP":{"contract_count":844,"observed_contract_value":"NaN"}})):
            r=copy.deepcopy(self.report);r["cohorts"]["2024"]["scottish_award_list"][branch][key]=new
            with self.subTest(branch=branch,key=key),self.assertRaises(ValueError):summarise(r)
    def test_source_and_matching_boundaries(self):
        for key,value in (("source_coverage_verified",True),("publisher_study","another")):
            r=copy.deepcopy(self.report);r[key]=value
            with self.assertRaises(ValueError):summarise(r)
        r=copy.deepcopy(self.report);r["cohorts"]["2024"]["exact_ocid_matches_after_cross_cohort_exclusion"]=81
        with self.assertRaises(ValueError):summarise(r)
