"""Interpretación de evidencias. No altera el corte, indicadores ni plantillas."""
from copy import deepcopy
from datetime import date, datetime
from operations import time


def clocked(value):
    return isinstance(value, str) and ':' in value


INSPECTIONS={
    'not_started':('no iniciada','off'),
    'in_progress':('en curso','warn'),
    'approved':('aprobada','ok'),
    'rejected':('rechazada','bad'),
    'no_record':('sin registro','off'),
    'unknown':('sin verificar','warn'),
}


def inspection_status(unit,key,cut):
    status=unit.get(key+'_status','unknown')
    if status=='pending':  # Los cortes anteriores no distinguen inicio de ausencia.
        status='unknown'
    if status not in INSPECTIONS:
        raise ValueError('Estado de inspección inválido')
    value=unit.get(key)
    if status in ('approved','rejected','in_progress') and not clocked(value):
        raise ValueError('Falta evidencia horaria de inspección')
    if status in ('not_started','no_record') and value not in (None,'·'):
        raise ValueError('Inspección sin actividad incompatible con un evento')
    if status in ('not_started','in_progress','no_record'):
        if not unit.get(key+'_basis','').strip():
            raise ValueError('Falta evidencia individual de inspección')
    if status=='no_record' and unit.get(key+'_review_complete') is not True:
        raise ValueError('Sin registro requiere una revisión completa de la inspección')
    if clocked(value) and time(value)>cut:
        raise ValueError('Inspección posterior al corte')
    return status


def equipment_status(unit, cut):
    states=[INSPECTIONS[inspection_status(unit,key,cut)][0] for key in ('internal','external')]
    ready=unit.get('dispatch_ready')
    if ready is not None:
        if type(ready)!=bool or not unit.get('dispatch_basis','').strip():
            raise ValueError('Disponibilidad sin evidencia')
        at=time(unit['dispatch_at'])
        if at>cut or (ready and (states!=['aprobada']*2 or
                               at<max(time(unit[k]) for k in ('internal','external')))):
            raise ValueError('Disponibilidad incompatible con las inspecciones')
    result={None:'sin confirmar',True:'confirmada',False:'bloqueada'}[ready]
    return f'Interna {states[0]}, externa {states[1]}. Disponibilidad para despacho {result}.'


def state(t, rows):
    cells=t['cells']
    if t.get('interrupted'):
        return 'Interrupción definitiva'
    if t.get('contingency') or any('C' in c for c in rows):
        return 'En contingencia'
    if t['closed']:
        return 'Recorrido completado'
    if any(k in c for c in rows for k in ('ST','SO','E','s/v','?')):
        return 'Continuidad sin verificar'
    truck=t['kind']=='Camión'
    start,end,port=(1,4,5) if truck else (7,12,13)
    if clocked(cells[port+1]):
        return 'Descarga registrada sin salida física acreditada' if truck else 'Recibo registrado sin salida física acreditada'
    if clocked(cells[port]):
        return 'En puerto sin descarga registrada' if truck else 'En puerto sin recibo registrado'
    if clocked(cells[end]):
        return 'En tránsito hacia puerto según la última salida'
    if clocked(cells[end-1]):
        return 'Cargue registrado sin salida de finca'
    if clocked(cells[start]):
        return 'En finca sin fin de cargue registrado'
    if any(clocked(c[start]) for c in rows[:-1]):
        return 'Ruta iniciada con otra visita pendiente'
    if truck and not clocked(cells[0]):
        return 'Inicio pendiente de verificar'
    if not truck and clocked(cells[6]):
        return 'Salida de origen sin ingreso a finca'
    if not truck and clocked(cells[2]):
        return 'En puerto de origen sin salida registrada'
    return 'Programado sin inicio registrado'


def resolve_loads(raw):
    """Resolver solo horas del mismo cargue sin alterar el corte de origen."""
    report=deepcopy(raw)
    for t in report['trips']:
        tractor=t['kind']=='Tractomula'
        if t.get('visit_order_verified') is True and not t.get('visit_order_basis','').strip():
            raise ValueError('Falta evidencia del orden de visitas')
        visits=t.get('visits',[])
        for i,v in enumerate(visits):
            v.pop('_depends_on',None)
            v.pop('_plain_start',None)
            last=i==len(visits)-1
            cells=t['cells'] if last else v['phases']
            index=(11 if tractor else 3) if last else -2
            stamps=[]
            for key,name in [('load_start_at','Inicio de cargue'),('last_pallet_at','Último pallet'),
                             ('load_end_at','Fin de cargue')]:
                if key not in v:
                    continue
                stamp=time(v[key])
                if (stamp.date()<date.fromisoformat(report['day']) or stamp>time(report['cut'])
                        or (stamps and stamp<stamps[-1])):
                    raise ValueError('Secuencia de cargue incompatible con el corte')
                stamps.append(stamp)
                t['detail']+=f" {v['farm']} · {name} "+(stamp.strftime('%H:%M') if stamp.date().isoformat()==report['day'] else stamp.strftime('%d/%m %H:%M'))+"."
            if 'last_pallet_at' not in v and 'load_end_at' not in v:
                continue
            final='load_end_at' in v
            hour=stamps[-1].strftime('%H:%M')
            if cells[index]!=hour:
                if not (final and 'last_pallet_at' in v and
                        cells[index]==time(v['last_pallet_at']).strftime('%H:%M')):
                    raise ValueError('Hora de contexto incompatible con la matriz')
                cells[index]=hour
            events=t.get('vehicle_events',{}) if last else v.get('vehicle_events',{})
            for j,entry in [(7 if tractor else 1,True),(12 if tractor else 4,False)]:
                event=events.get(str(j))
                if event:
                    at=time(event['at'])
                    if (entry and stamps[0]<at) or (not entry and stamps[-1]>at):
                        raise ValueError('Cargue fuera de la visita')
            if not final:
                t['detail']+=' Último pallet como referencia, sin fin de cargue acreditado.'
    return report


def sequence(t,rows,visits):
    """El orden de las visitas se acredita en origen. No inferir bloqueos por huecos."""
    if t['closed'] or t.get('interrupted') or t.get('contingency'):
        return ''
    tractor=t['kind']=='Tractomula'
    start,end=(7,12) if tractor else (1,4)
    phases=(['programación','programación de equipo','ingreso a origen','inspección externa',
             'inspección interna','asignación del vacío','salida del vacío','ingreso a finca',
             'inspección externa','inspección interna','armado','cargue','salida de finca',
             'retorno a puerto','recibo','salida final','exportación'] if tractor else
            ['programación','ingreso a finca','armado','cargue','salida de finca',
             'ingreso a puerto','descarga','salida final'])
    if any(x in ('ST','SO','C','X','E','?','s/v') for row in rows for x in row):
        return 'Secuencia pendiente de verificación'
    first=None
    messages=[]
    for i,(v,c) in enumerate(zip(visits,rows)):
        if '!' not in c and not v.get('quantity_pending'):
            continue
        j=c.index('!') if '!' in c else end-2
        if i and j<start:
            continue
        phase='pallets vinculados' if v.get('quantity_pending') else phases[j]
        if start<=j<=end:
            if j==end:
                phase='salida de '+v['farm']
            elif j==start:
                phase='ingreso a '+v['farm']
            else:
                phase+=' en '+v['farm']
        if first is None:
            first=(i,j,phase)
            if i and t.get('visit_order_verified') is not True and not clocked(rows[i-1][end]):
                return 'Orden de pendientes sin verificar'
            messages.append('Pendiente principal · '+phase)
            if len(visits)>1:
                v['context']='Pendiente principal. '+v['context']
        elif (t.get('visit_order_verified') is True and first[1]==end and j==start
              and i>first[0] and not any(
                  clocked(x) for row in rows[first[0]+1:i+1]
                  for pos,x in enumerate(row) if pos>=start and pos!=end-2)
              and all(vv.get('quantity')==0 for vv in visits[first[0]+1:i+1])):
            v['_depends_on']=first[0]
            v['_dependent_note']=v['context']
            v['context']='Paso posterior a la salida de '+visits[first[0]]['farm']+'. '+v['context']
            messages.append(phase+' depende de la salida anterior y aún no es exigible por secuencia')
        else:
            messages.append('Otro registro pendiente · '+phase+'. Dependencia sin verificar')
    if first and len(rows)==1 and first[1] in (start,end-1,end) and not any(
            clocked(x) for x in rows[first[0]][first[1]+1:] if x not in ('—','·')):
        messages.append('Las fases posteriores de la ruta dependen de este paso')
    return '. '.join(messages)


def trip_info(t, visit_rows, day):
    tractor=t['kind']=='Tractomula'
    start,end,port=(7,12,13) if tractor else (1,4,5)
    visits=t.get('visits')
    rows=[row['cells'] for row,*_ in visit_rows(t)]
    status=state(t,rows)
    arrived=sum(clocked(c[start]) for c in rows)
    loaded=sum(clocked(c[end-1]) and ('last_pallet_at' not in v or 'load_end_at' in v)
               for c,v in zip(rows,visits or [{}]))
    pending=[]
    if visits:
        for i,(v,c) in enumerate(zip(visits,rows)):
            if not clocked(c[start]):
                pending.append(v['farm'])
            # Solo ampliar el texto de las fases ya marcadas por la fuente.
            if '!' not in c and not v.get('quantity_pending'):
                continue
            if t.get('interrupted') or t.get('contingency'):
                continue
            evidence=t['vehicle_events'] if i==len(rows)-1 and 'vehicle_events' in t else v.get('vehicle_events',{})
            phases={start:'Ingreso a finca',end:'Salida de finca',port:'Ingreso a puerto'}
            facts=[]
            for j,label in phases.items():
                if clocked(c[j]) and str(j) in evidence:
                    at=time(evidence[str(j)]['at'])
                    facts.append((at,f'{label} el {at:%d/%m a las %H:%M}'))
            for key in ('load_end_at','discharge_at','inspection_at'):
                if key not in v:
                    continue
                at=time(v[key])
                label={'load_end_at':'Fin de cargue','discharge_at':'Descarga','inspection_at':'Inspección aprobada'}[key]
                facts.append((at,f'{label} el {at:%d/%m a las %H:%M}'))
            if not facts and i:
                before=visits[i-1]
                event=before.get('vehicle_events',{}).get(str(end))
                if event:
                    at=time(event['at'])
                    facts.append((at,f"Salida de {before['farm']} el {at:%d/%m a las %H:%M}"))
            if not facts and not i and clocked(c[0]):
                facts.append((datetime.fromisoformat(day+'T'+c[0]+'-05:00'),
                              f"Programación del {date.fromisoformat(day):%d/%m} a las {c[0]}"))
            v['_plain_start']=(not tractor and len(rows)==1 and c[1]=='!' and clocked(c[0])
                and v.get('context')=='Sin inicio de recorrido registrado.' and not v.get('cause')
                and not any(clocked(x) for x in c[2:]) and v.get('quantity')==0)
            context=v.get('context') or t['detail']
            if v.get('cause') or v.get('impact'):
                if not all(v.get(key,'').strip() for key in ('cause','impact','basis')):
                    raise ValueError('Causa e impacto requieren evidencia')
                context+=' '+v['cause']+' '+v['impact']
            if facts:
                at,label=max(facts)
                if at.date().isoformat()==day:
                    label=label.replace(at.strftime(' el %d/%m a las '),' ').replace(at.strftime(' del %d/%m a las '),' ')
                if label[-5:] not in context:
                    context=label+'. '+context
            v['context']=context
        order=sequence(t,rows,visits)
        if order:
            status+='. '+order
        if len(rows)>1 or not (arrived and loaded):
            status+=f'. Visitas con ingreso {arrived} de {len(rows)}. Cargues finalizados {loaded} de {len(rows)}'
        if pending:
            status+='. Sin ingreso registrado en '+', '.join(pending)
        if any('last_pallet_at' in v and 'load_end_at' not in v for v in visits):
            status=status.replace('Cargue registrado sin salida de finca','Último pallet registrado sin fin de cargue acreditado')
        if tractor:
            status+='. Exportación '+('registrada a las '+t['cells'][16] if clocked(t['cells'][16]) else 'sin registro en la matriz')
        amounts=[v.get('quantity') for v in visits]
        if all(type(x)==int for x in amounts):
            status+=f'. Pallets vinculados al viaje {sum(amounts)}'
    for key,label in [('port_load','Cargue en puerto'),('operational_close','Cierre operativo')]:
        if clocked(t.get(key)):
            at=time(t[key])
            status+=f'. {label} el {at:%d/%m a las %H:%M}'
    t['detail']=status+'. '+t['detail']
    return arrived,loaded,len(rows),clocked(t['cells'][port])


def analyze(raw,visit_rows):
    r=deepcopy(raw)
    trips=r['trips']
    units=r['units']
    cut=time(r['cut'])
    counts=[]
    manifest=r.get('audit',{}).get('manifests',{})
    for t in trips:
        for visit,(row,*_) in zip(t.get('visits',[]),visit_rows(t)):
            c=row['cells']
            tractor=t['kind']=='Tractomula'
            for key,indices in [('load_end_at',[11] if tractor else [3]),
                                ('discharge_at',[] if tractor else [6]),
                                ('inspection_at',[8,9] if tractor else [])]:
                if key in visit:
                    at=time(visit[key])
                    if (at>cut or at.date()<date.fromisoformat(r['day']) or
                            at.strftime('%H:%M') not in [c[j] for j in indices]):
                        raise ValueError('Hora de contexto incompatible con la matriz')
        if t.get('route')!='port':
            counts.append(trip_info(t,visit_rows,r['day']))
        quantities=[v.get('quantity') for v in t.get('visits',[])]
        if quantities and all(type(q)==int for q in quantities) and t['id'] in manifest:
            if sum(quantities)!=manifest[t['id']]['count']:
                raise ValueError('Cantidad por visita distinta del manifiesto de la OP '+str(t['id']))
    if counts and r.get('trips_verified') and all(t.get('visits') for t in trips if t.get('route')!='port'):
        arrivals,loads,total,returns=map(sum,zip(*counts))
        missing=sum(a==0 for a,_,_,_ in counts)
        partial=sum(0<a<n for a,_,n,_ in counts)
        summary=f'Ingreso registrado en {arrivals} de {total} visitas.'
        if missing:
            summary+=f' Viajes sin ingreso inicial · {missing}.'
        if partial:
            summary+=f' Rutas con visitas parciales · {partial}.'
        r['lead']=' '.join(filter(None,[r.get('lead','').strip(),summary]))
        r['notes'].append(f'Fin de cargue registrado en {loads} de {total} visitas. Retorno a puerto o zona externa en {returns} de {len(counts)} viajes a finca.')
    for u in units:
        if not u.get('trip') and any(k in u for k in ('internal_status','external_status','dispatch_ready')):
            u['detail']=u['detail']+' '+equipment_status(u,cut)
    prior=r.get('audit',{}).get('prior_units',[])
    seen={u['id'] for u in units}
    ids={t['id'] for t in trips}
    for u in prior:
        if (u['id'] in seen or not u['id'] or u['trip'] not in ids or date.fromisoformat(u['day'])>=date.fromisoformat(r['day'])
            or not u.get('basis','').strip() or type(u['cross'])!=bool
            or (u['cross'] and type(u.get('cross_closed'))!=bool)
            or (not u['cross'] and u.get('cross_closed'))):
            raise ValueError('Equipo anterior sin trazabilidad o duplicado')
        trip=next(t for t in trips if t['id']==u['trip'])
        if trip['kind']!='Tractomula' or u['id'] not in trip['label'].splitlines()[0].split(' · ')[2:]:
            raise ValueError('Equipo anterior no corresponde al viaje')
        seen.add(u['id'])
        r['notes'].append(f"OP {u['trip']} · {u['id']} programado el {date.fromisoformat(u['day']):%d/%m}. {u['basis']}")
    if r.get('equipment_verified') and r.get('trips_verified') and r.get('audit',{}).get('prior_units_verified') is True:
        for t in trips:
            if t['kind']=='Tractomula' and not any(x.get('trip')==t['id'] for x in units+prior):
                if t.get('route')=='port' and (t.get('no_equipment')=='vehicle_trace' or t.get('transfer')) and 'transport' in r['audit']:
                    continue
                raise ValueError('Falta conciliar un equipo de la jornada')
        active=[u for u in units+prior if u.get('trip') in ids and u.get('cross')]
        if active and all(type(u.get('cross_closed'))==bool for u in active):
            closed=sum(u['cross_closed'] for u in active)
            missing_ids=', '.join(sorted(str(u['trip']) for u in active if not u['cross_closed']))
            note=f'Equipos de viajes del día · Cierre operativo en {closed} de {len(active)} equipos.'
            if missing_ids:
                note+=' Sin cierre registrado · OP '+missing_ids+'.'
            # La tabla ya presenta el mismo conjunto y su cierre.
            if missing_ids or active != [u for u in units if u.get('cross')]:
                r.setdefault('cross_notes',[]).append(note)
    from pallets import normalize
    r["_balance"]=normalize(r)
    # Los textos libres no se reclasifican por palabras sueltas. Conservar
    # literalmente la primera copia de cada observación en su ámbito.
    for key in ('Camiones_notes','Tractomulas_notes','pallet_notes','cross_notes','notes'):
        if key in r:
            if not isinstance(r[key],list) or any(not isinstance(v,str) for v in r[key]):
                raise ValueError('Notas inválidas en '+key)
            r[key]=list(dict.fromkeys(v for v in r[key] if v.strip()))
    return r
