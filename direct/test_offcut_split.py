import unittest
from offcut_inventory import connect,split_consumed,transition
class SplitTests(unittest.TestCase):
    def test_split_and_rollback(self):
        db=connect(":memory:")
        try:
            with db:
                db.execute("INSERT INTO offcuts(id,plan_sha256,profile,predicted_um,measured_um,material_grade,batch,location,inspector,status) VALUES(?,?,?,?,?,?,?,?,?,'available')",("parent","source","[]",2500000,2500000,"A500","B1","Rack","Inspector"))
            transition(db,"parent","reserve","P1","Inspector")
            with self.assertRaises(ValueError):split_consumed(db,"parent","P1","Inspector","1200","3","1298","Rack")
            self.assertEqual(db.execute("SELECT status FROM offcuts WHERE id='parent'").fetchone()[0],"reserved")
            child=split_consumed(db,"parent","P1","Inspector","1200","3","1297","Rack")
            self.assertEqual(db.execute("SELECT status,measured_um,batch FROM offcuts WHERE id=?",(child,)).fetchone(),("available",1297000,"B1"))
            self.assertEqual(db.execute("SELECT status FROM offcuts WHERE id='parent'").fetchone()[0],"consumed")
            with self.assertRaises(ValueError):split_consumed(db,"parent","P1","Inspector","1200","3","1297","Rack")
            self.assertEqual(db.execute("SELECT COUNT(*) FROM offcuts").fetchone()[0],2)
        finally:db.close()
if __name__=="__main__":unittest.main()
