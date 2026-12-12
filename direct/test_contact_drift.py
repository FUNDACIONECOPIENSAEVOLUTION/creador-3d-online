import unittest, math
from contact_drift import contact_drift

class ContactDriftTest(unittest.TestCase):
    def test_stationary(self):
        r=contact_drift([(0,1,2,3),(.1,1,2,3),(.2,1,2,3)])
        self.assertEqual(r["horizontal_peak_m"],0)
        self.assertEqual(r["horizontal_path_m"],0)
    def test_sliding_and_return(self):
        r=contact_drift([(0,0,0,0),(.5,.03,.04,.01),(1,0,0,0)])
        self.assertAlmostEqual(r["horizontal_peak_m"],.05)
        self.assertAlmostEqual(r["horizontal_path_m"],.10)
        self.assertEqual(r["horizontal_end_m"],0)
        self.assertAlmostEqual(r["vertical_range_m"],.01)
    def test_bad_samples(self):
        for rows in ([],[(0,1,2,3)],[(0,0,0,0),(0,1,1,1)],[(0,0,0,0),(1,math.nan,0,0)]):
            with self.assertRaises(ValueError):
                contact_drift(rows)
if __name__=="__main__": unittest.main()
