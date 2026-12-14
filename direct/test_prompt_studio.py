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

    def test_unknown(self):
        with self.assertRaises(ValueError):
            plan("Crear modelo",load_catalog(),"unknown")
if __name__=="__main__": unittest.main()
