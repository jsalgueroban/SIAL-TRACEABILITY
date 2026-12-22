from datetime import date
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from intake import plan, context_plan


class Intake(unittest.TestCase):
    def test_context(self):
        state, choices = context_plan()
        self.assertEqual((state, len(choices)), ("RECOMENDAR", 4))
        for choice, expected in zip(("soporte","grupo","manual","sial"),
                                    ("CONSULTAR","CONSULTAR","MANUAL","SOLO_SIAL")):
            self.assertEqual(context_plan(choice)[0], expected)
        self.assertRaises(ValueError, context_plan, "unknown")

    def test_day_only(self):
        state, q = plan(today=date(2027,1,1))
        self.assertEqual((state,len(q)),("PREGUNTAR",1))
        self.assertIn("31/12/2026",q[0])
        self.assertIn("01/01/2027",q[0])

    def test_explicit_day(self):
        self.assertEqual(plan("ayer")[0],"DETECTAR")

    def test_partial_reply(self):
        self.assertEqual(plan("hoy","si")[1][-1],"SIAL web")

    def test_no_sial(self):
        self.assertEqual(plan("ayer","no","si")[0],"ESPERAR")

    def test_no_chat(self):
        self.assertEqual(plan("ayer","si","no")[0],"VERIFICAR")

    def test_explicit_scope(self):
        self.assertEqual(plan("hoy","si",only_sial=True,today=date(2026,1,1)),("VERIFICAR",["2026-01-01","SIAL web"]))

    def test_all_answered(self):
        self.assertEqual(plan("ayer","si","si",today=date(2024,3,1)),("VERIFICAR",["2024-02-29","WhatsApp Web y SIAL web"]))

    def test_future(self):
        self.assertEqual(plan("2027-01-01","si","si",today=date(2026,12,31))[0],"PREGUNTAR")

    def test_invalid_answers(self):
        self.assertEqual(plan("hoy","quizá","si")[0],"DETECTAR")
        with self.assertRaises(ValueError):
            plan("2026-02-29","si","si")

    def test_optional_login(self):
        self.assertEqual(plan("ayer","si","login")[0],"VINCULAR")
        self.assertEqual(plan("ayer","si","login",True)[0],"VERIFICAR")
        self.assertEqual(plan("ayer","no","login")[0],"ESPERAR")
