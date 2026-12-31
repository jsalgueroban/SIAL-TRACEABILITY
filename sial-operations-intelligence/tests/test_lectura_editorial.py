from pathlib import Path
import json,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from lectura_editorial import review

class EditorialTest(unittest.TestCase):
    def test_duplicate_visits(self):
        row = dict(farm="A", trips=["1"], cause="Ingreso 19:00", impact="Rechazo", basis="Traza")
        report = dict(interruptions=[row,dict(row, farm="B")])
        initial = json.dumps(report)
        for profile in ("interno", "operativo", "gerencial", "soporte"):
            lines = list(review(profile,report))
            self.assertEqual(len(lines),2)
            self.assertTrue(lines[-1].endswith(" 1"))
        self.assertEqual(json.dumps(report),initial)

    def test_missing_story(self):
        report = dict(trips=[dict(id="2",interrupted=True)],lead="Requieren revisión del equipo de desarrollo.")
        self.assertEqual(len(list(review("interno",report))),4)
        self.assertEqual(len(list(review("interno",dict(lead="Desarrollo de la jornada normal.")))),2)

    def test_time_and_unknown(self):
        row = dict(farm="B",trips=["3"],cause="Se desconoce",impact="Falta salida",basis="Vista")
        self.assertEqual(len(list(review("soporte",dict(interruptions=[row])))),3)


if __name__ == "__main__":
    unittest.main()
