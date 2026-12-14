import unittest
import json
import subprocess
import sys
from pathlib import Path
from prompt_studio import load_catalog, plan
class PromptStudioTests(unittest.TestCase):
    def test_catalog(self):
        entries=load_catalog()
        self.assertEqual(len(entries),375)
        self.assertTrue(all(e["reference_only"] for e in entries))
    def test_every_skill(self):
        entries=load_catalog()
        for e in entries:
            p=plan("Crear modelo editable",entries,e["id"])
            self.assertEqual(p["engine"],e["engine"])
            self.assertEqual(p["references"][0]["id"],e["id"])
            self.assertEqual(p["status"],"planned")
    def test_ecoia_plan(self):
        script=Path(__file__).with_name("ecoia_companion.py")
        result=subprocess.run([sys.executable,str(script),"plan","Diseñar pieza CAD paramétrica"],capture_output=True,text=True,check=True,timeout=15)
        data=json.loads(result.stdout)
        self.assertEqual(data["engine"],"freecad")
        self.assertEqual(data["status"],"planned")
        self.assertIs(data["execution_authorized"],False)
        self.assertTrue(all(e["reference_only"] for e in data["references"]))

    def test_spanish_architecture_relevance(self):
        from prompt_studio import concepts
        p=plan("Diseñar una vivienda hiperrealista con jardín, iluminación natural y materiales PBR",load_catalog())
        self.assertEqual(p["engine"],"blender")
        self.assertEqual(p["domains"],["architecture"])
        self.assertTrue(p["references"])
        for e in p["references"]:
            tags=concepts(e["title"]+" "+e["category"])[1]
            self.assertIn("architecture",tags)
            self.assertNotIn("games",tags)
        self.assertEqual(p["reference_match"],"matched")

    def test_no_irrelevant_fallback(self):
        entries=[{"id":"a","title":"AGI is here","category":"3d-workflow","engine":"blender","reference_only":True}]
        p=plan("Diseñar vivienda",entries)
        self.assertEqual(p["references"],[])
        self.assertEqual(p["reference_match"],"none")

    def test_revision_command_spanish(self):
        from prompt_execute import interpret_revision_request
        for phrase,action,options in [
            ("Renderisar jardín en media","render",{"camera":"jardin","quality":"medium"}),
            ("RENDERIZAR BAÑO.","render",{"camera":"bano","quality":"preview"}),
            ("Exportar GLB","glb",{}),
            ("Auditar geometría","audit",{})]:
            p=interpret_revision_request(phrase,"job-test","123")
            self.assertEqual(p,dict(action=action,project="job-test",revision="123",options=options))

    def test_revision_command_rejects_ambiguity(self):
        from prompt_execute import interpret_revision_request
        for phrase in ("no renderizar fachada","renderizar fachada y cocina","exportar todo","renderizar fachada; shell","renderizar fachada en ultra"):
            with self.assertRaises(ValueError):
                interpret_revision_request(phrase,"job-test","123")
        with self.assertRaises(ValueError):
            interpret_revision_request("auditar","job-test","")

    def test_ecoia_interpret_preview(self):
        script=Path(__file__).with_name("ecoia_companion.py")
        result=subprocess.run([sys.executable,str(script),"interpret","renderizar fachada en final","job-test@123"],capture_output=True,text=True,check=True,timeout=15)
        data=json.loads(result.stdout)
        self.assertFalse(data["execution_authorized"])
        self.assertEqual(data["proposal"]["options"],{"camera":"fachada","quality":"final"})

    def test_spanish_lighting_profiles(self):
        from prompt_execute import interpret_revision_request
        for phrase,preset in [
            ("Renderizar fachada con luz diurna","day"),
            ("Renderizar jardín con luz atardecer","sunset"),
            ("Renderizar fachada con iluminación nocturna","night"),
            ("Renderizar cocina en final con luz interior","interior"),
            ("Renderizar sala con luz original","original")]:
            result=interpret_revision_request(phrase,"job-test","123")
            self.assertEqual(result["options"]["lighting"],preset)
        with self.assertRaises(ValueError):
            interpret_revision_request("Renderizar fachada con luz nocturna y diurna","job-test","123")

    def test_unknown(self):
        with self.assertRaises(ValueError):
            plan("Crear modelo",load_catalog(),"unknown")
if __name__=="__main__": unittest.main()
