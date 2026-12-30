"""Matriz diaria. Las observaciones se mantienen fuera de la suite."""
from datetime import date
from html import escape
from operations import time

TRUCK = "Prog. veh.|Ing. finca|Pallets|Cargue|Salida finca|Ing. puerto|Descarga|Salida puerto".split("|")
TRACTOR = "Prog. veh.|Programación|Puerto|Ext.|Int.|Asign.|Salida|Finca|Ext.|Int.|Pallets|Cargue|Salida|Puerto|Recibo|Salida|Export.".split("|")
SYMBOLS = {"SO":"flag","ST":"flag","X":"cont","!":"bad","C":"cont","E":"bad","?":"warn","—":"off","·":"off","s/v":"warn"}
from pathlib import Path
from base64 import b64encode
from functools import lru_cache

@lru_cache(maxsize=1)
def identity():
    root=Path(__file__).resolve().parents[1]/"assets"
    def asset(path,mime):
        return "data:"+mime+";base64,"+b64encode((root/path).read_bytes()).decode()
    css=Path(__file__).with_name("approved.css").read_text("utf8")
    for weight,name in [(400,"Regular"),(600,"SemiBold"),(700,"Bold"),(800,"ExtraBold")]:
        font=asset(f"Poppins-{name}.ttf","font/ttf")
        css+="@font-face{font-family:P;src:url("+font+");font-weight:"+str(weight)+"}"
    owner=asset("banasan-logo.png","image/png")
    product=asset("isotipo-sial.svg","image/svg+xml")
    return css, f'<header><img width="224" alt="Banasan" src="{owner}"><figure><img width="56" height="56" alt="" src="{product}"><div><strong>SIAL</strong>Sistema de Información Agrologístico</div></figure></header>'

def indicator(name,items,field,verified,color):
    n=len(items)
    known=verified and all(type(x.get(field)) is bool for x in items)
    k=sum(x.get(field) is True for x in items)
    text="Sin verificar" if not known else "Sin programación" if field=="closed" else "Sin casos"
    if not n or not known:
        color="#52687b"
        bar='<div class="bar none"></div>'
    else:
        qty,pct=ratio(k,n).split(" · ")
        suffix=(" cerrado" if k==1 else " cerrados") if field=="cross_closed" else ""
        text=f'<i>{pct}</i>{qty}{suffix}'
        segments="".join('<s class="on"></s>' if j<k else '<s></s>' for j in range(n)) if n<=40 else f'<s style="background:linear-gradient(to right,var(--c) {100*k/n}%,#dfe7ee {100*k/n}%)"></s>'
        bar=f'<div class="bar" role="img" aria-label="{ratio(k,n)}">{segments}</div>'
    return f'<article style="--c:{color}">{name}<strong>{text}</strong>{bar}</article>'

def ratio(a,b):
    if not b:
        return "Sin casos"
    pct=f"{100*a/b:.1f}".removesuffix(".0").replace(".",",")
    return f"{a} de {b} · {pct} %"

def longdate(d):
    months="enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    return f"{d.day} de {months[d.month-1]} de {d.year}"

VEHICLE_PHASES = {
    "Camión": {1:"farm_in", 4:"farm_out", 5:"port_in", 7:"port_out"},
    "Tractomula": {2:"port_in", 6:"port_out", 7:"farm_in", 12:"farm_out", 13:"port_in", 15:"port_out"},
}

def verify_vehicle_events(t, cut, day):
    from datetime import datetime, timedelta
    evidence=t.get("vehicle_events", {})
    parts=t["label"].split("·")
    previous=None
    for index, phase in VEHICLE_PHASES[t["kind"]].items():
        value=t["cells"][index]
        if value in SYMBOLS:
            continue
        error=f"OP {t['id']} {phase} [{index}]: verificar el hito en Trazabilidad de vehículos"
        event=evidence.get(str(index)) if isinstance(evidence,dict) else None
        if (not isinstance(event,dict) or event.get("source")!="vehicle_trace"
            or event.get("op")!=t["id"] or event.get("event")!=phase
            or len(parts)<2 or not parts[1].splitlines()[0].strip() or event.get("plate")!=parts[1].splitlines()[0].strip()
            or not str(event.get("location") or "").strip()):
            raise ValueError(error)
        try:
            at=datetime.fromisoformat(event["at"])
        except (KeyError,TypeError,ValueError):
            raise ValueError(error) from None
        if (at.utcoffset()!=timedelta(hours=-5) or at.strftime("%H:%M")!=value
            or at.date()<day or at>cut or (previous and at<previous)):
            raise ValueError(error)
        previous=at

def validate(r):
    if time(r["cut"]).date()<date.fromisoformat(r["day"]):
        raise ValueError("Fecha incoherente")
    for key in ("trips","units","farms"):
        ids=[x["id"] for x in r[key]]
        if len(set(ids))!=len(ids) or not all(ids):
            raise ValueError("Identificador ausente o duplicado en "+key)
    cases=r.get("interruptions",[])
    links=set()
    for case in cases:
        if not all(str(case.get(k) or "").strip() for k in ("farm","cause","impact")):
            raise ValueError("Interrupción sin finca, causa o impacto")
        links.update(case.get("trips",[]))
    if links!={t["id"] for t in r["trips"] if t.get("interrupted")}:
        raise ValueError("Viaje interrumpido sin caso o vínculo incorrecto")
    travel_ids={t["id"] for t in r["trips"]}
    for u in r["units"]:
        if u.get("trip") and u["trip"] not in travel_ids:
            raise ValueError("Equipo asociado a un viaje ausente")
        if u.get("cross_closed") and not u.get("cross"):
            raise ValueError("Cierre de crossdocking sin etapa")
        if r.get("equipment_verified") and any(type(u.get(k))!=bool for k in ("cross","exported")):
            raise ValueError("Estado de equipo sin verificar")
    for t in r["trips"]:
        for index,(row,_,_,last,_) in enumerate(visit_rows(t)):
            validate_row(row,r)
            visit_arm(t,index,row["cells"],2 if t["kind"]=="Camión" else 10)
            if "visits" in t and t["closed"] and any(x in row["cells"] for x in ("!","C","SO","ST")):
                raise ValueError("Visita pendiente incompatible con cierre")
        for key in ("port_load","operational_close"):
            stamp(t.get(key),time(r["cut"]))
    for u in r["units"]:
        for key in ("scheduled","internal","external"):
            stamp(u.get(key),time(r["cut"]))
    for f in r["farms"]:
        if len(f["counts"])!=6 or any(type(x)!=int or x<0 for x in f["counts"]):
            raise ValueError("Conteos inválidos")
    if sum(sum(f["counts"]) for f in r["farms"])!=r["unique"]:
        raise ValueError("Conciliar SSCC únicos")

def validate_row(t,r):
    if type(t["closed"])!=bool or type(t.get("contingency",False))!=bool:
        raise ValueError("Estado inválido")
    labels={"Camión":TRUCK,"Tractomula":TRACTOR}[t["kind"]]
    h=t["cells"]
    if len(h)!=len(labels) or h.count("!")>1:
        raise ValueError("Matriz inválida")
    if type(t.get("interrupted",False))!=bool:
        raise ValueError("Interrupción inválida")
    stops=[j for j,v in enumerate(h) if v in ("SO","ST")]
    if stops:
        j=stops[0]
        if (t["closed"] or t.get("contingency") or t.get("interrupted") or
            any(v in ("!","C","X") for v in h) or any(v!="—" for v in h[j+1:])):
            raise ValueError("Estado sin continuidad incompatible con pendiente o cierre")
    if t.get("interrupted"):
        if t["closed"] or t.get("contingency") or h.count("X")!=1 or "!" in h or "C" in h:
            raise ValueError("Interrupción definitiva incompatible con cierre o pendiente")
        if any(v!="—" for v in h[h.index("X")+1:]):
            raise ValueError("Fases posteriores a la interrupción")
    elif "X" in h:
        raise ValueError("Falta clasificar la interrupción")
    verify_vehicle_events(t,time(r["cut"]),date.fromisoformat(r["day"]))
    for v in h:
        if v not in SYMBOLS:
            from datetime import datetime
            datetime.strptime(v,"%H:%M")
    if (t.get("contingency") or "C" in h) and t.get("closed"):
        raise ValueError("Separar contingencia y cierre digital")
    if t.get("closed") and h[labels.index("Salida puerto") if labels==TRUCK else 15] in SYMBOLS:
        raise ValueError("Falta salida final")

def visit_arm(t, index, cells, arm):
    """Keep the OP manifest maximum independent of the displayed visit."""
    visits=t.get("visits")
    if not visits:
        return cells[arm]
    v=visits[index]
    value=v.get("last_arm")
    original=cells[arm]
    if value is not None:
        from datetime import datetime
        if (not v.get("quantity") or not isinstance(value,str)
                or datetime.strptime(value,"%H:%M").strftime("%H:%M")!=value
                or original in SYMBOLS
                or (index<len(visits)-1 and value!=original)):
            raise ValueError("Armado de visita incompatible con el cargue")
    if original in SYMBOLS:
        return original
    if v.get("quantity")==0:
        return "—"
    if value is not None:
        return value
    if index and index==len(visits)-1:
        return "s/v"
    return original


def visit_rows(t):
    truck=t["kind"]=="Camión"
    start,end=(1,5) if truck else (7,13)
    visits=t.get("visits",[{}])
    if not isinstance(visits,list) or not visits:
        raise ValueError("Visitas inválidas")
    previous=None
    for pos,v in enumerate(visits):
        last=pos==len(visits)-1
        farm=v.get("farm","").strip()
        if "visits" in t and not farm:
            raise ValueError("Falta finca")
        qty=v.get("quantity")
        if qty is not None and (type(qty)!=int or qty<0):
            raise ValueError("Cantidad de visita inválida")
        if v.get("quantity_pending") and (qty!=0 or t["closed"] or t.get("interrupted")):
            raise ValueError("Pendiente de cantidad incompatible con el viaje")
        cells=t["cells"][:]
        events=t.get("vehicle_events",{})
        if not last:
            local=v["phases"]
            if len(local)!=end-start:
                raise ValueError("Fases de visita incompletas")
            cells[start:end]=local
            cells[end:]=["—"]*(len(cells)-end)
            events={k:e for k,e in events.items() if int(k)<start}
            events.update({k:e for k,e in v["vehicle_events"].items() if start<=int(k)<end})
            check=dict(t,cells=cells,vehicle_events=events,closed=False,interrupted=False)
            check.pop("visits")
            yield check,farm,qty,False,v.get("context","")
        else:
            if "phases" in v or "vehicle_events" in v:
                raise ValueError("Usar la matriz de la OP para la última visita")
            yield t,farm,qty,True,v.get("context","")
        if v.get("quantity_pending") and ("!" in cells or any(k in cells for k in ["SO","ST","C","X"])):
            raise ValueError("Revisar primer pendiente de la visita")
        for j in (start,end-1):
            if cells[j] not in SYMBOLS:
                from datetime import datetime
                at=datetime.fromisoformat(events[str(j)]["at"])
                if farm and events[str(j)]["location"].strip().casefold()!=v.get("location",farm).strip().casefold():
                    raise ValueError("La traza no corresponde a la finca de la visita")
                if previous and at<previous:
                    raise ValueError("Visitas fuera de orden")
                previous=at


def stamp(value,cut):
    from datetime import datetime,timedelta
    if value is None:
        return "s/v"
    if value in SYMBOLS:
        return value
    at=datetime.fromisoformat(value)
    if at.utcoffset()!=timedelta(hours=-5) or at>cut:
        raise ValueError("Hito fuera del corte")
    return at.strftime("%d/%m %H:%M")


def inspection_cell(unit,key,cut):
    from insights import INSPECTIONS,inspection_status
    status=inspection_status(unit,key,cut)
    label,style=INSPECTIONS[status]
    hour=stamp(unit.get(key),cut)
    if hour not in SYMBOLS:
        if status=='approved':
            return hour
        label+=chr(10)+hour
    return dict(text=label.capitalize(),style=style)


def table(head,rows,wide=False,total=False,ops=None):
    cls="route" if wide else "pallet"
    html=f'<div class="scroll"><table class="{cls}"><tr>'
    if wide:
        html+='<th rowspan="2" style="width:310px">Viaje · Placa · Contenedor<br>Finca o destino</th>'
        for title,n,color,bg in [("Programación",2,"005caa","edf5fd"),("Puerto de origen",5,"005caa","edf5fd"),("Finca",3,"396c42","f0f6ed"),("Cargue y salida",4,"855b04","fbf6e9"),("Retorno a puerto",4,"21677b","edf6f7")]:
            html+=f'<th class="g" style="--c:#{color};--b:#{bg}" colspan="{n}">{title}</th>'
        html+='</tr><tr>'
        head="Vehíc. Equipo Ingreso Ext. Int. Asign. Salida Ingreso Ext. Int. Armado Cant. Cargue Salida Ingreso Recibo Salida Export.".split()
    html+="".join("<th>"+escape(x)+"</th>" for x in head)+"</tr>"
    for i,row in enumerate(rows):
        html+='<tr class="'+('total' if total and i==len(rows)-1 else '')+'">'
        if ops and ops[i] is not None:
            html=html[:-1]+' data-op="'+escape(ops[i])+'">'
        for j,item in enumerate(row):
            if item is None:
                continue
            if isinstance(item,tuple):
                html+=f'<td class="off" colspan="{item[0]}">Puerto al terminar la ruta</td>'
                continue
            v=str(item)
            style=SYMBOLS.get(v,"ok" if j and ":" in v else "") if j else ""
            if isinstance(item,dict):
                v,style=item["text"],item["style"]
            if ops and j:
                v={"!":"Falta","?":"Por definir","SO":"Sin operación"}.get(v,v)
            if item=="0 !":
                style="bad"
            if j and not total and type(item)==int and item>0:
                style="ok"
            html+=f'<td class="{style}">'+escape(v).replace(chr(10),"<small>",1)+("</small>" if chr(10) in v else "")+"</td>"
        html+="</tr>"
    return html+"</table></div>"


def cross_table(cross,trips,cut,verified):
    lookup={t["id"]:t for t in trips}
    rows=[]
    for u in cross:
        op=u.get("trip")
        t=lookup.get(op,{})
        quantities=[v.get("quantity") for v in t.get("visits",[])]
        origin=sum(quantities) if quantities and all(type(q)==int for q in quantities) else None
        count=(u.get("load_snapshot") or {}).get("count")
        if count is not None and (type(count)!=int or count<0):
            raise ValueError("Saldo inválido")
        if sum(x.get("trip")==op for x in cross)>1:
            origin=None
        moves=u.get("movements",{})
        out,back=moves.get("unloaded"),moves.get("reloaded")
        if "movements" in u:
            if not u.get("cross_closed") or any(type(x)!=int or x<0 for x in (origin,out,back,count)) or out>origin or origin-out+back!=count:
                raise ValueError("Saldo de crossdocking inconsistente para "+u["id"])
        def state(key):
            return ("Sí" if u[key] else "Sin registrar") if verified and type(u.get(key))==bool else "s/v"
        closed=stamp(t["operational_close"],cut) if t.get("operational_close") and u.get("cross_closed") and verified else state("cross_closed")
        farms=", ".join(dict.fromkeys(v["farm"] for v in t.get("visits",[]) if v.get("farm")))
        loaded=stamp(t["port_load"],cut) if t.get("port_load") else "s/v"
        rows.append([(op or "Sin OP")+" · "+u["id"],farms or "s/v",origin,out,back,count,loaded,closed,state("exported")])
    def total(k):
        return f"{sum(u[k] for u in cross)} de {len(cross)}" if verified and all(type(u.get(k))==bool for u in cross) else "s/v"
    totals=[sum(col) if all(type(v)==int for v in col) else "s/v" for col in list(zip(*rows))[2:6]]
    rows.append(["Total","—",*totals,"—",total("cross_closed"),total("exported")])
    return table(["OP · Equipo","Finca de origen","Origen","Descargados","Recargados","Saldo","Cargue en puerto","Cierre operativo","Exportación"],
                 [["s/v" if v is None else v for v in row] for row in rows],total=True)


def note_block(notes, pending=False):
    """Notas literales, sin inferir estados por palabras sueltas."""
    if not isinstance(notes,list) or any(not isinstance(n,str) or not n.strip() for n in notes):
        raise ValueError("Se requiere una lista de observaciones no vacías")
    if not notes:
        return ""
    kind,label=("cross_pending","Pendientes de verificación") if pending else ("cross_notes","Observaciones")
    items="".join("<li>"+escape(n)+"</li>" for n in dict.fromkeys(notes))
    return f'<div class="{kind}"><strong>{label}</strong><ul>{items}</ul></div>'


def document(r,previous=None):
    from transport import reconcile, panel, is_port
    port_status={}
    source_details={t["id"]:t.get("detail","") for t in r["trips"]}
    entries=reconcile(r,port_status) if "transport" in r.get("audit",{}) else None
    if entries is None and any(is_port(t) for t in r["trips"]):
        raise ValueError("Falta Transporte para traslados")
    validate(r)
    from insights import analyze,resolve_loads
    r=resolve_loads(r)
    validate(r)
    r=analyze(r,visit_rows)
    day=date.fromisoformat(r["day"])
    cut=time(r["cut"])
    trips,units=r["trips"],r["units"]
    trucks=[x for x in trips if x["kind"]=="Camión"]
    tractors=[x for x in trips if x["kind"]=="Tractomula"]
    cross=[x for x in units if x.get("cross")]
    done=sum(t["closed"] for t in trips)
    title=ratio(done,len(trips)).replace(" · "," viajes completaron el recorrido vehicular　/　") if trips else "Sin viajes programados"
    metrics=[("Viajes",trips,"closed"),("Camiones",trucks,"closed"),("Tractomulas",tractors,"closed"),("Contenedores de origen",units,"origin_closed"),("Crossdocking",cross,"cross_closed")]
    css,logos=identity()
    css+="@page{size:1600px "+str(3000+140*len(trips)+180*sum(len(t.get("visits",[{}])) for t in trips)+120*len(units)+80*len(r["farms"]))+"px;margin:0}"
    if len(trips)==1:
        title=("1 de 1 viaje completado　/　100 %" if done else "0 de 1 viaje completado　/　0 %")
    elif done==1:
        title=title.replace("viajes completaron","viajes completó").replace("1 de 1 viajes","1 de 1 viaje")
    if r.get("trips_verified") is not True:
        title="Cobertura vehicular sin verificar"
    title,_,percent=title.partition("　/　")
    page=f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SIAL · {day}</title><style>{css}</style><main>{logos}<h1><span>{percent}</span>{escape(title)}</h1><p>Programaciones del <b>{longdate(day)}</b>　 /　 Semana {escape(str(r["week"]))}　 /　 Consulta del {longdate(cut)} a las {cut:%H:%M}, hora de Colombia</p><section>'
    before,headline=page.split("<h1>",1)
    heading,meta=headline.split("</h1>",1)
    page=before+'<div class="meta">'+meta.removesuffix("<section>")+'</div><h1>'+heading+'</h1><section>'
    for (name,items,field),color in zip(metrics,["#19486b","#005caa","#316d40","#895c06","#106879"]):
        page+=indicator(name,items,field,(r.get("trips_verified") is True if field=="closed" else r.get("equipment_verified") is True),color)
    page+='</section><div class="note"><b>'+escape(r["title"])+'</b><br>'+escape(r.get("lead",""))+'</div>'
    audit=r.get("audit",{})
    if audit.get("partial",{}).get("accepted"):
        page+='<p><b>Informe parcial</b></p>'
    if audit.get("limitation"):
        page+='<p>'+escape(audit.get("summary_limit") or audit["limitation"])+'</p>'
    if previous:
        if previous.get("company") != r.get("company") or previous.get("format") != r.get("format"):
            raise ValueError("Empresa o formato incompatible")
        if previous["day"]!=r["day"] or previous["source"]!=r["source"] or time(previous["cut"])>=cut or "unique" not in previous:
            raise ValueError("Cortes incompatibles")
        if r.get("pallets_verified") is True and previous.get("pallets_verified") is True:
            page+=f'<p>{r["unique"]-previous["unique"]:+d} pallets desde {time(previous["cut"]):%H:%M}</p>'
    codes={"!":"Rojo · Primer pendiente por visita","·":"Gris · Sin registro","—":"Gris · No aplica","?":"Según ruta","X":"Interrupción definitiva","SO":"Sin operación efectiva","ST":"Sin traza posterior","E":"Error","C":"Contingencia","s/v":"Sin verificar"}
    seen_codes=set()
    def legend_for(items):
        used=[k for k in codes if k not in seen_codes and any(k in x["cells"] for x in items)]
        seen_codes.update(used)
        return "　".join(f"<b>{k}</b> {codes[k]}" for k in used)
    completed=sorted((str(t["id"]) for t in trips if t["closed"]),key=lambda v:(not v.isdecimal(),int(v) if v.isdecimal() else v))
    supplementary=''
    if completed:
        supplementary+='<p><b>Recorrido completado</b> · '+escape(", ".join(completed))+'</p>'
    covered={u.get("trip") for u in cross}
    closed_ops={u.get("trip") for u in cross if u.get("cross_closed") and r.get("equipment_verified")}
    milestones=[]
    for t in trips:
        for key,name in [("port_load","Cargue en puerto"),("operational_close","Cierre operativo")]:
            if t.get(key) and t[key] not in SYMBOLS:
                if t["id"] in (covered if key=="port_load" else closed_ops):
                    continue
                milestones.append((time(t[key]),name,str(t["id"])))
    milestones_html=""
    if milestones:
        groups={}
        for at,name,op in sorted(milestones):
            groups.setdefault((at.date(),name),[]).append((op,at))
        parts=[]
        for (when,name),events in groups.items():
            values=", ".join(f"OP {op} "+at.strftime("%d/%m %H:%M" if len(events)==1 else "%H:%M") for op,at in events)
            parts.append(name+(when.strftime(" %d/%m") if len(events)>1 else "")+" · "+values)
        milestones_html='<p class="milestones">'+escape("　 /　 ".join(parts))+'</p>'
    legend_shown=False
    detail=''
    for label,items,cols in [('Camiones',trucks,TRUCK),('Tractomulas',[t for t in tractors if not is_port(t)],TRACTOR)]:
        if not items:
            continue
        starts={}
        pending={}
        rows=[]
        symbols=[]
        ops=[]
        truck=cols==TRUCK
        idx=2 if truck else 10
        phases=(["Programación vehicular","Ingreso a finca","Armado","Cargue","Salida de finca","Ingreso a puerto","Descarga","Salida de puerto"] if truck else
                ["Programación vehicular","Programación de equipo","Ingreso a puerto de origen","Inspección externa del vacío","Inspección interna del vacío","Despacho vacío","Salida de origen","Ingreso a finca","Inspección externa en finca","Inspección interna en finca","Armado","Cargue","Salida de finca","Retorno a puerto","Recibo","Salida final","Exportación"])
        for t in items:
            for index,(row,farm,qty,last,context) in enumerate(visit_rows(t)):

                name=t["label"]
                if farm:
                    identity_line=" · ".join(name.split(chr(10))[0].split("·")[:2 if truck else 3])
                    name=identity_line+chr(10)+farm
                cells=row["cells"][:]
                if t.get("visits",[{}])[index].get("quantity_pending"):
                    pending.setdefault("Pallets del viaje",[]).append((str(t["id"]),farm+" · "+(context or t["detail"])))
                    qty="0 !"
                if "!" in cells and (last or cells.index("!")>=(1 if truck else 7)):
                    phase=phases[cells.index("!")]
                    info=" · ".join(filter(None,[farm,context or t.get("detail","")]))
                    visit=t.get("visits",[{}])[index]
                    if visit.get("context","").startswith("Pendiente principal. ") and len(t.get("visits",[]))>1:
                        info=info.replace("Pendiente principal. ","",1)
                    if visit.get("_plain_start"):
                        starts.setdefault(farm,[]).append(f'OP {t["id"]} ({cells[0]})')
                    elif "_depends_on" not in visit:
                        for later in t.get("visits",[]):
                            if later.get("_depends_on")==index:
                                info+=" "+later["farm"]+" depende de esta salida. "+later["_dependent_note"]
                        pending.setdefault(phase,[]).append((str(t["id"]),info))
                if not last:
                    n=3 if truck else 4
                    cells[-n:]=[(n,)]+[None]*(n-1)
                cells[idx]=visit_arm(t,index,cells,idx)
                symbols.append(dict(row,cells=cells[:]))
                cells.insert(idx+1,qty if qty is not None else "s/v")
                ops.append(t["id"] if index==0 and entries is not None else None)
                if last:
                    for pos,key in ((6,"discharge_at"),(7,None)) if truck else ((15,None),):
                        value=(t.get("visits") or [{}])[-1].get(key) if key else t.get("vehicle_events",{}).get(str(pos),{}).get("at")
                        if value and value not in SYMBOLS and time(value).date()!=day and cells[pos+1]==time(value).strftime("%H:%M"):
                            cells[pos+1]=time(value).strftime("%d/%m %H:%M")
                rows.append([name]+cells)
        count=str(len(rows)) if all("visits" in t for t in items) else "Sin verificar"
        amounts=[row[idx+2] for row in rows]
        amount=f" · {sum(amounts)} pallets de origen" if all(type(x)==int for x in amounts) else ""
        page+=f'<h2>{label}<span>Viajes · {len(items)}　 /　 Visitas previstas · {count}{amount}</span></h2>'
        observations=[r[label]] if r.get(label) else []
        page+=table(["Viaje · placa · finca",*cols[:idx],"Armado","Cant. pallets",*cols[idx+1:]],rows,not truck,ops=ops)
        legend=("" if legend_shown else "Verde · Registro confirmado　")
        legend+=legend_for(symbols)
        if not truck:
            legend+="　 Ext. / Int. · Inspección externa / interna　 Asign. · Asignación del vacío al vehículo"
        page+='<div class="legend">'+legend+'</div>'
        legend_shown=True
        observations.extend(r.get(label+"_notes",[]))
        actions=[]
        for t in items:
            if "SO" in t["cells"]:
                observations.append("OP "+t["id"]+" · "+(source_details[t["id"]] or "Sin operación efectiva"))
        for farm,group in starts.items():
            actions.append("Ingreso a finca · Sin inicio registrado (hora programada) · "+farm+" · "+", ".join(group))
        for phase,group in pending.items():
            if phase=="Salida de puerto" and len(group)>1:
                actions.append("Salida de puerto · OP "+", ".join(op for op,_ in group)+". Verificar la salida física en portería.")
                supplementary+="".join("<p>"+escape(phase+" · "+op+" · "+info)+"</p>" for op,info in group)
            else:
                actions.extend(phase+" · "+op+" · "+info for op,info in group)
        page+=note_block(observations)+note_block(actions,True)
    if entries is not None:
        registry={v["id"]:v for v in audit["transport"]["rows"]}
        direct=[t for t in trips if is_port(t)]
        if direct:
            page+=f'<h2>Traslados a puerto<span>{len(direct)} viajes</span></h2>'
            missing=sum(bool(t.get("no_equipment")) for t in direct)
            port_notes=[]
            port_pending=[]
            if missing:
                port_pending.append(f"Sin contenedor confirmado · {missing} de {len(direct)}. Verificar la asignación de equipo.")
            port_rows=[]
            for t in direct:
                op=t["id"]
                v=registry[op]
                values=[]
                for j in (0,2,5,6,13,15):
                    cell=t["cells"][j]
                    at=t.get("vehicle_events",{}).get(str(j),{}).get("at")
                    if at and time(at).date()!=day and cell==time(at).strftime("%H:%M"):
                        cell=stamp(at,cut)
                    values.append(cell)
                port_rows.append([op+" · "+v["plate"]+chr(10)+v["destination"],*values])
                link=t.get("transfer")
                if link:
                    port_notes.append("OP "+op+" · Consolidado "+link["equipment"]+" · "+stamp(link["at"],cut)+" · "+link["basis"])
                if not t["closed"]:
                    action="Verificar el siguiente hito del traslado." if link or t.get("vehicle_events") else "Verificar ruta y despacho."
                    port_pending.append("OP "+op+" · "+port_status[op]+". "+action)
                if source_details[op]:
                    port_notes.append("OP "+op+" · "+source_details[op])
            page+=table(["OP · Placa / Destino","Prog. vehículo","Ingreso origen","Despacho","Salida origen","Ingreso puerto","Salida final"],port_rows,ops=[t["id"] for t in direct])
            page+=note_block(port_notes)+note_block(port_pending,True)
        supplementary+=panel(r,entries).replace(" data-op=", " data-entry=")
    for t in trips:
        state=' · Interrupción definitiva en SIAL' if t.get('interrupted') else ''
        detail+='<article class="trip"><strong>'+escape(t["label"].replace(chr(10),' · '))+state+'</strong><div>'+escape((entries[t['id']]+' · ' if entries is not None else '')+t["detail"])+'</div></article>'
    cases=r.get("interruptions",[])
    if cases:
        farms_count=len({c["farm"] for c in cases})
        linked_count=len({i for c in cases for i in c.get("trips",[])})
        page+=f'<h2>Interrupciones por finca<span>Fincas afectadas · {farms_count}　 /　 Viajes identificados · {linked_count}</span></h2>'
    for case in cases:
        ref=", ".join("OP-"+str(n) for n in case.get("trips",[]))
        page+='<aside><b>'+escape(case["farm"])+'<em>'+escape(ref)+'</em></b><div>'+escape(case["cause"]+" "+case["impact"])+'</div></aside>'
    orphan=[u for u in units if not u.get("trip")]
    if orphan:
        page+=f'<h2>Contenedores sin vehículo<span>{len(orphan)} equipo{"s" if len(orphan)!=1 else ""}</span></h2>'
        page+=table(["Contenedor","Programación","Interna","Externa"],
                    [[u["id"],stamp(u.get("scheduled"),cut),inspection_cell(u,"internal",cut),inspection_cell(u,"external",cut)] for u in orphan])
    farms=r["farms"]
    from pallets import lines
    balance=r["_balance"]
    rows=list(balance.rows)
    sums=balance.totals
    info="SSCC únicos" if farms else ""
    noun="pallet" if r["unique"]==1 else "pallets"
    page+=f'<h2>{r["unique"]} {noun} por finca<span>{info}</span></h2>'
    if r.get("pallets_verified") is False:
        page=page.rsplit("<h2>",1)[0]+"<h2>Pallets por finca<span>Cobertura parcial · Total sin verificar</span></h2>"
    if farms:
        rows.append(["Subtotal visible" if r.get("pallets_verified") is False else "Total",*sums,str(r["unique"])+(" *" if balance.exceptions else "")])
        page+=table("Finca|Solo armados|En camión|En tránsito|Recibidos|Desc. camión|Desc. contenedor|Recargados|Exportados|Total".split("|"),rows,total=True)
    facts=lines(balance,r["unique"])
    if audit.get("manifests"):
        facts.insert(0,("Manifiestos por OP",str(len(audit["manifests"]))))
    compact=[(k,v) for k,v in facts if k in ("Manifiestos por OP","Vínculo de origen","En puerto","Descargados")]
    if compact:
        page+='<div class="balances">'+"".join("<div><strong>"+escape(k)+"</strong>"+escape(v)+"</div>" for k,v in compact)+"</div>"
    page+=note_block([k+" · "+v for k,v in facts if (k,v) not in compact]+r.get("pallet_notes",[]))
    page+=note_block(r.get("pallet_pending",[]),True)
    cross_text="Sin casos registrados" if not cross else f'{sum(x.get("exported") is True for x in cross)} de {len(cross)} equipos con exportación registrada'
    if not r.get("equipment_verified") or any(type(u.get("exported"))!=bool for u in cross): cross_text="Cobertura sin verificar"
    if len(cross)==1 and r.get("equipment_verified"):
        cross_text="1 equipo con exportación registrada" if cross[0]["exported"] else "1 equipo sin exportación registrada"
    if cross and r.get("equipment_verified") and all(type(u.get("cross_closed")) is bool for u in cross):
        closed=sum(u["cross_closed"] for u in cross)
        cross_text=f"Equipos programados · Cierre operativo {closed} de {len(cross)}　/　"+cross_text
    page+='<h2>Crossdocking<span>'+cross_text+'</span></h2>'
    if cross:
        page+=cross_table(cross,trips,cut,r.get("equipment_verified"))
    page+=milestones_html
    page+=note_block(r.get("cross_notes",[]))+note_block(r.get("cross_pending",[]),True)
    footer="""<footer class="guide">
    <div><strong>Carga</strong>Cant. = pallets por visita. Armado / Pallets = hora del último armado de la visita. Cargue = fin del cargue. Si solo consta el último pallet, se indica en el detalle.</div>
    <div><strong>Recorrido</strong>En rutas a finca, la salida de origen marca el inicio del traslado. La salida final confirma el retorno y la salida física del vehículo. Una salida intermedia no confirma el retorno.</div>
    <div><strong>Estado al corte</strong>Pendiente indica que falta evidencia. El cierre vehicular, el cierre operativo y la exportación se verifican por separado.</div>
    </footer>"""
    scope=" · Sin WhatsApp" if audit.get("whatsapp",{}).get("status")=="excluded" else ""
    footer+=f'<footer class="source"><span>Fuente · SIAL web{scope}</span><span>{len(trips)} OP · Programación {day:%d/%m/%Y} · Corte {cut:%d/%m/%Y %H:%M} Colombia</span></footer>'
    extra=supplementary
    if orphan:
        extra+="<h2>Observaciones de equipos sin vehículo</h2>"
        by_status={}
        for item in orphan:
            by_status.setdefault(item["detail"],[]).append(item["id"])
        for observation,ids in by_status.items():
            extra+="<article><b>"+escape(", ".join(ids))+"</b> · "+escape(observation)+"</article>"
    extra+='<h2>Detalle de armado y carga</h2>'
    if farms:
        extra+=table(["Finca","Primer armado","Último armado","Cargados sin salida"],[[x["id"],x["first"],x["last"],x["counts"][1]] for x in farms])
    printed={audit.get('summary_limit') or audit.get('limitation')} if audit.get('limitation') else set()
    def once(note):
        if not note or note in printed:
            return ''
        printed.add(note)
        return '<p>'+escape(note)+'</p>'
    extra+=once(r['source_note'])
    for key,label in [("whatsapp","WhatsApp"),("trips","Vehículos"),("equipment","Contenedores"),("pallets","Pallets"),("errors","Errores")]:
        if key in audit:
            extra+='<p><b>'+label+'</b> · '+escape(audit[key]["scope"])+'</p>'
    extra+=once(audit.get('limitation'))
    for conflict in audit.get("conflicts",[]):
        if conflict.get("scope")=="observation":
            continue
        extra+='<article><b>'+escape(conflict["topic"])+'</b> · '+escape(" / ".join(conflict[k] for k in ("a","b","result")))+'</article>'
    for note in r["notes"]:
        extra+=once(note)
    if r["alerts"]:
        extra+='<h2>Estado al corte y observaciones</h2>'+''.join('<article><b>'+escape(a)+'</b>　'+escape(z)+'</article>' for a,z in r["alerts"])
    extra+='<p><b>Viajes anteriores</b>　'+escape(r["prior"])+'</p>'
    extra+='<h2>Bitácora y conciliación</h2>'+''.join('<article><b>'+escape(a)+'</b><br>'+escape(z)+'</article>' for a,z in r["history"])
    extra+='<h2>Detalle por viaje</h2><input aria-label="Buscar viaje" placeholder="Placa, viaje, finca o equipo" oninput="document.querySelectorAll(\'.trip\').forEach(d=>d.hidden=!d.textContent.toLowerCase().includes(this.value.toLowerCase()))">'+detail
    interaction="""<script>
const field=document.querySelector('#more input'), trips=[...document.querySelectorAll('.trip')];
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
field.oninput=()=>{const key=normalize(field.value.trim()).replace(/^op[- ]*/,'');
trips.forEach(t=>t.hidden=!normalize(t.textContent).includes(key))};
for(const row of document.querySelectorAll('tr[data-op]')){
 const cell=row.cells[0], button=document.createElement('button');
 button.type='button';button.className='op';button.append(cell.firstChild);cell.prepend(button);
 button.onclick=()=>{field.value=row.dataset.op;field.oninput();field.focus();field.scrollIntoView({block:'center'})};
}
</script>"""
    return page+footer+"</main></html>",page+footer+'<div id="more">'+extra+"</div></main>"+interaction+"</html>"
