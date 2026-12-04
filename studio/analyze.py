"""Análisis técnico del material: imagen, sonido, encuadre, rostros y silencios.

Todo se mide con FFmpeg + OpenCV localmente. El resultado (analisis/tecnico.json) lo usan
los cortes, el reencuadre, la corrección de color/sonido y el control de calidad.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from .util import Proyecto, escribir_json, ffmpeg_bin, probe, run


def silencios(video: Path, umbral_db: float = -35, minimo: float = 0.35) -> list[tuple[float, float]]:
    r = run([ffmpeg_bin(), "-v", "info", "-i", str(video), "-vn",
             "-af", f"silencedetect=noise={umbral_db}dB:d={minimo}", "-f", "null", "-"])
    out, ini = [], None
    for l in r.stderr.splitlines():
        if m := re.search(r"silence_start: ([\d.]+)", l):
            ini = float(m.group(1))
        elif (m := re.search(r"silence_end: ([\d.]+)", l)) and ini is not None:
            out.append((round(ini, 3), round(float(m.group(1)), 3))); ini = None
    return out


def sonoridad(video: Path) -> dict:
    """Loudness EBU R128 (LUFS). Redes sociales: objetivo ≈ -14 LUFS, pico ≤ -1 dBTP."""
    r = run([ffmpeg_bin(), "-v", "info", "-i", str(video), "-vn", "-af", "ebur128=peak=true",
             "-f", "null", "-"])
    txt = r.stderr[r.stderr.rfind("Summary:"):]
    def num(pat):
        m = re.search(pat, txt)
        return float(m.group(1)) if m else None
    return {"lufs": num(r"I:\s+(-?[\d.]+) LUFS"), "lra": num(r"LRA:\s+([\d.]+) LU"),
            "pico_dbtp": num(r"Peak:\s+(-?[\d.]+) dBFS")}


def ruido_fondo(video: Path) -> float | None:
    """Nivel RMS (dB) del 10% más silencioso: estima ruido de ambiente (local, aire acondicionado)."""
    from .util import extraer_audio_np
    a = extraer_audio_np(video, 16000)
    if len(a) < 16000:
        return None
    v = a[: len(a) // 1600 * 1600].reshape(-1, 1600)
    rms = np.sqrt((v ** 2).mean(axis=1) + 1e-12)
    return round(float(20 * np.log10(np.percentile(rms, 10))), 1)


def _muestras(video: Path, n: int = 24, ancho: int = 360):
    import cv2
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    for i in range(n):
        idx = int((i + 0.5) * total / n)
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if not ok:
            continue
        h, w = fr.shape[:2]
        fr = cv2.resize(fr, (ancho, int(h * ancho / w)))
        yield idx / fps, fr
    cap.release()


_CASCADA = None


def detectar_rostros(img) -> list[tuple[int, int, int, int]]:
    import cv2
    global _CASCADA
    if _CASCADA is None:
        _CASCADA = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    caras = _CASCADA.detectMultiScale(g, scaleFactor=1.1, minNeighbors=6,
                                      minSize=(max(24, img.shape[1] // 12),) * 2)
    return [tuple(map(int, c)) for c in caras]


def imagen(video: Path) -> dict:
    """Exposición, contraste, saturación, nitidez, movimiento de cámara y posición de rostros."""
    import cv2
    lum, con, sat, nit, caras, mov = [], [], [], [], [], []
    prev = None
    for t, fr in _muestras(video):
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        lum.append(g.mean() / 255); con.append(g.std() / 255); sat.append(hsv[..., 1].mean() / 255)
        nit.append(cv2.Laplacian(g, cv2.CV_64F).var())
        h, w = g.shape
        for (x, y, cw, ch) in detectar_rostros(fr):
            caras.append({"t": round(t, 2), "cx": (x + cw / 2) / w, "cy": (y + ch / 2) / h, "tam": ch / h})
        if prev is not None and prev.shape == g.shape:
            (dx, dy), _ = cv2.phaseCorrelate(np.float32(prev), np.float32(g))
            mov.append(float(np.hypot(dx, dy)))
        prev = g
    r = {"luminancia": round(float(np.mean(lum)), 3), "contraste": round(float(np.mean(con)), 3),
         "saturacion": round(float(np.mean(sat)), 3), "nitidez": round(float(np.median(nit)), 1),
         "movimiento_px": round(float(np.median(mov)) if mov else 0, 2), "rostros": caras}
    if caras:
        r["rostro_medio"] = {k: round(float(np.median([c[k] for c in caras])), 3) for k in ("cx", "cy", "tam")}
        r["rostro_presencia"] = round(len({c["t"] for c in caras}) / 24, 2)
    return r


def diagnostico(info: dict, img: dict, audio: dict, ruido: float | None) -> list[dict]:
    """Traduce las mediciones a observaciones entendibles y acciones automáticas."""
    obs = []
    def add(tipo, nivel, texto, accion):
        obs.append({"tipo": tipo, "nivel": nivel, "texto": texto, "accion": accion})
    if info.get("ancho", 0) < 1080 and info.get("alto", 0) < 1920:
        add("resolucion", "alerta", f"Resolución baja ({info.get('ancho')}x{info.get('alto')}).",
            "Se escala a 1080x1920; grabar en 1080p o 4K con la cámara trasera.")
    if info.get("hdr"):
        add("color", "aviso", "Video grabado en HDR10+.", "Se convierte a SDR (tonemap). Sugerencia: desactivar HDR en la cámara.")
    if img["luminancia"] < 0.32:
        add("iluminacion", "alerta", "Imagen oscura.", "Se aplica corrección de exposición.")
    elif img["luminancia"] > 0.72:
        add("iluminacion", "aviso", "Imagen sobreexpuesta.", "Se baja la exposición levemente.")
    if img["contraste"] < 0.16:
        add("contraste", "aviso", "Contraste bajo (imagen 'lavada').", "Se aumenta contraste.")
    if img["nitidez"] < 40:
        add("foco", "alerta", "Imagen poco nítida o fuera de foco.", "Limpiar el lente / tocar la pantalla para enfocar.")
    if img["movimiento_px"] > 3:
        add("estabilidad", "aviso", "Cámara con movimiento.", "Se aplica estabilización suave.")
    rm = img.get("rostro_medio")
    if rm:
        if rm["cy"] < 0.18:
            add("encuadre", "aviso", "Rostro muy arriba: puede quedar tapado por la interfaz.", "Se reencuadra si es posible.")
        if rm["cx"] > 0.68:
            add("encuadre", "aviso", "Rostro muy a la derecha (zona de botones).", "Se desplaza el encuadre.")
    if audio.get("lufs") is not None and audio["lufs"] < -26:
        add("audio", "aviso", f"Volumen bajo ({audio['lufs']} LUFS).", "Se normaliza a -14 LUFS.")
    if audio.get("pico_dbtp") is not None and audio["pico_dbtp"] > -0.5:
        add("audio", "alerta", "Audio saturado en algunos momentos.", "Se limita; si la distorsión es grave, regrabar más lejos del micrófono.")
    if ruido is not None and ruido > -45:
        add("ruido", "aviso", f"Ruido de fondo notable ({ruido} dB).", "Se aplica reducción de ruido.")
    return obs


def analizar(pr: Proyecto) -> dict:
    v = pr.original
    info = probe(v)
    img = imagen(v)
    aud = sonoridad(v) if info.get("tiene_audio") else {}
    ruido = ruido_fondo(v) if info.get("tiene_audio") else None
    sil = silencios(v) if info.get("tiene_audio") else []
    data = {"archivo": info, "imagen": img, "audio": {**aud, "ruido_db": ruido}, "silencios": sil,
            "diagnostico": diagnostico(info, img, aud, ruido)}
    escribir_json(pr.p("analisis", "tecnico.json"), data)
    pr.registrar("Análisis técnico", "; ".join(o["texto"] for o in data["diagnostico"]) or "sin problemas")
    return data


def rostro_en(video: Path, t: float) -> dict | None:
    """Posición relativa del rostro principal en el instante t (para centrar zooms y recortes)."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(t, 0) * 1000)
    ok, fr = cap.read()
    cap.release()
    if not ok:
        return None
    h, w = fr.shape[:2]
    chico = cv2.resize(fr, (360, int(h * 360 / w)))
    caras = detectar_rostros(chico)
    if not caras:
        return None
    x, y, cw, ch = max(caras, key=lambda c: c[2] * c[3])
    return {"cx": (x + cw / 2) / chico.shape[1], "cy": (y + ch / 2) / chico.shape[0]}
