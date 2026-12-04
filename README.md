# Deco Store AI Video Studio

Sistema propio de edición de video con IA para **Deco Store** (San Martín de los Andes).
Grabás con el celular, le pasás el video a Claude y el sistema hace el trabajo de edición; vos
elegís entre alternativas y aprobás.

## Cómo se usa (sin escribir código)
**Opción 1 — Interfaz:** doble clic en **"Deco Store Video Studio"** (acceso directo del escritorio, o
`Abrir Video Studio.bat`). Se abre en tu navegador: subís el video, elegís objetivo y estilo, revisás
la transcripción, elegís subtítulos y portada, ves el storyboard, pedís cambios escribiendo como a un
editor, renderizás y descargás un archivo por red social. Funciona solo en tu PC.

**Opción 2 — Chat con Claude Code:** abrís Claude Code en esta carpeta y escribís, por ejemplo:

> Editá `C:\Videos\promo-sommier.mp4`. Es una promo del sommier DS Collection 2 plazas,
> $ 1.250.000 en 6 cuotas sin interés. Estilo premium.

Claude sigue el método de Deco Store (skill `editar-video-deco`):

1. **Cortes** — analiza imagen y sonido, transcribe, quita silencios, muletillas y tomas repetidas.
2. **Transcripción** — te la muestra para corregir (marcas, modelos, precios). Aprende tus correcciones.
3. **Subtítulos** — 6 estilos sobre tu video (blanco + palabra amarilla es el habitual).
4. **Portada** — 6 alternativas con fotogramas reales y títulos distintos.
5. **Ideas + Storyboard** — dirección creativa, placas de precio/cuotas/CTA, B-roll, música.
6. **Render + control de calidad** — Reels, Stories, Feed y Estados de WhatsApp.

## Qué hay en cada carpeta
| Carpeta | Contenido |
|---|---|
| `studio/` | Motor (Python + FFmpeg): análisis, transcripción, cortes, subtítulos, portadas, gráficos, storyboard, render, QC, memoria |
| `.claude/skills/` | El "método" de edición que sigue Claude |
| `config/` | Marca, 5 estilos, plataformas y zonas seguras, glosario, reemplazos aprendidos |
| `memoria/` | Manual audiovisual vivo, elecciones y preferencias |
| `assets/` | Fuentes, logo oficial, biblioteca propia, música, efectos, diccionario es_AR |
| `proyectos/` | Un proyecto por video (no se sube a GitHub) |
| `docs/` | Investigación, arquitectura y costos, instalación en Windows, prueba piloto |

## Estado por fases
- [x] Fase 1 — Investigación y arquitectura (`docs/01`, `docs/02`)
- [x] Fase 2 — Componentes instalables (`instalar.ps1`, `docs/03`)
- [x] Fase 3 — Cortes, transcripción revisable, subtítulos (6 estilos), portadas (6)
- [x] Fase 4 — Ideas con Claude, storyboard, placas animadas (precio, descuento, cuotas, características, comparación, foto, CTA, título), cierre con logo animado, sfx, música con ducking, B-roll
- [x] Fase 5 — Skills, 5 estilos, manual editorial vivo y aprendizaje de correcciones (falta cargar tu logo oficial)
- [x] Fase 6 — Interfaz privada (navegador, local) con pedidos en lenguaje natural aplicados por Claude Code
- [~] Fase 7 — Registro de publicaciones, importación del CSV de Meta Business Suite, resultados comerciales e informe por estilo (sin API de Meta; se puede sumar después con permisos)

**Videos hablando a cámara:** ver `docs/05-guia-videos-hablando-a-camara.md` (cómo grabar y editar).
**Requisitos originales:** `docs/00-superprompt.md`.

## Comandos (para referencia; normalmente los ejecuta Claude)
```
python -m studio.app                       # interfaz en el navegador
python -m studio nuevo VIDEO [VIDEO2 ...] --objetivo "..." --estilo auto|marca_personal|premium|promocional|educativo|documental
python -m studio revisar PROYECTO
python -m studio subtitulos PROYECTO
python -m studio portadas PROYECTO --titulos PROYECTO/portadas/titulos.json
python -m studio storyboard PROYECTO
python -m studio render PROYECTO --formatos todos      # o reels,stories,feed,whatsapp
python -m studio publicado PROYECTO instagram --enlace URL
python -m studio resultado PROYECTO --consultas 4 --ventas 1
python -m studio metricas --csv export_meta.csv
python -m studio elegir PROYECTO subtitulos deco_clasico
python -m studio aprender "Nunca tapar la cara con placas" --categoria graficos
python -m studio.registrar_logo RUTA_LOGO.png
```
