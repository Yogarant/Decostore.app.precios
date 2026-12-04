# Fase 1 — Investigación del sistema mostrado en el video

## Qué es el video
Es un **anuncio de AvatarHype** ("La academia de anuncios con IA", avatarhype.ai). Lo comprobé
mirando los fotogramas: el logo *avatarhype* aparece al final, la marca de agua `avatarhype.ai` está
en todo el video y el cierre ofrece "3 sistemas para tu IA" con **pago único**, "+11.125 alumnos",
"7 días de garantía" y el botón "Quiero editar con IA". Duración: 3 min 25 s, 360×640 px.

## Lo que muestra (verificado en los fotogramas)
- Etapas numeradas en pantalla: **1 Cortes · 2 Subtítulos · 3 Portada · 4 Ideas · 5 Storyboard**.
- Cortes: "corta los silencios, une los clips y lo transcribe".
- Subtítulos: "6 estilos sobre tu video", "¿querés más? le pedís más", "lo adapta a tu marca: tu
  tipografía, tus colores".
- Portada: "te propone el texto y los diseños" (grilla de 6 alternativas sobre fotogramas reales).
- Ideas: "las ideas, momento a momento… tú decides / sí a todo".
- Storyboard: lámina con miniaturas de escenas, "o le pedís cambios".
- Montaje: motion graphics, "animaciones que enseñan lo que dices", transiciones, zooms en los
  remates, efectos de sonido.
- "Mi IA tiene conectado un sistema": logo de **Claude** + "Edición con IA — sistema AvatarHype".
- "Funciona dentro de la IA que ya usás": **Claude, Codex, Cursor**; **Mac y Windows**.
- "Guarda tu marca" (colores/tipografía) y "aprende de tus correcciones".

## Lo que NO se puede verificar
- La tecnología interna exacta. El video **no muestra** código, nombres de herramientas de render,
  ni de transcripción. No aparece Remotion, FFmpeg, Whisper ni MCP en pantalla.
- Su sitio no se pudo leer desde este entorno (bloqueado por la red); solo resultados de búsqueda.

## Inferencias (no comprobadas, pero muy probables)
- Que funcione "dentro de Claude, Codex y Cursor" en Mac y Windows indica que es un paquete de
  **instrucciones tipo Skill / agente** (archivos de texto con el "método" de edición) que el
  asistente ejecuta usando herramientas instaladas en la computadora. Claude Code, Codex y Cursor
  son justamente agentes que pueden ejecutar programas locales.
- Para cortar, subtitular y renderizar en la PC hace falta un **motor externo**: casi con seguridad
  FFmpeg y/o Remotion (render de gráficos con código), y un transcriptor tipo Whisper. Un modelo de
  lenguaje por sí solo no genera archivos de video.
- Es un **producto privado y pago** (curso + sistema), no un repositorio abierto.

## ¿Existen piezas abiertas que hagan algo parecido? (búsqueda, dic-2026)
- **Remotion Agent Skills** (oficiales de Remotion) para que Claude Code genere video con código.
  Licencia: gratis para personas y empresas de hasta 3 empleados; 4 o más requieren licencia paga.
- Repositorio **editar-con-ia** (GitHub, Hec-M12): skill para Claude Code/Codex que edita videos
  hablados, corta silencios, anima y "aprende tu estilo". Independiente de AvatarHype.
- Colecciones de skills de edición basadas en FFmpeg (vargHQ/skills y otras).
Decidí **no depender** de ninguna: construimos el sistema propio con componentes estándar, y
cualquiera de esas piezas se puede sumar más adelante si aporta.

## Qué hace Claude y qué hace el motor externo
| Tarea | Claude (razonamiento) | Motor local (programas) |
|---|---|---|
| Entender el mensaje comercial, elegir momentos, ideas, títulos, storyboard | ✅ | — |
| Transcribir con tiempos por palabra | — | faster-whisper |
| Detectar silencios, medir luz/sonido, rostros | — | FFmpeg + OpenCV |
| Cortar, colorear, limpiar voz, subtítulos, placas, render | Decide | FFmpeg + libass + Pillow |
| Control de calidad | Interpreta | FFmpeg + diccionario es_AR |
| Aprender de correcciones | ✅ (manual vivo) | archivos de memoria |

## Fuentes
- [AvatarHype — sitio](https://avatarhype.ai/en) · [MOGE: ficha de AvatarHype](https://moge.ai/product/avatarhype) · [Reseña en tryclout](https://www.tryclout.ai/blog/avatarhype-review)
- [Remotion: Agent Skills](https://www.remotion.dev/docs/ai/skills)
- [GitHub: Hec-M12/editar-con-ia](https://github.com/Hec-M12/editar-con-ia)
- [vargHQ/skills — editar video con Claude Code](https://github.com/vargHQ/skills/blob/main/how-to/edit-video-with-claude-code/README.md)
