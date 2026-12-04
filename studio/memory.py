"""Memoria editorial persistente: el "manual audiovisual vivo" de Deco Store.

- memoria/manual_editorial.md  → reglas en lenguaje natural (Claude las lee antes de editar).
- memoria/elecciones.jsonl     → cada elección (estilo, subtítulos, portada, transición rechazada…).
- memoria/preferencias.json    → resumen calculado: lo más elegido pasa a ser el valor por defecto.
- memoria/correcciones.jsonl   → correcciones de transcripción (alimentan config/reemplazos.json).
"""
from __future__ import annotations

import json
from collections import Counter

from .util import MEMORIA, Proyecto, ahora, escribir_json, leer_json

MANUAL = MEMORIA / "manual_editorial.md"


def aprender(regla: str, categoria: str = "general", proyecto: str = "") -> None:
    MEMORIA.mkdir(exist_ok=True)
    texto = MANUAL.read_text(encoding="utf-8") if MANUAL.exists() else "# Manual audiovisual vivo — Deco Store\n"
    marca_sec = "## Reglas aprendidas de correcciones"
    if marca_sec not in texto:
        texto += f"\n{marca_sec}\n"
    texto = texto.rstrip("\n") + f"\n- [{categoria}] {regla}  _(aprendido {ahora()[:10]}{', ' + proyecto if proyecto else ''})_\n"
    MANUAL.write_text(texto, encoding="utf-8")


def elegir(pr: Proyecto, tipo: str, valor: str, motivo: str = "") -> dict:
    """Registra una decisión de Deco Store y recalcula las preferencias."""
    MEMORIA.mkdir(exist_ok=True)
    reg = {"fecha": ahora(), "proyecto": pr.dir.name, "estilo": pr.meta.get("estilo"), "tipo": tipo,
           "valor": valor, "motivo": motivo}
    with open(MEMORIA / "elecciones.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")
    elecciones = pr.meta.get("elecciones", {})
    elecciones[tipo] = valor
    pr.actualizar(elecciones=elecciones)
    pr.registrar(f"Elección: {tipo}", f"{valor}{' — ' + motivo if motivo else ''}")
    if tipo == "subtitulos":
        plan = leer_json(pr.p("plan.json"))
        if plan:
            plan["subtitulos"] = valor
            escribir_json(pr.p("plan.json"), plan)
    return recalcular()


def recalcular() -> dict:
    regs = []
    p = MEMORIA / "elecciones.jsonl"
    if p.exists():
        regs = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    pref: dict = {"actualizado": ahora(), "por_estilo": {}, "global": {}, "rechazos": []}
    for tipo in {r["tipo"] for r in regs}:
        if tipo.startswith("rechazo"):
            pref["rechazos"] = sorted({r["valor"] for r in regs if r["tipo"].startswith("rechazo")})
            continue
        c = Counter(r["valor"] for r in regs if r["tipo"] == tipo)
        pref["global"][tipo] = c.most_common(1)[0][0]
        for est in {r.get("estilo") for r in regs}:
            ce = Counter(r["valor"] for r in regs if r["tipo"] == tipo and r.get("estilo") == est)
            if ce:
                pref["por_estilo"].setdefault(est or "auto", {})[tipo] = ce.most_common(1)[0][0]
    escribir_json(MEMORIA / "preferencias.json", pref)
    return pref


def preferido(tipo: str, estilo: str | None = None, defecto=None):
    pref = leer_json(MEMORIA / "preferencias.json", {}) or {}
    return (pref.get("por_estilo", {}).get(estilo or "", {}).get(tipo)
            or pref.get("global", {}).get(tipo) or defecto)
