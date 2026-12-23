import unittest
from test_visits import route
from standard import document
from pallets import normalize,lines


class PalletBalance(unittest.TestCase):
    def setUp(self):
        self.r=route()
        self.r['pallets_verified']=True
        for f in self.r['farms']:
            f.update(linked=1,incomplete_boxes=[12])

    def test_position(self):
        self.r['pallet_notes']=['Lote <A>','Lote <A>']
        page,_=document(self.r)
        self.assertEqual(page.count('Lote &lt;A&gt;'),1)
        self.assertLess(page.index('Desc. contenedor'),page.index('2 pallets incompletos'))
        self.assertLess(page.index('2 pallets incompletos'),page.index('<h2>Crossdocking'))
        self.assertNotIn('En puerto',page.split('</section>')[1].split('</div>')[0])

    def test_duplicate(self):
        self.r['farms'][1]['id']='  a '
        with self.assertRaisesRegex(ValueError,'duplicada'):
            normalize(self.r)

    def test_partial(self):
        self.r['pallets_verified']=False
        rows=dict(lines(normalize(self.r),2))
        self.assertNotIn('En puerto',rows)
        self.assertNotIn('Vínculo de origen',rows)

    def test_no_links(self):
        del self.r['farms'][0]['linked']
        self.assertNotIn('Vínculo de origen',dict(lines(normalize(self.r),2)))

    def test_bool_is_not_count(self):
        self.r['farms'][0]['linked']=True
        with self.assertRaises(ValueError):
            normalize(self.r)
