"""Proyección única del corte por finca. Los atributos no suman otro SSCC."""
from dataclasses import dataclass, field
from html import escape


@dataclass
class Balance:
    rows: list = field(default_factory=list)
    totals: list = field(default_factory=lambda: [0]*8)
    linked: int = 0
    links_known: bool = True
    unclassified: int = 0
    exceptions: list = field(default_factory=list)
    incomplete: list = field(default_factory=list)
    verified: bool = False


def natural(value):
    if type(value) is not int or value < 0:
        raise ValueError("Cantidad de pallets inválida")
    return value


def normalize(report):
    result = Balance(verified=report.get("pallets_verified") is True)
    seen = set()
    for farm in report["farms"]:
        key = " ".join(farm["id"].split()).casefold()
        if not key or key in seen:
            raise ValueError("Finca vacía o duplicada tras normalizar el identificador")
        seen.add(key)
        name = " ".join(farm["id"].split(" · ")[-1].split())
        counts = [natural(q) for q in farm["counts"]]
        built, loaded, transit, received, exported, other = counts
        truck, unit, reload = map(natural, farm.get("breakdown", [0,0,0]))
        unknown = other - truck - unit - reload
        if unknown < 0:
            raise ValueError("Desglose de SSCC inconsistente")
        total = sum(counts)
        if "linked" not in farm:
            result.links_known = False
        linked = natural(farm.get("linked", 0))
        if linked > total:
            raise ValueError("Vínculos fuera del total")
        result.linked += linked
        result.unclassified += unknown
        if loaded:
            result.exceptions.append(f"{name} · {loaded} con cargue sin salida registrada")
        if unknown:
            result.exceptions.append(f"{name} · {unknown} en otros estados sin desglose")
        boxes = farm.get("incomplete_boxes", [])
        if not isinstance(boxes,list) or len(boxes)>total or any(type(q)!=int or q<0 for q in boxes):
            raise ValueError("Contenido incompleto incompatible con los pallets de la finca")
        if boxes:
            result.incomplete.append((name, boxes))
        row = [built, loaded, transit, received, truck, unit, reload, exported]
        result.totals = [a+b for a,b in zip(result.totals,row)]
        result.rows.append([name,*row,str(total)+(" *" if loaded or unknown else "")])
    if sum(result.totals)+result.unclassified != report["unique"]:
        raise ValueError("Conciliar SSCC únicos")
    return result


def lines(balance, unique):
    if not balance.rows:
        return []
    _, _, _, received, truck, unit, reload, _ = balance.totals
    data = []
    if balance.verified:
        if balance.links_known:
            data.append(("Vínculo de origen", f"{balance.linked} vinculados a viajes · {unique-balance.linked} sin vínculo"))
        if not balance.unclassified:
            data.append(("En puerto", f"{received+reload} en total · {received} recibidos y {reload} recargados"))
            data.append(("Descargados", f"{truck+unit} en total · {truck} de camión y {unit} de contenedor"))
    if balance.exceptions:
        data.append(("* Incluidos en el total" if balance.verified else "* En el subtotal", " / ".join(balance.exceptions)))
    if balance.incomplete:
        count = sum(len(q) for _,q in balance.incomplete)
        label = "1 pallet incompleto" if count==1 else f"{count} pallets incompletos"
        if not balance.verified:
            label += " visibles"
        parts = [f"{name} · "+ " y ".join(map(str,boxes))+" cajas" for name,boxes in balance.incomplete]
        data.append((label, " / ".join(parts)))
    return data


def render_notes(balance, report):
    entries = lines(balance,report["unique"])
    for note in report.get("pallet_notes",[]):
        entries.append(("Observación",note))
    if not entries:
        return ""
    return '<div class="pallet-info">'+''.join(
        '<p><strong>'+escape(label)+'</strong>　'+escape(value)+'</p>'
        for label,value in entries)+'</div>'
