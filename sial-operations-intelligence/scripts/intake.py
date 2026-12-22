"""Decide qué preguntar antes de consultar. No abre sesiones ni guarda respuestas."""
import argparse
from datetime import date, datetime, timedelta, timezone

CO = timezone(timedelta(hours=-5))


def plan(day=None, sial=None, whatsapp=None, only_sial=False, today=None):
    today = today or datetime.now(CO).date()
    yesterday = today - timedelta(days=1)
    questions = []
    if sial not in ("si", "no"):
        sial = None
    if whatsapp not in ("si", "no", "login"):
        whatsapp = None
    if day in ("ayer", "hoy"):
        day = (yesterday if day == "ayer" else today).isoformat()
    if day is None:
        questions.append("¿Quieres el reporte de operaciones de ayer o el de hoy? "
                         f"Ayer ({yesterday:%d/%m/%Y}) · Hoy ({today:%d/%m/%Y}) · Otra fecha.")
    elif date.fromisoformat(day) > today:
        questions.append("La jornada indicada es futura. ¿Qué fecha ya iniciada quieres consultar?")
    if questions:
        return "PREGUNTAR", questions
    if sial is None:
        return "DETECTAR", [day, "Comprobar sesión y empresa en SIAL web"]
    if sial == "no":
        return "ESPERAR", ["Abre SIAL web e inicia sesión. Avísame cuando esté listo."]
    if whatsapp == "login" and not only_sial:
        return "VINCULAR", [day, "Vincula WhatsApp Web para añadir contexto o continúa solo con SIAL."]
    only_sial = only_sial or whatsapp != "si"
    return "VERIFICAR", [day, "SIAL web" if only_sial else "WhatsApp Web y SIAL web"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--dia", help="ayer, hoy o AAAA-MM-DD")
    parser.add_argument("--sial", choices=["si", "no"])
    parser.add_argument("--whatsapp", choices=["si", "no", "login"])
    parser.add_argument("--solo-sial", action="store_true")
    args = parser.parse_args()
    try:
        state, lines = plan(args.dia, args.sial, args.whatsapp, args.solo_sial)
    except ValueError:
        parser.error("Indica ayer, hoy o una fecha válida AAAA-MM-DD.")
    print(state, *lines, sep="\n")
