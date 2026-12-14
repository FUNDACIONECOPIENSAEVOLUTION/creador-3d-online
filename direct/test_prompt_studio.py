import unittest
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
    def test_unknown(self):
        with self.assertRaises(ValueError):
            plan("Crear modelo",load_catalog(),"unknown")
if __name__=="__main__": unittest.main()
