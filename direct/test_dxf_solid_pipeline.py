"""Synthetic DXF contracts; no real property files."""
import json
import http.client
import threading
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import ezdxf
from dxf_solid_pipeline import build, digest, inventory, prepare


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve(strict=True)
        self.source = self.root/"synthetic.dxf"
        self.doc = ezdxf.new("R2013", units=6)
        self.msp = self.doc.modelspace()

    def component(self, points, name="Wall", *, close=True, base=200, height=2700, **attrs):
        ent = self.msp.add_lwpolyline(points, close=close, dxfattribs={"layer": "FIXTURE", **attrs})
        return {"handle": ent.dxf.handle, "id": name, "base_mm": base,
                "height_mm": height, "color": [.6,.3,.2]}

    def spec(self, *components):
        self.doc.saveas(self.source)
        return {"units": "m", "components": list(components)}

    def legacy_component(self, points, name="LegacyWall", *, close=True, base=0, height=2700, **attrs):
        entity = self.msp.add_polyline2d(points, close=close, dxfattribs={"layer": "LEGACY", **attrs})
        return {"handle": entity.dxf.handle, "id": name, "base_mm": base,
                "height_mm": height, "color": [.6,.3,.2]}

    def test_legacy_2d_polygon_matches_lwpolyline(self):
        points = [(100,200),(104,200),(104,201),(102,201),(102,203),(100,203)]
        a = self.component(points, "Modern", base=0)
        b = self.legacy_component(points, "Legacy")
        spec = self.spec(a,b)
        sha = digest(self.source)
        candidates = {c["handle"]:c for c in inventory(self.source)["candidate_handles"]}
        self.assertEqual(candidates[b["handle"]]["entity_type"],"POLYLINE")
        plan = prepare(self.source,spec)
        self.assertEqual(plan["parts"][1]["entity_type"],"POLYLINE")
        for k in ("points_mm","area_mm2","bounds_mm"):
            self.assertEqual(plan["parts"][0][k],plan["parts"][1][k])
        self.assertEqual(digest(self.source),sha)

    def test_legacy_r12_unitless(self):
        self.doc = ezdxf.new("R12")
        self.msp = self.doc.modelspace()
        spec = self.spec(self.legacy_component([(0,0),(500,0),(500,200),(0,200)]))
        spec["units"] = "mm"
        plan = prepare(self.source,spec)
        self.assertEqual(plan["unit_header"],0)
        self.assertEqual(plan["parts"][0]["area_mm2"],100000)

    def test_legacy_reject_3d_and_open(self):
        entity = self.msp.add_polyline3d([(0,0,0),(1,0,0),(1,1,0)],close=True)
        c = {"handle":entity.dxf.handle,"id":"ThreeD","base_mm":0,"height_mm":100,"color":[1,1,1]}
        open_profile = self.legacy_component([(0,0),(1,0),(1,1)],close=False)
        for item in (c,open_profile):
            with self.subTest(handle=item["handle"]):
                spec = self.spec(item)
                self.assertNotIn(item["handle"],[e["handle"] for e in inventory(self.source)["candidate_handles"]])
                with self.assertRaisesRegex(ValueError,"closed"):
                    prepare(self.source,spec)

    def test_legacy_reject_bulges_and_widths(self):
        for key in ("bulge","start_width","end_width"):
            with self.subTest(key=key):
                c = self.legacy_component([(0,0),(1,0),(1,1)])
                setattr(self.doc.entitydb[c["handle"]].vertices[0].dxf,key,.25)
                with self.assertRaisesRegex(ValueError,"Bulges and variable widths"):
                    prepare(self.source,self.spec(c))
        c = self.legacy_component([(0,0),(1,0),(1,1)],default_start_width=.2)
        with self.assertRaisesRegex(ValueError,"width"):
            prepare(self.source,self.spec(c))

    def test_legacy_reject_fitted_curve(self):
        c = self.legacy_component([(0,0),(1,0),(1,1)],flags=2)
        with self.assertRaisesRegex(ValueError,"Fitted"):
            prepare(self.source,self.spec(c))

    def test_legacy_reject_nonzero_elevation(self):
        c = self.legacy_component([(0,0),(1,0),(1,1)],elevation=(0,0,1))
        with self.assertRaisesRegex(ValueError,"zero elevation"):
            prepare(self.source,self.spec(c))
        c = self.legacy_component([(0,0),(1,0),(1,1)])
        self.doc.entitydb[c["handle"]].vertices[0].dxf.location = (0,0,1)
        with self.assertRaisesRegex(ValueError,"zero elevation"):
            prepare(self.source,self.spec(c))

    def test_reject_dxf_thickness(self):
        for create in (self.component,self.legacy_component):
            with self.subTest(kind=create.__name__):
                c = create([(0,0),(1,0),(1,1)],thickness=1)
                with self.assertRaisesRegex(ValueError,"thickness"):
                    prepare(self.source,self.spec(c))

    def test_concave_polygon_scale_origin(self):
        c = self.component([(100,200),(104,200),(104,201),(102,201),(102,203),(100,203)])
        self.msp.add_text("NOT A SOLID")
        spec = self.spec(c)
        sha = digest(self.source)
        inv = inventory(self.source)
        plan = prepare(self.source, spec)
        self.assertEqual(inv["candidate_handles"][0]["handle"], c["handle"])
        self.assertEqual(plan["origin_xy_mm"], [100000,200000])
        self.assertEqual(plan["parts"][0]["area_mm2"], 8000000)
        self.assertEqual(plan["parts"][0]["bounds_mm"], [[0,0,200],[4000,3000,2900]])
        self.assertEqual(plan["unselected_modelspace_entities"],1)
        self.assertEqual(digest(self.source),sha)

    def test_reject_units_mismatch(self):
        c = self.component([(0,0),(1,0),(1,1),(0,1)])
        spec = self.spec(c)
        spec["units"]="mm"
        with self.assertRaisesRegex(ValueError,"INSUNITS"):
            prepare(self.source,spec)

    def test_reject_open_profile(self):
        spec = self.spec(self.component([(0,0),(1,0),(1,1)],close=False))
        with self.assertRaisesRegex(ValueError,"closed"):
            prepare(self.source,spec)

    def test_reject_self_crossing(self):
        spec = self.spec(self.component([(0,0),(1,1),(0,1),(1,0)]))
        with self.assertRaisesRegex(ValueError,"Self-intersecting"):
            prepare(self.source,spec)

    def test_reject_bulge(self):
        c=self.component([(0,0),(1,0),(1,1)])
        self.doc.entitydb[c["handle"]].set_points([(0,0,.25),(1,0,0),(1,1,0)],format="xyb")
        with self.assertRaisesRegex(ValueError,"Bulges"):
            prepare(self.source,self.spec(c))

    def test_reject_duplicate_id_or_handle(self):
        a=self.component([(0,0),(1,0),(1,1)],"Wall")
        b=self.component([(2,0),(3,0),(3,1)],"wall")
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            prepare(self.source,self.spec(a,b))

    def test_reject_block_handle(self):
        block=self.doc.blocks.new("B")
        entity=block.add_lwpolyline([(0,0),(1,0),(1,1)],close=True)
        c={"handle":entity.dxf.handle,"id":"Wall","base_mm":0,"height_mm":100,"color":[1,1,1]}
        with self.assertRaisesRegex(ValueError,"modelspace"):
            prepare(self.source,self.spec(c))

    def test_reject_width(self):
        spec=self.spec(self.component([(0,0),(1,0),(1,1)],const_width=.1))
        with self.assertRaisesRegex(ValueError,"width"):
            prepare(self.source,spec)

    def test_approved_unitless(self):
        self.doc.units=0
        p=self.spec(self.component([(0,0),(1,0),(1,1),(0,1)]))
        self.assertEqual(prepare(self.source,p)["unit_header"],0)

    def test_millimetres_and_reversed_winding(self):
        self.doc.units=4
        spec=self.spec(self.component([(0,0),(0,200),(500,200),(500,0)]))
        spec["units"]="mm"
        self.assertEqual(prepare(self.source,spec)["parts"][0]["area_mm2"],100000)

    def test_reject_nonzero_elevation(self):
        spec=self.spec(self.component([(0,0),(1,0),(1,1)],elevation=1))
        with self.assertRaisesRegex(ValueError,"zero elevation"):
            prepare(self.source,spec)

    def test_reject_invalid_color(self):
        c=self.component([(0,0),(1,0),(1,1)])
        c["color"]=[1,0,2]
        with self.assertRaisesRegex(ValueError,"Numeric"):
            prepare(self.source,self.spec(c))

    def test_failed_engine_not_visible(self):
        spec=self.spec(self.component([(0,0),(1,0),(1,1)]))
        with patch("dxf_solid_pipeline.run_engine") as run:
            with self.assertRaisesRegex(RuntimeError,"Missing CAD output"):
                build(self.source,spec,self.root,"fake-freecad","fake-blender")
            self.assertEqual(run.call_count,1)
        self.assertEqual(list(self.root.glob("job-*")),[])
        self.assertEqual(len(list(self.root.glob(".dxf-solid-*"))),1)

    @unittest.skipUnless(os.environ.get("ECOBLEND_TEST_ENGINES")=="1","Explicit engine smoke opt-in")
    def test_real_engines_pipeline(self):
        freecad=os.environ.get("ECOBLEND_FREECAD") or shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
        blender=os.environ.get("ECOBLEND_BLENDER") or shutil.which("blender")
        self.assertTrue(freecad and blender, "Engine smoke requested, but engines unavailable")
        a=self.component([(0,0),(4,0),(4,1),(2,1),(2,3),(0,3)],"ConcaveWall")
        b=self.legacy_component([(6,1),(7,1),(7,2),(6,2)],"Column",base=50,height=3000)
        spec=self.spec(a,b)
        sha=digest(self.source)
        result=build(self.source,spec,self.root,freecad,blender)
        self.assertEqual(result["components"],2)
        self.assertTrue(result["cad"]["step_reopened"])
        self.assertTrue(result["visual"]["reimported"])
        self.assertEqual(digest(self.source),sha)
        target=Path(result["folder"])
        self.assertTrue((target/"demo.glb").is_file())
        self.assertEqual(json.loads((target/"studio_project.json").read_text())["state"],"active")
        self.assertAlmostEqual(result["cad"]["components"][0]["volume_mm3"],21600000000,places=2)
        self.assertAlmostEqual(result["visual"]["components"][1]["bounds_m"][1][2],3.05,places=4)
        # Smoke the existing gallery HTTP contract without launching a browser.
        import gallery_v0916 as gallery
        with patch.object(gallery,"ROOT",self.root):
            self.assertEqual(gallery.project(result["project"]).resolve(), target.resolve())
            self.assertIn(result["project"],[row["id"] for row in gallery.catalog()])
            with gallery.ThreadingHTTPServer(("127.0.0.1",0),gallery.Handler) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                connection=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=5)
                try:
                    headers={"Host":"127.0.0.1:8788"}
                    connection.request("GET","/api/projects",headers=headers)
                    response=connection.getresponse()
                    self.assertEqual(response.status,200)
                    listing=json.loads(response.read())
                    self.assertIn(result["project"],[row["id"] for row in listing["projects"]])
                    connection.request("GET",f'/model/{result["project"]}/demo.glb',headers=headers)
                    response=connection.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertEqual(response.getheader("Content-Type"),"model/gltf-binary")
                    self.assertEqual(response.read(),(target/"demo.glb").read_bytes())
                finally:
                    connection.close()
                    server.shutdown()
                    thread.join(timeout=5)



if __name__=="__main__":
    unittest.main()
