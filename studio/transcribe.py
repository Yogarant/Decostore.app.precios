"""Transcripción en español rioplatense con marcas de tiempo por palabra.

- Motor: faster-whisper (Whisper de OpenAI optimizado; gratis, corre local en Windows/CPU).
- El glosario de Deco Store (config/glosario.txt) se pasa como contexto para que reconozca
  marcas, modelos y expresiones argentinas.
- config/reemplazos.json corrige errores frecuentes aprendidos de correcciones anteriores.
- Se genera transcripcion_revisar.txt para que Deco Store corrija antes de renderizar.
"""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

from .util import CONFIG, MEMORIA, Proyecto, escribir_json, extraer_audio_np, leer_json, normalizar

MODELO_DEFECTO = "small"  # "medium" o "large-v3" = más precisión, más lento


def glosario() -> list[str]:
    p = CONFIG / "glosario.txt"
    if not p.exists():
        return []
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


def prompt_inicial() -> str:
    terminos = ", ".join(glosario()[:80])
    return ("Video comercial de Deco Store, San Martín de los Andes, Argentina. "
            "Español rioplatense, con voseo. " + (f"Términos: {terminos}." if terminos else ""))


def aplicar_reemplazos(texto: str) -> str:
    reemplazos = leer_json(CONFIG / "reemplazos.json", {}) or {}
    for mal, bien in reemplazos.items():
        if mal.startswith("_"):
            continue
        texto = re.sub(rf"(?<!\w){re.escape(mal)}(?!\w)", bien, texto, flags=re.IGNORECASE)
    return texto


def bloques_de_habla(pr: Proyecto, dur: float, max_bloque: float = 22.0) -> list[tuple[float, float]]:
    """Divide el audio en bloques separados por pausas. Transcribir cada bloque por separado evita que
    Whisper "fusione" las tomas repetidas (al grabar se suele repetir una frase hasta que sale bien)."""
    from .analyze import silencios
    tec = leer_json(pr.p("analisis", "tecnico.json"), {}) or {}
    ruido = (tec.get("audio") or {}).get("ruido_db")
    umbral = min(-30.0, max((ruido or -60) + 8, -50.0))
    sil = silencios(pr.original, umbral, 0.5)
    islas, t = [], 0.0
    for a, b in sil:
        if a - t > 0.15:
            islas.append([t, a])
        t = b
    if dur - t > 0.15:
        islas.append([t, dur])
    bloques = []
    for s, e in islas:
        if bloques:
            ps, pe = bloques[-1]
            if s - pe < 0.9 and e - ps <= max_bloque:
                bloques[-1][1] = e
                continue
        bloques.append([s, e])
    return [(max(s - 0.2, 0), min(e + 0.25, dur)) for s, e in bloques] or [(0, dur)]


def transcribir(pr: Proyecto, modelo: str = MODELO_DEFECTO) -> dict:
    from faster_whisper import WhisperModel

    audio = extraer_audio_np(pr.original)
    sr = 16000
    dur = len(audio) / sr
    m = WhisperModel(modelo, device="auto", compute_type="int8")
    segmentos, idioma = [], "es"
    for b0, b1 in bloques_de_habla(pr, dur):
        trozo = audio[int(b0 * sr):int(b1 * sr)]
        segs, info = m.transcribe(trozo, language="es", word_timestamps=True, vad_filter=False,
                                  initial_prompt=prompt_inicial(), condition_on_previous_text=False,
                                  beam_size=5)
        idioma = info.language
        for s in segs:
            palabras = []
            for w in s.words or []:
                t = w.word.strip()
                if not t:
                    continue
                palabras.append({"w": aplicar_reemplazos(t), "s": round(b0 + w.start, 3),
                                 "e": round(b0 + w.end, 3), "p": round(w.probability, 3)})
            if palabras:
                segmentos.append({"id": len(segmentos) + 1, "s": palabras[0]["s"], "e": palabras[-1]["e"],
                                  "texto": " ".join(p["w"] for p in palabras), "palabras": palabras})
    data = {"modelo": modelo, "idioma": idioma, "duracion": dur, "segmentos": segmentos, "revisada": False}
    escribir_json(pr.p("transcripcion.json"), data)
    exportar_revision(pr, data)
    pr.registrar("Transcripción automática", f"modelo={modelo}, {len(segmentos)} frases")
    return data


def exportar_revision(pr: Proyecto, data: dict | None = None) -> Path:
    """Texto editable: una frase por línea. Las palabras dudosas se marcan con [?] al final."""
    data = data or leer_json(pr.p("transcripcion.json"))
    lineas = ["# REVISÁ Y CORREGÍ LA TRANSCRIPCIÓN. Editá solo el texto después de '|'.",
              "# No borres los números de línea. Para eliminar una frase del video, dejala vacía.",
              "# [?] = palabras con baja confianza (revisar marcas, modelos, precios).", ""]
    for s in data["segmentos"]:
        dudosas = [p["w"] for p in s["palabras"] if p["p"] < 0.55]
        marca = f"   [?] {', '.join(dudosas)}" if dudosas else ""
        lineas.append(f"{s['id']:03d} [{s['s']:7.2f}] | {s['texto']}{marca}")
    out = pr.p("transcripcion_revisar.txt")
    out.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return out


def _realinear(palabras: list[dict], nuevo_texto: str) -> list[dict]:
    """Conserva tiempos de palabras iguales y reparte el tiempo de las modificadas."""
    nuevas = nuevo_texto.split()
    if not nuevas:
        return []
    viejas = [normalizar(p["w"]) for p in palabras]
    sm = difflib.SequenceMatcher(a=viejas, b=[normalizar(x) for x in nuevas], autojunk=False)
    out: list[dict] = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                p = dict(palabras[i1 + k]); p["w"] = nuevas[j1 + k]; out.append(p)
        elif op in ("replace", "insert"):
            if i2 > i1:
                s, e = palabras[i1]["s"], palabras[i2 - 1]["e"]
            else:  # inserción: usar el hueco entre palabras vecinas
                s = palabras[i1 - 1]["e"] if i1 > 0 else palabras[0]["s"]
                e = palabras[i1]["s"] if i1 < len(palabras) else palabras[-1]["e"]
                if e - s < 0.08 * (j2 - j1):
                    e = s + 0.08 * (j2 - j1)
            grupo = nuevas[j1:j2]
            pesos = [max(len(x), 1) for x in grupo]
            total, t = sum(pesos), s
            for x, pz in zip(grupo, pesos):
                d = (e - s) * pz / total
                out.append({"w": x, "s": round(t, 3), "e": round(t + d, 3), "p": 1.0, "editada": True})
                t += d
        # "delete": se descartan esas palabras
    return out


def aplicar_revision(pr: Proyecto) -> dict:
    """Lee transcripcion_revisar.txt, actualiza la transcripción y aprende de las correcciones."""
    data = leer_json(pr.p("transcripcion.json"))
    por_id = {s["id"]: s for s in data["segmentos"]}
    aprendidas: dict[str, str] = {}
    cambios = 0
    for linea in pr.p("transcripcion_revisar.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\d{3}) \[[ \d.]+\] \|(.*)$", linea)
        if not m:
            continue
        sid, texto = int(m.group(1)), m.group(2)
        texto = re.sub(r"\s+\[\?\].*$", "", texto).strip()
        seg = por_id.get(sid)
        if seg is None or texto == seg["texto"]:
            continue
        cambios += 1
        viejas = seg["texto"].split()
        sm = difflib.SequenceMatcher(a=[normalizar(x) for x in viejas],
                                     b=[normalizar(x) for x in texto.split()], autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "replace" and (i2 - i1) <= 3 and (j2 - j1) <= 3:
                a = [w.strip(".,;:¿?¡!\"'") for w in viejas[i1:i2]]
                b = [w.strip(".,;:¿?¡!\"'") for w in texto.split()[j1:j2]]
                # separar pares palabra-a-palabra parecidos (ej. "habrá"→"abra") del resto ("Coca -Cola"→"CapCut")
                while a and b and difflib.SequenceMatcher(a=normalizar(a[0]), b=normalizar(b[0])).ratio() > 0.6 \
                        and (len(a) > 1 or len(b) > 1):
                    if normalizar(a[0]) != normalizar(b[0]):
                        aprendidas[a[0]] = b[0]
                    a, b = a[1:], b[1:]
                mal, bien = " ".join(a), " ".join(b)
                if mal and bien and normalizar(mal) != normalizar(bien):
                    aprendidas[mal] = bien
        seg["palabras"] = _realinear(seg["palabras"], texto)
        seg["texto"] = texto
        seg["eliminada"] = not texto
        if seg["palabras"]:
            seg["s"], seg["e"] = seg["palabras"][0]["s"], seg["palabras"][-1]["e"]
    data["revisada"] = True
    escribir_json(pr.p("transcripcion.json"), data)
    if aprendidas:
        _aprender_reemplazos(aprendidas, pr)
    pr.registrar("Transcripción revisada", f"{cambios} frases corregidas; aprendidas: {aprendidas or 'ninguna'}")
    return {"cambios": cambios, "aprendidas": aprendidas}


def _aprender_reemplazos(pares: dict[str, str], pr: Proyecto):
    """Memoria editorial: las correcciones quedan como candidatas; las repetidas se aplican solas."""
    cand_path = MEMORIA / "reemplazos_candidatos.json"
    cand = leer_json(cand_path, {}) or {}
    reemplazos = leer_json(CONFIG / "reemplazos.json", {}) or {}
    for mal, bien in pares.items():
        k = f"{mal}→{bien}"
        cand[k] = cand.get(k, 0) + 1
        # nombres propios / marcas (con mayúscula o dígitos) se aprenden de inmediato
        if cand[k] >= 2 or any(c.isupper() or c.isdigit() for c in bien):
            reemplazos[mal] = bien
    escribir_json(cand_path, cand)
    escribir_json(CONFIG / "reemplazos.json", reemplazos)
    with open(MEMORIA / "correcciones.jsonl", "a", encoding="utf-8") as f:
        for mal, bien in pares.items():
            f.write(json.dumps({"proyecto": pr.dir.name, "tipo": "transcripcion", "antes": mal,
                                "despues": bien}, ensure_ascii=False) + "\n")


def palabras_planas(data: dict) -> list[dict]:
    out = []
    for s in data["segmentos"]:
        if s.get("eliminada"):
            continue
        for p in s["palabras"]:
            q = dict(p); q["seg"] = s["id"]; out.append(q)
    return out
