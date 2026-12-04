# Arquitectura, costos y limitaciones

## Arquitectura elegida (simple, local y sin suscripciones extra)

```
 Vos (Claude Code en tu PC Windows)
        │  "editá este video, es una promo de colchones en 6 cuotas"
        ▼
 Skills de Deco Store (.claude/skills)  ← el "método" de edición + manual editorial vivo (memoria/)
        │  ejecutan
        ▼
 Motor studio (Python, en tu PC)
   1 analizar ─ 2 transcribir ─ 3 cortes ─ master ─ 4 subtítulos ─ 5 portadas ─ 6 plan/storyboard ─ 7 render + QC
        │            │             │                    │                │                 │
      FFmpeg     faster-whisper  FFmpeg            libass (FFmpeg)    Pillow+OpenCV      FFmpeg
      OpenCV     (Whisper local)                                                   diccionario es_AR
        ▼
 proyectos/<fecha>_<nombre>/  → original, transcripción, decisiones, versiones, finales por red social
```

### Por qué estas piezas
- **Claude Code + Skills**: es lo que "sabe editar". Las skills son archivos de texto con el método
  de Deco Store; se mejoran con cada corrección. No hace falta repetir un superprompt.
- **FFmpeg**: estándar de la industria, gratis, corre en Windows. Hace cortes, color, audio,
  subtítulos animados (libass), placas animadas, música con *ducking* y exportación.
- **faster-whisper**: Whisper de OpenAI optimizado, **gratis y local** (no se sube tu audio a
  ningún servicio). Con glosario de marcas/modelos y reemplazos aprendidos.
- **OpenCV + Pillow**: medición de imagen, rostros (reencuadre y portadas), placas y portadas.
- **Remotion: no por ahora.** Es excelente para animaciones complejas, pero exige Node, Chrome y
  **licencia paga si la empresa tiene 4 o más empleados**. Las placas actuales se resuelven con
  FFmpeg. Se evaluará en la Fase 4 avanzada solo si aporta valor y con tu autorización.
- **MCP / Google Drive**: opcional (Fase 6). La biblioteca puede vivir en `assets/biblioteca/`
  sincronizada con Google Drive para escritorio — sin integración extra.

## Interfaz (Fase 6)
`studio/app.py` levanta una página local (http://localhost:8765, solo accesible desde tu PC) que
ejecuta el mismo motor. Los pedidos en lenguaje natural se envían a **Claude Code en modo no
interactivo** (`claude -p`) con permisos limitados: solo puede leer/editar archivos del proyecto y
ejecutar el motor `studio`. Usa tu suscripción de Claude; no hay costo extra ni claves API.

## Costos
| Componente | Costo | Notas |
|---|---|---|
| Claude Code | Incluido en **Claude Pro (US$ 20/mes)** o Max | Lo único recurrente. Si ya tenés Pro, costo adicional 0. |
| FFmpeg, Python, faster-whisper, OpenCV, Pillow, spylls | Gratis | Código abierto |
| Fuente Inter | Gratis | Licencia OFL, incluida |
| Diccionario es_AR (Hunspell) | Gratis | MPL/LGPL/GPL, incluido |
| Efectos de sonido incluidos | Gratis | Sintetizados por nosotros, sin derechos de terceros |
| Música | Lo que ya tengas con licencia | Recomendado: biblioteca con licencia comercial (no es obligatorio) |
| API de Anthropic / OpenAI | **No se usa** | Sin claves API ni gastos por uso |
| Remotion | No se usa | Requeriría licencia de empresa si sumás 4+ empleados |

**Costo inicial: 0. Recurrente: la suscripción de Claude que ya uses.** No contraté nada.

## Requisitos de la PC
- Windows 10/11 de 64 bits, 16 GB de RAM recomendados (8 GB funciona con el modelo `small`).
- Procesador de 4+ núcleos. GPU NVIDIA opcional (acelera la transcripción con modelos grandes).
- ~5 GB libres (programas + modelos) más espacio para videos.

Tiempos medidos en la nube de prueba (4 núcleos, sin GPU): transcribir 50 s de habla ≈ 30-40 s
con el modelo `small`; master de 15 s ≈ 10 s; render final con placas ≈ 10 s por formato.
Un video típico de 1 minuto debería quedar listo para revisión en 3-5 minutos.

## Limitaciones técnicas (honestas)
1. **Transcripción**: muy buena, pero marcas/modelos nuevos pueden salir mal hasta que se cargan en
   el glosario o se corrigen una vez (después los aprende). Por eso la revisión es obligatoria.
2. **Tomas repetidas**: se detectan cuando repetís el comienzo de una frase; arranques muy distintos
   pueden no detectarse (se ven en el storyboard y se quitan dejando la línea vacía).
3. **Estabilización**: suave (FFmpeg `deshake`). No reemplaza un gimbal en tomas caminando.
4. **Reducción de ruido**: mejora ruido constante (aire, heladera). No hace milagros con música
   fuerte del local o mucha reverberación: conviene grabar cerca o con micrófono corbatero.
5. **Rostros**: detector clásico (Haar). Con perfiles marcados o poca luz puede fallar; el sistema
   centra el encuadre igual y nunca recorta información sin avisar.
6. **Zonas seguras**: Meta no publica márgenes oficiales en píxeles; usamos valores conservadores
   (configurables en `config/plataformas.json`). Siempre mirar la vista previa antes de publicar.
7. **Formato 4:5 (Feed)** desde un vertical implica recortar arriba/abajo; se guía por el rostro y
   los subtítulos se recalculan para ese formato.
8. **Duración de Estados de WhatsApp**: configurada en 60 s; verificar el límite vigente en la app.
9. **Métricas (Fase 7)**: dependen de los permisos de la API de Meta (cuenta profesional + app).
