import copy,unittest
from procurement.compiler import compile_process,compile_packages,version_process
def scalar(t):return {"type":[t,"null"]}
ITEM={"type":"object","properties":{"id":{"type":["string","integer"]},"name":scalar("string"),"amount":scalar("number")}}
SCHEMA={"properties":{"ocid":scalar("string"),"id":{"omitWhenMerged":True},"date":{"omitWhenMerged":True},"tag":{"omitWhenMerged":True},
    "tender":{"type":["object","null"],"properties":{"title":scalar("string"),"items":{"type":"array","items":{"$ref":"#/definitions/Item"}},"methods":{"type":"array","items":{"type":"string"}}}},
    "awards":{"type":"array","items":{"$ref":"#/definitions/Item"}},"whole":{"type":"array","wholeListMerge":True,"items":{"$ref":"#/definitions/Item"}}},
    "definitions":{"Item":ITEM}}
def r(n,**fields):return {"ocid":"p","id":str(n),"date":f"2024-01-{n:02}T00:00:00Z","tag":["tender"],**fields}
def merge(*rows):return compile_process(list(rows),SCHEMA,"2024-01-31T00:00:00Z")
class CompilerTests(unittest.TestCase):
    def test_keyed_merge_and_null(self):
        d=merge(r(1,tender={"title":"a","items":[{"id":1,"name":"x","amount":2}]}),r(2,tender={"items":[{"id":1,"name":None},{"id":"1","amount":3}]}))
        self.assertEqual(d["tender"],{"title":"a","items":[{"id":1,"amount":2},{"id":"1","amount":3}]})
    def test_whole_list_and_empty(self):
        a=r(1,tender={"methods":["a"],"items":[{"id":1}]},whole=[{"id":1}])
        b=r(2,tender={"methods":[],"items":[]},whole=[])
        self.assertEqual(merge(a,b)["tender"],{"methods":[],"items":[{"id":1}]})
        self.assertEqual(merge(a,b)["whole"],[])
    def test_object_delete_and_reintroduction(self):
        d=merge(r(1,tender={"title":"a","methods":["x"]}),r(2,tender=None),r(3,tender={"title":"b"}))
        self.assertEqual(d["tender"],{"title":"b"})
    def test_ties_conflicts_and_unknown_field(self):
        a=r(1);b=r(1);b["id"]="other"
        for rows in ([a,b],[a,r(1,tender={})],[r(1,unknown=1)],[r(1,awards=[{"id":1},{"id":1}])],[r(1,tender="bad")]):
            with self.assertRaises(ValueError):merge(*rows)
    def test_cutoff_metadata_duplicate_order(self):
        a=r(1,tender={"title":"a"});b=r(2,tender={"title":"b"})
        before=copy.deepcopy([a,b])
        x=compile_process([b,a,a],SCHEMA,a["date"])
        self.assertEqual(x["tender"],{"title":"a"});self.assertEqual(x["tag"],["compiled"])
        self.assertEqual(x["id"],"p-"+a["date"]);self.assertEqual([a,b],before)
    def test_package_version_and_extension_refused(self):
        for p in ({"version":"1.0","releases":[r(1)]},{"version":"1.1","extensions":["x"],"releases":[r(1)]}):
            with self.assertRaises(ValueError):compile_packages([p],SCHEMA,"2024-01-31T00:00:00Z")
        self.assertEqual(len(compile_packages([{"version":"1.1","releases":[r(1)]}],SCHEMA,"2024-01-31T00:00:00Z")),1)

    def test_versioned_values_and_array_keys(self):
        a=r(1,tender={"title":"a","items":[{"id":1,"name":"x"}]})
        b=r(2,tender={"title":"a","items":[{"id":1,"name":None}]})
        d=version_process([b,a],SCHEMA,b["date"])
        self.assertEqual(d["ocid"],"p")
        self.assertEqual(len(d["tender"]["title"]),1)
        self.assertEqual(d["tender"]["items"][0]["id"],1)
        self.assertEqual([x["value"] for x in d["tender"]["items"][0]["name"]],["x",None])
        self.assertEqual(d["tender"]["items"][0]["name"][-1]["releaseID"],"2")
    def test_versioned_structured_null_fails_closed(self):
        a=r(1,tender={"title":"a"});b=r(2,tender=None)
        self.assertNotIn("tender",merge(a,b))
        with self.assertRaisesRegex(ValueError,"structured null"):version_process([a,b],SCHEMA,b["date"])

    def test_reviewed_reference_tie_order_is_explicit(self):
        a=r(1,tender={"title":"a"});b=r(1,tender={"title":"b"});b["id"]="b"
        with self.assertRaisesRegex(ValueError,"timestamp"):compile_process([a,b],SCHEMA,a["date"])
        d=compile_process([a,b],SCHEMA,a["date"],reviewed_equal_date_order=True)
        self.assertEqual(d["tender"]["title"],"b")
        v=version_process([a,b],SCHEMA,a["date"],reviewed_equal_date_order=True)
        self.assertEqual([x["value"] for x in v["tender"]["title"]],["a","b"])

    def test_literal_arrays_validate_nested_fields_and_types(self):
        for fields in ({"whole":[{"id":1,"amount":"bad"}]},{"whole":[{"id":1,"unknown":True}]},{"tender":{"methods":[123]}}):
            with self.assertRaises(ValueError):merge(r(1,**fields))
    def test_empty_package_still_checks_cutoff(self):
        with self.assertRaises(ValueError):compile_packages([],SCHEMA,"2024-01-01")

    def test_annotation_ref_and_missing_ref_rejected(self):
        for ref in ("#/default", "#/definitions/missing", "#/properties", "#/definitions/Item/properties"):
            schema=copy.deepcopy(SCHEMA)
            schema["default"]={"type":"string"}
            schema["properties"]["extension"]={"$ref":ref}
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                compile_process([r(1,extension="test")],schema,"2024-01-31T00:00:00Z")

    def test_duplicate_release_tags_refused(self):
        with self.assertRaises(ValueError):
            merge(r(1,tag=["tender","tender"]))


    def test_root_reference_compiled_and_versioned(self):
        schema={"$ref":"#/definitions/Root","definitions":{"Root":copy.deepcopy(SCHEMA)}}
        schema["definitions"]["Item"]=ITEM
        row=r(1,tender={"items":[{"id":1,"name":"x"}]})
        expected=compile_process([row],SCHEMA,row["date"])
        self.assertEqual(compile_process([row],schema,row["date"]),expected)
        self.assertEqual(version_process([row],schema,row["date"]),version_process([row],SCHEMA,row["date"]))

    def test_reference_encoded_pointer_and_cycles(self):
        schema=copy.deepcopy(SCHEMA)
        schema["definitions"]["A/B ~"]=scalar("string")
        schema["properties"]["extension"]={"$ref":"#/definitions/A~1B%20~0"}
        self.assertEqual(compile_process([r(1,extension="yes")],schema,r(1)["date"])["extension"],"yes")
        for ref in ("#/definitions/A%ZZ","#/definitions/A~2","#/definitions/A%FF","#/definitions/Loop"):
            bad=copy.deepcopy(schema)
            bad["definitions"]["Loop"]={"$ref":"#/definitions/%4Coop"}
            bad["properties"]["extension"]={"$ref":ref}
            with self.subTest(ref=ref),self.assertRaises(ValueError):
                compile_process([r(1,extension="yes")],bad,r(1)["date"])

    def test_package_optimised_path_preserves_both_outputs(self):
        rows=[r(1,tender={"items":[{"id":1,"name":"x"}]}),r(2,tender={"items":[{"id":1,"amount":4}]})]
        cutoff=rows[1]["date"]
        records=compile_packages([{"version":"1.1","releases":rows[::-1]}],SCHEMA,cutoff,versioned=True)
        self.assertEqual(records,[{"ocid":"p","compiledRelease":compile_process(rows,SCHEMA,cutoff),"versionedRelease":version_process(rows,SCHEMA,cutoff)}])
