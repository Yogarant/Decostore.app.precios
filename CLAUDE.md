# Deco Store AI Video Studio

Sistema de edición audiovisual para Deco Store (San Martín de los Andes). El usuario es el dueño de
la empresa, no programa: hablale en español rioplatense, explicá decisiones en lenguaje simple y
mostrá resultados (imágenes/videos) en lugar de código.

- Requisitos completos del dueño: `docs/00-superprompt.md` (no hace falta que lo repita).
- Interfaz sin código: `Abrir Video Studio.bat` → `python -m studio.app` (http://localhost:8765).
- Para editar videos usá la skill **editar-video-deco** (y **direccion-creativa-deco** para ideas,
  placas y storyboard).
- Motor: `python -m studio <comando>` (ver `studio/__main__.py`). FFmpeg + faster-whisper + OpenCV + Pillow.
- Configuración de marca: `config/` (marca, estilos, plataformas/zonas seguras, glosario, reemplazos).
- Memoria editorial: `memoria/` (manual vivo, elecciones, preferencias, correcciones). Leela antes de editar.
- Proyectos: `proyectos/<fecha>_<nombre>/` (no se versionan en git).

Reglas: nunca inventar precios/condiciones (solo `datos_comerciales.json`); solo el logo oficial
registrado; no gastar dinero ni contratar servicios sin autorización; respetar zonas seguras.

En Windows, si existe `.venv`, ejecutá el motor con `.venv\Scripts\python.exe -m studio ...`
(en lugar de `python -m studio`).
