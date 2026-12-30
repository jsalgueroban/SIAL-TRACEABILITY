"""Conciliación de la lista de Transporte con las trazas del corte."""
from datetime import datetime, timedelta
from html import escape


def stamp(value):
    at = datetime.fromisoformat(value)
    if at.utcoffset() != timedelta(hours=-5):
        raise ValueError("Se requiere hora de Colombia")
    return at


def index(rows):
    result = {}
    for row in rows:
        key = str(row["id"]).strip()
        if not key or key in result or key != row["id"] or key.startswith("OP-") or (key.isdecimal() and str(int(key))!=key):
            raise ValueError("OP ausente, no textual o duplicada: " + key)
        result[key] = row
    return result


def is_port(t):
    return t.get("route") == "port"


def reconcile(r, port_status=None):
    audit = r["audit"]
    register = audit.get("transport")
    if not isinstance(register, dict) or not isinstance(register.get("rows"), list):
        raise ValueError("Falta el listado independiente de Transporte")
    expected = index(register["rows"])
    actual = index(r["trips"])
    if expected.keys() != actual.keys():
        raise ValueError(f"OP faltantes {sorted(expected.keys()-actual.keys())}, adicionales {sorted(actual.keys()-expected.keys())}")
    if type(register["total"]) != int or register["total"] != len(expected):
        raise ValueError("El total de Transporte no coincide con las OP listadas")
    cut = stamp(r["cut"])
    units = r["units"] + audit.get("prior_units", [])
    result = {}
    for op, t in actual.items():
        row = expected[op]
        start = stamp(row["scheduled"])
        parts = t["label"].splitlines()[0].split("·")
        if (len(parts)<2 or parts[0].strip().removeprefix("OP-")!=op or not row["plate"].strip() or parts[1].strip()!=row["plate"] or t["kind"]!=row["kind"]
                or start.date().isoformat()!=r["day"] or start>cut
                or start.strftime("%H:%M")!=t["cells"][0] or not row["destination"].strip()):
            raise ValueError("Programación, placa, tipo o destino incompatible en OP "+op)
        cap = row["capacity"]
        if cap is not None and (type(cap)!=int or cap<0):
            raise ValueError("Capacidad inválida en OP "+op)
        route = t.get("route")
        if route not in ("farm","port","unknown"):
            raise ValueError("Clasificar la ruta de OP "+op)
        tractor = t["kind"]=="Tractomula"
        if is_port(t) and (not tractor or "visits" in t or any(x not in ("—","?") for x in t["cells"][7:13])):
            raise ValueError("Traslado incompatible con visitas a finca en OP "+op)
        linked = [u["id"] for u in units if u.get("trip")==op]
        visits = t.get("visits",[])
        from standard import VEHICLE_PHASES
        physical = []
        for v in [*visits,t]:
            for key,e in v.get("vehicle_events",{}).items():
                i=int(key)
                if (str(i)!=key or VEHICLE_PHASES[t["kind"]].get(i)!=e["event"]
                        or not e["location"].strip() or (is_port(t) and i not in (2,6,13,15))):
                    raise ValueError("Hito incompatible en OP "+op)
                if v is t:
                    clock=t["cells"][i]
                else:
                    offset=i-(7 if tractor else 1)
                    if offset not in (0,5 if tractor else 3):
                        raise ValueError("Hito ajeno a la visita en OP "+op)
                    clock=v["phases"][offset]
                if stamp(e["at"]).strftime("%H:%M")!=clock:
                    raise ValueError("Hora sin respaldo en OP "+op)
                physical.append(e)
        for e in physical:
            if (e["op"]!=op or e["plate"]!=row["plate"] or e["source"]!="vehicle_trace"
                    or not start<=stamp(e["at"])<=cut):
                raise ValueError("Movimiento fuera de la traza en OP "+op)
        if is_port(t) and not linked and not t.get("transfer") and not t.get("no_equipment"):
            raise ValueError("Acreditar el equipo o su ausencia en OP "+op)
        if t.get("no_equipment"):
            if (not is_port(t) or linked or t["no_equipment"]!="vehicle_trace"
                    or t.get("transfer") or len(parts)>2 or op in audit.get("manifests",{})
                    or any(":" in t["cells"][i] for i in (1,3,4,5,14,16))):
                raise ValueError("Ausencia de equipo incompatible en OP "+op)
        last = max(physical,key=lambda e:stamp(e["at"]),default=None)
        at = stamp(last["at"]) if last else start
        location = "Sin inicio físico registrado" if r["trips_verified"] else "Inicio sin verificar"
        if last:
            verb = {"farm_in":"Ingreso a ","farm_out":"Salida de ","port_in":"Ingreso a ","port_out":"Salida de "}[last["event"]]
            location = verb+last["location"]
        final = "15" if tractor else "7"
        if t["closed"] and (not last or last["event"]!="port_out" or final not in t.get("vehicle_events",{})):
            raise ValueError("Cierre sin salida final en OP "+op)
        label = [row["plate"],start.strftime("%H:%M"),"Destino "+row["destination"],location+at.strftime(" · %d/%m %H:%M") if last else location]
        if t.get("administrative_at"):
            admin = stamp(t["administrative_at"])
            if not start<=admin<=cut:
                raise ValueError("Cierre administrativo fuera del corte en OP "+op)
            label.append("Cierre administrativo "+admin.strftime("%d/%m %H:%M"))
        if not t["closed"]:
            h,m = divmod(int((cut-at).total_seconds()//60),60)
            label.append(f"{h} h {m:02} min desde "+("el último movimiento físico" if last else "la programación"))
        else:
            label.append("Recorrido completado")
        if is_port(t):
            if port_status is not None:
                port_status[op]=" · ".join(label[3:])
            label.append("Traslado a puerto")
            if t.get("no_equipment"):
                label.append("Sin contenedor confirmado")
            if not last:
                label.append("Confirmar ruta y despacho")
        if t.get("administrative_at") and not t["closed"]:
            label.append("Sin salida física final acreditada")
        if linked:
            label.append("Equipo de origen "+", ".join(linked))
        if t.get("transfer"):
            link=t["transfer"]
            if not is_port(t) or not link["basis"].strip() or link["equipment"] not in {u["id"] for u in units} or not start<=stamp(link["at"])<=cut:
                raise ValueError("Traslado sin vínculo acreditado en OP "+op)
            label.append("Consolidado "+link["equipment"]+" · "+link["basis"])
        qty = audit.get("manifests",{}).get(op,{}).get("count")
        if visits:
            qs = [v["quantity"] for v in visits]
            if all(type(x)==int for x in qs):
                if qty is not None and qty!=sum(qs):
                    raise ValueError("Cantidad incompatible en OP "+op)
                qty=sum(qs)
            arrival = "7" if tractor else "1"
            missing = [v["farm"] for j,v in enumerate(visits)
                       if arrival not in (t if j==len(visits)-1 else v).get("vehicle_events",{})]
            if missing:
                label.append(("Recorrido parcial · " if len(missing)<len(visits) else "")+"Sin ingreso registrado en "+", ".join(missing))
            label.append("Visitas "+", ".join(v["farm"]+" ("+str(v["quantity"] if v["quantity"] is not None else "s/v")+")" for v in visits))
        label.append(f"Pallets vinculados {qty if qty is not None else 's/v'} · Capacidad {cap if cap is not None else 's/v'}")
        if cap==0 or (cap is not None and qty is not None and qty>cap):
            label.append("Verificar capacidad registrada")
        for unit in units:
            if unit.get("trip")!=op or not unit.get("load_snapshot"):
                continue
            load=unit["load_snapshot"]
            seen=stamp(load["at"])
            if not start<=seen<=cut or type(load["count"])!=int or load["count"]<0 or not load["stage"].strip():
                raise ValueError("Revisar carga de equipo al corte en OP "+op)
            label.append(f'{unit["id"]} · {load["stage"]} {seen:%d/%m %H:%M} · {load["count"]} pallets en equipo')
        result[op]=" · ".join(label)
    return result


def panel(r, entries):
    title = "OP conciliadas con Transporte" if r["trips_verified"] else "OP revisadas · cobertura parcial"
    blocks=[f'<h2>{title}<span>{len(entries)} de {r["audit"]["transport"]["total"]} listadas</span></h2>']
    for direct in (True,False):
        group=[t for t in r["trips"] if is_port(t)==direct]
        if group:
            blocks.append("<h3>"+("Traslados a puerto" if direct else "Seguimiento por operación")+"</h3>")
        for t in group:
            op=t["id"]
            text=entries[op]
            if direct:
                text+=" · "+t["detail"]
                for i,phase in [(2,"Ingreso de origen"),(5,"Despacho"),(6,"Salida de origen"),(13,"Ingreso a puerto"),(14,"Recibo"),(15,"Salida final"),(16,"Exportación")]:
                    if ":" in t["cells"][i]:
                        text+=" · "+phase+" "+t["cells"][i]
            blocks.append(f'<p data-op="{escape(op)}"><b>OP {escape(op)}</b> · {escape(text)}</p>')
    return "".join(blocks)
