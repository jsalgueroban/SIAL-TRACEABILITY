import json,sys,unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from review import review,reconcile

class Coverage(unittest.TestCase):
    def setUp(self):
        self.r=json.loads((root/'references/demo.json').read_text('utf8'))
        self.a=self.r['audit']
        self.t=self.r['trips'][0]

    def test_pagination(self):
        for spans in ([[1,2]],[[1,2],[4,5]],[[1,3],[3,5]]):
            self.a['errors'].update(total=5,ranges=spans)
            self.assertRaises(ValueError,review,self.r)
        self.a['errors']['ranges']=[[1,3],[4,5]]
        self.assertEqual(review(self.r),[])

    def test_media(self):
        w=self.a['whatsapp']
        w['counts']['audio']=[1,2]
        w['audio']='reviewed'
        self.assertRaises(ValueError,review,self.r)
        w.update(status='partial',audio='partial')
        self.a.update(limitation='Audio inaccesible',partial=dict(accepted=False,attempts=dict(whatsapp=['Abrir','Reintentar reproducción'])))
        self.assertEqual(review(self.r),[])
        self.a['limitation']=''
        self.assertRaises(ValueError,review,self.r)

    def test_stop(self):
        self.t['cells'][-1]='ST'
        self.assertRaises(ValueError,review,self.r)

    def test_manifest(self):
        for stamp in ('07:30','15:00'):
            self.a['manifests']['1']['last']=self.r['day']+'T'+stamp+'-05:00'
            self.assertRaises(ValueError,review,self.r)

    def test_inspection(self):
        self.t.update(kind='Tractomula',cells=['·']*17)
        self.t['cells'][3]='08:12'
        self.a['manifests']={}
        self.r['farms'][0]['linked']=0
        ev=dict(source='updated',time='08:12')
        self.a['inspections']={'1':{'3':ev}}
        self.assertRaises(ValueError,review,self.r)
        ev['source']='approved_completion'
        self.assertEqual(review(self.r),[])

        ev['source']='approval_event'
        self.assertEqual(review(self.r),[])
        ev['time']='08:13'
        self.assertRaises(ValueError,review,self.r)

    def test_origin(self):
        rows=[dict(sscc=str(i).zfill(18),farm='A',at=at+'-05:00') for i,at in enumerate(['2025-01-01T23:50','2025-01-02T00:01'])]
        codes=[x['sscc'] for x in rows]
        self.assertRaises(ValueError,reconcile,rows,{'A':codes,'B':codes})
        self.assertRaises(ValueError,reconcile,rows+rows,{})
        self.assertIn('00:01',reconcile(rows,{'A':codes})['manifests']['A']['last'])

    def test_observation(self):
        from quality import evidence
        self.a['limitation']='Causa no confirmada'
        item=dict(scope='observation',topic='Visita',a='Ingreso',b='Motivo',asked=True,
                  resolution='unresolved',result='No puedo confirmarlo')
        self.a['conflicts']=[item]
        self.assertRaises(ValueError,review,self.r)
        item['answered']=True
        evidence(self.r)
        self.assertEqual(review(self.r),[])
        item['scope']='data'
        self.assertRaises(ValueError,review,self.r)

    def test_missing_time(self):
        from standard import validate
        self.a['manifests']['1']['last']=None
        self.assertRaises(ValueError,review,self.r)
        self.t['cells'][2]='s/v'
        self.assertRaises(ValueError,review,self.r)
        self.a.update(missing_times={'1':{'2':'Sin hora en detalle y trazabilidad'}},limitation='Hora de armado no disponible')
        validate(self.r)
        self.assertEqual(review(self.r),[])
        self.a['manifests']['1']['count']=2
        self.assertRaises(ValueError,review,self.r)

    def test_partial_times(self):
        rows=[dict(sscc=str(i).zfill(18),farm='A',at=at) for i,at in enumerate([None,'2025-01-02T01:10:00Z'])]
        codes=[x['sscc'] for x in rows]
        result=reconcile(rows,{'1':codes})
        self.assertEqual(result['manifests']['1'],{'count':2,'last':None})
        self.assertEqual(result['linked'],{'A':2})
        self.assertIn('20:10',reconcile(rows,{'1':codes[1:]})['manifests']['1']['last'])

    def test_decisions(self):
        w=self.a['whatsapp']
        item=dict(topic='Incidente',basis='Foto y evento',proposed='Visita sin registro.')
        w['proposals']=[item]
        self.assertRaises(ValueError,review,self.r)
        item.update(answered=True,decision='approved',final='Otra causa')
        self.assertRaises(ValueError,review,self.r)
        item['final']=item['proposed']
        self.assertEqual(review(self.r),[])
        item.update(decision='corrected',final='Corrección del solicitante.')
        self.assertEqual(review(self.r),[])
        item.update(decision='omit')
        self.assertRaises(ValueError,review,self.r)
        item['final']=''
        self.assertEqual(review(self.r),[])

    def test_resume(self):
        from review import merge_batch
        a,b=dict(id='01',n=1),dict(id='02',n=2)
        start=merge_batch({},[a],'id')
        self.assertEqual(len(merge_batch(start,[a,b],'id')),2)
        self.assertRaises(ValueError,merge_batch,start,[dict(id='01',n=3)],'id')
        self.assertRaises(ValueError,merge_batch,start,[b,b],'id')
        self.assertEqual(len(start),1)

    def test_editorial_output(self):
        from quality import layout
        from standard import document
        item=dict(topic='Visita',basis='Registro y foto',proposed='Causa sin respaldo.',
                  final='El vehículo fue sustituido.',answered=True,decision='corrected')
        self.a['whatsapp']['proposals']=[item]
        self.assertRaises(ValueError,layout,self.r,*document(self.r))
        self.r['notes']=[item['final']]
        layout(self.r,*document(self.r))
        self.r['notes'].append(item['proposed'])
        self.assertRaises(ValueError,layout,self.r,*document(self.r))
        item.update(decision='omit',final='')
        self.assertRaises(ValueError,layout,self.r,*document(self.r))

    def test_optional_context(self):
        from quality import evidence,layout
        from standard import document
        w=dict.fromkeys(['status','text','replies','photos','audio'],'excluded')
        self.a.update(whatsapp=w,limitation='No se consultó WhatsApp')
        w.update(scope='Solo SIAL web',exclusion_reason='not_provided')
        evidence(self.r)
        self.assertEqual(review(self.r),[])
        page,detail=document(self.r)
        layout(self.r,page,detail)
        self.assertIn(self.a['limitation'],page)
        call=dict(topic='Visita',basis='Llamada',proposed='El solicitante confirmó la visita por teléfono.')
        self.a['calls']=[call]
        self.assertRaises(ValueError,review,self.r)
        call.update(answered=True,decision='approved',final=call['proposed'])
        self.assertEqual(review(self.r),[])
        self.assertRaises(ValueError,layout,self.r,*document(self.r))
        self.r['notes']=[call['final']]
        layout(self.r,*document(self.r))

    def test_carryover(self):
        row=dict(id="A",day="2025-12-31",state="open",basis="Ficha abierta")
        self.a["carryover"]=dict(coverage="complete",items=[row])
        review(self.r)
        self.assertNotIn("Pendientes",self.r["prior"])
        row["state"]="pending"
        self.assertRaises(ValueError,review,self.r)
        row.update(actionable=True,confirmed_by="trace",**{"next":"Recibir carga"})
        review(self.r)
        self.assertIn("Pendientes operativos confirmados",self.r["prior"])
        row["id"]=self.t["id"]
        self.assertRaises(ValueError,review,self.r)
        row.update(id="B",day=self.r["day"])
        self.assertRaises(ValueError,review,self.r)
