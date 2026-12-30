import unittest
from test_standard import sample
from standard import document
from quality import layout


def route():
    r=sample()
    t=r["trips"][0]
    t["label"]="1 · DEMO\nB / A"
    events={str(i):dict(t["vehicle_events"][str(i)],location="B",at="2026-12-01T"+h+"-05:00")
            for i,h in [(1,"08:10"),(4,"08:35")]}
    t["visits"]=[dict(farm="B",quantity=1,phases=["08:10","08:15","08:30","08:35"],vehicle_events=events),
                 dict(farm="A",quantity=1,context="Cargue confirmado en A.")]
    t.update(closed=False,cells=t["cells"][:7]+["!"])
    del t["vehicle_events"]["7"]
    r["units"][0].update(scheduled="2026-12-01T12:40-05:00")
    r["farms"].append(dict(id="B",counts=[0,1,0,0,0,0],first="08:15",last="08:15"))
    r["unique"]=2
    return r


class Visits(unittest.TestCase):
    def test_route(self):
        r=route()
        page,full=document(r)
        layout(r,page,full)
        for value in ("Visitas previstas · 2","Puerto al terminar la ruta","En camión",
                      "Salida de puerto · 1","Cargue confirmado en A.","01/12 12:40"):
            self.assertIn(value,page)
        self.assertEqual(full.count('<article class="trip">'),1)

    def test_bad_visit(self):
        for field,value in [("quantity",-1),("quantity",True),("vehicle_events",{}),("farm","")]:
            r=route()
            r["trips"][0]["visits"][0][field]=value
            with self.assertRaises(ValueError):
                document(r)

    def test_cut(self):
        r=sample()
        t=r["trips"][0]
        t["port_load"]="2026-12-02T02:15-05:00"
        with self.assertRaises(ValueError):
            document(r)
        r["cut"]="2026-12-02T08:00-05:00"
        t["operational_close"]="2026-12-02T06:25-05:00"
        page=document(r)[0]
        self.assertIn("02/12 02:15",page)
        self.assertIn("02/12 06:25",page)


    def test_location(self):
        r=route()
        r["trips"][0]["visits"][0]["farm"]="Otra"
        with self.assertRaises(ValueError):
            document(r)

    def test_zero(self):
        r=route()
        v=r["trips"][0]["visits"][0]
        v.update(quantity_pending=True,quantity=0)
        self.assertIn("Pallets del viaje",document(r)[0])
        v["quantity"]=None
        with self.assertRaises(ValueError):
            document(r)

    def test_local_arm(self):
        from standard import visit_arm
        r=route()
        t=r["trips"][0]
        v=t["visits"][-1]
        self.assertEqual(visit_arm(t,1,t["cells"],2),"s/v")
        v["last_arm"]="08:05"
        page,full=document(r)
        self.assertIn("08:05",page)
        self.assertEqual(t["cells"][2],"08:40")
        v["quantity"]=0
        with self.assertRaises(ValueError):
            document(r)
        del v["last_arm"]
        self.assertEqual(visit_arm(t,1,t["cells"],2),"—")
        self.assertNotIn("08:40",document(r)[0].split("<table")[1].split("</table>")[0])

    def test_tractor_arm(self):
        from standard import visit_arm
        t={"visits":[{},{"quantity":1,"last_arm":"16:13"}]}
        self.assertEqual(visit_arm(t,1,["·"]*10+["16:55"],10),"16:13")
        t["visits"][1]["last_arm"]="28:00"
        with self.assertRaises(ValueError):
            visit_arm(t,1,["·"]*10+["16:55"],10)
