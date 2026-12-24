import json
import math
import tempfile
import unittest
from pathlib import Path

import ezdxf
from pascal_bridge import export
from dxf_solid_pipeline import digest


def fixture(root, scale=1, closed=True, last=(0,200)):
    doc = ezdxf.new(units=4 if scale == 1 else 6)
    pts = [(10000+.6*x-.8*y, 20000+.8*x+.6*y)
           for x,y in [(0,0),(4000,0),(4000,200),last]]
    entity = doc.modelspace().add_lwpolyline([(x/scale,y/scale) for x,y in pts], close=closed)
    source = root / "test.dxf"
    doc.saveas(source)
    spec = dict(units="mm" if scale == 1 else "m", components=[
        dict(handle=entity.dxf.handle, id="Demo", base_mm=500,
             height_mm=2700, color=[1,1,1])])
    review = dict(dxf_sha256=digest(source), base_mm=500, storey_mm=3000,
                  site_bounds_mm=[0,0,30000,30000],
                  walls=dict(Demo=dict(axis_edge=0, thickness_mm=200)))
    return source, spec, review, pts


class BridgeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_rotated_roundtrip(self):
        ids = set()
        for scale in (1,1000):
            src, spec, review, pts = fixture(self.root, scale)
            out = self.root / str(scale)
            export(src, spec, review, out)
            self.assertEqual(digest(src), review["dxf_sha256"])
            raw = (out / "scene.pascal.json").read_text()
            self.assertNotIn("Demo", raw)
            nodes = json.loads(raw)["nodes"]
            meta = json.loads((out / "private-map.json").read_text())
            key, = nodes["level_eco"]["children"]
            ids.add(key)
            self.assertEqual(meta["walls"][key]["id"], "Demo")
            self.assertEqual(nodes["level_eco"]["baseElevation"], .5)
            w = nodes[key]
            length = math.dist(w["start"], w["end"])
            self.assertAlmostEqual(length, 4)
            self.assertAlmostEqual(length*w["thickness"]*w["height"], 2.16)
            ox,oy = meta["origin_xy_mm"]
            for point,(x,z),sign in zip(pts,[w["start"],w["end"],w["end"],w["start"]],[-1,-1,1,1]):
                half = sign*w["thickness"]*500
                self.assertLess(math.dist(point,[ox+x*1000-.8*half,oy-z*1000+.6*half]), .1)
            with self.assertRaises(FileExistsError):
                export(src, spec, review, out)
        self.assertEqual(len(ids), 1)

    def test_dwg_review_folder(self):
        from unittest.mock import patch
        from dwg_solid_pipeline import convert_dwg
        import shutil
        import sys

        src, spec, review, _ = fixture(self.root)
        dwg = self.root / "fixture.dwg"
        dwg.write_bytes(b"AC1015 synthetic test")
        def simulate(args, **kwargs):
            shutil.copyfile(src, args[2])
        with patch("dwg_solid_pipeline.subprocess.run", side_effect=simulate):
            result = convert_dwg(dwg, self.root, sys.executable)
        folder = Path(result["folder"])
        out = self.root / "accepted"
        export(folder, spec, review, out)
        meta = json.loads((out / "private-map.json").read_text())
        self.assertEqual(meta["dwg_sha256"], digest(dwg))
        with (folder / "review.dxf").open("ab") as stream:
            stream.write(b"changed")
        with self.assertRaisesRegex(ValueError, "mismatch"):
            export(folder, spec, review, self.root / "tampered")

    def test_rejections(self):
        for case in ("open","concave","wrong_axis","changed","units","missing","nan","duplicate","level"):
            with self.subTest(case=case):
                src,s,r,_ = fixture(self.root, closed=case!="open",
                                    last=(3000,50) if case=="concave" else (0,200))
                if case=="wrong_axis": r["walls"]["Demo"]["axis_edge"]=1
                if case=="changed": r["dxf_sha256"]="0"*64
                if case=="units": s["units"]="m"
                if case=="missing": r["walls"]={}
                if case=="nan": r["walls"]["Demo"]["thickness_mm"]=float("nan")
                if case=="duplicate": s["components"]*=2
                if case=="level": r["base_mm"]=0
                out = self.root / "invalid"
                with self.assertRaises(ValueError):
                    export(src,s,r,out)
                self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
