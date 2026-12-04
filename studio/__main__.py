"""Deco Store AI Video Studio — línea de comandos.

Uso típico (Claude lo ejecuta por vos; no hace falta escribir código):
    python -m studio nuevo "C:/Videos/promo.mp4" --objetivo "promo colchones 6 cuotas" --estilo auto
    python -m studio revisar proyectos/2026-12-04_promo
    python -m studio subtitulos proyectos/2026-12-04_promo
    python -m studio render proyectos/2026-12-04_promo --formatos reels,feed
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import analyze, covers, cuts, memory, qc, render, storyboard, transcribe
from .util import PROYECTOS, Proyecto, estilo, leer_json

PALABRAS_ESTILO = {
    "promocional": ["precio", "promo", "descuento", "cuota", "oferta", "off", "liquidación", "hot sale", "black", "cyber"],
    "premium": ["ds collection", "premium", "alta gama", "lujo", "exclusivo"],
    "educativo": ["explicar", "diferencia", "material", "cómo elegir", "como elegir", "consejo", "resorte", "espuma", "densidad"],
    "documental": ["camión", "camion", "descarga", "depósito", "deposito", "entrega", "testimonio", "recorrido", "llegó", "llego"],
}


def elegir_estilo(objetivo: str) -> str:
    o = (objetivo or "").lower()
    for est, claves in PALABRAS_ESTILO.items():
        if any(c in o for c in claves):
            return est
    return memory.preferido("estilo", defecto="marca_personal")


def _pr(ruta: str) -> Proyecto:
    p = Path(ruta)
    if not p.exists() and (PROYECTOS / ruta).exists():
        p = PROYECTOS / ruta
    return Proyecto(p)


def cmd_nuevo(a):
    est = a.estilo if a.estilo != "auto" else elegir_estilo(a.objetivo)
    pr = Proyecto.crear(Path(a.video), a.objetivo, est, a.nombre)
    cfg = estilo(est)
    sub_pref = memory.preferido("subtitulos", est, cfg.get("subtitulos"))
    cfg["subtitulos"] = sub_pref
    pr.actualizar(estilo_config=cfg)
    print(f"Proyecto: {pr.dir}\nEstilo: {est} ({cfg['nombre']})")
    if a.solo_crear:
        return
    preparar(pr, a.modelo)


def preparar(pr: Proyecto, modelo: str):
    print("1/4 Análisis técnico…"); t = analyze.analizar(pr)
    for o in t["diagnostico"]:
        print(f"   · [{o['nivel']}] {o['texto']} → {o['accion']}")
    print("2/4 Transcripción…"); tr = transcribe.transcribir(pr, modelo)
    print(f"   {len(tr['segmentos'])} frases. Para revisar: {pr.p('transcripcion_revisar.txt')}")
    print("3/4 Cortes…"); c = cuts.generar(pr)
    print(f"   {c['duracion_original']}s → {c['duracion_final']}s ({len(c['eliminados'])} recortes)")
    print("4/4 Master (cortes + color + voz)…"); m = render.render_master(pr)
    print(f"   {m}")


def cmd_revisar(a):
    pr = _pr(a.proyecto)
    r = transcribe.aplicar_revision(pr)
    print(f"Frases corregidas: {r['cambios']}. Aprendido: {r['aprendidas'] or '—'}")
    c = cuts.generar(pr); print(f"Cortes recalculados: {c['duracion_final']}s")
    m = render.render_master(pr); print(f"Nuevo master: {m}")


def cmd_cortes(a):
    pr = _pr(a.proyecto); c = cuts.generar(pr, a.pausa)
    print(json.dumps({k: c[k] for k in ("duracion_original", "duracion_final")}, ensure_ascii=False))
    for e in c["eliminados"]:
        if e["motivo"] != "silencio":
            print(f"  - {e['s']:7.2f}s {e['motivo']}: {e['texto']}")
    if a.master:
        print(render.render_master(pr))


def cmd_subtitulos(a):
    pr = _pr(a.proyecto); print(render.previsualizar_subtitulos(pr, a.segundos, a.desde))


def cmd_portadas(a):
    pr = _pr(a.proyecto)
    titulos = leer_json(Path(a.titulos)) if a.titulos else None
    print(covers.generar(pr, titulos))


def cmd_storyboard(a):
    pr = _pr(a.proyecto); print(storyboard.generar(pr, a.regenerar))


def cmd_render(a):
    pr = _pr(a.proyecto)
    plan = leer_json(pr.p("plan.json"))
    if plan is None:
        storyboard.generar(pr); plan = leer_json(pr.p("plan.json"))
    formatos = a.formatos.split(",") if a.formatos else plan.get("formatos", ["reels"])
    peor = "ok"
    for f in formatos:
        print(f"Render {f}…")
        v = render.render_final(pr, f, plan)
        r = qc.verificar(pr, v, f)
        print(f"   {v}\n   QC: {r['estado']} → {r['informe']}")
        for s, c, d in r["chequeos"]:
            if s != "ok":
                print(f"     [{s}] {c}: {d}")
        peor = "error" if "error" in (peor, r["estado"]) else ("aviso" if "aviso" in (peor, r["estado"]) else "ok")
    pr.actualizar(estado=f"renderizado ({peor})")
    if peor == "error":
        sys.exit(2)


def cmd_qc(a):
    pr = _pr(a.proyecto); r = qc.verificar(pr, Path(a.video), a.formato); print(r["informe"].read_text(encoding="utf-8"))


def cmd_elegir(a):
    pr = _pr(a.proyecto); p = memory.elegir(pr, a.tipo, a.valor, a.motivo or "")
    print(json.dumps(p["global"], ensure_ascii=False))


def cmd_aprender(a):
    memory.aprender(a.regla, a.categoria, a.proyecto or ""); print("Regla agregada al manual editorial.")


def cmd_estado(a):
    pr = _pr(a.proyecto); print(json.dumps(pr.meta, ensure_ascii=False, indent=2))


def cmd_preparar(a):
    preparar(_pr(a.proyecto), a.modelo)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio", description="Deco Store AI Video Studio")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("nuevo", help="crear proyecto, analizar, transcribir, cortar y armar master")
    p.add_argument("video"); p.add_argument("--objetivo", default=""); p.add_argument("--estilo", default="auto")
    p.add_argument("--nombre"); p.add_argument("--modelo", default=transcribe.MODELO_DEFECTO)
    p.add_argument("--solo-crear", action="store_true"); p.set_defaults(f=cmd_nuevo)
    p = sp.add_parser("preparar"); p.add_argument("proyecto"); p.add_argument("--modelo", default=transcribe.MODELO_DEFECTO); p.set_defaults(f=cmd_preparar)
    p = sp.add_parser("revisar", help="aplicar la transcripción corregida"); p.add_argument("proyecto"); p.set_defaults(f=cmd_revisar)
    p = sp.add_parser("cortes"); p.add_argument("proyecto"); p.add_argument("--pausa", type=float)
    p.add_argument("--master", action="store_true"); p.set_defaults(f=cmd_cortes)
    p = sp.add_parser("subtitulos", help="6 alternativas de subtítulos"); p.add_argument("proyecto")
    p.add_argument("--segundos", type=float, default=6.0); p.add_argument("--desde", type=float); p.set_defaults(f=cmd_subtitulos)
    p = sp.add_parser("portadas", help="6 alternativas de portada"); p.add_argument("proyecto"); p.add_argument("--titulos"); p.set_defaults(f=cmd_portadas)
    p = sp.add_parser("storyboard"); p.add_argument("proyecto"); p.add_argument("--regenerar", action="store_true"); p.set_defaults(f=cmd_storyboard)
    p = sp.add_parser("render", help="render final + control de calidad"); p.add_argument("proyecto"); p.add_argument("--formatos"); p.set_defaults(f=cmd_render)
    p = sp.add_parser("qc"); p.add_argument("proyecto"); p.add_argument("video"); p.add_argument("--formato", default="reels"); p.set_defaults(f=cmd_qc)
    p = sp.add_parser("elegir", help="registrar una elección (memoria editorial)"); p.add_argument("proyecto")
    p.add_argument("tipo"); p.add_argument("valor"); p.add_argument("--motivo"); p.set_defaults(f=cmd_elegir)
    p = sp.add_parser("aprender", help="agregar una regla al manual editorial"); p.add_argument("regla")
    p.add_argument("--categoria", default="general"); p.add_argument("--proyecto"); p.set_defaults(f=cmd_aprender)
    p = sp.add_parser("estado"); p.add_argument("proyecto"); p.set_defaults(f=cmd_estado)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
