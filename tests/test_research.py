import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from procurement.research import load_histories,preflight,compare_records
from scripts.predictive_check import fixture,ASOF,SPLIT
from test_compiler import SCHEMA,r,merge
from procurement.compiler import version_process
class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
    def write(self,name,doc):
        p=self.folder/name;p.write_text(json.dumps(doc));return p
    def test_record_package_preflight_and_fingerprints(self):
        rows=fixture()[0]["releases"]
        records=[{"ocid":rows[i]["ocid"],"releases":rows[i:i+2]} for i in range(0,len(rows),2)]
        path=self.write("private-history.json",{"version":"1.1","records":records})
        with patch("urllib.request.urlopen",side_effect=AssertionError("Unexpected network")):
            p,r,m=load_histories([path]);report,_=preflight(p,ASOF,SPLIT)
        self.assertEqual(len(r),360);self.assertEqual(m[0]["releases"],720)
        self.assertEqual(report["partitions"],{"train":240,"test":120})
        self.assertTrue(report["training_eligible"])
        self.assertNotIn("fiction-model",json.dumps(report))
    def test_linked_mixed_or_compiled_inputs_rejected(self):
        good={"ocid":"p","releases":[r(1)]}
        for bad in ({"ocid":"p","releases":[{"url":"https://example.invalid"}]},
                    {"ocid":"p","releases":[{**r(1),"tag":["compiled"]}]},
                    {"ocid":"other","releases":[r(1)]}):
            with self.assertRaises(ValueError):load_histories([self.write("bad.json",{"records":[bad]})])
        with self.assertRaises(ValueError):load_histories([self.write("bad.json",{"records":[good,good]})])
    def test_reference_comparison_reconciles_and_rejects(self):
        rows=[r(1,tender={"title":"a"}),r(2,tender={"title":"b"})]
        record={"ocid":"p","releases":rows,"compiledRelease":merge(*rows),"versionedRelease":version_process(rows,SCHEMA,rows[-1]["date"])}
        def counts(rec,version="1.1",ext=False,cutoff=ASOF):
            return compare_records([(rec,version,ext)],SCHEMA,cutoff)["counts"]
        self.assertEqual(counts(record)["compiled_exact_match"],1)
        self.assertEqual(counts(record)["versioned_exact_match"],1)
        bad=copy.deepcopy(record);bad["compiledRelease"]["tender"]["title"]="different"
        self.assertEqual(counts(bad)["compiled_difference"],1)
        self.assertEqual(counts(record,version="1.0")["unsupported_version_or_extensions"],1)
        self.assertEqual(counts(record,cutoff=rows[0]["date"])["reference_cutoff_incompatible"],1)
    def test_preflight_cli_does_not_train_by_default(self):
        p=self.write("example.json",fixture()[0])
        out=subprocess.run([sys.executable,"-m","procurement.research","--as-of",ASOF,"--split",SPLIT,str(p)],capture_output=True,text=True,check=True)
        result=json.loads(out.stdout)
        self.assertTrue(result["preflight"]["training_eligible"])
        self.assertNotIn("evaluation",result);self.assertNotIn(str(p),out.stdout)
    def test_aggregate_cli_strict_input(self):
        p=self.folder/"bad.json";p.write_text('{"releases":[],"releases":[]}')
        out=subprocess.run([sys.executable,"-m","procurement","--as-of",ASOF,str(p)],capture_output=True,text=True)
        self.assertEqual(out.returncode,2);self.assertNotIn(str(p),out.stderr)
    def test_empty_preflight_is_ineligible(self):
        report,_=preflight([{"releases":[]}],ASOF,SPLIT)
        self.assertFalse(report["training_eligible"])

    def test_reference_only_cli_and_schema_fingerprint(self):
        rows=[r(1,tender={"title":"a"}),r(2,tender={"title":"b"})]
        record={"ocid":"p","releases":rows,"compiledRelease":merge(*rows)}
        p=self.write("records.json",{"version":"1.1","records":[record]})
        schema=self.write("schema.json",SCHEMA)
        out=subprocess.run([sys.executable,"-m","procurement.research","--as-of",ASOF,"--schema",str(schema),str(p)],capture_output=True,text=True,check=True)
        d=json.loads(out.stdout)
        self.assertNotIn("preflight",d);self.assertNotIn("evaluation",d)
        self.assertEqual(d["reference_comparison"]["counts"]["compiled_exact_match"],1)
        import hashlib
        self.assertEqual(d["schema_sha256"],hashlib.sha256(schema.read_bytes()).hexdigest())
    def test_mixed_package_populations_refused(self):
        a=self.write("records.json",{"records":[{"ocid":"p","releases":[r(1)]}]})
        b=self.write("releases.json",{"releases":[r(1)]})
        with self.assertRaisesRegex(ValueError,"populations"):load_histories([a,b])
    def test_json_boolean_not_equal_to_number_in_reference(self):
        rows=[r(1,awards=[{"id":"a","amount":1}])]
        d=merge(*rows);d["awards"][0]["amount"]=True
        record={"ocid":"p","releases":rows,"compiledRelease":d}
        self.assertEqual(compare_records([(record,"1.1",False)],SCHEMA,ASOF)["counts"]["compiled_difference"],1)
