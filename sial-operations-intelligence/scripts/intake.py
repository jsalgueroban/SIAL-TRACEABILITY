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


CONTEXT = {
    "soporte": "WhatsApp de soporte SIAL, grupo y chats de soporte autorizados (recomendado)",
    "grupo": "Mi WhatsApp, solo el grupo SIAL",
    "manual": "Aportar contexto directamente, incluidas llamadas",
    "sial": "Continuar solo con SIAL",
}


def context_plan(choice=None):
    if choice is None:
        return "RECOMENDAR", list(CONTEXT.values())
    if choice not in CONTEXT:
        raise ValueError("Alcance desconocido")
    return {"manual": "MANUAL", "sial": "SOLO_SIAL"}.get(choice, "CONSULTAR"), [CONTEXT[choice]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--dia", help="ayer, hoy o AAAA-MM-DD")
    parser.add_argument("--sial", choices=["si", "no"])
    parser.add_argument("--whatsapp", choices=["si", "no", "login"])
    parser.add_argument("--solo-sial", action="store_true")
    parser.add_argument("--incidencias", action="store_true")
    parser.add_argument("--contexto", choices=CONTEXT)
    args = parser.parse_args()
    if args.incidencias:
        state, lines = context_plan("sial" if args.solo_sial or args.whatsapp == "no" else args.contexto)
        print(state, *lines, sep="\n")
        raise SystemExit(0)
    try:
        state, lines = plan(args.dia, args.sial, args.whatsapp, args.solo_sial)
    except ValueError:
        parser.error("Indica ayer, hoy o una fecha válida AAAA-MM-DD.")
    print(state, *lines, sep="\n")
