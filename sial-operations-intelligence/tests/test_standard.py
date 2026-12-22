import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from standard import document

def sample():
    trip=dict(id="1",kind="Camión",label="1 · DEMO · A / B",cells=["08:00","09:00","08:40","09:30","09:31","10:00","10:05","10:20"],closed=True,detail="Visita A y visita B")
    trip["vehicle_events"]={str(i):dict(source="vehicle_trace",op="1",plate="DEMO",event=phase,location=site,at="2026-12-01T"+trip["cells"][i]+"-05:00") for i,phase,site in [(1,"farm_in","A"),(4,"farm_out","A"),(5,"port_in","Puerto"),(7,"port_out","Puerto")]}
    return dict(trips_verified=True,format="sial-daily-v1",day="2026-12-01",cut="2026-12-01T14:00-05:00",week=49,status="En curso",title="Demo",source="Simulación",source_note="Demo",trips=[trip],units=[dict(id="U",detail="Sin vínculo",cross=True,cross_closed=False,exported=False)],equipment_verified=True,farms=[dict(id="A",first="08:40",last="08:40",counts=[0,0,0,1,0,0])],unique=1,notes=[],alerts=[],history=[],prior="Sin arrastre",Camiones="Una ruta")
class Standard(unittest.TestCase):
    def test_truck(self):
        png,html=document(sample())
        self.assertIn("1 de 1 · 100 %",png)
        self.assertIn("Visita A y visita B",html)
        self.assertIn("Sin vínculo",png)
        self.assertIn("0 de 1 · 0 %",png)
    def test_missing(self):
        r=sample()
        r["trips"][0].update(kind="Tractomula",cells=["08:00","C"]+["·"]*15,closed=False,contingency=True)
        r["title"]="<script>"
        self.assertNotIn("<script>",document(r)[0])
        r["trips"][0]["closed"]=True
        with self.assertRaises(ValueError):document(r)
    def test_counts(self):
        r=sample()
        r["unique"]=2
        with self.assertRaises(ValueError):document(r)
        r=sample()
        r["units"]*=2
        with self.assertRaises(ValueError):document(r)
    def test_no_final_exit(self):
        r=sample()
        r["trips"][0]["cells"][-1]="!"
        with self.assertRaises(ValueError):document(r)
    def test_terminal_case(self):
        r=sample()
        r["trips"][0].update(interrupted=True,closed=False,cells=["08:00","X"]+["—"]*6)
        r["interruptions"]=[dict(farm="Norte",cause="Destino omitido.",impact="Sin ingreso.",trips=["1"]),dict(farm="Sur",cause="Sin dispositivo.",impact="Sin captura.",trips=[])]
        png,html=document(r)
        self.assertIn("0 de 1 · 0 %",png)
        self.assertIn("Interrupción definitiva en SIAL",html)
        self.assertIn("Sin dispositivo.",png)
        for value in ["!", "?", "11:00"]:
            r["trips"][0]["cells"][-1]=value
            with self.assertRaises(ValueError):document(r)
    def test_unknown_assignment(self):
        r=sample()
        r["interruptions"]=[dict(farm="Norte",cause="Sustitución.",impact="Sin registro.",trips=["9"])]
        with self.assertRaises(ValueError):document(r)
    def test_reference_distribution(self):
        r=sample()
        r["units"][0]["origin_closed"]=True
        r["trips"][0].update(kind="Tractomula",label="1 · DEMO · U\nSur",cells=["08:00","!"]+["·"]*15,closed=False)
        r["farms"][0].update(counts=[0,1,0,0,0,0],linked=1)
        png,html=document(r)
        self.assertEqual(png.split("<section>")[1].split("</section>")[0].count("<strong>"),4)
        self.assertIn('<small>Sur</small>',png)
        self.assertLess(png.index("sin vehículo"),png.index("pallet por finca"))
        self.assertLess(png.index("pallet por finca"),png.index("<h2>Crossdocking"))
        self.assertNotIn("Primer armado",png)
        self.assertIn("Primer armado",html)
        self.assertIn("1 *",png)
        self.assertIn("Contenedores de origen<strong><i>100 %</i>1 de 1",png)

    def test_untraced_or_unused(self):
        for code in ("ST","SO"):
            r=sample()
            t=r["trips"][0]
            t.update(closed=False,cells=["08:00",code]+["—"]*6)
            self.assertIn("Sin traza posterior" if code=="ST" else "Sin operación efectiva",document(r)[0])
            for invalid in ("!", "09:00", "X"):
                t["cells"][2]=invalid
                with self.assertRaises(ValueError):
                    document(r)

    def test_full_cause_and_impact_in_both_outputs(self):
        r=sample()
        r['interruptions']=[dict(farm='Sur',trips=[],cause='Equipo en casa.',impact='Sin registro en finca.',short='Texto genérico')]
        for doc in document(r):
            self.assertIn('Equipo en casa. Sin registro en finca.',doc)
            self.assertNotIn('Texto genérico',doc)

    def test_vehicle_source(self):
        for field,value in [('source','updated_at'),('source','container_receipt'),('op','2'),('plate','OTRA'),('event','port_in'),('at','2026-12-01T10:21-05:00')]:
            r=sample()
            r['trips'][0]['vehicle_events']['7'][field]=value
            with self.assertRaisesRegex(ValueError,'Trazabilidad'):
                document(r)
        r=sample()
        del r['trips'][0]['vehicle_events']
        with self.assertRaisesRegex(ValueError,'Trazabilidad'):
            document(r)

    def test_tractor_exit(self):
        r=sample()
        t=r['trips'][0]
        t.update(kind='Tractomula',cells=['·']*15+['10:20','—'])
        t['vehicle_events']={'15':t['vehicle_events']['7']}
        document(r)
        t['vehicle_events']['15']['source']='updated_at'
        with self.assertRaisesRegex(ValueError,'Trazabilidad'):
            document(r)

    def test_no_coverage_and_no_trips(self):
        r=sample()
        r.update(trips=[],units=[],farms=[],unique=0,equipment_verified=False)
        view=document(r)[0]
        self.assertIn("Sin viajes programados",view)
        self.assertEqual(view.count("<strong>Sin verificar"),2)
        self.assertNotIn('class="on"',view)

    def test_independent_bars(self):
        from standard import indicator
        for n in [1,3,17,41]:
            rows=[dict(closed=i==0) for i in range(n)]
            bar=indicator("Camiones",rows,"closed",True,"#123456")
            self.assertIn(f"1 de {n}",bar)
            self.assertEqual(bar.count('<s ')+bar.count('<s>'),n if n<=40 else 1)
        r=sample()
        r["units"][0].update(cross_closed=True,exported=False,origin_closed=False)
        page=document(r)[0]
        self.assertIn('1 de 1 cerrado',page)
        self.assertIn('1 equipo sin exportación registrada',page)
        self.assertIn('Contenedores de origen<strong><i>0 %',page)

    def test_partial_coverage(self):
        r=sample()
        r['trips_verified']=False
        page=document(r)[0]
        self.assertIn('Cobertura vehicular sin verificar',page)
        self.assertIn('Camiones<strong>Sin verificar',page)

    def test_missing_coverage(self):
        r=sample()
        del r['trips_verified']
        self.assertIn('Cobertura vehicular sin verificar',document(r)[0])