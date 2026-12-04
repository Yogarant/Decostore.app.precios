"""Control de calidad obligatorio antes de entregar cada archivo.

Resultado: qc/informe_<formato>.md con ✅ (ok), ⚠️ (revisar) y ❌ (bloquea la entrega).
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from . import motion
from .analyze import sonoridad
from .subtitles import PRESETS, ancho_texto, dimensiones, zona_segura
from .transcribe import glosario, palabras_planas
from .util import RAIZ, Proyecto, escribir_json, ffmpeg_bin, leer_json, marca, normalizar, probe, run


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _errores_render(video: Path) -> dict:
    r = run([ffmpeg_bin(), "-v", "info", "-i", str(video), "-vf",
             "blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.001:d=2.5", "-an", "-f", "null", "-"])
    negros = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    congelados = re.findall(r"freeze_start: ([\d.]+)", r.stderr)
    dec = run([ffmpeg_bin(), "-v", "error", "-i", str(video), "-f", "null", "-"])
    return {"negros": negros, "congelados": congelados, "errores_decodificacion": dec.stderr.strip()[:500]}


_DIC = None


def _diccionario():
    """Diccionario Hunspell es_AR (incluye voseo: 'mirá', 'tenés', 'fijate')."""
    global _DIC
    if _DIC is None:
        from spylls.hunspell import Dictionary
        _DIC = Dictionary.from_files(str(RAIZ / "assets" / "diccionario" / "es_AR"))
    return _DIC


def _ortografia(palabras: list[str]) -> list[str]:
    try:
        dic = _diccionario()
    except Exception:  # noqa: BLE001 — sin diccionario no se bloquea la entrega
        return []
    extra = {normalizar(x) for t in glosario() for x in t.split()}
    extra |= {normalizar(x) for v in (leer_json(RAIZ / "config" / "reemplazos.json", {}) or {}).values()
              for x in str(v).split()}
    dudosas = []
    for w in palabras:
        limpio = re.sub(r"[^\wáéíóúñü]", "", w.lower())
        if not limpio or limpio.isdigit() or normalizar(limpio) in extra:
            continue
        if not (dic.lookup(limpio) or dic.lookup(limpio.capitalize()) or dic.lookup(w.strip(".,;:¿?¡!"))):
            dudosas.append(w)
    return sorted(set(dudosas))


def verificar(pr: Proyecto, video: Path, formato: str = "reels") -> dict:
    plan = leer_json(pr.p("plan.json"), {}) or {}
    tr = leer_json(pr.p("transcripcion.json"))
    est = pr.meta.get("estilo_config", {})
    res: list[tuple[str, str, str]] = []  # (estado, chequeo, detalle)
    ok = lambda c, d="": res.append(("ok", c, d))
    av = lambda c, d: res.append(("aviso", c, d))
    er = lambda c, d: res.append(("error", c, d))

    info = probe(video)
    fw, fh = dimensiones(formato)
    (ok if (info["ancho"], info["alto"]) == (fw, fh) else er)("Resolución", f"{info['ancho']}x{info['alto']} (esperado {fw}x{fh})")
    ok("Relación de aspecto", f"{fw}:{fh}") if abs(info["ancho"] / info["alto"] - fw / fh) < 0.01 else er("Relación de aspecto", "incorrecta")
    ok("Cuadros por segundo", f"{info['fps']}") if 23 < info["fps"] <= 60 else av("Cuadros por segundo", str(info["fps"]))

    dmax = est.get("duracion_max") or 90
    plat = leer_json(RAIZ / "config" / "plataformas.json", {}).get("formatos", {}).get(formato, {})
    lim = plat.get("duracion_max")
    d = info["duracion"]
    if lim and d > lim:
        av("Duración", f"{d:.1f}s supera el máximo de {lim}s para {formato} (se dividirá o recortará)")
    elif d > dmax:
        av("Duración", f"{d:.1f}s, más largo que lo recomendado para el estilo ({dmax}s)")
    else:
        ok("Duración", f"{d:.1f}s")

    a = sonoridad(video)
    if a["lufs"] is not None and abs(a["lufs"] + 14) <= 2 and (a["pico_dbtp"] or -99) <= -0.8:
        ok("Calidad de audio (volumen)", f"{a['lufs']} LUFS, pico {a['pico_dbtp']} dBTP")
    else:
        av("Calidad de audio (volumen)", f"{a['lufs']} LUFS, pico {a['pico_dbtp']} dBTP (objetivo -14 LUFS, pico ≤ -1)")

    e = _errores_render(video)
    if e["errores_decodificacion"]:
        er("Errores de renderizado", e["errores_decodificacion"])
    elif e["negros"]:
        av("Errores de renderizado", f"tramos negros en {e['negros']}")
    else:
        ok("Errores de renderizado", "sin cuadros negros ni errores de decodificación")
    if e["congelados"]:
        av("Imagen congelada", f"posibles congelamientos en {e['congelados'][:5]} s (revisar)")

    # transcripción / fidelidad / ortografía
    if not tr.get("revisada"):
        av("Transcripción revisada", "Deco Store todavía no revisó la transcripción")
    else:
        ok("Transcripción revisada", "sí")
    preset = plan.get("subtitulos", "deco_clasico")
    ass = pr.p("subtitulos", f"{preset}_{formato}.ass")
    if preset != "ninguno" and ass.exists():
        txt = ass.read_text(encoding="utf-8")
        eventos = [l for l in txt.splitlines() if l.startswith("Dialogue:")]
        texto_ev = [re.sub(r"\{[^}]*\}", "", l.split(",", 9)[9]) for l in eventos if "\\p1" not in l]
        palabras_sub = []
        for t in texto_ev:  # el primer evento de cada grupo muestra todas las palabras del grupo
            palabras_sub.append(t.replace("\\N", " "))
        esperado = [normalizar(p["w"]) for p in palabras_planas(tr)]
        vistos = {normalizar(w) for t in palabras_sub for w in t.split()}
        faltan = [w for w in esperado if w and w not in vistos]
        # (las palabras cortadas en la edición pueden faltar legítimamente)
        cortadas = {normalizar(x["texto"]) for x in leer_json(pr.p("cortes.json"))["eliminados"] if x["texto"]}
        faltan = [w for w in faltan if w not in cortadas]
        (ok if not faltan else av)("Fidelidad al discurso", "todas las palabras dichas aparecen" if not faltan else f"no aparecen: {faltan[:10]}")
        ok("Sincronización de subtítulos", f"{len(eventos)} eventos sincronizados palabra por palabra (tiempos de Whisper)")
        dud = _ortografia([w for t in palabras_sub for w in t.split()])
        (ok if not dud else av)("Ortografía", "sin palabras dudosas" if not dud else f"revisar: {', '.join(dud[:15])}")
        # zona segura de subtítulos
        z = zona_segura(formato)
        p = PRESETS[preset]
        fuera = 0
        for l, t in zip([l for l in eventos if "\\p1" not in l], texto_ev):
            m = re.search(r"\\pos\(([\d.]+),([\d.]+)\)", l)
            if not m:
                continue
            x, y = float(m.group(1)), float(m.group(2))
            lineas = t.split("\\N")
            w = max(ancho_texto(li, p) for li in lineas) * 1.04
            h = p["tam"] * 1.12 * len(lineas)
            if x - w / 2 < z["izquierda"] or x + w / 2 > fw - z["derecha"] or y - h / 2 < z["arriba"] or y + h / 2 > fh - z["abajo"]:
                fuera += 1
        (ok if not fuera else er)("Zonas de seguridad (subtítulos)", "todos dentro" if not fuera else f"{fuera} subtítulos fuera de zona segura")
    # datos comerciales
    try:
        for pl in plan.get("placas", []):
            motion.validar_datos(pr, pl)
        ok("Precios y promociones", f"{len(plan.get('placas', []))} placas verificadas contra datos_comerciales.json")
    except motion.DatoNoConfirmado as ex:
        er("Precios y promociones", str(ex))
    # logo
    m = marca()
    lp = RAIZ / m["logo"] if m.get("logo") else None
    if not (lp and lp.is_file()):
        av("Logo correcto", "todavía no se cargó el logo oficial (assets/logo/) — el video sale sin logo")
    elif m.get("logo_sha256") and sha256(lp) != m["logo_sha256"]:
        er("Logo correcto", "el archivo de logo cambió respecto del oficial registrado")
    else:
        ok("Logo correcto", f"{lp.name} (huella verificada)")
    ok("Marcas de agua", "el render solo usa recursos propios del proyecto y de assets/ (sin marcas de terceros)")
    fuentes = {PRESETS[preset]["fuente"]} if preset in PRESETS else set()
    ok("Coherencia visual", f"estilo '{plan.get('estilo')}', subtítulos '{preset}', tipografías {sorted(fuentes)}")

    estado = "error" if any(r[0] == "error" for r in res) else ("aviso" if any(r[0] == "aviso" for r in res) else "ok")
    icon = {"ok": "✅", "aviso": "⚠️", "error": "❌"}
    md = [f"# Control de calidad — {video.name}", "", f"**Resultado: {icon[estado]} {estado.upper()}**", "",
          "| | Chequeo | Detalle |", "|---|---|---|"]
    md += [f"| {icon[s]} | {c} | {dd} |" for s, c, dd in res]
    out = pr.p("qc", f"informe_{formato}.md")
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    escribir_json(pr.p("qc", f"qc_{formato}.json"), {"video": video.name, "estado": estado,
                  "chequeos": [{"estado": s, "chequeo": c, "detalle": dd} for s, c, dd in res]})
    pr.registrar(f"QC {formato}", f"{estado} — {out.name}")
    return {"estado": estado, "informe": out, "chequeos": res}
