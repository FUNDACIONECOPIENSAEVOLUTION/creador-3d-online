import json
import tempfile
import unittest
from pathlib import Path
from eco_creative_exchange import stage
from eco_creative_tools import inventory

class CreativeTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(inventory()), 9)
        self.assertFalse(any(x["distribution_approved"] for x in inventory()))

    def test_stage_and_preserve(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "test.png"
            data = b"\x89PNG\r\n\x1a\nfixture"
            src.write_bytes(data)
            dest = stage("laigter", src, root)
            self.assertEqual((dest / "asset.png").read_bytes(), data)
            self.assertEqual(src.read_bytes(), data)
            self.assertEqual(json.loads((dest / "provenance.json").read_text())["license_status"], "review_required")

    def test_rejections(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "test.png"
            src.write_bytes(b"invalid")
            for tool in ("laigter", "unknown", "furnace"):
                with self.assertRaises(ValueError):
                    stage(tool, src, tmp)

if __name__ == "__main__":
    unittest.main()
