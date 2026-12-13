import unittest,json
from decimal import Decimal
from offcut_reuse_proposal import propose
class ReuseTests(unittest.TestCase):
    def test_eligibility_and_capacity(self):
        sig=json.dumps(["tube","ROUND"],sort_keys=True)
        groups={"A":(Decimal(6000),Decimal(3),Decimal(10),sig)}
        cfg={"groups":[{"id":"A","required_grade":"A500","approved_batches":["B1"]}]}
        base=dict(profile=sig,material_grade="A500",batch="B1",status="available",measured_um=2500000)
        stock=[dict(base,id="valid"),dict(base,id="reserved",status="reserved"),dict(base,id="wrong",batch="B2")]
        r=propose("CUT\tA\tP1\t1200\t1\nCUT\tA\tP2\t1200\t1\nCUT\tA\tP3\t100\t1",groups,cfg,stock)
        self.assertEqual([x["offcut_id"] for x in r["assignments"]],["valid","valid"])
        self.assertEqual(r["stock_used"][0]["remaining_um"],74000)
        self.assertEqual(r["unmatched"][0]["piece_id"],"P3")
        self.assertFalse(r["inventory_reserved"])
if __name__=="__main__":unittest.main()
