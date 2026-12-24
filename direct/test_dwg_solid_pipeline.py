"""Synthetic DWG bridge contracts; real LibreDWG and CAD engines are opt-in."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import ezdxf
from dxf_solid_pipeline import digest
from dwg_solid_pipeline import build_review, convert_dwg, plan_review


class DWGTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.original = self.root / "source with spaces.dwg"
        self.original.write_bytes(b"AC1015 synthetic subprocess fixture; not a real DWG")
        self.original_sha = digest(self.original)

    def make_dxf(self, output):
        doc = ezdxf.new("R2000", units=4)
        doc.modelspace().add_lwpolyline([(0,0),(1000,0),(1000,500),(0,500)], close=True)
        doc.saveas(output)

    def fake_converter(self, args, **kwargs):
        self.assertEqual(args[1], "-o")
        self.assertNotEqual(Path(args[3]), self.original)
        self.assertEqual(digest(Path(args[3])), self.original_sha)
        self.assertEqual(kwargs["timeout"], 180)
        self.assertTrue(kwargs["check"])
        self.make_dxf(Path(args[2]))

    def convert_fixture(self):
        with patch("dwg_solid_pipeline.subprocess.run", side_effect=self.fake_converter):
            return convert_dwg(self.original, self.root, sys.executable)

    def selection(self, result):
        candidate = result["inventory"]["candidate_handles"][0]
        return {"units":"mm", "components":[{"handle":candidate["handle"],"id":"Wall",
                    "base_mm":0,"height_mm":2500,"color":[.6,.4,.2]}]}

    def test_conversion_review_and_provenance(self):
        result = self.convert_fixture()
        folder = Path(result["folder"])
        self.assertEqual(result["status"],"review_required")
        self.assertEqual(result["dwg_sha256"],self.original_sha)
        self.assertEqual(digest(self.original),self.original_sha)
        self.assertEqual(digest(folder/"review.dxf"),result["dxf_sha256"])
        self.assertFalse((folder/"input.dwg").exists())
        self.assertFalse(list(self.root.glob("job-*")))
        self.assertEqual(len(result["inventory"]["candidate_handles"]),1)
        plan = plan_review(folder,self.selection(result),result["dxf_sha256"])
        self.assertEqual(plan["parts"][0]["area_mm2"],500000)
        self.assertEqual(plan["dwg_import"]["dwg_sha256"],self.original_sha)

    def test_wrong_digest_and_tampered_dxf(self):
        result = self.convert_fixture()
        folder = Path(result["folder"])
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            plan_review(folder,self.selection(result),"0"*64)
        with (folder/"review.dxf").open("ab") as stream:
            stream.write(b"changed")
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            plan_review(folder,self.selection(result),result["dxf_sha256"])

    def test_invalid_header(self):
        self.original.write_bytes(b"not DWG")
        with self.assertRaisesRegex(ValueError,"DWG header"):
            convert_dwg(self.original,self.root,sys.executable)

    def test_converter_failure(self):
        with patch("dwg_solid_pipeline.subprocess.run",side_effect=subprocess.CalledProcessError(1,["fixture"])):
            with self.assertRaisesRegex(RuntimeError,"Unpublished local DWG"):
                convert_dwg(self.original,self.root,sys.executable)
        self.assertEqual(digest(self.original),self.original_sha)
        self.assertFalse(list(self.root.glob("dwg-review-*")))
        self.assertFalse(list(self.root.glob(".dwg-import-*/input.dwg")))

    def test_converter_timeout(self):
        with patch("dwg_solid_pipeline.subprocess.run",side_effect=subprocess.TimeoutExpired(["fixture"],180)):
            with self.assertRaisesRegex(RuntimeError,"Unpublished local DWG"):
                convert_dwg(self.original,self.root,sys.executable)
        self.assertFalse(list(self.root.glob("dwg-review-*")))

    def test_conversion_rejects_modified_copy(self):
        def corrupt(args, **kwargs):
            self.fake_converter(args, **kwargs)
            Path(args[3]).write_bytes(b"converter changed its copy")
        with patch("dwg_solid_pipeline.subprocess.run",side_effect=corrupt):
            with self.assertRaisesRegex(RuntimeError,"DWG changed during conversion"):
                convert_dwg(self.original,self.root,sys.executable)
        self.assertEqual(digest(self.original),self.original_sha)
        self.assertFalse(list(self.root.glob("dwg-review-*")))

    def test_conversion_rejects_invalid_dxf(self):
        def broken(args, **kwargs):
            Path(args[2]).write_bytes(b"not a DXF")
        with patch("dwg_solid_pipeline.subprocess.run",side_effect=broken):
            with self.assertRaisesRegex(RuntimeError,"Unpublished local DWG"):
                convert_dwg(self.original,self.root,sys.executable)
        self.assertFalse(list(self.root.glob("dwg-review-*")))

    def test_build_refuses_wrong_digest_before_engines(self):
        result = self.convert_fixture()
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            build_review(result["folder"],self.selection(result),"0"*64,self.root,"fake","fake")
        self.assertFalse(list(self.root.glob("job-*")))

    def verify_engines(self, result):
        freecad=os.environ.get("ECOBLEND_FREECAD") or shutil.which("freecadcmd") or shutil.which("FreeCADCmd")
        blender=os.environ.get("ECOBLEND_BLENDER") or shutil.which("blender")
        self.assertTrue(freecad and blender)
        output=build_review(result["folder"],self.selection(result),result["dxf_sha256"],self.root,freecad,blender)
        folder=Path(output["folder"])
        for name in ("demo.FCStd","demo.step","demo.blend","demo.glb"):
            self.assertGreater((folder/name).stat().st_size,0)
        for name in ("plan.json","audit.json"):
            record=json.loads((folder/name).read_text(encoding="utf-8"))
            self.assertEqual(record["dwg_import"]["dwg_sha256"],result["dwg_sha256"])
            self.assertEqual(record["dwg_import"]["dxf_sha256"],result["dxf_sha256"])
        self.assertEqual(output["source_sha256"],result["dxf_sha256"])
        self.assertEqual(digest(self.original),self.original_sha)

    @unittest.skipUnless(os.environ.get("ECOBLEND_TEST_ENGINES")=="1","Explicit CAD engine opt-in")
    def test_bridge_with_real_cad_engines(self):
        self.verify_engines(self.convert_fixture())

    @unittest.skipUnless(os.environ.get("ECOBLEND_TEST_LIBREDWG")=="1","Explicit LibreDWG opt-in")
    def test_real_libredwg_roundtrip(self):
        dxf2dwg=os.environ.get("ECOBLEND_DXF2DWG") or shutil.which("dxf2dwg")
        dwg2dxf=os.environ.get("ECOBLEND_DWG2DXF") or shutil.which("dwg2dxf")
        self.assertTrue(dxf2dwg and dwg2dxf,"LibreDWG tools required")
        fixture=self.root/"fixture.dxf"
        self.make_dxf(fixture)
        self.original.unlink()
        proc=subprocess.run([dxf2dwg,"--as","r2000","-o",str(self.original),str(fixture)],
                         capture_output=True,timeout=60,cwd=self.root)
        self.assertEqual(proc.returncode,0,proc.stderr.decode(errors="replace")[-2000:])
        self.original_sha=digest(self.original)
        result=convert_dwg(self.original,self.root,dwg2dxf)
        self.assertEqual(digest(self.original),self.original_sha)
        plan=plan_review(result["folder"],self.selection(result),result["dxf_sha256"])
        self.assertAlmostEqual(plan["parts"][0]["area_mm2"],500000,places=5)
        if os.environ.get("ECOBLEND_TEST_ENGINES")=="1":
            self.verify_engines(result)


if __name__=="__main__":
    unittest.main()
