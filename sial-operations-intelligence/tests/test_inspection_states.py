import unittest
from test_standard import sample
from standard import document
from quality import layout


class InspectionStates(unittest.TestCase):
    def setUp(self):
        self.r=sample()
        self.u=self.r['units'][0]
        self.at='2026-12-01T12:00-05:00'

    def test_independent_review(self):
        self.u.update(internal_status='no_record',internal_review_complete=True,
                      internal_basis='Ficha completa sin eventos',external_status='unknown')
        page,html=document(self.r)
        layout(self.r,page,html)
        self.assertIn('Interna sin registro, externa sin verificar',html)
        self.assertIn('>Sin registro</td>',page)
        self.assertIn('>Sin verificar</td>',page)
        self.assertIn('Disponibilidad para despacho sin confirmar',html)

    def test_missing_evidence(self):
        self.u.update(internal_status='no_record',internal_basis='Ficha')
        with self.assertRaises(ValueError):
            document(self.r)
        self.u.update(internal_review_complete=True,internal=self.at)
        with self.assertRaises(ValueError):
            document(self.r)

    def test_open(self):
        self.u.update(internal_status='not_started',external_status='in_progress',
                      external=self.at,external_basis='Inicio activo')
        with self.assertRaises(ValueError):
            document(self.r)
        self.u['internal_basis']='Estado explícito'
        page,html=document(self.r)
        self.assertIn('Interna no iniciada, externa en curso',html)
        self.assertIn('En curso<small>01/12 12:00',page)

    def test_decisions(self):
        self.u.update(internal_status='approved',external_status='rejected',internal=self.at)
        with self.assertRaises(ValueError):
            document(self.r)
        self.u['external']=self.at
        page,html=document(self.r)
        self.assertIn('Interna aprobada, externa rechazada',html)
        self.assertIn('Rechazada<small>01/12 12:00',page)

    def test_legacy(self):
        self.u.update(internal_status='pending',external=self.at)
        page,html=document(self.r)
        self.assertIn('Interna sin verificar, externa sin verificar',html)
        self.assertNotIn('>Sin registro</td>',page)

    def test_future(self):
        self.u.update(internal_status='in_progress',internal_basis='Ficha',
                      internal='2026-12-02T12:00-05:00')
        with self.assertRaises(ValueError):
            document(self.r)
