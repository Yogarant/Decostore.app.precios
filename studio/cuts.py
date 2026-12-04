"""Etapa 1 — Cortes: lista de decisiones de edición (EDL) a partir de la transcripción.

Quita silencios largos, muletillas ("eh", "mmm"), palabras repetidas y tomas repetidas
(cuando se repite el comienzo de una frase, se conserva la ÚLTIMA toma, que suele ser la buena).
Cada eliminación queda registrada con su motivo para que Deco Store la pueda revertir.
"""
from __future__ import annotations

import difflib
import re

from .transcribe import palabras_planas
from .util import Proyecto, escribir_json, leer_json, normalizar

MULETILLAS = {"eh", "ehh", "ehhh", "em", "emm", "ehm", "mmm", "mm", "mhm", "aaa", "eeh", "eeeh"}


def _tomas_repetidas(segs: list[dict]) -> dict[int, str]:
    """Devuelve {id_segmento: motivo} para frases que son un arranque fallido de la siguiente."""
    malos = {}
    for i, a in enumerate(segs):
        na = [normalizar(p["w"]) for p in a["palabras"]]
        if len(na) < 2:
            continue
        for b in segs[i + 1:i + 3]:
            nb = [normalizar(p["w"]) for p in b["palabras"]]
            if b["s"] - a["e"] > 12:
                break
            k = min(len(na), len(nb), 4)
            mismo_inicio = k >= 2 and na[:k] == nb[:k]
            prefijo = difflib.SequenceMatcher(a=na, b=nb[:len(na)]).ratio() if len(nb) >= len(na) else 0
            if mismo_inicio or prefijo > 0.8:
                malos[a["id"]] = f"toma repetida (se conserva la frase {b['id']})"
                break
    return malos


def generar(pr: Proyecto, pausa_max: float | None = None, margen_in: float = 0.06,
            margen_out: float = 0.14) -> dict:
    tr = leer_json(pr.p("transcripcion.json"))
    tec = leer_json(pr.p("analisis", "tecnico.json"), {}) or {}
    est = pr.meta.get("estilo_config", {})
    if pausa_max is None:
        pausa_max = est.get("pausa_max", 0.4)
    dur = tec.get("archivo", {}).get("duracion") or tr.get("duracion")
    segs = [s for s in tr["segmentos"] if not s.get("eliminada")]
    eliminados = [{"s": s["s"], "e": s["e"], "motivo": "eliminada en la revisión", "texto": s["texto"]}
                  for s in tr["segmentos"] if s.get("eliminada")]

    malos = _tomas_repetidas(segs)
    for s in segs:
        if s["id"] in malos:
            eliminados.append({"s": s["s"], "e": s["e"], "motivo": malos[s["id"]], "texto": s["texto"]})

    palabras = [p for p in palabras_planas(tr) if p["seg"] not in malos]
    conservadas = []
    for i, p in enumerate(palabras):
        n = normalizar(p["w"])
        if n in MULETILLAS:
            eliminados.append({"s": p["s"], "e": p["e"], "motivo": "muletilla", "texto": p["w"]})
            continue
        sig = palabras[i + 1] if i + 1 < len(palabras) else None
        if sig and normalizar(sig["w"]) == n and len(n) > 1 and sig["s"] - p["e"] < 0.6 and not n.isdigit():
            eliminados.append({"s": p["s"], "e": p["e"], "motivo": "palabra repetida", "texto": p["w"]})
            continue
        conservadas.append(p)

    # extender finales de palabra hasta el inicio del silencio real (Whisper suele recortar)
    sil = tec.get("silencios", [])
    def fin_real(t):
        for a, b in sil:
            if a >= t:
                return min(a, t + 0.25)
        return t

    tramos: list[dict] = []
    for p in conservadas:
        s, e = max(p["s"] - margen_in, 0), fin_real(p["e"]) + margen_out
        if dur:
            e = min(e, dur)
        if tramos and s - tramos[-1]["e"] <= pausa_max:
            tramos[-1]["e"] = max(tramos[-1]["e"], e)
            tramos[-1]["segs"].add(p["seg"])
        else:
            if tramos and s < tramos[-1]["e"]:
                s = tramos[-1]["e"]
            tramos.append({"s": s, "e": e, "segs": {p["seg"]}})

    # Naturalidad (marca personal): una pausa que NO es silencio (risa, gesto sonoro, respiración
    # expresiva) se conserva si es corta. Solo se corta lo que realmente es silencio.
    if est.get("conservar_sonidos", False) and sil:
        max_sonido = est.get("max_sonido", 1.5)
        fusionados = [tramos[0]] if tramos else []
        for t in tramos[1:]:
            a, b = fusionados[-1]["e"], t["s"]
            hueco = b - a
            silencio = sum(max(0.0, min(b, y) - max(a, x)) for x, y in sil)
            if 0 < hueco <= max_sonido and silencio < 0.5 * hueco:
                fusionados[-1]["e"] = t["e"]
                fusionados[-1]["segs"] |= t["segs"]
            else:
                fusionados.append(t)
        tramos = fusionados

    # pausas recortadas
    for a, b in zip(tramos, tramos[1:]):
        if b["s"] - a["e"] > 0.05:
            eliminados.append({"s": round(a["e"], 3), "e": round(b["s"], 3), "motivo": "silencio", "texto": ""})

    # Acercamientos con función: (1) en cada corte, para disimular el salto (jump cut);
    # (2) opcionalmente al empezar cada frase nueva; (3) más cerrado en los remates (¡…! / ¿…?).
    zoom_on = est.get("zoom_cortes", True)
    niveles = est.get("zoom_niveles", [1.0, 1.12])
    zoom_remate = est.get("zoom_remate")
    textos_seg = {s["id"]: s["texto"] for s in segs}
    piezas = []
    for t in tramos:
        corte_previo = bool(piezas) and t["s"] - piezas[-1]["e"] > 0.05
        if est.get("zoom_frases") and len(t["segs"]) > 1:
            ps = [p for p in conservadas if t["s"] <= p["s"] < t["e"]]
            inicio, seg_actual = t["s"], ps[0]["seg"] if ps else None
            for a, b in zip(ps, ps[1:]):
                if b["seg"] != a["seg"]:
                    medio = (a["e"] + b["s"]) / 2
                    if medio - inicio >= 1.2:
                        piezas.append({"s": inicio, "e": medio, "segs": {seg_actual}, "salto": corte_previo})
                        inicio, corte_previo = medio, True
                    seg_actual = b["seg"]
            piezas.append({"s": inicio, "e": t["e"], "segs": t["segs"], "salto": corte_previo})
        else:
            piezas.append({**t, "salto": corte_previo})
    out, z = [], 0
    for t in piezas:
        if zoom_on and t["salto"]:
            z = (z + 1) % len(niveles)
        nivel = niveles[z] if zoom_on else 1.0
        if zoom_on and zoom_remate and t["e"] - t["s"] < 4 and any(
                re.search(r"[!?¡¿]", textos_seg.get(sid, "")) for sid in t["segs"]):
            nivel = zoom_remate
        out.append({"s": round(t["s"], 3), "e": round(t["e"], 3), "segs": sorted(t["segs"]), "zoom": nivel})

    total = sum(t["e"] - t["s"] for t in out)
    data = {"pausa_max": pausa_max, "duracion_original": round(dur or 0, 2),
            "duracion_final": round(total, 2), "tramos": out,
            "eliminados": sorted(eliminados, key=lambda x: x["s"])}
    escribir_json(pr.p("cortes.json"), data)
    pr.registrar("Cortes generados", f"{dur:.1f}s → {total:.1f}s; {len(out)} tramos; "
                 f"{sum(1 for e in eliminados if e['motivo'].startswith('toma'))} tomas repetidas quitadas")
    return data


def mapa_tiempo(tramos: list[dict]):
    """Función que convierte un tiempo del original al tiempo del video editado (None si se cortó)."""
    acum, tabla = 0.0, []
    for t in tramos:
        tabla.append((t["s"], t["e"], acum))
        acum += t["e"] - t["s"]
    def f(x: float):
        for s, e, a in tabla:
            if s - 1e-3 <= x <= e + 1e-3:
                return a + min(max(x - s, 0), e - s)
        return None
    return f
