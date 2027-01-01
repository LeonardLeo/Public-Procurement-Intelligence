import unittest
from procurement.network import analyse_network
from procurement.cohort_study import metadata
from test_core import r
def buyer(row,key="b1"):
    row["buyer"]={"id":"b","identifier":{"scheme":"DEMO","id":key}}
    return row
def study(*rows):
    return analyse_network([{"releases":list(rows)}],"2024-12-31T23:59:59Z")
class NetworkTests(unittest.TestCase):
    def test_joint_not_allocated(self):
        a=buyer(r(suppliers=[{"identifier":{"scheme":"DEMO","id":"s1"}},{"identifier":{"scheme":"DEMO","id":"s2"}}]))
        d=study(a)
        self.assertEqual(d["supplier_resolution_counts"],{"multiple_supplier_entries":1})
        self.assertEqual(d["network_by_currency"]["GBP"]["edges"],0)
    def test_repeated_edge(self):
        d=study(buyer(r()),buyer(r(ocid="demo-2",amount=200)))
        g=d["network_by_currency"]["GBP"]
        self.assertEqual((g["edges"],g["graph_award_count"],g["both_identified_value"]),(1,2,"300"))
    def test_unresolved_buyer_separate(self):
        g=study(r())["network_by_currency"]["GBP"]
        self.assertEqual(g["supplier_allocated_value"],"100");self.assertEqual(g["both_identified_value"],"0")
    def test_cross_scheme_not_merged(self):
        a=buyer(r());b=buyer(r(ocid="demo-2",suppliers=[{"identifier":{"scheme":"OTHER","id":"s1"}}]))
        g=study(a,b)["network_by_currency"]["GBP"]
        self.assertEqual(g["edges"],2);self.assertEqual(g["top_supplier_share_allocated"],.5)
    def test_licence_classification(self):
        d=metadata([{"license":"https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/","version":"1.1","releases":[r()]}],"2024-01-01")
        self.assertEqual(d,{"ogl_v3_packages":1,"version_1_1_packages":1,"release_date_matches_window":1})
if __name__=="__main__":unittest.main()
