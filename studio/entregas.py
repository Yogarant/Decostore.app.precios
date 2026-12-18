"""Paquete de entrega: un archivo por red social, con nombres claros, portadas y la versión archivada.

final/entrega_vN/
  Instagram_Reels.mp4 · Facebook_Reels.mp4        (1080×1920, zona segura de Reels)
  Instagram_Stories.mp4 · Facebook_Stories.mp4    (1080×1920, zona segura de Historias)
  Instagram_Feed.mp4 · Facebook_Feed.mp4          (1080×1350)
  WhatsApp_Estado.mp4 (o _parte1, _parte2… si supera el límite)
  Portada_9x16.jpg · Portada_4x5.jpg
  LEEME.txt
"""
from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

from .util import Proyecto, escribir_json, ffmpeg_bin, leer_json, plataformas, probe, run

DESTINOS = {
    "reels": ["Instagram_Reels", "Facebook_Reels"],
    "stories": ["Instagram_Stories", "Facebook_Stories"],
    "feed": ["Instagram_Feed", "Facebook_Feed"],
    "whatsapp": ["WhatsApp_Estado"],
    "tiktok": ["TikTok"],  # versión aparte, con el área segura de TikTok
}


def _partir(video: Path, limite: float, base: Path) -> list[Path]:
    dur = probe(video)["duracion"]
    if dur <= limite + 0.5:
        destino = base.with_suffix(".mp4")
        shutil.copy2(video, destino)
        return [destino]
    partes, n, t = [], 1, 0.0
    while t < dur - 0.5:
        destino = base.parent / f"{base.name}_parte{n}.mp4"
        run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", str(video), "-t", f"{limite:.3f}",
             "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac",
             "-b:a", "192k", "-movflags", "+faststart", str(destino)])
        partes.append(destino)
        t += limite
        n += 1
    return partes


def portadas(pr: Proyecto, carpeta: Path) -> list[Path]:
    eleccion = str(pr.meta.get("elecciones", {}).get("portada", "1"))
    origen = pr.p("portadas", f"portada_{eleccion}.jpg")
    if not origen.exists():
        return []
    img = Image.open(origen)
    a = carpeta / "Portada_9x16.jpg"
    img.save(a, quality=94)
    # 4:5 para Feed: se conserva la franja central, donde las portadas ubican el título
    y0 = (img.height - 1350) // 2
    b = carpeta / "Portada_4x5.jpg"
    img.crop((0, y0, 1080, y0 + 1350)).save(b, quality=94)
    return [a, b]


def entregar(pr: Proyecto, renders: dict[str, Path]) -> Path:
    v = pr.meta.get("version", 1)
    carpeta = pr.p("final", f"entrega_v{v}")
    carpeta.mkdir(parents=True, exist_ok=True)
    formatos = plataformas().get("formatos", {})
    archivos = []
    for formato, video in renders.items():
        for nombre in DESTINOS.get(formato, [formato]):
            limite = formatos.get(formato, {}).get("duracion_max")
            if formato == "whatsapp" and limite:
                archivos += _partir(video, float(limite), carpeta / nombre)
            else:
                destino = carpeta / f"{nombre}.mp4"
                shutil.copy2(video, destino)
                archivos.append(destino)
    archivos += portadas(pr, carpeta)
    plan = leer_json(pr.p("plan.json"), {})
    escribir_json(pr.p("versiones", f"plan_v{v}.json"), plan)  # decisiones de esta versión
    lineas = [f"Deco Store — {pr.meta.get('nombre')} (versión {v})", "",
              "Cada archivo ya tiene el tamaño y las zonas seguras de su red:"]
    for a in archivos:
        lineas.append(f"  · {a.name}")
    lineas += ["", "Portada: en Instagram elegí 'Portada' → 'Agregar desde el carrete' y subí Portada_9x16.jpg.",
               "Control de calidad: ver la carpeta qc/ del proyecto."]
    (carpeta / "LEEME.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    pr.registrar(f"Entrega v{v}", f"{len(archivos)} archivos en {carpeta.name}")
    return carpeta
