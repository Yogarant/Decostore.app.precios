"""Registra el logo OFICIAL de Deco Store y guarda su huella digital (SHA-256).

Uso: python -m studio.registrar_logo "C:/ruta/logo-decostore.png"
El control de calidad bloquea cualquier render si el archivo del logo cambia.
"""
import shutil
import sys
from pathlib import Path

from PIL import Image

from .qc import sha256
from .util import ASSETS, CONFIG, RAIZ, escribir_json, marca

if __name__ == "__main__":
    origen = Path(sys.argv[1])
    img = Image.open(origen)
    if img.mode != "RGBA":
        print("Aviso: el logo no tiene transparencia (ideal: PNG con fondo transparente).")
    destino = ASSETS / "logo" / origen.name
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen, destino)
    m = marca()
    m["logo"] = destino.relative_to(RAIZ).as_posix()
    m["logo_sha256"] = sha256(destino)
    escribir_json(CONFIG / "marca.json", m)
    print(f"Logo oficial registrado: {m['logo']} ({img.size[0]}x{img.size[1]})")
