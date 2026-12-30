"""Controles del corte independiente y de la composición aprobada."""
from hashlib import sha256
from pathlib import Path
from html import escape
import json
import re

BASE = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def evidence(report):
    audit = report.get("audit", {})
    require(audit.get("fresh") is True, "Reconstruir el corte desde las vistas actuales")
    for key in ("trips", "equipment", "pallets", "errors"):
        view = audit.get(key, {})
        require(isinstance(view.get("scope"), str) and view["scope"].strip(),
                "Falta ventana y evidencia de " + key)
        require(view.get("status") in ("complete", "partial", "unavailable"), "Falta cobertura de "+key)
        if key != "errors":
            require(report[key+"_verified"] == (view["status"]=="complete"),
                    "Cobertura incoherente de "+key)
    chat = audit.get("whatsapp", {})
    require(chat.get("status") in ("complete","partial","excluded"), "Falta cobertura de WhatsApp")
    require(bool(str(chat.get("scope") or "").strip()), "Describir alcance de WhatsApp")
    for key in ("text","replies","photos","audio"):
        require(chat.get(key) in ("reviewed","absent","partial","unavailable","excluded"),
                "Falta revisión de "+key)
        if chat["status"]=="complete":
            require(chat[key] in ("reviewed","absent"), "WhatsApp tiene medios sin revisar")
        if chat["status"]=="excluded":
            require(chat[key]=="excluded", "WhatsApp excluido no puede aportar datos")
    if chat["status"]=="excluded":
        require(chat.get("user_opt_out") is True or chat.get("exclusion_reason") in ("not_provided","unavailable","declined"), "Declarar alcance sin WhatsApp")
    require(isinstance(audit.get("conflicts"), list), "Declarar conflictos contrastados")
    for case in audit["conflicts"]:
        require(case.get("resolution") in ("confirmed","unresolved") and
                case.get("asked") is True and all(str(case.get(k) or "").strip()
                for k in ("topic","a","b","result")), "Aclarar discrepancias con el responsable")
    if not report["trips_verified"] or not report["equipment_verified"] or not report["pallets_verified"] or chat["status"]!="complete" or audit["errors"]["status"]!="complete" or any(c["resolution"]=="unresolved" for c in audit["conflicts"]):
        require(bool(str(audit.get("limitation") or "").strip()),"Explicar cobertura parcial en el resumen")


def layout(report, page, detail):
    fingerprints=json.loads((BASE/"references/approved.json").read_text("utf8"))
    for file,digest in fingerprints.items():
        raw=(BASE/file).read_bytes()
        if file.endswith((".css",".svg")):
            raw=raw.replace(b"\r\n",b"\n")
        require(sha256(raw).hexdigest()==digest, "Recurso distinto de la referencia aprobada: "+file)
    require(page.count("<img ")==2 and page.count('class="bar')==5, "Faltan marcas o barras")
    require("<strong>SIAL</strong>" in page and 'alt="Banasan"' in page, "Marcas incompletas")
    strip=page.split("<section>")[1].split("</section>")[0]
    require(re.findall(r'<article[^>]*>([^<]+)<strong>',strip)==
            ["Viajes","Camiones","Tractomulas","Contenedores de origen","Crossdocking"], "Orden de indicadores incorrecto")
    require(detail.count('<article class="trip">')==len(report["trips"]), "Faltan detalles de viaje")
    for case in report.get("interruptions",[]):
        require(escape(case["cause"]+" "+case["impact"]) in page,"Explicación incompleta")
    for item in report.get("audit",{}).get("whatsapp",{}).get("proposals",[])+report.get("audit",{}).get("calls",[]):
        if item["decision"]=="omit":
            require(escape(item["proposed"]) not in detail+page,"Propuesta omitida publicada")
        else:
            require(escape(item["final"]) in detail or escape(item["final"]) in page,
                    "Falta el texto aprobado")
            if item["decision"]=="corrected" and item["proposed"]!=item["final"] and item["proposed"] not in item["final"]:
                require(escape(item["proposed"]) not in detail+page,"Se publicó la versión anterior")
    if "transport" in report.get("audit",{}):
        for trip in report["trips"]:
            marker='data-op="'+escape(trip["id"])+'"'
            require(page.count(marker)==detail.count(marker)==1, "Falta OP o está duplicada en la conciliación")
    sizes=[]
    for kind,width in [("Camión",10),("Tractomula",19)]:
        n=sum(len(t.get("visits",[{}])) for t in report["trips"] if t["kind"]==kind and t.get("route")!="port")
        if n:
            sizes.append((width,n))
    direct=sum(t.get("route")=="port" for t in report["trips"])
    if direct:
        sizes.append((7,direct))
    orphan=sum(not u.get("trip") for u in report["units"])
    if orphan:
        sizes.append((4,orphan))
    if report["farms"]:
        sizes.append((10,len(report["farms"])+1))
    cross=sum(bool(u.get("cross")) for u in report["units"])
    if cross:
        sizes.append((9,cross+1))
    tables=re.findall(r'<table .*?</table>',page,re.S)
    require(len(tables)==len(sizes),"Cantidad de matrices incorrecta")
    if cross:
        actual=re.findall(r'<tr class=""><td class="">([^<]+)</td>',tables[-1])
        expected=[escape((u.get("trip") or "Sin OP")+" · "+u["id"]) for u in report["units"] if u.get("cross")]
        require(actual==expected,"Equipos de crossdocking incompletos o duplicados")
    for table,(width,n) in zip(tables,sizes):
        rows=[row.count("<td ")+sum(int(k)-1 for k in re.findall(r'<td class="off" colspan="([34])"',row)) for row in table.split("</tr>") if "<td " in row]
        require(rows==[width]*n,"Matriz incompleta")
        if width==19:
            require(re.findall('colspan="([0-9]+)"',table.split('</tr>')[0])==["2","5","3","4","4"],"Agrupación incorrecta")


def visual(sheet, image, report):
    text="".join(sheet.get_text().split())
    require(abs(sheet.rect.width-1200)<2 and image.width>0 and image.height>0,"Ancho o escala incorrectos")
    for label in ("Camiones","Tractomulas","Contenedores de origen","Crossdocking","Pallets = hora"):
        require("".join(label.split()) in text, "Texto fuera de página: "+label)
    for t in report["trips"]:
        require(t["label"].split("·")[1].splitlines()[0].strip() in text,"Placa ausente en PDF")
    require(any("Poppins" in str(font) for font in sheet.get_fonts()), "Tipografía corporativa ausente")
    require(all(b[0]>=-1 and b[2]<=sheet.rect.width+1 and b[3]<=sheet.rect.height+1
                for b in sheet.get_text("blocks")), "Contenido fuera del área imprimible")
    for x in (0.1,0.5,0.9):
        rgb=image.pixel(int(image.width*x),int(image.width*0.003))
        require(max(abs(x-y) for x,y in zip(rgb,(0,92,170)))<15,"Falta la franja azul institucional")
