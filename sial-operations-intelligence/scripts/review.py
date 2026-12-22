"""Verificación de cobertura documentada y conciliación privada de manifiestos."""
from datetime import datetime, timezone, timedelta
import re


def check(ok, message):
    if not ok:
        raise ValueError(message)


def ranges(view, name):
    total = view.get("total")
    spans = view.get("ranges")
    check(isinstance(spans, list), f"{name}: faltan intervalos revisados")
    if total is None:
        check(view["status"] != "complete", f"{name}: falta el total")
        return
    check(type(total) is int and total >= 0, f"{name}: total inválido")
    last = 0
    for pair in spans:
        check(isinstance(pair,list) and len(pair)==2 and all(type(x) is int for x in pair),
              f"{name}: intervalo inválido")
        a,b = pair
        check(last < a <= b <= total, f"{name}: revisar duplicados y límites")
        if view["status"] == "complete":
            check(a == last+1, f"{name}: falta revisar desde {last+1}")
        last = b
    if view["status"] == "complete":
        check(last == total, f"{name}: falta revisar desde {last+1} de {total}")


def reconcile(rows, manifests):
    """Solo en memoria. No devuelve los identificadores individuales."""
    index = {}
    for item in rows:
        code = item["sscc"]
        check(isinstance(code,str) and re.fullmatch(r"[0-9]{18}",code), "SSCC inválido")
        check(code not in index, "SSCC repetido en el universo de armado")
        at = datetime.fromisoformat(item["at"]) if item["at"] is not None else None
        if at is not None:
            check(at.utcoffset() is not None, "Armado sin zona horaria")
            at = at.astimezone(timezone(timedelta(hours=-5)))
        index[code] = (item["farm"],at)
    linked, result, seen = {}, {}, set()
    for op,codes in manifests.items():
        check(codes and len(set(codes))==len(codes), "Manifiesto vacío o repetido")
        check(all(c in index for c in codes), "Falta conciliar SSCC del manifiesto")
        check(not seen.intersection(codes),"SSCC en varios viajes de origen. Revisar transferencias")
        seen.update(codes)
        times = [index[c][1] for c in codes]
        result[op]={"count":len(codes),"last":None if None in times else max(times).isoformat()}
        for code in codes:
            farm=index[code][0]
            linked[farm]=linked.get(farm,0)+1
    return {"manifests":result,"linked":linked,"unique":len(index)}


def editorial(chat):
    if chat["status"]=="excluded":
        check(not chat.get("proposals"),"WhatsApp excluido con propuestas")
        return
    proposals=chat.get("proposals")
    check(isinstance(proposals,list) and chat.get("analysis_done") is True,
          "Concluir análisis de WhatsApp antes de la entrega")
    check(proposals or str(chat.get("empty_reason") or "").strip(),"Justificar ausencia de observaciones")
    for item in proposals:
        check(all(isinstance(item.get(k),str) and item[k].strip() for k in ("topic","basis","proposed")),
              "Falta fundamento o propuesta")
        check(item.get("decision") in ("approved","corrected","omit") and item.get("answered") is True,
              "Esperar la decisión del solicitante por observación")
        final=item.get("final","")
        if item["decision"]=="omit":
            check(not final,"Excluir la observación descartada")
        else:
            check(isinstance(final,str) and final.strip() and
                  (item["decision"]=="corrected" or final==item["proposed"]),
                  "Texto distinto del aprobado")


def prior_summary(r):
    from datetime import date
    day = date.fromisoformat(r["day"])
    data = r["audit"].get("carryover", {})
    scope = data.get("coverage")
    rows = data.get("items")
    check(scope in ("complete","partial","unknown") and isinstance(rows,list),
          "Declarar cobertura de viajes anteriores")
    check(scope!="unknown" or not rows, "Cobertura incompatible")
    seen = {str(t["id"]) for t in r["trips"]}
    labels = {"open":"Abiertos sin actividad comprobada", "active":"Con movimiento",
              "pending":"Pendientes operativos confirmados", "interrupted":"Interrumpidos",
              "administrative":"Cierres administrativos", "closed":"Recorridos terminados",
              "unverified":"Sin verificar"}
    groups = {key:[] for key in labels}
    for row in rows:
        op = str(row.get("id") or "").strip()
        state = row.get("state")
        check(op and op not in seen and date.fromisoformat(row["day"]) < day,
              "OP repetida o ajena a jornadas anteriores")
        seen.add(op)
        check(state in labels and str(row.get("basis") or "").strip(), "Falta evidencia de estado")
        if state=="pending":
            check(row.get("actionable") is True and str(row.get("next") or "").strip()
                  and row.get("confirmed_by") in ("trace","responsible"),
                  "Abierto no demuestra pendiente operativo")
        groups[state].append(op)
    if not rows:
        return "Sin viajes anteriores en el alcance revisado." if scope=="complete" else "Viajes anteriores sin cobertura completa."
    parts = [f"{labels[k]} ({len(v)}) · {', '.join(v)}" for k,v in groups.items() if v]
    return ("Cobertura parcial. " if scope=="partial" else "") + " / ".join(parts)


def review(r):
    r["prior"] = prior_summary(r)
    audit=r["audit"]
    pending=[]
    ids={t["id"] for t in r["trips"]}
    for name in ("trips","equipment","errors","pallets"):
        v=audit[name]
        ranges(v,name)
        if v["status"]!="complete":
            pending.append(name)
    for key,value in (("trips",len(ids)),("equipment",len(r["units"])),("pallets",r["unique"])):
        v=audit[key]
        check(type(v.get("selected")) is int and v["selected"]==value, f"{key}: el universo filtrado no cuadra con el corte")
        if v["status"]=="complete":
            check(value<=v["total"],f"{key}: el universo supera el total consultado")
    for unit in r["units"]:
        if type(unit.get("origin_closed")) is not bool or (unit.get("cross") and type(unit.get("cross_closed")) is not bool):
            pending.append("equipment")
    chat=audit["whatsapp"]
    editorial(chat)
    if audit.get("calls"):
        editorial(dict(status="complete",analysis_done=True,proposals=audit["calls"]))
    if chat["status"]=="partial":
        pending.append("whatsapp")
    if chat["status"]!="excluded":
        for k in ("photos","audio","replies"):
            n=chat.get("counts",{}).get(k)
            check(isinstance(n,list) and len(n)==2 and all(type(x) is int for x in n)
                  and 0<=n[0]<=n[1],f"WhatsApp: revisar conteo de {k}")
            if chat[k]=="reviewed":
                check(n[0]==n[1] and n[1]>0,f"WhatsApp: faltan {k}")
            elif chat[k]=="absent":
                check(n==[0,0],f"WhatsApp: {k} presentes")
        check(bool(chat.get("window")), "WhatsApp: registrar límites de la jornada")
    manifests=audit.get("manifests",{})
    check(set(manifests)<=ids,"Manifiesto ajeno a la jornada")
    inspections=audit.get("inspections",{})
    check(isinstance(inspections,dict) and set(inspections)<=ids,"Inspecciones sin OP")
    linked=0
    for t in r["trips"]:
        op=t["id"]
        c=t["cells"]
        tractor=t["kind"]=="Tractomula"
        arm,load=(10,11) if tractor else (2,3)
        if ":" in c[load] or ":" in c[arm] or op in manifests:
            m=manifests.get(op)
            if not m:
                check(":" not in c[arm],"Hora de armado sin manifiesto")
                pending.append("manifests")
            else:
                check(type(m.get("count")) is int and m["count"]>0,"Cantidad de manifiesto inválida")
                if m["last"] is None:
                    check(c[arm]=="s/v", "Sin hora completa de armado usar s/v")
                else:
                    stamp=datetime.fromisoformat(m["last"])
                    check(stamp.utcoffset() is not None and stamp.strftime("%H:%M")==c[arm]
                          and stamp<=datetime.fromisoformat(r["cut"]) and stamp.utcoffset().total_seconds()==-18000,
                          "Último armado no coincide con manifiesto")
                linked+=m["count"]
        if tractor:
            for j in (3,4,8,9):
                if ":" in c[j]:
                    ev=inspections.get(op,{}).get(str(j),{})
                    check(ev.get("source") in ("approved_completion", "approval_event") and ev.get("time")==c[j],
                          f"{op}: comprobar hora de aprobación o finalización de inspección {j}")

        if "ST" in c or "SO" in c:
            check(bool(t.get("stop_basis","").strip()),f"{op}: justificar el fin de la traza")
        for j,value in enumerate(c):
            if value!="s/v":
                continue
            reason=audit.get("missing_times",{}).get(op,{}).get(str(j))
            if reason:
                check(isinstance(reason,str) and reason.strip() and audit.get("limitation","").strip(),
                      "Explicar hora no disponible en detalle y resumen")
            else:
                pending.append("inspections" if tractor and j in (3,4,8,9) else "phases")
    if any("linked" not in f for f in r["farms"]):
        pending.append("manifests")
    check(linked==sum(f.get("linked",0) for f in r["farms"]), "Conciliar vinculados por finca y manifiesto")
    for case in r.get("interruptions",[]):
        check(bool(case.get("basis","").strip()), "Identificar evidencia por finca y causa")
    check(audit.get("destinations_reviewed") is True, "Contrastar destinos previstos, despachados y reportados")
    for case in audit["conflicts"]:
        if case.get("scope")=="observation":
            check(case.get("asked") is True and case.get("answered") is True,
                  "Consultar la observación al solicitante y esperar su respuesta")
        elif case["resolution"]=="unresolved":
            pending.append("conflicts")
    # Las fuentes auxiliares incompletas no invalidan universos ya conciliados.
    if "whatsapp" in pending or "errors" in pending:
        check(bool(audit.get("limitation","").strip()), "Explicar cobertura auxiliar limitada")
        pending=[key for key in pending if key not in ("whatsapp","errors")]
    if pending:
        p=audit.get("partial",{})
        missing=sorted(set(pending))
        check(p.get("accepted") is True and bool(audit.get("limitation","").strip()) and
              all(isinstance(items,list) and len({x.strip() for x in items if isinstance(x,str)})>=2 and all(isinstance(x,str) and x.strip() for x in items) for items in (p.get("attempts",{}).get(key) for key in missing)),
              "Antes de emitir: completar o documentar dos intentos y autorización parcial para "+", ".join(missing))
    return sorted(set(pending))


def merge_batch(index, rows, key):
    """Combina bloques de una misma vista sin alterar el avance anterior."""
    result = dict(index)
    batch = set()
    for row in rows:
        value = row.get(key)
        check(isinstance(value,str) and value.strip() and value not in batch,
              "Clave ausente o repetida dentro del lote")
        check(value not in result or result[value]==row, "Cambió el registro entre bloques")
        batch.add(value)
        result[value] = dict(row)
    return result


def recover_times(rows, events):
    """Completa exclusivamente horas respaldadas por el evento de origen."""
    result = [dict(row) for row in rows]
    index = {r["sscc"]: r for r in result}
    check(len(index) == len(result), "SSCC duplicado")
    for e in events:
        check(e["source"] in ("assembly", "creation"), "Evento incorrecto")
        check(e["sscc"] in index, "SSCC no seleccionado")
        row = index[e["sscc"]]
        stamp = datetime.fromisoformat(e["at"])
        check(stamp.utcoffset() is not None, "Evento sin zona")
        check(row["at"] is None or datetime.fromisoformat(row["at"]) == stamp,
              "Horas contradictorias")
        row["at"] = stamp.astimezone(timezone(timedelta(hours=-5))).isoformat()
    return result
