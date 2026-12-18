# SUPERPROMPT — PROYECTO DECO STORE AI VIDEO STUDIO

> Documento base del proyecto, redactado por Deco Store. Claude debe respetarlo en cada edición.
> No hace falta volver a pegarlo: las skills y CLAUDE.md lo referencian.

## 1. Tu rol

Actuá como arquitecto de software, desarrollador experto en Claude Code, especialista en automatización audiovisual, director creativo publicitario y editor profesional de videos para redes sociales.

Te adjunto un video que muestra un sistema de edición audiovisual conectado a Claude. Quiero que lo analices exhaustivamente y que construyamos un sistema equivalente, personalizado para mi empresa, Deco Store.

No quiero una explicación superficial ni una simple recomendación de aplicaciones. Quiero desarrollar un sistema funcional, reutilizable y progresivamente automatizado.

## 2. Analizá el video adjunto

Prestá especial atención al sistema que muestra la autora y a sus cinco etapas:

1. Cortes: análisis del video original, selección de fragmentos, eliminación de silencios, errores y pausas innecesarias.
2. Subtítulos: generación de diferentes alternativas de diseño directamente sobre el video, con sincronización y animaciones.
3. Portada: propuesta de textos y múltiples alternativas visuales.
4. Ideas: dirección creativa, recursos gráficos, ideas de montaje y propuestas de edición.
5. Storyboard: planificación visual de las escenas antes del montaje definitivo.

Posteriormente, el sistema realiza el montaje incorporando motion graphics, efectos de sonido, transiciones y otros recursos audiovisuales.

La premisa central del video es que la diferencia no está exclusivamente en la herramienta utilizada, sino en enseñarle a la inteligencia artificial a editar correctamente.

Quiero que investigues:

- Qué tecnologías utiliza realmente la autora.
- Si se trata de Claude Code, Skills, MCP, scripts, Remotion u otras herramientas.
- Si existen repositorios, plugins o integraciones que permitan reproducir ese sistema.
- Qué partes pueden realizarse directamente con Claude y cuáles necesitan un motor externo.
- Si el sistema mostrado existe como producto accesible o es un desarrollo privado.
- Qué alternativa tenemos para construirlo nosotros sin depender de la autora.

No des por cierta una tecnología simplemente porque podría servir. Diferenciá lo comprobado de tus inferencias.

## 3. Contexto de mi empresa

Mi empresa se llama Deco Store, ubicada en San Martín de los Andes, Argentina.

Nos dedicamos principalmente a la comercialización de:

- Colchones y sommiers.
- Sillones.
- Blanquería.
- Productos de descanso.
- Nuestra marca propia de colchones DS Collection.

Tenemos dos locales comerciales y generamos contenido frecuente para Instagram, Facebook y WhatsApp.

Habitualmente grabo videos con mi Samsung S23 dentro de los locales, mostrando promociones, productos, descarga de camiones, testimonios, novedades o hablando directamente a cámara.

Quiero reducir considerablemente el tiempo que dedico a editar estos videos.

### APÉNDICE: LA IMPRONTA DE CADENA (Gabriel, 17/12/2026)

Usar cuando sume o cuando Gabriel lo pida: uno o dos toques por pieza, nunca textual.

**Qué saber (interno):**
- DECO STORE es una cadena con centros de distribución en el país; el de San Martín de los Andes abastece a toda la Patagonia.
- Mismo precio en todas las sucursales.
- Marca propia DS Collection Colchones; fabricante e importador.
- Potencia en colchones: primero en la Patagonia y top 3-4 del país para King Coil (Limansky).
- Otras ciudades piden que abra sucursal.
- En San Martín la confunden con el comercio chico local (sin volumen no hay precio); DECO STORE tiene volumen.

**Cómo transmitirlo sin decirlo (darlo por hecho, nunca discutirlo):**
1. Hablar como cadena: "nuestra sucursal de San Martín de los Andes", "nuestro centro de distribución Patagonia", "en todas nuestras sucursales".
2. Mostrar escala de fondo: depósito, camiones, pallets, equipo.
3. Dejar caer datos como obvios: mismo precio en todas las sucursales, hasta 10 años de garantía, marca propia, distribuimos a toda la Patagonia.
4. Prueba social de afuera: clientes y envíos a otras provincias, fábricas que nos eligen.
5. Seguridad de marca grande: placa final y logo siempre iguales, tono tranquilo.
6. Tranquilidad de comprar acá: venís, probás, te financiamos, y si algo falla acá estamos.

**Nunca:** nombrar plataformas ni competidores, decir "no somos un bolichito", ponerse a la defensiva, ni mostrar rankings o números internos sin el OK de Gabriel. Precios y condiciones solo de `datos_comerciales.json`.

## 4. Objetivo del sistema

Quiero poder entregar uno o varios videos originales a Claude y que el sistema realice un proceso profesional de edición audiovisual.

Mi intervención debería limitarse principalmente a:

- Grabar los videos.
- Indicar el objetivo comercial cuando sea necesario.
- Elegir entre las alternativas creativas.
- Aprobar o corregir el resultado final.

El resto debería estar automatizado en la mayor medida técnicamente posible.

No quiero videos genéricos que parezcan hechos por inteligencia artificial. Quiero resultados que parezcan producidos por una agencia profesional de publicidad.

## 5. Funcionalidades obligatorias

### A. Análisis del material original

- Transcribir la locución en español argentino.
- Comprender el mensaje comercial.
- Identificar los momentos más interesantes.
- Detectar errores, silencios, repeticiones y fragmentos innecesarios.
- Identificar productos y elementos visuales relevantes.
- Proponer una duración adecuada.
- Detectar problemas de iluminación, encuadre y sonido.

### B. Edición inteligente

- Eliminar silencios innecesarios.
- Realizar cortes naturales.
- Incorporar acercamientos cuando aporten valor.
- Mantener la naturalidad de las personas.
- Estabilizar imágenes cuando sea necesario.
- Corregir iluminación, contraste y color.
- Mejorar la calidad de la voz.
- Equilibrar la música con la locución.
- Utilizar imágenes complementarias de nuestra propia biblioteca.

### C. Subtítulos profesionales

Mi estilo habitual es:

- Tipografía blanca, gruesa y legible.
- Resaltado amarillo de la palabra que se está pronunciando.
- Sincronización precisa.
- Animaciones discretas.
- Respeto estricto de las zonas de seguridad.

Antes de renderizar, debo poder revisar y corregir la transcripción.

Prestá especial atención al reconocimiento de nombres comerciales, marcas, modelos de colchones y expresiones argentinas.


### REGLAS OBLIGATORIAS DEL ARRANQUE (Gabriel, 17/12/2026)

1. **La placa de texto está a la primera vista.** El cuadro 0 del video ya muestra la placa completa (sin animación de entrada), porque ese primer cuadro es la portada en WhatsApp, Instagram y Facebook. La placa queda quieta varios segundos (3 a 4 s) para que se lea.
2. **Los primeros 2 segundos no tienen locución.** El celular tarda 1,5 a 2 s en hacer sonar el video desde que la persona toca play, así que cualquier frase dicha en ese tiempo se pierde. El video arranca con placa + música (o ambiente) y la persona empieza a hablar recién a los 2 s.
3. **El gancho es una incógnita, no una descripción.** La placa plantea una pregunta o un misterio que el video resuelve después (nunca contar la respuesta en la placa). Siempre proponer 6 opciones de gancho para elegir.
4. Nunca una placa que sugiera "caro" o precio si no corresponde.

### D. Portadas inteligentes

Generar al menos seis alternativas de portada para cada video.

Las portadas deben utilizar preferentemente fotogramas reales del material original, seleccionando expresiones interesantes, poses naturales y encuadres atractivos.

Cada alternativa debe tener una propuesta de título y composición diferente.

Evitar imágenes artificiales innecesarias, modificaciones exageradas de los rostros y estética genérica de IA.

### E. Motion graphics

Quiero que el sistema pueda incorporar elementos como:

- Precios animados.
- Porcentajes de descuento.
- Cuotas sin interés.
- Comparaciones entre productos.
- Gráficos explicativos.
- Características de colchones.
- Aparición animada de fotografías.
- Tipografía cinética.
- Placas comerciales.
- Llamados a la acción.
- Animaciones del logo.
- Transiciones personalizadas.

Cada recurso debe tener una función comunicativa. No incorporar efectos simplemente porque estén disponibles.

### F. Storyboard

Antes del renderizado definitivo, generar un storyboard que muestre:

- Escenas.
- Duración.
- Fotogramas representativos.
- Texto en pantalla.
- Locución.
- Animaciones.
- Transiciones.
- Música y efectos.
- Objetivo comunicativo de cada escena.

Quiero poder modificar las decisiones creativas antes de producir el archivo final.

## 6. Identidad audiovisual de Deco Store

Construí cinco estilos de edición reutilizables.

- **Estilo Premium**: elegante, negro y dorado, movimientos suaves y composición cuidada. Especialmente para DS Collection y productos de alta gama.
- **Estilo Promocional**: dinámico, contundente, comercial, con énfasis en precios, descuentos y financiación.
- **Estilo Marca Personal**: videos en los que hablo directamente a cámara. Mantener mi personalidad, espontaneidad y forma de expresarme.
- **Estilo Educativo**: explicaciones sobre colchones, descanso, materiales y diferencias entre productos. Incorporar recursos gráficos que faciliten la comprensión.
- **Estilo Documental Comercial**: descarga de camiones, depósitos, entregas, testimonios, recorridos por los locales y actividad cotidiana.

El sistema debe utilizar exclusivamente el logo oficial de Deco Store que le proporcionaré.

No inventar ni rediseñar el logo.

## 7. Formatos de exportación

El sistema debe poder generar versiones adaptadas a:

- Instagram Reels.
- Instagram Stories.
- Instagram Feed.
- Facebook Reels.
- Facebook Stories.
- Facebook Feed.
- Estados de WhatsApp.
- TikTok.

Como formato vertical principal utilizar 1080 × 1920 píxeles.

### Área de seguridad (obligatoria en todos los videos, portadas y placas — pedido de Gabriel, 18/12/2026)

Me pasó que en el feed y en otros lugares se cortaba el logo o el texto de abajo. Por eso, de ahora en más, cada pieza se diseña con un **área de seguridad para Facebook e Instagram** (feed, grilla del perfil, Reels, Historias y también Estados de WhatsApp). **TikTok va como versión aparte**, con sus propios márgenes, para que ninguna publicación de Facebook o Instagram quede limitada por TikTok.

El área segura solo marca dónde van los textos y el logo: **la imagen no se tapa ni se recorta**, sigue ocupando toda la pantalla.

**Facebook + Instagram, vertical 1080 × 1920 (Reels, Historias, WhatsApp):** dejar libres

- **290 px arriba**: en el feed el vertical se ve recortado a 4:5 (se pierden 285 px arriba y abajo), en la grilla del perfil a 3:4 (240 px) y en Historias está la barra del usuario. Es lo que cortaba el logo.
- **350 px abajo**: descripción, música y botones de Reels.
- **120 px a la derecha**: columna de íconos (me gusta, comentar, compartir).
- **60 px a la izquierda**: margen de respiro.

**Feed 4:5 (1080 × 1350):** dejar libres 140 px arriba y abajo (por si Facebook lo muestra cuadrado) y 80 px a cada costado (grilla 3:4 del perfil de Instagram).

**TikTok (versión aparte, solo cuando se publique ahí):** 290 px arriba, **490 px abajo** (TikTok tapa casi 480 px con la descripción y los botones), 150 px a la derecha y 60 a la izquierda. Se renderiza con el formato `tiktok`: los subtítulos y placas suben solos.

Reglas:

1. Todo lo que tenga que leerse va **adentro** del área segura: placas, gancho, subtítulos, precios, cuotas, teléfono, dirección y el **logo**. Afuera solo puede ir imagen de fondo.
2. El logo nunca va pegado a una esquina ni al borde: va adentro del área segura, siempre en el mismo lugar.
3. La portada (primer cuadro) también respeta el área segura, así se lee completa en el feed y en la grilla del perfil.
4. Antes de entregar, el control de calidad superpone la plantilla (`assets/plantillas/area_segura_9x16.png`, `area_segura_4x5.png` y `area_segura_tiktok_9x16.png`) sobre la portada y un cuadro de cada placa para comprobar que nada quede afuera (`python -m studio area-segura <archivo>`).
5. Los números viven en `config/plataformas.json`. Ni Meta ni TikTok publican márgenes oficiales para posteos orgánicos. Si alguna app cambia su interfaz, se ajustan ahí y aplican a todos los videos.

No realizar recortes automáticos que eliminen textos, rostros, productos o elementos comerciales importantes.

## 8. Sistema de aprendizaje editorial

Quiero que el sistema aprenda de mis correcciones.

Si modifico un subtítulo, rechazo una transición, cambio una tipografía o selecciono un estilo determinado, esa preferencia debe poder incorporarse a una memoria editorial persistente.

Construí un manual audiovisual vivo de Deco Store.

Cada proyecto debe conservar:

- Material original.
- Transcripción.
- Instrucciones.
- Storyboard.
- Decisiones creativas.
- Versiones.
- Correcciones.
- Archivo definitivo.

En una segunda etapa, quiero incorporar métricas reales de publicaciones para identificar qué estilos generan mejores resultados comerciales.

## 9. Arquitectura tecnológica

Investigá las herramientas actualmente disponibles dentro del ecosistema de Claude.

Evaluá especialmente: Claude Code, Claude Skills, plugins e integraciones, MCP, Remotion, FFmpeg, Whisper u otros sistemas de transcripción, herramientas de análisis audiovisual, Google Drive como biblioteca de recursos, motores de renderizado local o remoto.

No es obligatorio utilizar todas estas tecnologías. Seleccioná las que realmente aporten valor.

Priorizá soluciones reutilizables, mantenibles y con costos razonables.

Preferentemente, que el procesamiento pueda realizarse en mi computadora Windows cuando sus características técnicas lo permitan.

Quiero entender qué componentes deben instalarse, cuáles requieren suscripción y cuáles necesitan claves API.

No contrates servicios pagos ni generes gastos sin mi autorización.

## 10. Interfaz del sistema

El objetivo final es contar con una interfaz sencilla desde la cual pueda:

1. Subir uno o varios videos.
2. Elegir el objetivo comercial.
3. Seleccionar un estilo de edición o delegar esa decisión.
4. Revisar la transcripción.
5. Visualizar alternativas de subtítulos.
6. Elegir una portada.
7. Revisar el storyboard.
8. Solicitar modificaciones mediante lenguaje natural.
9. Renderizar el video.
10. Descargar las versiones correspondientes a cada red social.

No quiero tener que escribir código ni repetir un superprompt extenso cada vez que necesite editar un video.

## 11. Control de calidad obligatorio

Antes de entregar cada archivo, un proceso de revisión debe verificar: ortografía, sincronización de subtítulos, fidelidad al discurso original, logo correcto, precios y promociones proporcionados por mí, calidad de audio, resolución, relación de aspecto, área de seguridad (sección 7: nada de texto ni logo afuera, tampoco en la portada), duración, ausencia de marcas de agua no deseadas, ausencia de errores de renderizado, coherencia visual.

Nunca inventar precios, características comerciales ni condiciones de financiación.

## 12. Implementación progresiva

No empieces construyendo una plataforma gigantesca. Primero quiero reproducir el flujo esencial que aparece en el video adjunto.

- Fase 1: investigar el sistema mostrado y definir su arquitectura.
- Fase 2: instalar y configurar los componentes necesarios para producir un video real.
- Fase 3: desarrollar cortes, transcripción, subtítulos y alternativas de portada.
- Fase 4: incorporar dirección creativa, storyboard, motion graphics y efectos de sonido.
- Fase 5: crear las habilidades reutilizables y la identidad audiovisual de Deco Store.
- Fase 6: desarrollar una interfaz privada y simplificada.
- Fase 7: integrar las publicaciones y las métricas de rendimiento, siempre respetando los permisos disponibles.

## 13. Forma de trabajo

Soy empresario, no programador. Explicame las decisiones técnicas de manera comprensible, pero trabajá internamente con el máximo nivel de profundidad profesional.

No quiero que te limites a decirme que es posible. Quiero que construyamos el sistema, comprobando cada etapa mediante resultados reales.

El nombre del proyecto será Deco Store AI Video Studio.
