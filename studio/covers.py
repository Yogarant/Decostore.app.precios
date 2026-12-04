"""Etapa 3 — Portadas: 6 alternativas con fotogramas REALES del video.

Selección automática del fotograma: nitidez, presencia y tamaño del rostro, ojos abiertos,
buena exposición y variedad (fotogramas separados en el tiempo). No se modifican rostros ni se
generan imágenes artificiales. El texto se ubica dentro del área que Instagram muestra en la
grilla del perfil (recorte central 3:4) y fuera de las zonas de interfaz.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .analyze import detectar_rostros
from .util import RAIZ, H, W, Proyecto, fuente, leer_json, marca, normalizar

AMARILLO, NEGRO, BLANCO, DORADO = (255, 212, 0), (17, 17, 17), (255, 255, 255), (201, 162, 74)
_OJOS = None


def _ojos(gris) -> int:
    import cv2
    global _OJOS
    if _OJOS is None:
        _OJOS = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye_tree_eyeglasses.xml")
    return len(_OJOS.detectMultiScale(gris, 1.1, 5))


def candidatos(video: Path, paso: float = 0.4, n: int = 6, separacion: float = 1.5) -> list[dict]:
    import cv2
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    puntajes = []
    for idx in range(0, total, max(int(paso * fps), 1)):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if not ok:
            continue
        chico = cv2.resize(fr, (360, int(fr.shape[0] * 360 / fr.shape[1])))
        g = cv2.cvtColor(chico, cv2.COLOR_BGR2GRAY)
        nit = cv2.Laplacian(g, cv2.CV_64F).var()
        lum = g.mean() / 255
        caras = detectar_rostros(chico)
        p = min(nit / 300, 1.5) * (1 - abs(lum - 0.5))
        info = {"t": idx / fps, "rostro": None}
        if caras:
            x, y, w, h = max(caras, key=lambda c: c[2] * c[3])
            tam = h / g.shape[0]
            ojos = _ojos(g[y:y + h, x:x + w])
            p *= 1.6 * (1 + min(tam, 0.35)) * (1.3 if ojos >= 2 else 0.8)
            info["rostro"] = {"cx": (x + w / 2) / g.shape[1], "cy": (y + h / 2) / g.shape[0], "tam": tam}
        info["puntaje"] = round(float(p), 4)
        puntajes.append(info)
    cap.release()
    puntajes.sort(key=lambda d: -d["puntaje"])
    elegidos = []
    for c in puntajes:
        if all(abs(c["t"] - e["t"]) >= separacion for e in elegidos):
            elegidos.append(c)
        if len(elegidos) == n:
            break
    return elegidos


def _frame(video: Path, t: float) -> Image.Image:
    import cv2
    cap = cv2.VideoCapture(str(video))
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, fr = cap.read()
    cap.release()
    img = Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
    if img.size != (W, H):
        r = max(W / img.width, H / img.height)
        img = img.resize((int(img.width * r), int(img.height * r)), Image.LANCZOS)
        x, y = (img.width - W) // 2, (img.height - H) // 2
        img = img.crop((x, y, x + W, y + H))
    return img


def _f(nombre, tam):
    return ImageFont.truetype(fuente(nombre), tam)


def _ajustar(texto: str, f, ancho: int) -> list[str]:
    lineas, actual = [], ""
    for p in texto.split():
        prueba = (actual + " " + p).strip()
        if f.getlength(prueba) > ancho and actual:
            lineas.append(actual); actual = p
        else:
            actual = prueba
    return lineas + ([actual] if actual else [])


def _tam_que_entra(texto, nombre, ancho, max_lineas, tam_max, tam_min=56):
    tam = tam_max
    while tam > tam_min:
        if len(_ajustar(texto, _f(nombre, tam), ancho)) <= max_lineas:
            break
        tam -= 4
    return tam


def _texto_bloque(d, texto, resaltar, y, nombre, tam, ancho, color, color_res, caja_res=None,
                  trazo=0, centro=W // 2, alinear="centro", interlinea=1.08):
    f = _f(nombre, tam)
    lineas = _ajustar(texto, f, ancho)
    res = {normalizar(x) for x in (resaltar or "").split()}
    for i, l in enumerate(lineas):
        lw = f.getlength(l)
        x = centro - lw / 2 if alinear == "centro" else centro
        yy = y + i * tam * interlinea
        for p in l.split():
            pw = f.getlength(p)
            es = normalizar(p) in res
            if es and caja_res:
                d.rounded_rectangle((x - 14, yy - 4, x + pw + 14, yy + tam * 1.02), radius=14, fill=caja_res)
            d.text((x, yy), p, font=f, fill=color_res if es else color,
                   stroke_width=0 if (es and caja_res) else trazo, stroke_fill=NEGRO)
            x += pw + f.getlength(" ")
    return y + len(lineas) * tam * interlinea


def _degradado(img, desde_y, hasta_y, alfa_max=210, abajo=True):
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for y in range(desde_y, hasta_y):
        k = (y - desde_y) / max(hasta_y - desde_y, 1)
        a = int(alfa_max * (k if abajo else 1 - k))
        d.line((0, y, W, y), fill=(0, 0, 0, a))
    return Image.alpha_composite(img.convert("RGBA"), capa)


def _logo(img):
    m = marca()
    p = RAIZ / m["logo"] if m.get("logo") else None
    if p and p.is_file():
        lg = Image.open(p).convert("RGBA")
        lg = lg.resize((200, int(lg.height * 200 / lg.width)), Image.LANCZOS)
        img.alpha_composite(lg, (70, 270))
    return img


def componer(img: Image.Image, diseno: int, titulo: str, resaltar: str, bajada: str = "") -> Image.Image:
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)
    ancho = 860
    if diseno == 1:  # titular arriba, palabra en caja amarilla
        img = _degradado(img, 240, 900, 170, abajo=False); d = ImageDraw.Draw(img)
        tam = _tam_que_entra(titulo.upper(), "Inter-Black.otf", ancho, 3, 128)
        _texto_bloque(d, titulo.upper(), resaltar.upper(), 330, "Inter-Black.otf", tam, ancho, BLANCO, NEGRO,
                      caja_res=AMARILLO, trazo=5)
    elif diseno == 2:  # banda inferior oscura
        img = _degradado(img, 900, 1680, 235); d = ImageDraw.Draw(img)
        tam = _tam_que_entra(titulo.upper(), "Inter-Black.otf", ancho, 3, 120)
        y = _texto_bloque(d, titulo.upper(), resaltar.upper(), 1170, "Inter-Black.otf", tam, ancho, BLANCO, AMARILLO)
        if bajada:
            d.text((W // 2, y + 30), bajada, font=_f("Inter-ExtraBold.otf", 44), fill=BLANCO, anchor="mt")
    elif diseno == 3:  # premium negro y dorado
        img = _degradado(img, 0, H, 120, abajo=True)
        img = Image.alpha_composite(img, Image.new("RGBA", img.size, (0, 0, 0, 60))); d = ImageDraw.Draw(img)
        tam = _tam_que_entra(titulo, "Inter-SemiBold.otf", ancho - 40, 3, 96)
        d.line((W // 2 - 120, 1150, W // 2 + 120, 1150), fill=DORADO, width=4)
        _texto_bloque(d, titulo, resaltar, 1185, "Inter-SemiBold.otf", tam, ancho - 40, BLANCO, DORADO)
    elif diseno == 4:  # caja amarilla inclinada (promo)
        f = _f("Inter-Black.otf", _tam_que_entra(titulo.upper(), "Inter-Black.otf", 780, 3, 112))
        lineas = _ajustar(titulo.upper(), f, 780)
        hh = int(len(lineas) * f.size * 1.1 + 70)
        caja = Image.new("RGBA", (900, hh), (0, 0, 0, 0)); dc = ImageDraw.Draw(caja)
        dc.rounded_rectangle((0, 0, 900, hh), radius=26, fill=AMARILLO)
        for i, l in enumerate(lineas):
            dc.text((450, 35 + i * f.size * 1.1), l, font=f, fill=NEGRO, anchor="mt")
        caja = caja.rotate(3, expand=True, resample=Image.BICUBIC)
        sombra = caja.copy(); sombra.putalpha(caja.split()[-1].point(lambda v: v * 0.45))
        sombra = Image.new("RGBA", caja.size, (0, 0, 0, 0)).convert("RGBA")
        img.alpha_composite(caja, ((W - caja.width) // 2, 1150))
    elif diseno == 5:  # dos niveles: frase chica + palabra gigante amarilla
        img = _degradado(img, 1000, 1680, 200); d = ImageDraw.Draw(img)
        resto = re.sub(rf"\b{re.escape(resaltar)}\b", "", titulo, flags=re.I).strip() if resaltar else titulo
        tam = _tam_que_entra(resto.upper(), "Inter-ExtraBold.otf", ancho, 2, 70)
        y = _texto_bloque(d, resto.upper(), "", 1150, "Inter-ExtraBold.otf", tam, ancho, BLANCO, BLANCO, trazo=3)
        if resaltar:
            tg = _tam_que_entra(resaltar.upper(), "Inter-Black.otf", ancho, 1, 190)
            d.text((W // 2, y + 10), resaltar.upper(), font=_f("Inter-Black.otf", tg), fill=AMARILLO,
                   anchor="mt", stroke_width=6, stroke_fill=NEGRO)
    elif diseno == 6:  # minimal editorial, alineado a la izquierda con etiqueta
        img = _degradado(img, 700, 1680, 190); d = ImageDraw.Draw(img)
        d.rounded_rectangle((80, 1060, 80 + _f("Inter-Black.otf", 36).getlength("DECO STORE") + 40, 1120),
                            radius=10, fill=AMARILLO)
        d.text((100, 1068), "DECO STORE", font=_f("Inter-Black.otf", 36), fill=NEGRO)
        tam = _tam_que_entra(titulo, "Inter-ExtraBold.otf", 820, 3, 92)
        _texto_bloque(d, titulo, resaltar, 1150, "Inter-ExtraBold.otf", tam, 820, BLANCO, AMARILLO,
                      centro=80, alinear="izquierda", trazo=2)
    return _logo(img).convert("RGB")


def titulos_por_defecto(pr: Proyecto) -> list[dict]:
    tr = leer_json(pr.p("transcripcion.json"))
    frases = [s["texto"] for s in tr["segmentos"] if not s.get("eliminada")]
    base = (frases[0] if frases else pr.meta.get("nombre", "Deco Store")).strip(" .,")
    palabras = base.split()
    corto = " ".join(palabras[:6])
    larga = max(palabras[:8], key=len) if palabras else ""
    return [{"titulo": corto, "resaltar": larga}] * 6


def generar(pr: Proyecto, titulos: list[dict] | None = None) -> Path:
    """titulos: lista de {"titulo", "resaltar", "bajada"} (los propone Claude a partir del guion)."""
    master = pr.p("versiones", pr.meta["master"])
    cands = candidatos(master)
    titulos = titulos or leer_json(pr.p("portadas", "titulos.json")) or titulos_por_defecto(pr)
    salida = pr.p("portadas")
    rutas = []
    for i in range(6):
        c = cands[i % len(cands)]
        t = titulos[i % len(titulos)]
        img = componer(_frame(master, c["t"]), i + 1, t["titulo"], t.get("resaltar", ""), t.get("bajada", ""))
        r = salida / f"portada_{i+1}.jpg"
        img.save(r, quality=92)
        rutas.append((r, c["t"], t["titulo"]))
    # lámina comparativa con la zona de grilla 3:4 marcada
    hoja = Image.new("RGB", (3 * 380 + 20, 2 * 720 + 20), "#111111")
    d = ImageDraw.Draw(hoja)
    f = _f("Inter-ExtraBold.otf", 20)
    for i, (r, t, tit) in enumerate(rutas):
        x, y = 20 + (i % 3) * 380, 20 + (i // 3) * 720
        im = Image.open(r).resize((360, 640))
        dd = ImageDraw.Draw(im)
        dd.rectangle((0, 80, 359, 560), outline=(0, 255, 255), width=1)  # recorte de grilla 3:4
        hoja.paste(im, (x, y))
        d.text((x, y + 648), f"{i+1}. fotograma {t:.1f}s", font=f, fill="#FFD400")
        d.text((x, y + 676), tit[:34], font=_f("Inter-SemiBold.otf", 18), fill="#DDDDDD")
    out = salida / "comparativa_portadas.jpg"
    hoja.save(out, quality=88)
    pr.registrar("Portadas generadas", f"fotogramas {[round(c['t'], 1) for c in cands]}")
    return out
