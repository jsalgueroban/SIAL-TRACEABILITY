import unittest
from standard import document
from test_visits import route
from insights import resolve_loads


class Narrative(unittest.TestCase):
    def test_source_once(self):
        r=route()
        r['source_note']='Fuente del corte de prueba.'
        r['notes']=[r['source_note'],'Alcance independiente.']
        _,full=document(r)
        self.assertEqual(full.count(r['source_note']),1)
        self.assertIn('Alcance independiente.',full)

    def test_ignore_unverified_dependency(self):
        r=route()
        v=r['trips'][0]['visits'][0]
        v.update(_depends_on=1,_plain_start=True)
        cleaned=resolve_loads(r)['trips'][0]['visits'][0]
        self.assertNotIn('_depends_on',cleaned)
        self.assertNotIn('_plain_start',cleaned)
        self.assertIn('_depends_on',v)
