import unittest,json
from procurement.source import acquire,checked_url,BASE,first_url,schema_inventory,decode_package,MIN_REQUEST_INTERVAL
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
    def test_strict_package_decoding(self):
        for raw in (b'{"releases":[],"releases":[]}',b'{"releases":[NaN]}',b'{"releases":[Infinity]}',b'[]'):
            with self.assertRaises(ValueError):decode_package(raw)
    def test_malformed_next_rejected(self):
        for link in (0,False,[],{},""," "):
            with self.assertRaises(ValueError):
                acquire("2024-06-03",fetch=lambda _:fake({"releases":[],"links":{"next":link}}))
    def test_live_fetch_spacing_and_throttle_stop(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        calls=[];pauses=[]
        def request(url):
            calls.append(url)
            if len(calls)==1:return fake({"releases":[],"links":{"next":BASE+"?cursor=next"}})
            raise HTTPError(url,429,"",{},None)
        with patch("procurement.source.request_page",request):
            with self.assertRaises(HTTPError):acquire("2024-06-03",pause=pauses.append)
        self.assertEqual(len(calls),2)
        self.assertEqual(pauses,[MIN_REQUEST_INTERVAL])
if __name__=="__main__":unittest.main()
