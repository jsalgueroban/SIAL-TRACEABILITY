"""Revisión orientativa de campos de un corte. No altera datos ni certifica causas."""
import argparse
import json
import re
from pathlib import Path

PROFILES = {
    "gerencial": "Impacto, viajes únicos y recuperaciones.",
    "operativo": "Responsable por rol, paso omitido y repercusión.",
    "interno": "Hecho, discrepancia y pregunta funcional sin asignar tareas.",
    "soporte": "Orientación, evidencia de recuperación y pendiente por rol.",
}


def review(profile, report):
    yield PROFILES[profile]
    texts = [report.get("lead", ""), report.get("title", "")]
    for key, value in report.items():
        if key.endswith("notes") or key == "alerts":
            texts.append(str(value))
    interrupted = set()
    for row in report.get("interruptions", []):
        ids = {str(i) for i in row.get("trips", [])}
        interrupted.update(ids)
        label = ", ".join(sorted(ids)) or "sin OP"
        body = " ".join(str(row.get(k, "")) for k in ("cause", "impact"))
        texts.append(body)
        if not re.search(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b", body):
            yield label + " · Precisar hora o indicar que se desconoce."
        for k in ("farm", "cause", "impact", "basis"):
            if not str(row.get(k) or "").strip():
                yield label + " · Revisar " + k
    for trip in report.get("trips", []):
        texts.append(trip.get("detail", ""))
        if trip.get("interrupted") and str(trip["id"]) not in interrupted:
            yield str(trip["id"]) + " · Falta relato de la interrupción."
    yield "Viajes distintos en interrupciones: " + str(len(interrupted))
    body = " ".join(map(str, texts))
    if profile == "interno" and re.search(
            r"desarrollo.{0,35}(?:valid|revis|debe)|(?:valid|revis|escalar).{0,45}desarrollo", body, re.I):
        yield "Reemplazar encargo genérico a Desarrollo por hecho y pregunta concreta."
    if profile == "gerencial" and re.search(r"\b[A-Z]+_[A-Z_]+\b", str(texts[:2])):
        yield "Traducir código técnico del resumen a impacto operativo."


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("perfil", choices=PROFILES)
    parser.add_argument("corte", type=Path)
    args = parser.parse_args()
    print(*review(args.perfil, json.loads(args.corte.read_text(encoding="utf-8-sig"))), sep="\n")
