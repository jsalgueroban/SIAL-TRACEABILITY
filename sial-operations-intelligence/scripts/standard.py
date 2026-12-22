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
            or len(parts)<2 or not parts[1].strip() or event.get("plate")!=parts[1].strip()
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
    for f in r["farms"]:
        if len(f["counts"])!=6 or any(type(x)!=int or x<0 for x in f["counts"]):
            raise ValueError("Conteos inválidos")
    if sum(sum(f["counts"]) for f in r["farms"])!=r["unique"]:
        raise ValueError("Conciliar SSCC únicos")

def table(head,rows,wide=False,total=False):
    cls="route" if wide else "pallet"
    html=f'<div class="scroll"><table class="{cls}"><tr>'
    if wide:
        html+='<th rowspan="2" style="width:310px">Viaje · Placa · Contenedor<br>Finca o destino</th>'
        for title,n,color,bg in [("Programación",2,"005caa","edf5fd"),("Puerto de origen",5,"005caa","edf5fd"),("Finca",3,"396c42","f0f6ed"),("Cargue y salida",3,"855b04","fbf6e9"),("Retorno a puerto",4,"21677b","edf6f7")]:
            html+=f'<th class="g" style="--c:#{color};--b:#{bg}" colspan="{n}">{title}</th>'
        html+='</tr><tr>'
        head="Vehíc. Equipo Ingreso Ext. Int. Asign. Salida Ingreso Ext. Int. Pallets Cargue Salida Ingreso Recibo Salida Export.".split()
    html+="".join("<th>"+escape(x)+"</th>" for x in head)+"</tr>"
    for i,row in enumerate(rows):
        html+='<tr class="'+('total' if total and i==len(rows)-1 else '')+'">'
        for j,item in enumerate(row):
            v=str(item)
            style=SYMBOLS.get(v,"ok" if j and ":" in v else "") if j else ""
            html+=f'<td class="{style}">'+escape(v).replace(chr(10),"<small>",1)+("</small>" if chr(10) in v else "")+"</td>"
        html+="</tr>"
    return html+"</table></div>"

def document(r,previous=None):
    validate(r)
    day=date.fromisoformat(r["day"])
    cut=time(r["cut"])
    trips,units=r["trips"],r["units"]
    trucks=[x for x in trips if x["kind"]=="Camión"]
    tractors=[x for x in trips if x["kind"]=="Tractomula"]
    cross=[x for x in units if x.get("cross")]
    done=sum(t["closed"] for t in trips)
    title=ratio(done,len(trips)).replace(" · "," viajes completaron el recorrido vehicular　/　") if trips else "Sin viajes programados"
    metrics=[("Camiones",trucks,"closed"),("Tractomulas",tractors,"closed"),("Contenedores de origen",units,"origin_closed"),("Crossdocking",cross,"cross_closed")]
    css,logos=identity()
    css+="@page{size:1600px "+str(3000+110*len(trips)+80*len(r["farms"]))+"px;margin:0}"
    if len(trips)==1:
        title=("1 de 1 viaje completado　/　100 %" if done else "0 de 1 viaje completado　/　0 %")
    elif done==1:
        title=title.replace("viajes completaron","viajes completó").replace("1 de 1 viajes","1 de 1 viaje")
    if r.get("trips_verified") is not True:
        title="Cobertura vehicular sin verificar"
    title,_,percent=title.partition("　/　")
    page=f'<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SIAL · {day}</title><style>{css}</style><main>{logos}<h1><span>{percent}</span>{escape(title)}</h1><p>Programaciones del <b>{longdate(day)}</b>　 /　 Semana {escape(str(r["week"]))}　 /　 Consulta del {longdate(cut)} a las {cut:%H:%M}, hora de Colombia</p><section>'
    for (name,items,field),color in zip(metrics,["#005caa","#316d40","#895c06","#106879"]):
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
    codes={"!":"Primer pendiente","·":"Sin registro","—":"No aplica","?":"Según ruta","X":"Interrupción definitiva","SO":"Sin operación efectiva","ST":"Sin traza posterior","E":"Error","C":"Contingencia","s/v":"Sin verificar"}
    def legend_for(items): return "　　".join(f"<b>{k}</b> {v}" for k,v in codes.items() if any(k in x["cells"] for x in items))
    detail='' 
    for label,items,cols in [('Camiones',trucks,TRUCK),('Tractomulas',tractors,TRACTOR)]:
        if not items:
            continue
        page+='<h2>'+label+'<span>'+escape(r.get(label,""))+'</span></h2>'
        page+=table(['Radicado · placa · finca' if cols==TRUCK else 'Viaje · placa · contenedor']+cols,[[x["label"]]+x["cells"] for x in items],cols==TRACTOR)
        page+='<div class="legend">'+legend_for(items)+("　　Ext. / Int.　Inspección externa / interna" if cols==TRACTOR else "")+"</div>"
        for note in r.get(label+"_notes",[]):
            page+='<p>'+escape(note)+'</p>'
        for t in items:
            state=' · Interrupción definitiva en SIAL' if t.get('interrupted') else ''
            detail+='<details><summary>'+escape(t["label"].replace(chr(10),' · '))+state+'</summary><div>'+escape(t["detail"])+'</div></details>'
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
        page+='<h2>Contenedores sin vehículo</h2>'
    for item in orphan:
        page+='<aside><b>'+escape(item["id"])+'</b><div>'+escape(item["detail"])+'</div></aside>'
    farms=r["farms"]
    rows=[]
    linked=0
    exceptions=[]
    for f in farms:
        built,loaded,transit,received,exported,other=f["counts"]
        truck,unit,reload=f.get("breakdown",[0,0,0])
        if min(truck,unit,reload)<0 or truck+unit+reload>other:
            raise ValueError("Desglose de SSCC inconsistente")
        if not 0<=f.get("linked",0)<=sum(f["counts"]):
            raise ValueError("Vínculos fuera del total")
        linked+=f.get("linked",0)
        extra_count=loaded+other-truck-unit-reload
        name=f["id"].split(" · ")[-1]
        if loaded:
            exceptions.append(f"{name} · {loaded} con cargue sin salida registrada")
        if extra_count>loaded:
            exceptions.append(f"{name} · {extra_count-loaded} en otros estados sin desglose")
        rows.append([name,built,transit,received,truck,unit,reload,exported,str(sum(f["counts"]))+(" *" if extra_count else "")])
    sums=[sum(x[i] for x in rows) for i in range(1,8)]
    info=f"{sums[0]} solo " + ("armado" if sums[0]==1 else "armados")
    if farms and all("linked" in x for x in farms):
        link_text="vinculado" if linked==1 else "vinculados"
        info=f"{linked} {link_text} a viajes y {info}"
    noun="pallet" if r["unique"]==1 else "pallets"
    page+=f'<h2>{r["unique"]} {noun} por finca<span>{info}</span></h2>'
    if r.get("pallets_verified") is False:
        page=page.rsplit("<h2>",1)[0]+"<h2>Pallets por finca<span>Cobertura parcial · Total sin verificar</span></h2>"
    if farms:
        diff=r["unique"]-sum(sums)
        rows.append(["Subtotal visible" if r.get("pallets_verified") is False else "Total",*sums,str(r["unique"])+(" *" if diff else "")])
        page+=table("Finca|Solo armados|En tránsito|Recibidos|Desc. camión|Desc. contenedor|Recargados|Exportados|Total".split("|"),rows,total=True)
        if diff:
            page+='<small>* Incluidos en el total　'+escape(" / ".join(exceptions))+'</small>'
    cross_text="Sin casos registrados" if not cross else f'{sum(x.get("exported") is True for x in cross)} de {len(cross)} equipos con exportación registrada'
    if not r.get("equipment_verified") or any(type(u.get("exported"))!=bool for u in cross): cross_text="Cobertura sin verificar"
    if len(cross)==1 and r.get("equipment_verified"):
        cross_text="1 equipo con exportación registrada" if cross[0]["exported"] else "1 equipo sin exportación registrada"
    if cross and r.get("equipment_verified") and all(type(u.get("cross_closed")) is bool for u in cross):
        closed=sum(u["cross_closed"] for u in cross)
        cross_text=f"Cierre operativo {closed} de {len(cross)}　/　"+cross_text
    page+='<h2>Crossdocking<span>'+cross_text+'</span></h2>'
    for note in r.get("cross_notes",[]):
        page+='<p>'+escape(note)+'</p>'
    footer='<footer>Pallets = hora del último armado vinculado. Cargue = último pallet en camión o cierre del cargue del contenedor.<br>El HTML detalla las fases y las incidencias. El retorno de origen y el crossdocking se evalúan por separado.</footer>'
    extra='<h2>Detalle de armado y carga</h2>'
    if farms:
        extra+=table(["Finca","Primer armado","Último armado","Cargados sin salida"],[[x["id"],x["first"],x["last"],x["counts"][1]] for x in farms])
    extra+='<p>'+escape(r["source_note"])+'</p>'
    for key,label in [("whatsapp","WhatsApp"),("trips","Vehículos"),("equipment","Contenedores"),("pallets","Pallets"),("errors","Errores")]:
        if key in audit:
            extra+='<p><b>'+label+'</b> · '+escape(audit[key]["scope"])+'</p>'
    if audit.get("limitation"):
        extra+='<p>'+escape(audit["limitation"])+'</p>'
    for conflict in audit.get("conflicts",[]):
        if conflict.get("scope")=="observation":
            continue
        extra+='<article><b>'+escape(conflict["topic"])+'</b> · '+escape(" / ".join(conflict[k] for k in ("a","b","result")))+'</article>'
    for note in r["notes"]:
        extra+='<p>'+escape(note)+'</p>'
    if r.get("interruptions"):
        extra+='<h2>Interrupciones definitivas en SIAL</h2>'
        for case in r["interruptions"]:
            extra+='<article><b>'+escape(case["farm"])+'</b>　'+escape(case["cause"])+' '+escape(case["impact"])+'</article>'
    extra+='<h2>Estado al corte y observaciones</h2>'+''.join('<article><b>'+escape(a)+'</b>　'+escape(z)+'</article>' for a,z in r["alerts"])
    extra+='<p><b>Viajes anteriores</b>　'+escape(r["prior"])+'</p>'
    extra+='<h2>Bitácora y conciliación</h2>'+''.join('<article><b>'+escape(a)+'</b><br>'+escape(z)+'</article>' for a,z in r["history"])
    extra+='<h2>Detalle por viaje</h2><input aria-label="Buscar viaje" placeholder="Placa, viaje, finca o equipo" oninput="document.querySelectorAll(\'details\').forEach(d=>d.hidden=!d.textContent.toLowerCase().includes(this.value.toLowerCase()))">'+detail
    return page+footer+"</main></html>",page+footer+'<div id="more">'+extra+"</div></main></html>"

