# Guía: tus videos hablando a cámara (estilo Marca Personal)

Este es el proyecto listo para los próximos videos donde hablás vos. El estilo **Marca Personal**
está configurado para que el video siga sonando a vos, no a una IA.

## Qué hace el sistema con tu video
| Etapa | Qué hace | Qué conserva |
|---|---|---|
| Cortes | Quita los silencios reales, los "eh/mmm" y las frases que repetiste porque te trabaste (se queda con la última toma) | Risas, gestos y sonidos naturales de hasta 1,5 s; el voseo y tu forma de hablar |
| Acercamientos | Zoom suave (8 %) al empezar cada frase y más cerrado (16 %) en los remates (¡…! / ¿…?), siguiendo tu cara | Nunca recorta tu cara ni lo que mostrás |
| Imagen y voz | Corrige exposición, contraste y color; limpia la voz y la deja a volumen de redes (−14 LUFS) | El color natural del local |
| Subtítulos | Blanco grueso con la palabra que decís en amarillo, dentro de la zona segura | Exactamente lo que dijiste (después de tu revisión) |
| Gráficos | Pocos: título de gancho, CTA, y foto de producto si aporta | Tu cara siempre libre: las placas se ubican lejos de ella |
| Entrega | Reels, Historias y Feed de Instagram y Facebook, Estados de WhatsApp, y portada en 9:16 y 4:5 | — |

## Cómo grabar (2 minutos de preparación)
1. Samsung S23, **cámara trasera, vertical, 1080p o 4K a 30 fps**, HDR10+ apagado.
2. Celular apoyado o en trípode, a la altura de los ojos, a 1-1,5 m.
3. Luz de frente (que la ventana o las luces del local estén detrás del celular).
4. Si hay ruido, usá un micrófono corbatero; si no, hablá cerca y con el aire acondicionado apagado.
5. Mirá a la lente. **Si te equivocás, hacé una pausa y repetí la frase completa.** No hace falta cortar la grabación.
6. Dejá libre el borde de arriba y el lateral derecho de la imagen (ahí van los botones de Instagram).
7. Podés grabar en varias partes: subí todos los clips juntos y el sistema los une en orden.

## Cómo editar (dos caminos, mismo resultado)

### A. Con la interfaz (doble clic en "Deco Store Video Studio")
1. **Nuevo video**: elegí el o los archivos, escribí el objetivo en una línea y en Estilo elegí *Marca Personal*.
2. **Resumen**: mirá el diagnóstico de la grabación y el master ya cortado.
3. **1 · Transcripción**: corregí nombres, marcas y precios → *Guardar y aplicar*.
4. **2 · Subtítulos**: *Generar 6 alternativas* → *Elegir*.
5. **3 · Portada**: escribí o pedí títulos → *Generar 6 portadas* → *Elegir*.
6. **Precios y promos**: solo si nombrás precios o cuotas (si no los cargás, no aparecen).
7. **4 · Ideas y storyboard**: *Pedir ideas a Claude* → revisá → *Aprobar*.
8. **5 · Pedir cambios**: escribí como le hablarías a un editor ("sacá la parte donde me río", "menos zoom").
9. **6 · Render y descargas**: tildá las redes → *Renderizar* → descargá cada archivo.

### B. Hablándole a Claude Code
Abrí Claude Code en la carpeta del proyecto y escribí, por ejemplo:

> Editá mi video hablando a cámara: `C:\Videos\novedades.mp4`. Objetivo: contar que llegaron los
> sillones nuevos e invitar a visitar el local de San Martín. Estilo marca personal.

Claude sigue el mismo método y te muestra cada alternativa para que elijas.

## Pedidos útiles (copiá y pegá)
- "Mostrame qué cortaste y devolveme la parte donde me río."
- "Subtítulos más grandes y la palabra en caja amarilla."
- "Poné la foto del sillón cuando digo 'llegaron'." (la foto tiene que estar en `assets/biblioteca/`)
- "Hacé 6 títulos de portada más cortos y con gancho."
- "Cerrá con el logo animado y el texto 'Te esperamos en el local'."
- "Exportá también para Estados de WhatsApp."

## Después de publicar (para medir qué funciona)
- Interfaz o Claude: "registrá que publiqué este video en Instagram con este link: …".
- Una vez por mes, exportá el CSV de **Meta Business Suite → Estadísticas → Contenido → Exportar** y
  decile a Claude "importá las métricas de este archivo". Si querés, cargá también las consultas y
  ventas que generó cada video. El informe compara estilos, subtítulos y portadas.
