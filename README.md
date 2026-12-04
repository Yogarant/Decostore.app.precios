# Deco Store AI Video Studio

Sistema propio de edición de video con IA para **Deco Store** (San Martín de los Andes).
Grabás con el celular, le pasás el video a Claude y el sistema hace el trabajo de edición; vos
elegís entre alternativas y aprobás.

## Cómo se usa (sin escribir código)
Abrís Claude Code en esta carpeta y escribís, por ejemplo:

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
- [~] Fase 4 — Dirección creativa, storyboard, placas animadas, sfx, música con ducking, B-roll (base lista; falta afinar con material real)
- [~] Fase 5 — Skills e identidad (5 estilos creados; falta logo oficial y ajustes con tus elecciones)
- [ ] Fase 6 — Interfaz privada simplificada
- [ ] Fase 7 — Publicación y métricas

## Comandos (para referencia; normalmente los ejecuta Claude)
```
python -m studio nuevo VIDEO --objetivo "..." --estilo auto
python -m studio revisar PROYECTO
python -m studio subtitulos PROYECTO
python -m studio portadas PROYECTO --titulos PROYECTO/portadas/titulos.json
python -m studio storyboard PROYECTO
python -m studio render PROYECTO --formatos reels,stories,feed,whatsapp
python -m studio elegir PROYECTO subtitulos deco_clasico
python -m studio aprender "Nunca tapar la cara con placas" --categoria graficos
python -m studio.registrar_logo RUTA_LOGO.png
```
