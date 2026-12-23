import unittest
from copy import deepcopy
from test_visits import route
from standard import document,visit_rows
from insights import analyze,equipment_status,state
from operations import time


class Insights(unittest.TestCase):
    def test_same_source(self):
        r=route()
        before=deepcopy(r)
        page,full=document(r)
        self.assertEqual(r,before)
        self.assertIn('Descarga registrada sin salida física',full)
        self.assertIn('2 de 2 visitas',page)
        self.assertEqual(document(r),(page,full))

    def test_manifest(self):
        r=route()
        r['audit']={'manifests':{'1':{'count':3}}}
        with self.assertRaisesRegex(ValueError,'manifiesto'):
            analyze(r,visit_rows)

    def test_availability(self):
        cut=time('2026-01-02T12:00-05:00')
        u=dict(internal_status='approved',external_status='approved',
               internal='2026-01-01T12:00-05:00',external='2026-01-01T13:00-05:00')
        self.assertIn('sin confirmar',equipment_status(u,cut))
        u.update(dispatch_ready=True,dispatch_basis='Registro',dispatch_at='2026-01-02T11:00-05:00')
        self.assertIn('confirmada',equipment_status(u,cut))
        u['internal_status']='rejected'
        with self.assertRaises(ValueError):
            equipment_status(u,cut)

    def test_prior(self):
        r=route()
        r['audit']={'prior_units_verified':True,'prior_units':[
            dict(id='U',trip='1',day='2026-11-30',basis='Ficha',cross=True,cross_closed=False)]}
        with self.assertRaisesRegex(ValueError,'duplicado'):
            analyze(r,visit_rows)
        r['trips'][0].update(kind='Tractomula',label='1 · DEMO · V',cells=['08:00']+['·']*16)
        del r['trips'][0]['visits']
        r['audit']['prior_units'][0]['id']='V'
        self.assertIn('0 de 1 equipos',analyze(r,visit_rows)['cross_notes'][0])

    def test_incomplete(self):
        r=route()
        r['pallets_verified']=True
        for f in r['farms']:
            f.update(linked=1,incomplete_boxes=[10,15])
        with self.assertRaisesRegex(ValueError,'incompleto'):
            analyze(r,visit_rows)

    def test_no_inference(self):
        t=route()['trips'][0]
        t['cells']=['08:00','ST']+['—']*6
        self.assertEqual(state(t,[t['cells']]),'Continuidad sin verificar')
        t['interrupted']=True
        self.assertEqual(state(t,[t['cells']]),'Interrupción definitiva')

    def test_clock(self):
        r=route()
        r['trips'][0]['visits'][-1]['discharge_at']='2026-12-02T10:05-05:00'
        with self.assertRaisesRegex(ValueError,'Hora de contexto'):
            analyze(r,visit_rows)
