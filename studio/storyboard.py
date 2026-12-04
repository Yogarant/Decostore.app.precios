"""Etapa 5 — Plan creativo (plan.json) y storyboard visual (storyboard/storyboard.html).

plan.json es la "fuente de verdad" de las decisiones creativas: estilo, subtítulos, placas,
B-roll, música, logo y formatos. Claude lo propone; Deco Store lo aprueba o pide cambios en
lenguaje natural; el render final lee exclusivamente este archivo.
"""
from __future__ import annotations

import html
from pathlib import Path

from .cuts import mapa_tiempo
from .util import Proyecto, escribir_json, extraer_frame, leer_json, tc


def plan_base(pr: Proyecto) -> dict:
    tr = leer_json(pr.p("transcripcion.json"))
    cortes = leer_json(pr.p("cortes.json"))
    f = mapa_tiempo(cortes["tramos"])
    est = pr.meta.get("estilo_config", {})
    escenas = []
    vivos = [s for s in tr["segmentos"] if not s.get("eliminada")]
    for s in vivos:
        ts = [f(p["s"]) for p in s["palabras"]]
        ts = [t for t in ts if t is not None]
        if not ts:
            continue
        te = [f(p["e"]) for p in s["palabras"]]
        te = [t for t in te if t is not None]
        escenas.append({"desde": round(min(ts), 2), "hasta": round(max(te or ts), 2), "locucion": s["texto"]})
    for i, e in enumerate(escenas):
        e["n"] = i + 1
        if i + 1 < len(escenas):
            e["hasta"] = escenas[i + 1]["desde"]
        else:
            e["hasta"] = round(cortes["duracion_final"], 2)
        e["objetivo"] = "Gancho: retener en los primeros 2 segundos" if i == 0 else (
            "Cierre y llamado a la acción" if i == len(escenas) - 1 else "Desarrollo del mensaje")
        e["transicion"] = "corte directo con zoom" if i else "entrada"
        e["animaciones"], e["texto_pantalla"], e["sonido"] = [], [], ""
    return {
        "estilo": pr.meta.get("estilo", "promocional"),
        "subtitulos": est.get("subtitulos", "deco_clasico"),
        "musica": {"archivo": est.get("musica"), "volumen": est.get("musica_volumen", 0.14)},
        "logo": {"mostrar": True, "posicion": "arriba_izquierda"},
        "placas": [], "broll": [], "formatos": ["reels", "feed"],
        "escenas": escenas,
        "aprobado": False,
    }


def _escena_items(plan: dict, e: dict):
    placas = [p for p in plan.get("placas", []) if p["desde"] < e["hasta"] and p["hasta"] > e["desde"]]
    broll = [b for b in plan.get("broll", []) if b["desde"] < e["hasta"] and b["hasta"] > e["desde"]]
    return placas, broll


def html_storyboard(pr: Proyecto, plan: dict | None = None) -> Path:
    plan = plan or leer_json(pr.p("plan.json"))
    master = pr.p("versiones", pr.meta["master"])
    carpeta = pr.p("storyboard")
    filas = []
    for e in plan["escenas"]:
        t = (e["desde"] + e["hasta"]) / 2
        img = extraer_frame(master, t, carpeta / f"escena_{e['n']:02d}.jpg", ancho=270)
        placas, broll = _escena_items(plan, e)
        txt = [f"<b>{html.escape(p['tipo'].upper())}</b> {html.escape(' · '.join(str(v) for k, v in p.items() if k not in ('tipo', 'desde', 'hasta', 'funcion', 'posicion', 'sfx')))}"
               f"<br><small>función: {html.escape(p.get('funcion', '—'))}</small>" for p in placas]
        txt += [html.escape(x) for x in e.get("texto_pantalla", [])]
        anim = [html.escape(x) for x in e.get("animaciones", [])] + [f"B-roll: {html.escape(b['archivo'])}" for b in broll]
        filas.append(f"""
<tr><td class=n>{e['n']}</td><td><img src="{img.name}"></td>
<td class=t>{tc(e['desde'])}<br>→ {tc(e['hasta'])}<br><b>{e['hasta'] - e['desde']:.1f}s</b></td>
<td>{html.escape(e['locucion'])}</td><td>{'<hr>'.join(txt) or '—'}</td>
<td>{'<br>'.join(anim) or '—'}</td><td>{html.escape(e.get('transicion', ''))}</td>
<td>{html.escape(', '.join(filter(None, [e.get('sonido', '')] + [f"sfx {p['sfx']}" for p in placas if p.get('sfx')])) or '—')}</td><td class=o>{html.escape(e.get('objetivo', ''))}</td></tr>""")
    mus = plan.get("musica", {}) or {}
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">
<title>Storyboard — {html.escape(pr.meta['nombre'])}</title><style>
body{{font-family:Inter,Segoe UI,Arial,sans-serif;background:#111;color:#eee;margin:24px}}
h1{{color:#FFD400;margin:0}} .meta{{color:#aaa;margin:6px 0 18px}}
table{{border-collapse:collapse;width:100%;font-size:14px}} th{{background:#FFD400;color:#111;text-align:left;padding:8px}}
td{{border-bottom:1px solid #333;padding:8px;vertical-align:top}} img{{width:135px;border-radius:8px}}
.n{{font-size:22px;font-weight:900;color:#FFD400}} .t{{white-space:nowrap;color:#bbb}} .o{{color:#9fd;}}
small{{color:#999}} .chip{{display:inline-block;background:#222;border:1px solid #444;border-radius:20px;padding:3px 10px;margin-right:6px}}
</style></head><body>
<h1>Storyboard · {html.escape(pr.meta['nombre'])}</h1>
<div class=meta><span class=chip>Estilo: {html.escape(plan.get('estilo', ''))}</span>
<span class=chip>Subtítulos: {html.escape(plan.get('subtitulos', ''))}</span>
<span class=chip>Música: {html.escape(str(mus.get('archivo') or 'sin música'))}</span>
<span class=chip>Formatos: {html.escape(', '.join(plan.get('formatos', [])))}</span>
<span class=chip>Estado: {'APROBADO' if plan.get('aprobado') else 'pendiente de aprobación'}</span></div>
<table><tr><th>#</th><th>Fotograma</th><th>Tiempo</th><th>Locución</th><th>Texto en pantalla</th>
<th>Animaciones / recursos</th><th>Transición</th><th>Música y efectos</th><th>Objetivo</th></tr>
{''.join(filas)}</table>
<p class=meta>Para cambiar algo, pedíselo a Claude en lenguaje natural (ej.: "en la escena 3 mostrá el precio en una placa").</p>
</body></html>"""
    out = carpeta / "storyboard.html"
    out.write_text(doc, encoding="utf-8")
    return out


def generar(pr: Proyecto, regenerar_plan: bool = False) -> Path:
    if regenerar_plan or not pr.p("plan.json").exists():
        escribir_json(pr.p("plan.json"), plan_base(pr))
        pr.registrar("Plan creativo base generado")
    out = html_storyboard(pr)
    pr.actualizar(estado="storyboard")
    return out
