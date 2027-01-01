import json
import unittest
from procurement.lifecycle import aggregate,change,status
from procurement.competition_demo import release,CUTOFF

def row(process,rid,day,**fields):
    r=release(process,rid,day,include_tender=False)
    r.update(fields)
    return r

def report(*rows,cutoff=CUTOFF):
    return aggregate([{"releases":list(rows)}],cutoff)

class LifecycleTests(unittest.TestCase):
    def test_field_observation_states(self):
        cases=[({},{},"both_omitted"),({"x":1},{},"now_omitted"),
               ({},{"x":None},"newly_null"),({},{"x":1},"newly_present"),
               ({"x":None},{"x":None},"unchanged"),({"x":1},{"x":None},"now_null"),
               ({"x":None},{"x":1},"null_to_value"),({"x":1},{"x":2},"changed")]
        for old,new,expected in cases:
            self.assertEqual(change(old,new,"x"),expected)
    def test_status_allowlist(self):
        for value,expected in [(None,"null"),("terminated","terminated"),("SECRET","unknown_or_invalid"),([],"unknown_or_invalid")]:
            self.assertEqual(status("contract",{"status":value}),expected)
        self.assertEqual(status("award",{}),"omitted")
    def test_history_oracle(self):
        rows=[row("p","1",1,planning={},tender={"status":"active","value":{"amount":100}}),
              row("p","2",2,tender={"status":"complete","value":None},awards=[{"id":"a","status":"pending"}]),
              row("p","3",3,awards=[{"id":"a","status":"active"}],contracts=[{"id":"c","awardID":"a","status":"active"}]),
              row("p","4",4,contracts=[{"id":"c","awardID":"a","status":"terminated","implementation":{}}])]
        d=report(*rows)
        self.assertEqual(d["stage_patterns"],{"planning+tender+award+contract+implementation":1})
        self.assertEqual(d["contract_award_reference"],{"earlier_observed_key":1,"same_release_unique_key":1})
        self.assertEqual(d["histories"]["tender"]["status_pairs"],[{"from":"active","to":"complete","count":1}])
        self.assertIn({"field":"value","change":"now_null","count":1},d["histories"]["tender"]["field_changes"])
        self.assertEqual(d["histories"]["award"]["latest_explicit_status"],{"active":1})
        self.assertEqual(d["histories"]["contract"]["latest_explicit_status"],{"terminated":1})
        self.assertEqual(d,report(*reversed(rows)))
    def test_tied_versions_break_comparison_chain(self):
        rows=[row("p","1",1,tender={"status":"active"}),
              row("p","2",2,tender={"status":"complete"}),
              row("p","3",2,tender={"status":"cancelled"}),
              row("p","4",3,tender={"status":"complete"})]
        d=report(*rows)["histories"]["tender"]
        self.assertEqual(d["version_counts"],{"ambiguous_groups":1,"comparable_groups":2,"raw_observations":4,"timestamp_groups":3})
        self.assertEqual(d["status_pairs"],[])
        self.assertEqual(d["latest_explicit_status"],{"complete":1})
        self.assertEqual(report(*rows[:-1])["histories"]["tender"]["latest_explicit_status"],{"ambiguous":1})
    def test_invalid_tender_breaks_chain(self):
        rows=[row("p","1",1,tender={"status":"active"}),row("p","2",2,tender=None),row("p","3",3,tender={"status":"complete"})]
        d=report(*rows)
        self.assertEqual(d["quality"],{"invalid_tender_object":1})
        self.assertEqual(d["histories"]["tender"]["status_pairs"],[])
    def test_reference_temporal_and_process_scope(self):
        rows=[row("p","1",1,contracts=[{"id":"c","awardID":"a"}]),
              row("p","2",2,contracts=[{"id":"c","awardID":"a"}]),
              row("p","3",2,awards=[{"id":"a"}]),
              row("p","4",3,contracts=[{"id":"c","awardID":"a"}]),
              row("q","1",4,contracts=[{"id":"c","awardID":"a"}])]
        d=report(*rows)
        self.assertEqual(d["contract_award_reference"],{"concurrent_other_release_only":1,"earlier_observed_key":1,"not_observed_by_release":2})
        self.assertEqual(d["histories"]["contract"]["distinct_keys"],2)
    def test_duplicate_keys_not_ordered(self):
        r=row("p","1",1,awards=[{"id":"a"},{"id":"a"}],contracts=[{"id":"c","awardID":"a"},{"id":"d"},{"id":"d"}])
        d=report(r)
        self.assertEqual(d["contract_award_reference"],{"ambiguous_contract_key":2,"same_release_duplicate_key":1})
        self.assertEqual(d["histories"]["award"]["latest_explicit_status"],{"ambiguous":1})
        self.assertEqual(d["quality"]["awards_duplicate_keys"],1)
    def test_invalid_keys_and_lists(self):
        d=report(row("p","1",1,awards=None,contracts=[{},42,{"id":"c","awardID":42}]))
        self.assertEqual(d["quality"]["awards_invalid_list"],1)
        self.assertEqual(d["quality"]["contracts_invalid_key"],2)
        self.assertEqual(d["contract_award_reference"],{"missing_or_invalid_award_reference":1})
    def test_inventory_cutoff_duplicate_and_conflict(self):
        a=row("p","1",1,tender={})
        b=row("q","1",1,tender={})
        c=row("q","1",1,tender={"status":"active"})
        future=row("p","2",30,contracts=[{"id":"c"}])
        d=report(a,a,b,c,future,cutoff="2024-01-20T23:59:59Z")
        self.assertEqual(d["accepted_processes"],1)
        self.assertEqual(d["contract_version_count"],0)
        self.assertEqual(d["inventory"]["exact_duplicate"],1)
        self.assertEqual(d["inventory"]["quarantined_processes"],1)
    def test_no_raw_keys_or_values(self):
        d=report(row("secret-process","secret-release",1,tender={"status":"secret-status"},contracts=[{"id":"secret-contract","awardID":"secret-award","description":"secret-text"}]))
        self.assertNotIn("secret-",json.dumps(d))
        self.assertEqual(report()["accepted_processes"],0)
