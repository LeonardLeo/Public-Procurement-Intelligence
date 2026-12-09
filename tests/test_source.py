import unittest,json
from procurement.source import acquire,checked_url,BASE,first_url,schema_inventory
def fake(doc):
    return doc,json.dumps(doc).encode()
class SourceTests(unittest.TestCase):
    def test_cursor_pagination(self):
        pages=iter([fake({"releases":[{"id":"a"}],"links":{"next":BASE+"?cursor=next"}}),fake({"releases":[{"id":"b"}],"links":{}})])
        docs,m=acquire("2024-06-03",fetch=lambda _:next(pages))
        self.assertEqual(len(docs),2);self.assertEqual(m["stop_reason"],"no_next_in_links")
        self.assertEqual(len(m["pages"][0]["sha256"]),64)
    def test_no_links_not_complete(self):
        _,m=acquire("2024-06-03",fetch=lambda _:fake({"releases":[]}))
        self.assertEqual(m["stop_reason"],"links_absent_unverified")
    def test_external_link(self):
        for x in ("https://evil.example/x","http://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search",BASE+"/other",BASE+"#fragment","https://www.contractsfinder.service.gov.uk@evil.example/Published/Notices/OCDS/Search"):
            with self.assertRaises(ValueError):checked_url(x)
    def test_loop(self):
        doc=fake({"releases":[],"links":{"next":first_url("2024-06-03")}})
        with self.assertRaises(ValueError):acquire("2024-06-03",fetch=lambda _:doc)
    def test_cap(self):
        _,m=acquire("2024-06-03",max_pages=1,fetch=lambda _:fake({"releases":[],"links":{"next":BASE+"?cursor=next"}}))
        self.assertEqual(m["stop_reason"],"page_cap")
    def test_schema_counts_no_names(self):
        d=schema_inventory([{"releases":[{"buyer":{"name":"Private fixture"},"tag":["award"],"awards":[{"status":"active","value":{"currency":"GBP"}}]}]}])
        self.assertEqual(d["award_statuses"],{"active":1});self.assertNotIn("Private fixture",json.dumps(d))
if __name__=="__main__":unittest.main()
