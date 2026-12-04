"""Etapa 4 — Motion graphics: placas comerciales generadas como PNG y animadas en FFmpeg.

Regla de oro: los precios, descuentos, cuotas y condiciones SOLO pueden salir de
`datos_comerciales.json` del proyecto (cargado por Deco Store). Si una placa contiene un dato
numérico que no figura allí, el render se detiene. Cada placa debe tener una función
comunicativa ("funcion") — no se agregan efectos porque sí.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .util import Proyecto, fuente, leer_json, normalizar

TEMAS = {
    "premium": {"fondo": "#0E0E0E", "texto": "#FFFFFF", "acento": "#C9A24A", "texto_acento": "#0E0E0E", "radio": 18},
    "promocional": {"fondo": "#FFD400", "texto": "#111111", "acento": "#E3262E", "texto_acento": "#FFFFFF", "radio": 26},
    "marca_personal": {"fondo": "#FFFFFF", "texto": "#111111", "acento": "#FFD400", "texto_acento": "#111111", "radio": 26},
    "educativo": {"fondo": "#FFFFFF", "texto": "#1A1A1A", "acento": "#2F6FDE", "texto_acento": "#FFFFFF", "radio": 22},
    "documental": {"fondo": "#111111", "texto": "#FFFFFF", "acento": "#FFD400", "texto_acento": "#111111", "radio": 14},
}

TIPOS_COMERCIALES = {"precio", "descuento", "cuotas", "comparacion"}


class DatoNoConfirmado(Exception):
    pass


def _f(nombre: str, tam: int):
    return ImageFont.truetype(fuente(nombre), tam)


def _hex(c: str, a: int = 255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def validar_datos(pr: Proyecto, placa: dict):
    """Todo número de una placa comercial debe existir en datos_comerciales.json."""
    if placa["tipo"] not in TIPOS_COMERCIALES:
        return
    datos = json.dumps(leer_json(pr.p("datos_comerciales.json"), {}), ensure_ascii=False)
    datos_norm = re.sub(r"[^0-9%]", " ", datos)
    numeros_ok = set(re.findall(r"\d+%?", re.sub(r"(?<=\d)[.,](?=\d{3})", "", datos)))
    contenido = json.dumps({k: v for k, v in placa.items() if k not in ("desde", "hasta", "posicion", "funcion", "sfx")},
                           ensure_ascii=False)
    contenido = re.sub(r"(?<=\d)[.,](?=\d{3})", "", contenido)
    for n in re.findall(r"\d+%?", contenido):
        if n not in numeros_ok and n.rstrip("%") not in numeros_ok:
            raise DatoNoConfirmado(
                f"La placa '{placa['tipo']}' usa el dato '{n}' que NO está en datos_comerciales.json. "
                "Cargalo primero (el sistema no inventa precios ni condiciones).")
    del datos_norm


def _caja(d: ImageDraw.ImageDraw, xy, color, radio):
    d.rounded_rectangle(xy, radius=radio, fill=color)


def _sombra(img: Image.Image, radio=18, opacidad=110) -> Image.Image:
    a = img.split()[-1]
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sombra.putalpha(a.point(lambda v: v * opacidad // 255))
    sombra = sombra.filter(ImageFilter.GaussianBlur(radio))
    base = Image.new("RGBA", (img.width, img.height), (0, 0, 0, 0))
    base.alpha_composite(sombra, (0, 10))
    base.alpha_composite(img)
    return base


def _lienzo(w, h):
    return Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))


def render_placa(placa: dict, tema_nombre: str, salida: Path, ancho_max: int = 880) -> tuple[Path, tuple[int, int]]:
    t = TEMAS.get(tema_nombre, TEMAS["promocional"])
    tipo = placa["tipo"]
    neg, xb = "Inter-Black.otf", "Inter-ExtraBold.otf"
    if tipo == "precio":
        prod, precio, antes = placa.get("producto", ""), placa["precio"], placa.get("antes")
        w = 820
        img = _lienzo(w, 360); d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w, 400), _hex(t["fondo"]), t["radio"])
        tp = 46
        while tp > 26 and _f(xb, tp).getlength(prod.upper()) > w - 80:
            tp -= 2
        d.text((80, 70), prod.upper(), font=_f(xb, tp), fill=_hex(t["texto"]))
        y = 140
        if antes:
            fa = _f(xb, 48); d.text((80, y), antes, font=fa, fill=_hex(t["texto"], 150))
            lw = fa.getlength(antes); d.line((80, y + 30, 80 + lw, y + 30), fill=_hex(t["acento"]), width=7)
            y += 64
        _caja(d, (70, y, 70 + _f(neg, 120).getlength(precio) + 40, y + 150), _hex(t["acento"]), t["radio"] - 6)
        d.text((90, y + 6), precio, font=_f(neg, 120), fill=_hex(t["texto_acento"]))
    elif tipo == "descuento":
        pct, det = placa["porcentaje"], placa.get("detalle", "")
        w = 640
        img = _lienzo(w, 400); d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w, 440), _hex(t["acento"]), t["radio"])
        fz = _f(neg, 190)
        d.text((40 + w / 2, 200), pct, font=fz, fill=_hex(t["texto_acento"]), anchor="mm")
        if det:
            d.text((40 + w / 2, 360), det.upper(), font=_f(xb, 44), fill=_hex(t["texto_acento"]), anchor="mm")
    elif tipo == "cuotas":
        n, txt = str(placa["cuotas"]), placa.get("texto", "cuotas sin interés")
        w = 820
        img = _lienzo(w, 260); d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w, 300), _hex(t["fondo"]), t["radio"])
        _caja(d, (70, 70, 270, 270), _hex(t["acento"]), t["radio"] - 6)
        d.text((170, 170), n, font=_f(neg, 150), fill=_hex(t["texto_acento"]), anchor="mm")
        palabras, lineas, actual = txt.upper().split(), [], ""
        for p in palabras:
            if _f(neg, 64).getlength((actual + " " + p).strip()) > w - 290:
                lineas.append(actual); actual = p
            else:
                actual = (actual + " " + p).strip()
        lineas.append(actual)
        y0 = 170 - (len(lineas) * 72) / 2
        for i, l in enumerate(lineas):
            d.text((300, y0 + i * 72), l, font=_f(neg, 64), fill=_hex(t["texto"]))
    elif tipo == "cta":
        txt, sub = placa["texto"], placa.get("sub", "")
        f1 = _f(neg, 64); w = int(max(f1.getlength(txt.upper()), _f(xb, 40).getlength(sub)) + 100)
        hh = 150 + (56 if sub else 0)
        img = _lienzo(w, hh); d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w, 40 + hh), _hex(t["acento"]), t["radio"])
        d.text((40 + w / 2, 40 + 75), txt.upper(), font=f1, fill=_hex(t["texto_acento"]), anchor="mm")
        if sub:
            d.text((40 + w / 2, 40 + 140), sub, font=_f(xb, 40), fill=_hex(t["texto_acento"]), anchor="mm")
    elif tipo == "caracteristicas":
        tit, items = placa.get("titulo", ""), placa["items"]
        w, hh = 860, 110 + 86 * len(items)
        img = _lienzo(w, hh); d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w, 40 + hh), _hex(t["fondo"], 240), t["radio"])
        d.text((80, 70), tit.upper(), font=_f(neg, 52), fill=_hex(t["acento"] if t["fondo"] != t["acento"] else t["texto"]))
        for i, it in enumerate(items):
            y = 150 + i * 86
            d.ellipse((84, y + 6, 124, y + 46), fill=_hex(t["acento"]))
            d.text((104, y + 26), "✓", font=_f("Inter-Black.otf", 30), fill=_hex(t["texto_acento"]), anchor="mm")
            d.text((146, y), it, font=_f(xb, 46), fill=_hex(t["texto"]))
    elif tipo == "titulo":
        txt, res = placa["texto"].upper(), (placa.get("resaltado") or "").upper()
        f1 = _f(neg, placa.get("tam", 96))
        w = int(f1.getlength(txt) + 80); hh = int(placa.get("tam", 96) * 1.5)
        img = _lienzo(w, hh); d = ImageDraw.Draw(img)
        x = 80
        for p in txt.split():
            pw = f1.getlength(p)
            if res and normalizar(p) in normalizar(res).split() or normalizar(p) == normalizar(res):
                _caja(d, (x - 14, 46, x + pw + 14, 40 + hh - 6), _hex(t["acento"]), 12)
                d.text((x, 40 + hh / 2), p, font=f1, fill=_hex(t["texto_acento"]), anchor="lm")
            else:
                d.text((x, 40 + hh / 2), p, font=f1, fill=(255, 255, 255, 255), anchor="lm",
                       stroke_width=6, stroke_fill=(0, 0, 0, 255))
            x += pw + f1.getlength(" ")
    elif tipo == "comparacion":
        a, b = placa["a"], placa["b"]
        w, filas = 900, max(len(a.get("items", [])), len(b.get("items", [])))
        hh = 140 + 74 * filas
        img = _lienzo(w, hh); d = ImageDraw.Draw(img)
        for k, (lado, x0, dest) in enumerate([(a, 40, False), (b, 40 + w // 2 + 10, True)]):
            col = _hex(t["acento"]) if dest else _hex(t["fondo"], 235)
            tx = _hex(t["texto_acento"]) if dest else _hex(t["texto"])
            _caja(d, (x0, 40, x0 + w // 2 - 10, 40 + hh), col, t["radio"])
            d.text((x0 + (w // 2 - 10) / 2, 100), lado["nombre"].upper(), font=_f(neg, 44), fill=tx, anchor="mm")
            for i, it in enumerate(lado.get("items", [])):
                d.text((x0 + 30, 160 + i * 74), "• " + it, font=_f(xb, 36), fill=tx)
    elif tipo == "foto":  # foto de la biblioteca propia como tarjeta (producto, local, cliente)
        from .util import RAIZ
        ruta = Path(placa["archivo"])
        ruta = ruta if ruta.is_absolute() else RAIZ / ruta
        foto = Image.open(ruta).convert("RGBA")
        w = int(placa.get("ancho", 620))
        foto = foto.resize((w, int(foto.height * w / foto.width)), Image.LANCZOS)
        borde = 14
        img = _lienzo(w + 2 * borde, foto.height + 2 * borde + (70 if placa.get("epigrafe") else 0))
        d = ImageDraw.Draw(img)
        _caja(d, (40, 40, 40 + w + 2 * borde, img.height - 40), (255, 255, 255, 255), 22)
        mascara = Image.new("L", foto.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle((0, 0, *foto.size), radius=14, fill=255)
        img.paste(foto, (40 + borde, 40 + borde), mascara)
        if placa.get("epigrafe"):
            d.text((40 + borde + w / 2, 40 + borde + foto.height + 36), placa["epigrafe"].upper(),
                   font=_f(xb, 38), fill=(17, 17, 17, 255), anchor="mm")
        img = img.rotate(placa.get("giro", -2), expand=True, resample=Image.BICUBIC)
    else:
        raise ValueError(f"Tipo de placa desconocido: {tipo}")
    img = _sombra(img)
    bbox = img.getbbox()
    img = img.crop(bbox)
    if img.width > ancho_max:  # nunca salir de la zona segura
        img = img.resize((ancho_max, int(img.height * ancho_max / img.width)), Image.LANCZOS)
    salida.parent.mkdir(parents=True, exist_ok=True)
    img.save(salida)
    return salida, img.size
