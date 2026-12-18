"""Etapa 2 — Subtítulos animados (formato ASS, renderizado con libass dentro de FFmpeg).

Estilo base de Deco Store: tipografía blanca y gruesa, palabra pronunciada en amarillo,
animación discreta de entrada y respeto estricto de las zonas de seguridad.
Se generan 6 alternativas para elegir; la elegida queda registrada en la memoria editorial.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

from .cuts import mapa_tiempo
from .transcribe import palabras_planas
from .util import H, W, Proyecto, fuente, leer_json, plataformas

# Colores ASS en formato &HAABBGGRR
def ass_color(hex_rgb: str, alpha: int = 0) -> str:
    h = hex_rgb.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


PRESETS: dict[str, dict] = {
    "deco_clasico": {
        "titulo": "Deco clásico", "fuente": "Inter-Black.otf", "familia": "Inter Black",
        "tam": 92, "mayus": True, "color": "#FFFFFF", "activo": "#FFD400", "borde": 7, "sombra": 3,
        "max_palabras": 3, "lineas": 1, "pop": True},
    "deco_grande": {
        "titulo": "Impacto", "fuente": "Inter-Black.otf", "familia": "Inter Black",
        "tam": 118, "mayus": True, "color": "#FFFFFF", "activo": "#FFD400", "borde": 8, "sombra": 4,
        "max_palabras": 2, "lineas": 1, "pop": True, "escala_activo": 108},
    "caja_amarilla": {
        "titulo": "Caja amarilla", "fuente": "Inter-Black.otf", "familia": "Inter Black",
        "tam": 80, "mayus": True, "color": "#FFFFFF", "activo": "#111111", "caja": "#FFD400", "borde": 6,
        "sombra": 2, "max_palabras": 3, "lineas": 1, "pop": False},
    "premium_dorado": {
        "titulo": "Premium dorado", "fuente": "Inter-SemiBold.otf", "familia": "Inter SemiBold",
        "tam": 72, "mayus": False, "color": "#FFFFFF", "activo": "#D4AF37", "borde": 2, "sombra": 4,
        "max_palabras": 6, "lineas": 2, "pop": False, "fade": True},
    "palabra_a_palabra": {
        "titulo": "Palabra a palabra", "fuente": "Inter-Black.otf", "familia": "Inter Black",
        "tam": 112, "mayus": True, "color": "#FFD400", "activo": "#FFD400", "borde": 8, "sombra": 4,
        "max_palabras": 1, "lineas": 1, "pop": True},
    "educativo": {
        "titulo": "Educativo", "fuente": "Inter-ExtraBold.otf", "familia": "Inter ExtraBold",
        "tam": 62, "mayus": False, "color": "#FFFFFF", "activo": "#FFD400", "borde": 12, "sombra": 0,
        "max_palabras": 8, "lineas": 2, "pop": False, "fondo": "#000000", "fondo_alpha": 0x60},
}


@lru_cache(maxsize=32)
def _fuente_pil(archivo: str, tam_ass: int):
    f = ImageFont.truetype(fuente(archivo), 100)
    asc, desc = f.getmetrics()
    ratio = (asc + desc) / 100  # libass escala por (ascendente + descendente)
    return ImageFont.truetype(fuente(archivo), max(int(round(tam_ass / ratio)), 1))


def ancho_texto(texto: str, preset: dict) -> float:
    return _fuente_pil(preset["fuente"], preset["tam"]).getlength(texto)


def zona_segura(formato: str = "reels") -> dict:
    z = plataformas().get("formatos", {}).get(formato, {}).get("zona_segura")
    return z or {"arriba": 150, "abajo": 300, "izquierda": 40, "derecha": 100}  # margen mínimo FB+IG


def zona_logo(formato: str = "reels") -> dict:
    """Zona más protegida para el logo y el gancho (no se cortan en el feed ni en la grilla del perfil)."""
    f = plataformas().get("formatos", {}).get(formato, {})
    z, zl = zona_segura(formato), f.get("zona_logo_gancho") or {}
    return {k: max(z[k], zl.get(k, 0)) for k in z}


def dimensiones(formato: str = "reels") -> tuple[int, int]:
    f = plataformas().get("formatos", {}).get(formato, {})
    return f.get("ancho", W), f.get("alto", H)


def _limpiar(w: str, mayus: bool) -> str:
    w = w.strip()
    if mayus:
        w = re.sub(r"[.,;:]+$", "", w).upper()
    return w


def agrupar(palabras: list[dict], preset: dict, ancho_max: float) -> list[list[dict]]:
    grupos, actual = [], []
    for p in palabras:
        if actual:
            prev = actual[-1]
            texto = " ".join(_limpiar(x["w"], preset["mayus"]) for x in actual + [p])
            lineas = preset["lineas"]
            demasiado_ancho = ancho_texto(texto, preset) > ancho_max * lineas * 0.92
            corte = (len(actual) >= preset["max_palabras"] or demasiado_ancho or p["s"] - prev["e"] > 0.45
                     or re.search(r"[.?!…]$", prev["w"]))
            if corte:
                grupos.append(actual); actual = []
        actual.append(p)
    if actual:
        grupos.append(actual)
    return grupos


def _partir_lineas(palabras: list[str], preset: dict, ancho_max: float) -> list[list[int]]:
    if preset["lineas"] == 1 or ancho_texto(" ".join(palabras), preset) <= ancho_max:
        return [list(range(len(palabras)))]
    mejor, mejor_dif = None, 1e9
    for k in range(1, len(palabras)):
        a, b = ancho_texto(" ".join(palabras[:k]), preset), ancho_texto(" ".join(palabras[k:]), preset)
        if max(a, b) <= ancho_max and abs(a - b) < mejor_dif:
            mejor, mejor_dif = k, abs(a - b)
    k = mejor or len(palabras) // 2
    return [list(range(k)), list(range(k, len(palabras)))]


def generar_ass(pr: Proyecto, preset_nombre: str, salida: Path | None = None, formato: str = "reels",
                desde: float | None = None, hasta: float | None = None, y_centro: int | None = None) -> Path:
    preset = PRESETS[preset_nombre]
    tr = leer_json(pr.p("transcripcion.json"))
    cortes = leer_json(pr.p("cortes.json"))
    f = mapa_tiempo(cortes["tramos"]) if cortes else (lambda x: x)
    z = zona_segura(formato)
    fw, fh = dimensiones(formato)
    izq, der = z["izquierda"], fw - z["derecha"]
    ancho_max = der - izq - 40
    cx = (izq + der) / 2
    if y_centro is None:
        y_centro = pr.meta.get("estilo_config", {}).get("subtitulo_y") or int(fh - z["abajo"] - 260)

    palabras = []
    for p in palabras_planas(tr):
        s, e = f(p["s"]), f(p["e"])
        if s is None:
            continue
        if e is None:
            e = s + max(p["e"] - p["s"], 0.12)
        palabras.append({**p, "s": s, "e": max(e, s + 0.08)})
    if desde is not None:
        palabras = [p for p in palabras if desde <= p["s"] < hasta]

    grupos = agrupar(palabras, preset, ancho_max)
    eventos = []
    for gi, g in enumerate(grupos):
        g_ini = g[0]["s"]
        sig = grupos[gi + 1][0]["s"] if gi + 1 < len(grupos) else g[-1]["e"] + 0.4
        g_fin = min(sig, g[-1]["e"] + 0.6)
        textos = [_limpiar(p["w"], preset["mayus"]) for p in g]
        lineas = _partir_lineas(textos, preset, ancho_max)
        n_lin = len(lineas)
        alto_lin = preset["tam"] * 1.12
        for k, p in enumerate(g):
            t0 = g_ini if k == 0 else p["s"]
            t1 = g[k + 1]["s"] if k + 1 < len(g) else g_fin
            if t1 - t0 < 0.02:
                continue
            partes_lin = []
            for li in lineas:
                partes = []
                for j in li:
                    w = textos[j].replace("{", "(").replace("}", ")")
                    if j == k and preset.get("caja"):
                        partes.append(f"{{\\c{ass_color(preset['activo'])}&\\4a&HFF&}}{w}{{\\r}}")
                    elif j == k:
                        esc = preset.get("escala_activo")
                        tag = f"\\fscx{esc}\\fscy{esc}" if esc else ""
                        partes.append(f"{{\\c{ass_color(preset['activo'])}&{tag}}}{w}{{\\r}}")
                    else:
                        partes.append(w)
                partes_lin.append(" ".join(partes))
            anim = ""
            if k == 0 and preset.get("pop"):
                anim = "\\fscx86\\fscy86\\t(0,90,\\fscx104\\fscy104)\\t(90,150,\\fscx100\\fscy100)"
            if k == 0 and preset.get("fade"):
                anim += "\\fad(120,0)"
            eventos.append((t0, t1, 1, f"{{\\an5\\pos({cx:.0f},{y_centro})\\q2{anim}}}" + "\\N".join(partes_lin)))
            # caja amarilla dibujada detrás de la palabra activa
            if preset.get("caja") and n_lin == 1:
                total = ancho_texto(" ".join(textos), preset)
                x = cx - total / 2 + ancho_texto(" ".join(textos[:k]) + (" " if k else ""), preset)
                wk = ancho_texto(textos[k], preset)
                pad = 12
                xc = x + wk / 2
                hh = preset["tam"] * 0.86
                dib = f"m 0 0 l {wk + 2*pad:.0f} 0 l {wk + 2*pad:.0f} {hh + pad:.0f} l 0 {hh + pad:.0f}"
                eventos.append((t0, t1, 0, f"{{\\an5\\pos({xc:.0f},{y_centro + 4})\\p1\\bord0\\shad0\\1c{ass_color(preset['caja'])}&}}{dib}{{\\p0}}"))

    est = preset
    fondo = est.get("fondo")
    borde_estilo = 3 if fondo else 1
    back = ass_color(fondo, est.get("fondo_alpha", 0)) if fondo else ass_color("#000000", 0x40)
    outline_col = ass_color(fondo, est.get("fondo_alpha", 0)) if fondo else ass_color("#000000")
    cab = f"""[Script Info]
; Deco Store AI Video Studio — subtítulos '{preset_nombre}'
ScriptType: v4.00+
PlayResX: {fw}
PlayResY: {fh}
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{est['familia']},{est['tam']},{ass_color(est['color'])},{ass_color(est['activo'])},{outline_col},{back},0,0,0,0,100,100,0,0,{borde_estilo},{est['borde']},{est['sombra']},5,{izq},{fw - der},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def t(x):
        x = max(x, 0)
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h)}:{int(m):02d}:{s:05.2f}"
    off = desde or 0
    lineas = [f"Dialogue: {ly},{t(a - off)},{t(b - off)},Default,,0,0,0,,{txt}" for a, b, ly, txt in sorted(eventos)]
    salida = salida or pr.p("subtitulos", f"{preset_nombre}.ass")
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(cab + "\n".join(lineas) + "\n", encoding="utf-8")
    return salida


def caja_texto(preset_nombre: str, texto: str, formato: str = "reels") -> tuple[float, float]:
    """Ancho/alto estimado del bloque de subtítulo (lo usa el control de calidad)."""
    p = PRESETS[preset_nombre]
    return ancho_texto(texto.upper() if p["mayus"] else texto, p), p["tam"] * 1.12 * p["lineas"]
