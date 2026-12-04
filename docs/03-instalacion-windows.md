# Instalación en tu PC con Windows (una sola vez, ~20 minutos)

## Opción rápida (recomendada)
1. Abrí **PowerShell** (botón Inicio → escribí "PowerShell").
2. Instalá Claude Code (instalador oficial):
   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```
   Iniciá sesión con tu cuenta de Claude (Pro o Max).
3. Descargá este proyecto (desde GitHub → *Code* → *Download ZIP*, o con Git) y descomprimilo en,
   por ejemplo, `C:\DecoStore\VideoStudio`.
4. En PowerShell, dentro de esa carpeta:
   ```powershell
   Set-ExecutionPolicy -Scope Process Bypass
   .\instalar.ps1
   ```
   El script instala (con `winget`, el instalador oficial de Windows) **Python 3.12** y **FFmpeg**,
   y después las librerías del motor. Al final hace una prueba.
5. Abrí Claude Code en esa carpeta (`claude`) y decile: *"Editá el video C:\Videos\promo.mp4,
   es una promo de colchones"*.

## Qué se instala y para qué
| Programa | Para qué | Costo |
|---|---|---|
| Claude Code | El editor inteligente (usa tu suscripción) | incluido en Claude Pro/Max |
| Python 3.12 | Ejecuta el motor `studio` | gratis |
| FFmpeg | Cortes, color, audio, subtítulos, render | gratis |
| faster-whisper (+ modelo `small`, ~480 MB la primera vez) | Transcripción local | gratis |
| OpenCV, Pillow, spylls | Imagen, portadas, ortografía | gratis |

No hace falta ninguna clave API.

## Primer uso: cargar la identidad de Deco Store
- **Logo oficial** (PNG con fondo transparente):
  `python -m studio.registrar_logo "C:\ruta\logo-decostore.png"` — guarda su huella; el control de
  calidad bloquea cualquier cambio del archivo.
- **Glosario**: completá `config/glosario.txt` con los modelos exactos de colchones, marcas que
  venden y nombres propios.
- **Biblioteca**: copiá fotos y videos de productos en `assets/biblioteca/` (o sincronizá esa
  carpeta con Google Drive para escritorio). Música con licencia en `assets/musica/`.

## Cómo grabar con el Samsung S23 para mejores resultados
- Cámara trasera, **1080p o 4K a 30 fps**, vertical. Desactivá **HDR10+** (el sistema lo convierte,
  pero el color sale más fiel sin él).
- Luz de frente (ventana o local iluminado detrás de la cámara, no detrás tuyo).
- Teléfono apoyado o con trípode; a 1-1,5 m. Si hay ruido en el local, micrófono corbatero.
- Si te equivocás, **repetí la frase completa**: el sistema se queda con la última toma.
- Dejá libre el borde de arriba y el lateral derecho (ahí van los botones de Instagram).
