import unittest
from test_operations import ROOT
from standard import cross_table, document
from quality import layout
from datetime import datetime
import json


class Corporate(unittest.TestCase):
    def setUp(self):
        self.unit=dict(id="X",trip="1",cross_closed=True,exported=False,
                       load_snapshot={"count":4},movements=dict(unloaded=2,reloaded=1))
        self.trip=dict(id="1",visits=[dict(quantity=5)])

    def render(self, *units):
        return cross_table(units,[self.trip],datetime.now().astimezone(),True)

    def test_moves(self):
        self.assertIn("1 · X",self.render(self.unit))
        self.unit["load_snapshot"]["count"]=8
        with self.assertRaises(ValueError):
            self.render(self.unit)

    def test_shared_origin(self):
        with self.assertRaises(ValueError):
            self.render(self.unit,dict(self.unit,id="Y"))

    def test_reject_excess(self):
        self.unit["movements"]=dict(unloaded=6,reloaded=5)
        with self.assertRaises(ValueError):
            self.render(self.unit)

    def test_missing_movements(self):
        self.unit.pop("movements")
        self.assertIn(">s/v</td>",self.render(self.unit))

    def test_missing_op(self):
        report=json.loads((ROOT/"references/demo.json").read_text("utf8"))
        page,full=document(report)
        layout(report,page,full)
        with self.assertRaises(ValueError):
            layout(report,page.replace("data-op=","data-other="),full)

    def test_cross_times_and_farm(self):
        self.trip["visits"][0]["farm"]="Vega"
        self.trip.update(port_load="2020-01-02T23:58-05:00",operational_close="2020-01-03T00:04-05:00")
        html=self.render(self.unit)
        for value in ("Vega","02/01 23:58","03/01 00:04"):
            self.assertEqual(html.count(value),1)

    def test_footer_pending(self):
        r=json.loads((ROOT/"references/demo.json").read_text("utf8"))
        r["cross_pending"]=["Confirmar A & B"]*2
        page,full=document(r)
        layout(r,page,full)
        self.assertEqual(page.count("Confirmar A &amp; B"),1)
        self.assertIn('class="guide"',page)
        r["cross_pending"]="texto"
        with self.assertRaises(ValueError):
            document(r)

    def test_section_notes(self):
        from standard import note_block
        self.assertEqual(note_block([]),"")
        self.assertIn("cross_pending",note_block(["A"],True))
        self.assertEqual(note_block(["<B>","<B>"]).count("&lt;B&gt;"),1)
        with self.assertRaises(ValueError):
            note_block("nota")

    def test_pallet_sections(self):
        r=json.loads((ROOT/"references/demo.json").read_text("utf8"))
        r["pallet_pending"]=["Revisar el saldo"]
        page,detail=document(r)
        layout(r,page,detail)
        self.assertLess(page.index("Revisar el saldo"),page.index("<h2>Crossdocking"))
        self.assertEqual(page.count("Revisar el saldo"),1)
