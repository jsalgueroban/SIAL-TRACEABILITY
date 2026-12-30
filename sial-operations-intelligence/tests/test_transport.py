import unittest
from copy import deepcopy
from test_operations import ROOT
from standard import document
from transport import reconcile
from quality import layout
import json


class Transport(unittest.TestCase):
    def setUp(self):
        r=self.r=json.loads((ROOT/"references/demo.json").read_text("utf8"))
        r["audit"]["prior_units_verified"]=True
        reg=r["audit"]["transport"]
        reg["total"]=2
        reg["rows"].append(dict(id="2",plate="TEST",kind="Tractomula",capacity=20,
                                destination="Puerto",scheduled="2026-01-08T08:30-05:00"))
        self.t=dict(id="2",kind="Tractomula",route="port",label="2 · TEST",closed=False,
                    cells=["08:30"]+["—"]*16,no_equipment="vehicle_trace",detail="Solo programación")
        r["trips"].append(self.t)

    def test_direct(self):
        page,full=document(self.r)
        layout(self.r,page,full)
        for s in ("Traslados a puerto","Sin contenedor confirmado","5 h 30 min","1 de 2","OP 2"):
            self.assertIn(s,page)
        self.assertEqual(full.count('data-op="2"'),1)

    def test_missing_duplicate_extra(self):
        for ids in [[0],[1],[0,0],[0,1,1],[]]:
            r=deepcopy(self.r)
            r["trips"]=[r["trips"][i] for i in ids]
            with self.assertRaises(ValueError):
                document(r)
        self.r["audit"]["transport"]["rows"][0]["id"]="9"
        with self.assertRaises(ValueError):
            reconcile(self.r)

    def test_bad_source(self):
        for key,value in [("plate","X"),("capacity",-1),("kind","Camión"),("scheduled","2026-01-07T08:30-05:00")]:
            r=deepcopy(self.r)
            r["audit"]["transport"]["rows"][1][key]=value
            with self.assertRaises(ValueError):
                reconcile(r)

    def test_phantom(self):
        for i in ("7","99","2"):
            self.t["vehicle_events"]={i:dict(event="farm_in",source="vehicle_trace",location="B",op="2",plate="TEST",at="2026-01-08T09:00-05:00")}
            with self.assertRaises(ValueError):
                document(self.r)

    def test_admin(self):
        self.t["administrative_at"]="2026-01-08T13:00-05:00"
        self.assertIn("Sin salida física",reconcile(self.r)["2"])
        self.t["administrative_at"]="2026-01-08T14:01-05:00"
        with self.assertRaises(ValueError):
            reconcile(self.r)

    def test_confirmed_transfer(self):
        del self.t["no_equipment"]
        with self.assertRaises(ValueError):
            reconcile(self.r)
        self.r["units"].append(dict(id="SYN",trip="1",origin_closed=True,cross=True,cross_closed=False,exported=False))
        self.t["transfer"]=dict(equipment="SYN",at="2026-01-08T11:00-05:00",basis="Despacho verificado")
        self.assertIn("Consolidado",document(self.r)[0])

    def test_no_bypass(self):
        self.r["audit"].pop("transport")
        with self.assertRaises(ValueError):
            document(self.r)
