"""Fase 7 (base) — Métricas reales de publicaciones y qué estilos funcionan mejor.

Respeta los permisos disponibles: no necesita acceso a la API de Meta. Se usa:
1. `publicado`: registrar dónde se publicó cada video (red + enlace + fecha).
2. `metricas`: importar el CSV que exporta Meta Business Suite (Estadísticas → Contenido → Exportar).
3. `resultado`: cargar a mano resultados comerciales (consultas por WhatsApp, ventas) o vistas de Estados.
Luego `informe` cruza todo con las decisiones de cada proyecto (estilo, subtítulos, portada, duración).
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

from .util import MEMORIA, PROYECTOS, Proyecto, ahora, leer_json

ARCHIVO = MEMORIA / "metricas.jsonl"
COLUMNAS = {
    "enlace": ["enlace permanente", "permalink", "enlace", "link"],
    "fecha": ["hora de publicación", "fecha de publicación", "publish time", "fecha"],
    "reproducciones": ["reproducciones", "plays", "visualizaciones", "views"],
    "alcance": ["alcance", "reach"],
    "me_gusta": ["me gusta", "likes", "reacciones", "reactions"],
    "comentarios": ["comentarios", "comments"],
    "compartidos": ["veces que se compartió", "compartido", "shares"],
    "guardados": ["veces que se guardó", "guardado", "saves"],
    "seguidores": ["seguimientos", "follows"],
}


def _guardar(reg: dict):
    MEMORIA.mkdir(exist_ok=True)
    with open(ARCHIVO, "a", encoding="utf-8") as f:
        f.write(json.dumps({"registrado": ahora(), **reg}, ensure_ascii=False) + "\n")


def publicado(pr: Proyecto, red: str, enlace: str = "", fecha: str = ""):
    pubs = pr.meta.get("publicaciones", [])
    pubs.append({"red": red, "enlace": enlace, "fecha": fecha or ahora()[:10]})
    pr.actualizar(publicaciones=pubs)
    pr.registrar("Publicado", f"{red} {enlace}")


def resultado(pr: Proyecto, **valores):
    _guardar({"proyecto": pr.dir.name, "fuente": "manual", **{k: v for k, v in valores.items() if v is not None}})
    pr.registrar("Resultado cargado", json.dumps(valores, ensure_ascii=False))


def _num(x) -> float | None:
    """Acepta formatos '1.523' / '1.523,5' (Argentina) y '1,523' / '1523.5' (inglés)."""
    if x in (None, ""):
        return None
    t = re.sub(r"[^\d,.-]", "", str(x))
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?", t):
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", t):
        t = t.replace(",", "")
    else:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def importar_csv(ruta: Path) -> int:
    """Importa un CSV de Meta Business Suite y lo asocia a proyectos por enlace."""
    enlaces = {}
    for carpeta in PROYECTOS.glob("*/proyecto.json"):
        meta = leer_json(carpeta)
        for p in meta.get("publicaciones", []):
            if p.get("enlace"):
                enlaces[p["enlace"].rstrip("/").split("?")[0]] = carpeta.parent.name
    texto = Path(ruta).read_text(encoding="utf-8-sig")
    dialecto = csv.Sniffer().sniff(texto[:2000], delimiters=",;\t")
    filas = list(csv.DictReader(texto.splitlines(), dialect=dialecto))
    n = 0
    for fila in filas:
        low = {k.lower().strip(): v for k, v in fila.items() if k}
        reg = {}
        for campo, nombres in COLUMNAS.items():
            for nom in nombres:
                col = next((k for k in low if nom in k), None)
                if col:
                    reg[campo] = low[col] if campo in ("enlace", "fecha") else _num(low[col])
                    break
        enlace = (reg.get("enlace") or "").rstrip("/").split("?")[0]
        proyecto = enlaces.get(enlace)
        if proyecto:
            _guardar({"proyecto": proyecto, "fuente": Path(ruta).name, **reg})
            n += 1
    return n


def informe() -> Path:
    regs = [json.loads(l) for l in ARCHIVO.read_text(encoding="utf-8").splitlines()] if ARCHIVO.exists() else []
    por_proy = defaultdict(dict)
    for r in regs:  # el último valor de cada métrica gana; los manuales se suman
        d = por_proy[r["proyecto"]]
        for k, v in r.items():
            if isinstance(v, (int, float)) and k not in ("registrado",):
                d[k] = d.get(k, 0) + v if r.get("fuente") == "manual" else v
    filas = []
    for nombre, m in por_proy.items():
        meta = leer_json(PROYECTOS / nombre / "proyecto.json", {}) or {}
        cortes = leer_json(PROYECTOS / nombre / "cortes.json", {}) or {}
        el = meta.get("elecciones", {})
        filas.append({"proyecto": nombre, "estilo": meta.get("estilo"), "subtitulos": el.get("subtitulos"),
                      "portada": el.get("portada"), "duracion": cortes.get("duracion_final"), **m})
    def prom(grupo, campo):
        vals = [f.get(campo) for f in grupo if isinstance(f.get(campo), (int, float))]
        return round(sum(vals) / len(vals), 1) if vals else "—"
    md = ["# Informe de rendimiento — Deco Store", "", f"Proyectos con datos: {len(filas)}", ""]
    for eje in ("estilo", "subtitulos", "portada"):
        grupos = defaultdict(list)
        for f in filas:
            grupos[f.get(eje) or "—"].append(f)
        md += [f"## Por {eje}", "", "| Valor | Videos | Reproducciones | Alcance | Guardados | Compartidos | Consultas | Ventas |",
               "|---|---|---|---|---|---|---|---|"]
        for val, g in sorted(grupos.items(), key=lambda x: -len(x[1])):
            md.append(f"| {val} | {len(g)} | {prom(g, 'reproducciones')} | {prom(g, 'alcance')} | {prom(g, 'guardados')} | "
                      f"{prom(g, 'compartidos')} | {prom(g, 'consultas')} | {prom(g, 'ventas')} |")
        md.append("")
    md += ["## Detalle", "", "| Proyecto | Estilo | Duración | Reproducciones | Guardados | Consultas | Ventas |",
           "|---|---|---|---|---|---|---|"]
    for f in filas:
        md.append(f"| {f['proyecto']} | {f.get('estilo')} | {f.get('duracion')} | {f.get('reproducciones', '—')} | "
                  f"{f.get('guardados', '—')} | {f.get('consultas', '—')} | {f.get('ventas', '—')} |")
    md += ["", "_Con pocos videos las diferencias no son concluyentes: mirar tendencias a partir de 8-10 por estilo._"]
    out = MEMORIA / "informe_metricas.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    return out
