import copy
import math
import unittest

from roof_timber import layout

# Synthetic, deliberately unrelated to any specific property.
def example():
    return {
        "schema": "ecoblend.roof-timber.v1", "roof_module_id": "synthetic-roof",
        "revision": "r1", "units": "mm", "reviewed_geometry": True,
        "rectangular_facet": {
            "eave_start_mm": [100, 200, 300], "eave_end_mm": [2500, 200, 300],
            "horizontal_run_mm": 1800, "slope_percent": 25,
            "uphill_side": 1, "max_spacing_mm": 600, "rafter_section_mm": [45, 95],
        },
        "reviewed_support_members": [{
            "id": "support-1", "role": "perimeter_beam", "start_mm": [100, 200, 200],
            "end_mm": [2500, 200, 200], "section_mm": [85, 170], "width_axis": [0,1,0],
        }],
    }


class TimberTest(unittest.TestCase):
    def test_separate_layer_and_inputs_preserved(self):
        s = example()
        before = copy.deepcopy(s)
        p = layout(s)
        self.assertEqual(s, before)
        self.assertEqual(p["layer"], "timber_structure")
        self.assertFalse(p["roof_covering_included"])
        self.assertFalse(p["structural_design_verified"])
        self.assertEqual(p["placement"], "local_only")
        self.assertEqual(p["rafter_count"], 5)
        self.assertEqual(p["member_count"], 6)

    def test_dimensions_and_ends(self):
        p = layout(example())
        rafters = p["members"][:5]
        self.assertEqual([r["start_mm"][0] for r in rafters], [100,700,1300,1900,2500])
        self.assertEqual(rafters[0]["end_mm"], [100,2000,750])
        self.assertAlmostEqual(rafters[0]["length_mm"], math.hypot(1800,450))
        self.assertEqual(rafters[0]["section_mm"], [45,95])
        self.assertEqual(p["members"][-1]["role"], "perimeter_beam")

    def test_last_edge_on_nonmultiple(self):
        s = example()
        s["rectangular_facet"]["eave_end_mm"] = [2400,200,300]
        p = layout(s)
        x = [r["start_mm"][0] for r in p["members"][:p["rafter_count"]]]
        self.assertEqual(x[-1], 2400)
        self.assertTrue(all(0 < b-a <= 600 for a,b in zip(x,x[1:])))

    def test_rotated_eave_and_side(self):
        s = example()
        f = s["rectangular_facet"]
        f["eave_end_mm"] = [100,2600,300]
        f["uphill_side"] = -1
        r = layout(s)["members"][0]
        self.assertEqual(r["end_mm"], [1900,200,750])
        self.assertEqual(r["width_axis"], [0,1,0])
        self.assertAlmostEqual(sum(a*b for a,b in zip(r["width_axis"],r["depth_axis"])),0)

    def test_deterministic(self):
        self.assertEqual(layout(example()),layout(example()))

    def test_review_and_units(self):
        for key, value in [("reviewed_geometry",False),("units","m"),("roof_module_id","../bad")]:
            s = example(); s[key] = value
            with self.assertRaises(ValueError):
                layout(s)

    def test_bad_dimensions(self):
        for key,value in [("max_spacing_mm",0),("slope_percent",float("nan")),
                          ("horizontal_run_mm",-2),("uphill_side",True),
                          ("rafter_section_mm",[0,100]),("eave_end_mm",[100,200,300]),
                          ("eave_end_mm",[2500,200,301])]:
            s = example(); s["rectangular_facet"][key] = value
            with self.assertRaises(ValueError):
                layout(s)

    def test_support_duplicate_and_axis(self):
        for key,value in [("id","rafter-0001"),("width_axis",[1,0,0]),("role","unknown")]:
            s = example(); s["reviewed_support_members"][0][key] = value
            with self.assertRaises(ValueError):
                layout(s)

    def test_bound_on_member_count(self):
        s = example(); s["rectangular_facet"]["max_spacing_mm"] = .11
        with self.assertRaises(ValueError):
            layout(s)


if __name__ == "__main__":
    unittest.main()
