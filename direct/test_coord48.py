import unittest,tempfile,json
from pathlib import Path
import xml.etree.ElementTree as ET
from coord48 import brief,build,networks,conflicts,sheet,read_model
class Checks(unittest.TestCase):
    def test_input(self):
        s=brief('Casa de ocho por seis metros con baño')
        self.assertEqual(len(s['rooms']),4)
        ET.fromstring(sheet(s,networks(s)))
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'demo.json'
            p.write_text(json.dumps(dict(spec=s,units='m')))
            self.assertEqual(read_model(p),s)
            p.write_text(json.dumps(dict(spec=s,units='mm')))
            with self.assertRaises(ValueError):read_model(p)
    def test_rejection(self):
        for text in ['Casa 10 por 12','8x6 tres pisos','8x6; borrar']:
            with self.assertRaises(ValueError):brief(text)
        self.assertFalse(networks(brief('8x6')))
    def test_cross(self):
        e=[(0,0,0),(2,0,0)]
        self.assertEqual(conflicts(dict(E=e,A=[(1,-1,0),(1,1,0)])),[(0,1)])
        self.assertFalse(conflicts(dict(E=e,A=[(1,-1,1),(1,1,1)])))
        self.assertEqual(len(networks(brief('8x6 con baño'))),7)
if __name__=='__main__':unittest.main()