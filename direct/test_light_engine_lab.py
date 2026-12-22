import hashlib, json, math, pathlib, struct, tempfile, unittest
from unittest.mock import patch
import light_engine_lab as lab
from architecture_plus_v092 import DEMO
from install_light_engines import executable_bytes

class LabTests(unittest.TestCase):
    def test_same_spec(self):
        pieces,surfaces=lab.architecture(DEMO)
        self.assertEqual((len(pieces),len(surfaces)),(26,18))
        pipe=lab.scene_pipe(pieces)
        self.assertEqual(pipe.count(" = box("),len(pieces))
        self.assertNotIn("load(",pipe)
        self.assertNotIn("render(",pipe)
        self.assertIn('render(size=(640,360),spp=16,bounces=6,threads=2,seed=42)',lab.scene_pipe(pieces,True,DEMO))
    def test_reject_dimensions(self):
        with self.assertRaises(ValueError): lab.architecture(dict(DEMO,wall=-1))
    def test_selector(self):
        self.assertEqual(lab.choose_engine("geometry","linux"),"bob")
        self.assertEqual(lab.choose_engine("geometry","windows"),"sculta")
        self.assertEqual(lab.choose_engine("photo","windows"),"blender")
        self.assertEqual(lab.choose_engine("photo","windows",True),"bob")
        self.assertEqual(lab.choose_engine("preview","linux"),"sculta")
    def test_compare_respects_platform(self):
        self.assertEqual(lab.select_engines("compare","windows"),("sculta","blender"))
        self.assertEqual(lab.select_engines("compare","windows",True),lab.ENGINES)
        self.assertEqual(lab.select_engines("compare","linux"),lab.ENGINES)
        self.assertEqual(lab.select_engines("sculta","windows"),("sculta",))
    def test_report(self):
        pieces,_=lab.architecture(DEMO)
        data={"ok":True,"parts":{k:{"watertight":True,"volume":math.prod(v["size"]),"bbox_min":v["xyz"],"bbox_max":[x+s for x,s in zip(v["xyz"],v["size"])]} for k,v in pieces.items()}}
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"report.json"
            p.write_text(json.dumps(data));lab.validate_report(p,pieces)
            data["parts"]["P01"]["bbox_max"][0]+=1
            p.write_text(json.dumps(data))
            with self.assertRaises(ValueError):lab.validate_report(p,pieces)
    def test_gltf_reject(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"model.glb";p.write_bytes(b"bad")
            with self.assertRaises(ValueError):lab.glb_document(p)
    def test_missing_engine_unpublished(self):
        pieces,surfaces=lab.architecture(DEMO)
        with tempfile.TemporaryDirectory() as d, patch.object(lab,"command",side_effect=FileNotFoundError("No instalado")):
            root=pathlib.Path(d)
            r=lab.evaluate("bob",pieces,surfaces,DEMO,root,1,False,None,None)
            self.assertEqual(r["status"],"failed")
            self.assertFalse(list(root.glob("job-*")))
    def test_lock_reject(self):
        with self.assertRaises(ValueError):executable_bytes(b"bad",{"sha256":"0"*64,"format":"raw"})
    def test_finca_reference_gate(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            spec=root/"spec.json"; spec.write_text("{}")
            (root/"plan.dxf").write_text("fixture")
            manifest=root/"reference.json"
            record={"project":"finca-sede-campestre","dimensions_reviewed":True,
                    "spec_sha256":hashlib.sha256(spec.read_bytes()).hexdigest(),"plans":["plan.dxf"]}
            manifest.write_text(json.dumps(record))
            self.assertEqual(lab.check_finca_reference(manifest,spec)["plans"],1)
            with self.assertRaises(ValueError):lab.check_finca_reference(manifest,spec,True)
            spec.write_text('{"changed":true}')
            with self.assertRaises(ValueError):lab.check_finca_reference(manifest,spec)
    def test_wrong_host(self):
        with patch.object(lab,"PROFILE","windows"),patch.object(lab.sys,"platform","linux"):
            with self.assertRaises(ValueError):lab.validate_host()

if __name__=="__main__": unittest.main()
