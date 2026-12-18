---
name: direccion-creativa-deco
description: Dirección creativa publicitaria para videos de Deco Store - propone ideas de montaje, placas animadas (precio, descuento, cuotas, características, comparación, CTA), B-roll de la biblioteca propia, música, efectos y objetivos por escena, escribiéndolos en plan.json. Usar en la etapa "Ideas" y "Storyboard" o cuando el usuario pide ideas, gráficos, motion graphics o cambios creativos.
---

# Dirección creativa — Deco Store

Pensá como director creativo de una agencia: cada recurso debe ayudar a vender o a entender.
Primero leé: transcripción (`transcripcion.json`), `cortes.json` (duración final), `plan.json`,
`datos_comerciales.json`, el estilo en `config/estilos/` y `memoria/manual_editorial.md`.

## 1. Ideas momento a momento (presentar ANTES de tocar plan.json)
Entregá una lista corta, con tiempos del video editado:
- **Gancho (0-2 s)**: qué texto o recurso detiene el scroll (beneficio, precio confirmado, pregunta).
- **Escenas**: qué se ve, qué refuerza la placa, qué B-roll de `assets/biblioteca/` aporta.
- **Cierre**: CTA claro (WhatsApp / visitar los locales).
Ofrecé 2-3 alternativas cuando el estilo lo permita. El usuario decide ("sí a todo" vale).

## 2. Traducir a plan.json
Tiempos en segundos del video EDITADO. Tipos de placa (ver `studio/motion.py`):
- `titulo` {texto, resaltado, tam?} — tipografía cinética para ideas clave.
- `precio` {producto, precio, antes?} · `descuento` {porcentaje, detalle?} · `cuotas` {cuotas, texto}
  → SOLO con datos de `datos_comerciales.json` (el render bloquea lo no confirmado).
- `caracteristicas` {titulo, items[]} · `comparacion` {a:{nombre,items}, b:{nombre,items}}
  → características solo si el usuario las dijo o están en datos_comerciales.
- `cta` {texto, sub?}
- `foto` {archivo (assets/biblioteca/…), epigrafe?, ancho?, giro?} — aparición animada de una foto propia;
  sin `posicion` se ubica sola lejos de la cara.
Cierre con logo oficial animado: `"cierre_logo": {"mostrar": true, "duracion": 1.8}` (solo si hay logo registrado).
Campos comunes: `desde`, `hasta`, `posicion` (arriba|centro|abajo), `funcion` (obligatorio), `sfx` (whoosh|pop).
B-roll: `{"archivo": "assets/biblioteca/...", "desde", "hasta", "funcion"}` (foto o video; la voz sigue).
Música: `{"archivo": "assets/musica/...", "volumen": 0.12-0.18}` (ducking automático). Usar solo
música con licencia de uso comercial que Deco Store tenga.
Completá en cada escena: `objetivo`, `transicion`, `animaciones`, `texto_pantalla`, `sonido`.

## 3. Criterios por estilo
- **Premium** (DS Collection): pocas placas, `premium_dorado`, sin sfx estridentes, ritmo pausado.
- **Promocional**: precio/beneficio en los primeros 3 s, cuotas visibles, CTA final, sfx corto.
- **Marca personal**: la persona manda; máximo 1-2 títulos + CTA; nada que tape la cara; sin música
  o muy baja (0.08-0.10); sfx solo si subraya un remate.
- **Educativo**: una idea por placa; `caracteristicas`/`comparacion` para explicar.
- **Documental**: B-roll real (camiones, depósito, entregas), música con ritmo, títulos cortos.

## 4. Evitar
Placas encima de la cara, más de una placa a la vez, textos de más de 7 palabras, efectos sin
función, estética genérica de IA, cualquier dato no confirmado.

Área de seguridad universal (Gabriel, 18/12/2026): toda placa, gancho, portada y el logo se diseñan
adentro del área segura de `config/plataformas.json` (vertical: 290 px libres arriba, 490 abajo, 150 a la
derecha, 60 a la izquierda; feed 4:5: 140 arriba/abajo, 80 a los costados), para que no se corten en
Facebook, Instagram ni TikTok. Ver superprompt, sección 7.

Después: `python -m studio storyboard <proyecto>` y mostrar el storyboard.
