from test_standard import sample
from standard import document
from review import recover_times
from render import print_page
from unittest.mock import patch
import unittest, tempfile, subprocess, pymupdf
from pathlib import Path


class Release(unittest.TestCase):
    def test_time(self):
        rows=[dict(sscc="0"*18,at=None)]
        event=dict(sscc="0"*18,source="creation",at="2025-03-10T12:00:00Z")
        result=recover_times(rows,[event])
        self.assertIn("07:00",result[0]["at"])
        self.assertRaises(ValueError,recover_times,rows,[dict(event,source="updated")])
        self.assertRaises(ValueError,recover_times,result,[dict(event,at="2025-03-10T13:00:00Z")])

    def test_summary(self):
        r=sample()
        r["farms"][0]["counts"]=[0,1,0,0,0,0]
        r["audit"]=dict(summary_limit="Alcance breve",limitation="Detalle técnico")
        page,detail=document(r)
        self.assertIn("A · 1 con cargue sin salida",page)
        self.assertIn("Cierre operativo 0 de 1",page)
        self.assertIn("Alcance breve",page)
        self.assertNotIn("Detalle técnico",page)
        self.assertIn("Detalle técnico",detail)

    def test_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def run(args,**kwargs):
                if "--disable-gpu" not in args:
                    raise subprocess.TimeoutExpired("test",1)
                with pymupdf.open() as pdf:
                    pdf.new_page().insert_text((40,40),"Crossdocking")
                    pdf.save(root/"raw-0-1.pdf")
            with patch("render.subprocess.run",side_effect=run):
                self.assertTrue(print_page("demo",root,root/"test.html",0).exists())
