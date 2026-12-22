import unittest
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from quality import evidence,layout
from standard import document

class Independent(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((root/'references/demo.json').read_text('utf8'))
        self.a=self.r["audit"]

    def test_reuse(self):
        self.a["fresh"]=False
        with self.assertRaises(ValueError): evidence(self.r)

    def test_media(self):
        self.a["whatsapp"]["audio"]="unavailable"
        with self.assertRaises(ValueError): evidence(self.r)
        self.a["whatsapp"]["status"]="partial"
        with self.assertRaises(ValueError): evidence(self.r)
        self.a["limitation"]="Audio no accesible"
        evidence(self.r)
        self.assertIn(self.a["limitation"],document(self.r)[0])

    def test_conflict(self):
        item=dict(topic="Finca",a="A",b="B",resolution="confirmed",result="A")
        self.a["conflicts"]=[item]
        with self.assertRaises(ValueError): evidence(self.r)
        item["asked"]=True
        evidence(self.r)

    def test_scope(self):
        self.a["trips"]["status"]="partial"
        with self.assertRaises(ValueError): evidence(self.r)

    def test_design(self):
        page,full=document(self.r)
        layout(self.r,page,full)
        for key in ['<img ','class="bar','<td ','<strong>']:
            with self.assertRaises(ValueError): layout(self.r,page.replace(key,"",1),full)
