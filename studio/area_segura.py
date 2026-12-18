"""Área de seguridad de Facebook + Instagram: margen mínimo para textos y zona protegida para logo y gancho (TikTok aparte) — pedido de Gabriel, 18/12/2026.

- `plantillas()` dibuja las plantillas transparentes de assets/plantillas/ (para superponer y chequear a ojo).
- `chequear(imagen_o_video, formato)` superpone la plantilla sobre una portada o un cuadro de video y
  guarda una imagen de control al lado (…_area_segura.jpg).
Los márgenes salen de config/plataformas.json (zona_segura de cada formato).
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .subtitles import dimensiones, zona_logo, zona_segura
from .util import RAIZ, ffmpeg_bin

PLANTILLAS = RAIZ / "assets" / "plantillas"
FUENTE = RAIZ / "assets" / "fuentes" / "Inter-ExtraBold.otf"
NOMBRES = {"reels": "area_segura_9x16.png", "feed": "area_segura_4x5.png", "tiktok": "area_segura_tiktok_9x16.png"}


def _fuente(tam: int):
    try:
        return ImageFont.truetype(str(FUENTE), tam)
    except OSError:
        return ImageFont.load_default()


def capa(formato: str = "reels") -> Image.Image:
    """Capa RGBA: rojo = lo que tapa la app (ningún texto); marco verde = textos y subtítulos;
    marco amarillo = logo y gancho/portada (no se cortan en el feed ni en la grilla del perfil)."""
    fw, fh = dimensiones(formato)
    z, zl = zona_segura(formato), zona_logo(formato)
    x0, y0, x1, y1 = z["izquierda"], z["arriba"], fw - z["derecha"], fh - z["abajo"]
    im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rojo = (230, 40, 40, 110)
    d.rectangle([0, 0, fw, y0], fill=rojo)
    d.rectangle([0, y1, fw, fh], fill=rojo)
    d.rectangle([0, y0, x0, y1], fill=rojo)
    d.rectangle([x1, y0, fw, y1], fill=rojo)
    d.rectangle([x0, y0, x1, y1], outline=(40, 220, 90, 255), width=6)
    d.rectangle([zl["izquierda"], zl["arriba"], fw - zl["derecha"], fh - zl["abajo"]], outline=(255, 210, 0, 255), width=5)
    f = _fuente(30 if fh > 1500 else 26)
    d.text((fw / 2, y0 / 2), "NINGÚN TEXTO", font=f, fill=(255, 255, 255, 235), anchor="mm")
    d.text((fw / 2, (y1 + fh) / 2), "NINGÚN TEXTO", font=f, fill=(255, 255, 255, 235), anchor="mm")
    d.text((fw / 2, y0 + 34), "TEXTOS Y SUBTÍTULOS (verde)", font=f, fill=(40, 220, 90, 255), anchor="mm")
    d.text((fw / 2, zl["arriba"] + 34), "LOGO Y GANCHO (amarillo)", font=f, fill=(255, 210, 0, 255), anchor="mm")
    return im


def plantillas() -> list[Path]:
    PLANTILLAS.mkdir(parents=True, exist_ok=True)
    salidas = []
    for formato, nombre in NOMBRES.items():
        p = PLANTILLAS / nombre
        capa(formato).save(p)
        salidas.append(p)
    return salidas


def chequear(archivo: Path, formato: str = "reels", segundo: float = 0.0, salida: Path | None = None) -> Path:
    """Superpone la plantilla sobre una imagen o un cuadro de video (por defecto el cuadro 0 = portada)."""
    archivo = Path(archivo)
    fw, fh = dimensiones(formato)
    if archivo.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        base = Image.open(archivo).convert("RGB")
    else:
        with tempfile.TemporaryDirectory() as t:
            cuadro = Path(t) / "cuadro.png"
            subprocess.run([ffmpeg_bin(), "-y", "-loglevel", "error", "-ss", f"{segundo:.3f}", "-i", str(archivo),
                            "-frames:v", "1", str(cuadro)], check=True)
            base = Image.open(cuadro).convert("RGB")
    base = base.resize((fw, fh), Image.LANCZOS).convert("RGBA")
    base.alpha_composite(capa(formato))
    salida = salida or archivo.with_name(f"{archivo.stem}_area_segura.jpg")
    base.convert("RGB").save(salida, quality=90)
    return salida
