# Prueba piloto con un video real de Deco Store

## Objetivo
Validar el flujo completo con UN video comercial real y medir: tiempo total, cantidad de
correcciones, calidad percibida (¿parece de agencia?) y precisión de la transcripción.

## Video sugerido
**Promoción hablada a cámara en el local, 30-60 s**, estilo *Promocional* (o *Premium* si es DS
Collection). Contenido: presentás un colchón/sommier, decís el precio y la financiación vigentes y
cerrás invitando a escribir por WhatsApp. Grabalo sin preocuparte por los errores: repetí las frases
que salgan mal.

## Qué necesito que me pases
1. El archivo original del S23 (sin editar).
2. El objetivo comercial en una línea.
3. Los datos comerciales EXACTOS a mostrar (producto, precio, cuotas, vigencia).
4. El logo oficial en PNG transparente.
5. (Opcional) 3-5 fotos/videos del producto para B-roll y una música con licencia.

## Pasos y qué vas a ver
| Paso | Qué hace el sistema | Tu intervención |
|---|---|---|
| 1 | Diagnóstico técnico + transcripción + cortes + master | — |
| 2 | Te muestra la transcripción con dudas marcadas | Corregir marcas/modelos/precios |
| 3 | 6 estilos de subtítulos sobre tu video | Elegir uno |
| 4 | 6 portadas con fotogramas reales | Elegir una |
| 5 | Ideas de montaje + storyboard | Aprobar o pedir cambios |
| 6 | Render Reels/Stories/Feed/WhatsApp + control de calidad | Aprobar o corregir |

## Criterios de éxito
- Tiempo de tu intervención < 10 minutos por video.
- 0 errores de precios/condiciones; 0 subtítulos fuera de zona segura.
- Transcripción: < 3 correcciones por minuto en el primer video, menos en los siguientes.
- Tu evaluación: ¿lo publicarías sin retocar en CapCut?

## Prueba técnica ya realizada (sin material de Deco Store)
Se probó el flujo completo con un fragmento del video de referencia, armando a propósito una
"grabación cruda" con un arranque fallido y pausas largas:
- Detectó y quitó la toma repetida y los silencios: 20,6 s → 15,5 s.
- La transcripción reconoció "mi IA" gracias al glosario; "CapCut" salió como "coca": al corregirlo
  una vez quedó aprendido en `config/reemplazos.json`.
- Generó las 6 alternativas de subtítulos, 6 portadas, el storyboard, placas de precio/cuotas/CTA,
  y exportó Reels (1080×1920) y Feed (1080×1350).
- El control de calidad bloqueó una placa con un dato no cargado ("2 plazas") hasta que se cargó en
  `datos_comerciales.json`; con datos cargados: audio −13,6 LUFS, sin errores, todo en zona segura.
- Único aviso: falta cargar el logo oficial.
