import unittest
from test_visits import route
from insights import sequence,resolve_loads,analyze
from standard import visit_rows,document


class Sequence(unittest.TestCase):
    def test_dependency(self):
        t=route()['trips'][0]
        rows=[['08:00','08:10','08:15','08:30','!','—','—','—'],
              ['08:00','!','·','·','·','·','·','·']]
        t['visit_order_verified']=True
        visits=[dict(farm=f,quantity=0,context='Sin registro.') for f in ['Uno','Dos']]
        msg=sequence(t,rows,visits)
        self.assertEqual(msg.count('Pendiente principal'),1)
        self.assertIn('depende',msg)
        rows[1][2]='08:15'  # Máximo de toda la OP, no un movimiento de la segunda visita.
        self.assertIn('depende de',sequence(t,rows,visits))
        visits[1]['quantity']=1
        self.assertNotIn('depende de',sequence(t,rows,visits))
        visits[1]['quantity']=0
        t['visit_order_verified']=False
        self.assertNotIn('depende de',sequence(t,rows,visits))
        t['interrupted']=True
        self.assertFalse(sequence(t,rows,visits))

    def test_load_precedence(self):
        r=route()
        t=r['trips'][0]
        v=t['visits'][0]
        v.update(last_pallet_at='2026-12-01T08:30-05:00',load_end_at='2026-12-01T08:32-05:00')
        self.assertEqual(resolve_loads(r)['trips'][0]['visits'][0]['phases'][-2],'08:32')
        self.assertEqual(v['phases'][-2],'08:30')
        self.assertIn('08:32',document(r)[0])
        for hour in ['08:36','08:28']:
            v['load_end_at']='2026-12-01T'+hour+'-05:00'
            with self.assertRaises(ValueError):
                document(r)

    def test_last_is_not_completion(self):
        r=route()
        r['trips'][0]['visits'][0]['last_pallet_at']='2026-12-01T08:30-05:00'
        self.assertIn('Cargues finalizados 1 de 2',document(r)[1])

    def test_exclusive_totals(self):
        r=route()
        r['pallets_verified']=True
        r['farms']=[dict(counts=[0,0,0,2,0,8],linked=10,breakdown=[2,5,1],id='F')]
        r['unique']=10
        from pallets import lines
        report=analyze(r,visit_rows)
        data=dict(lines(report['_balance'],10))
        self.assertTrue(data['En puerto'].startswith('3 en total'))
        self.assertTrue(data['Descargados'].startswith('7 en total'))
        self.assertNotIn('Descargados',report['lead'])
        r['farms'][0]['breakdown']=[2,4,1]
        self.assertNotIn('Descargados',dict(lines(analyze(r,visit_rows)['_balance'],10)))

    def test_no_unverified_order(self):
        r=route()
        r['trips'][0]['visit_order_verified']=True
        with self.assertRaises(ValueError):
            document(r)
