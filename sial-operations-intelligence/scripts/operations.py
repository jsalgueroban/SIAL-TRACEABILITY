"""Valida y publica el corte de lectura preparado desde las interfaces autorizadas."""
import argparse
import json
from datetime import datetime, timedelta, timezone, date
from pathlib import Path

CO = timezone(timedelta(hours=-5))


def time(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError('Falta zona horaria')
    return dt.astimezone(CO)


def load_cut(path, day, *, historical=False):
    report=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(report,dict) or report.get("format")!="sial-daily-v1" or report.get("day")!=day.isoformat():
        raise ValueError("Formato o día incorrecto")
    if report.get("company")!="C.I. BANASAN S.A.S." or report.get("source")!="SIAL web":
        raise ValueError("Comprobar empresa y origen web del corte")
    for key in ("trips_verified","equipment_verified","pallets_verified"):
        if type(report.get(key)) is not bool:
            raise ValueError("Declarar cobertura booleana de "+key)
    if not str(report.get("source_note") or "").strip():
        raise ValueError("Faltan horas y limitaciones de las fuentes")
    if not isinstance(report.get("week"),int) or not 1<=report["week"]<=53:
        raise ValueError("Semana fuera de rango")
    if type(report.get("unique")) is not int or report["unique"]<0:
        raise ValueError("Total de pallets inválido")
    if "events" in report or "credentials" in report:
        raise ValueError("Usar únicamente el corte agregado")
    if not historical or "transport" in report.get("audit", {}):
        from transport import reconcile
        reconcile(report)
    from quality import evidence
    evidence(report)
    from review import review
    review(report)
    return report


def main():
    from render import publish
    from standard import document,validate
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument("day",type=date.fromisoformat)
    parser.add_argument("output",type=Path)
    parser.add_argument("--web-cut",type=Path,required=True,help="Corte agregado UTF-8")
    parser.add_argument("--previous",type=Path,help="Corte anterior de la misma jornada")
    parser.add_argument("--validate-only",action="store_true",help="Validar sin generar archivos")
    args=parser.parse_args()
    try:
        report=load_cut(args.web_cut,args.day)
        previous=load_cut(args.previous,args.day,historical=True) if args.previous else None
        if previous:
            validate(previous)
        if args.validate_only:
            from quality import layout
            layout(report,*document(report,previous))
            print("Corte válido. No se generaron archivos.")
        else:
            publish(report,args.output,previous)
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,ImportError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
