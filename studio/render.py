"""Motor de render (FFmpeg).

Paso A — master: aplica los cortes, reencuadre vertical sin perder contenido, zooms de corte
centrados en el rostro, corrección de exposición/contraste/color, estabilización opcional y
limpieza de voz.
Paso B — final por formato: subtítulos, placas animadas, B-roll de la biblioteca propia,
logo oficial, música con ducking (baja sola cuando habla la voz) y normalización a -14 LUFS.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import motion
from .analyze import rostro_en
from .subtitles import dimensiones, generar_ass, zona_logo, zona_segura
from .util import ASSETS, FUENTES, RAIZ, W, H, Proyecto, ffmpeg_bin, leer_json, marca, probe, run

FPS = 30
X264 = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart"]
AAC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]


def _tiene_filtro(nombre: str) -> bool:
    r = run([ffmpeg_bin(), "-hide_banner", "-filters"])
    return f" {nombre} " in r.stdout


def _rel(p: Path, base: Path) -> str:
    """Rutas relativas con '/' (evita el problema de 'C:' dentro de filtros de FFmpeg en Windows)."""
    return os.path.relpath(p, base).replace("\\", "/")


def _correccion_color(tec: dict, est: dict) -> str:
    img = tec.get("imagen", {})
    lum, con = img.get("luminancia", 0.47), img.get("contraste", 0.2)
    c = est.get("color", {})
    brillo = max(min((0.46 - lum) * 0.45, 0.10), -0.08)
    contraste = c.get("contraste", 1.04) + (0.06 if con < 0.16 else 0)
    gamma = 1.0 + max(min((0.46 - lum) * 0.6, 0.25), -0.15)
    sat = c.get("saturacion", 1.06)
    f = f"eq=brightness={brillo:.3f}:contrast={contraste:.3f}:saturation={sat:.3f}:gamma={gamma:.3f}"
    calidez = c.get("calidez", 0)
    if calidez:
        f += f",colorbalance=rm={calidez:.3f}:bm={-calidez:.3f}:rh={calidez/2:.3f}:bh={-calidez/2:.3f}"
    if c.get("vineta"):
        f += ",vignette=PI/5"
    return f


def render_master(pr: Proyecto, estabilizar: bool | None = None) -> Path:
    cortes = leer_json(pr.p("cortes.json"))
    tec = leer_json(pr.p("analisis", "tecnico.json"), {}) or {}
    est = pr.meta.get("estilo_config", {})
    info = tec.get("archivo") or probe(pr.original)
    sw, sh = info["ancho"], info["alto"]
    tramos = cortes["tramos"]
    n = len(tramos)
    rm = tec.get("imagen", {}).get("rostro_medio", {"cx": 0.5, "cy": 0.38})
    if estabilizar is None:
        estabilizar = tec.get("imagen", {}).get("movimiento_px", 0) > 3

    pre = [f"fps={FPS}"]
    if info.get("hdr") and _tiene_filtro("zscale"):
        pre.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
                   "zscale=t=bt709:m=bt709:r=tv")
    pre.append("format=yuv420p")
    if estabilizar:
        pre.append("deshake=rx=32:ry=32")
    vertical = abs(sw / sh - W / H) < 0.03
    if vertical:
        pre.append(f"scale={W}:{H}:flags=lanczos,setsar=1")
    graph = []
    if vertical:
        graph.append(f"[0:v]{','.join(pre)},split={n}" + "".join(f"[b{i}]" for i in range(n)))
    else:
        # sin recortes destructivos: video completo encima de un fondo desenfocado del mismo plano
        graph.append(f"[0:v]{','.join(pre)},split=2[fg][bg]")
        graph.append(f"[bg]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.12[bgb]")
        graph.append(f"[fg]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fgs]")
        graph.append(f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1,split={n}" + "".join(f"[b{i}]" for i in range(n)))
    color = _correccion_color(tec, est)
    for i, t in enumerate(tramos):
        z = t.get("zoom", 1.0)
        v = f"[b{i}]trim={t['s']}:{t['e']},setpts=PTS-STARTPTS"
        if z > 1.001:
            zw, zh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
            # seguir el rostro en este tramo (si la persona se movió), si no, posición media
            r = (rostro_en(pr.original, (t["s"] + t["e"]) / 2) if vertical else None) or rm
            cx = min(max(r["cx"] * zw - W / 2, 0), zw - W)
            cy = min(max(r["cy"] * zh - H * r["cy"], 0), zh - H)
            v += f",scale={zw}:{zh}:flags=lanczos,crop={W}:{H}:{cx:.0f}:{cy:.0f}"
        graph.append(v + f",setsar=1[v{i}]")
        d = t["e"] - t["s"]
        fade = min(0.012, d / 4)
        graph.append(f"[0:a]atrim={t['s']}:{t['e']},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={fade:.3f},afade=t=out:st={d - fade:.3f}:d={fade:.3f}[a{i}]")
    graph.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    graph.append(f"[vc]{color}[vout]")
    ruido = tec.get("audio", {}).get("ruido_db")
    voz = ["highpass=f=75", "lowpass=f=15000"]
    if ruido is not None and ruido > -55:
        voz.append("afftdn=nf=-28:tn=1")
    voz += ["equalizer=f=3000:t=q:w=1.2:g=2", "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2"]
    graph.append(f"[ac]{','.join(voz)}[aout]")

    vnum = pr.meta.get("version", 0) + 1
    salida = pr.p("versiones", f"master_v{vnum}.mp4")
    script = pr.p("versiones", f"master_v{vnum}.filtro.txt")
    script.write_text(";\n".join(graph), encoding="utf-8")
    run([ffmpeg_bin(), "-y", "-v", "error", "-i", str(pr.original), "-filter_complex_script", str(script),
         "-map", "[vout]", "-map", "[aout]", *X264, *AAC, str(salida)])
    pr.actualizar(version=vnum, master=salida.name, estado="master")
    pr.registrar(f"Master v{vnum}", f"{n} tramos, estabilizado={estabilizar}, color='{color}'")
    return salida


def _pos_placa(pos: str, w: int, h: int, formato: str, sub_y: int, tope: int | None = None) -> tuple[int, int]:
    fw, fh = dimensiones(formato)
    z = zona_segura(formato)
    cx = (z["izquierda"] + fw - z["derecha"]) / 2
    x = int(cx - w / 2)
    tope = tope if tope is not None else z["arriba"] + 30
    if pos == "arriba":
        y = tope
    elif pos == "abajo":
        y = sub_y - 130 - h
    else:
        y = int(fh * 0.40 - h / 2)
    return max(x, z["izquierda"]), max(int(y), tope)


def render_final(pr: Proyecto, formato: str = "reels", plan: dict | None = None, master: Path | None = None,
                 salida: Path | None = None, desde: float | None = None, hasta: float | None = None) -> Path:
    plan = plan or leer_json(pr.p("plan.json"), {}) or {}
    master = master or pr.p("versiones", pr.meta["master"])
    fw, fh = dimensiones(formato)
    tec = leer_json(pr.p("analisis", "tecnico.json"), {}) or {}
    rm = tec.get("imagen", {}).get("rostro_medio", {"cx": 0.5, "cy": 0.38})
    preset = plan.get("subtitulos", "deco_clasico")
    tema = plan.get("estilo", pr.meta.get("estilo", "promocional"))
    dur_master = probe(master)["duracion"]

    entradas = ["-i", _rel(master, pr.dir)]
    graph, sfx_labels = [], []
    # 1) adaptar al formato (sin quitar caras/textos: recorte guiado por el rostro)
    if (fw, fh) == (W, H):
        graph.append("[0:v]null[base]")
    else:
        y0 = int(min(max(rm["cy"] * H - fh * 0.40, 0), H - fh)) if fh < H else 0
        graph.append(f"[0:v]crop={fw}:{min(fh, H)}:0:{y0},scale={fw}:{fh},setsar=1[base]")
    actual, k = "base", 1

    # 2) B-roll de la biblioteca propia (tapa la imagen, mantiene la voz)
    for i, b in enumerate(plan.get("broll", [])):
        arch = (RAIZ / b["archivo"]) if not Path(b["archivo"]).is_absolute() else Path(b["archivo"])
        if not arch.exists():
            raise SystemExit(f"B-roll no encontrado: {arch}")
        d = b["hasta"] - b["desde"]
        es_img = arch.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
        entradas += (["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}"] if es_img else
                     ["-ss", str(b.get("inicio_clip", 0)), "-t", f"{d:.3f}"]) + ["-i", _rel(arch, pr.dir)]
        mov = (f",zoompan=z='min(zoom+0.0012,1.12)':d={int(d*FPS)}:s={fw}x{fh}:fps={FPS}" if es_img else "")
        graph.append(f"[{k}:v]scale={fw}:{fh}:force_original_aspect_ratio=increase,crop={fw}:{fh}{mov},"
                     f"fps={FPS},format=yuva420p,fade=t=in:st=0:d=0.15:alpha=1,fade=t=out:st={d-0.15:.3f}:d=0.15:alpha=1,"
                     f"setpts=PTS-STARTPTS+{b['desde']:.3f}/TB[br{i}]")
        graph.append(f"[{actual}][br{i}]overlay=0:0:eof_action=pass:enable='between(t,{b['desde']:.3f},{b['hasta']:.3f})'[vb{i}]")
        actual, k = f"vb{i}", k + 1

    # 3) subtítulos (generados para este formato y su zona segura)
    if plan.get("subtitulos") != "ninguno":
        ass = generar_ass(pr, preset, pr.p("subtitulos", f"{preset}_{formato}.ass"), formato=formato)
        graph.append(f"[{actual}]ass={_rel(ass, pr.dir)}:fontsdir={_rel(FUENTES, pr.dir)}[vs]")
        actual = "vs"
    sub_y = pr.meta.get("estilo_config", {}).get("subtitulo_y") or int(fh - zona_segura(formato)["abajo"] - 260)

    # 4) placas animadas (precios, cuotas, CTA…). Si hay logo arriba, las placas empiezan debajo.
    _m, _lg = marca(), plan.get("logo", {"mostrar": True})
    _lp = RAIZ / _m["logo"] if _m.get("logo") else None
    tope = zona_logo(formato)["arriba"] + 30  # placas/gancho: zona protegida (no se cortan en el feed)
    if _lg.get("mostrar", True) and _lp and _lp.is_file() and "arriba" in _lg.get("posicion", "arriba_izquierda"):
        from PIL import Image as _Img
        with _Img.open(_lp) as _im:
            _ancho = int(_lg.get("ancho", _m.get("logo_ancho", 220)))
            tope = zona_logo(formato)["arriba"] + 10 + int(_im.height * _ancho / _im.width) + 24
    for i, pl in enumerate(plan.get("placas", [])):
        motion.validar_datos(pr, pl)
        zs = zona_segura(formato)
        png, (pw, ph) = motion.render_placa(pl, tema, pr.p("graficos", f"placa_{i+1}_{pl['tipo']}.png"),
                                            ancho_max=fw - zs["izquierda"] - zs["derecha"])
        # nunca tapar subtítulos ni salir de la zona segura: si no entra, se achica
        alto_max = (sub_y - 120) - tope
        if ph > alto_max:
            from PIL import Image as _Img
            im = _Img.open(png)
            pw, ph = int(pw * alto_max / ph), int(alto_max)
            im.resize((pw, ph), _Img.LANCZOS).save(png)
        posicion = pl.get("posicion", "auto" if pl["tipo"] == "foto" else "centro")
        if posicion == "auto":  # lejos de la cara en ese momento
            r = rostro_en(master, (pl["desde"] + pl["hasta"]) / 2)
            posicion = "abajo" if (r and r["cy"] < 0.45) else "arriba"
        x, y = _pos_placa(posicion, pw, ph, formato, sub_y, tope)
        y = min(y, sub_y - 120 - ph)
        d = pl["hasta"] - pl["desde"]
        entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", _rel(png, pr.dir)]
        graph.append(f"[{k}:v]format=rgba,fade=t=in:st=0:d=0.18:alpha=1,fade=t=out:st={d-0.2:.3f}:d=0.2:alpha=1,"
                     f"setpts=PTS-STARTPTS+{pl['desde']:.3f}/TB[pl{i}]")
        # entrada deslizándose desde abajo con desaceleración (ease-out)
        ye = f"{y}+80*pow(max(0\\,1-(t-{pl['desde']:.3f})/0.28)\\,3)"
        graph.append(f"[{actual}][pl{i}]overlay=x={x}:y='{ye}':eof_action=pass:enable='between(t,{pl['desde']:.3f},{pl['hasta']:.3f})'[vp{i}]")
        actual, k = f"vp{i}", k + 1
        sfx = pl.get("sfx")
        if sfx:
            sp = ASSETS / "sfx" / f"{sfx}.wav"
            if sp.exists():
                entradas += ["-i", _rel(sp, pr.dir)]
                ms = int(pl["desde"] * 1000)
                graph.append(f"[{k}:a]adelay={ms}|{ms},volume=0.5[sx{i}]")
                sfx_labels.append(f"[sx{i}]")
                k += 1

    # 5) logo oficial (nunca se genera ni se modifica: se usa el archivo provisto)
    lg = plan.get("logo", {"mostrar": True})
    m = marca()
    logo_path = RAIZ / m.get("logo", "") if m.get("logo") else None
    if lg.get("mostrar", True) and logo_path and logo_path.is_file():
        z = zona_logo(formato)  # el logo siempre en la zona protegida
        ancho = int(lg.get("ancho", m.get("logo_ancho", 220)))
        entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur_master:.3f}", "-i", _rel(logo_path, pr.dir)]
        pos = lg.get("posicion", "arriba_izquierda")
        lx = z["izquierda"] if "izquierda" in pos else fw - z["derecha"] - ancho
        ly = z["arriba"] + 10 if "arriba" in pos else fh - z["abajo"] - 160
        graph.append(f"[{k}:v]scale={ancho}:-1,format=rgba,colorchannelmixer=aa={lg.get('opacidad', 0.92)}[lg]")
        graph.append(f"[{actual}][lg]overlay={lx}:{ly}:eof_action=pass[vl]")
        actual, k = "vl", k + 1
    # 5b) cierre con el logo oficial animado (aparece con fundido y leve acercamiento)
    cierre = plan.get("cierre_logo", {})
    if cierre.get("mostrar") and logo_path and logo_path.is_file():
        dc = float(cierre.get("duracion", 1.8))
        t0 = max(dur_master - dc, 0)
        ancho_c = int(cierre.get("ancho", 520))
        entradas += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dc:.3f}", "-i", _rel(logo_path, pr.dir)]
        graph.append(f"[{k}:v]format=rgba,scale={ancho_c}:-1,fade=t=in:st=0:d=0.35:alpha=1,"
                     f"setpts=PTS-STARTPTS+{t0:.3f}/TB[lc]")
        graph.append(f"[{actual}]drawbox=x=0:y=0:w=iw:h=ih:color=black@0.55:t=fill:enable='gte(t,{t0:.3f})'[vd]")
        graph.append(f"[vd][lc]overlay=x=(W-w)/2:y=(H-h)/2+40*pow(max(0\\,1-(t-{t0:.3f})/0.4)\\,2):"
                     f"eof_action=pass:enable='gte(t,{t0:.3f})'[vlc]")
        actual, k = "vlc", k + 1
    graph.append(f"[{actual}]format=yuv420p[vout]")

    # 6) audio: voz + música con ducking + efectos, normalizado para redes
    mus = plan.get("musica") or {}
    voz = "[0:a]"
    if mus.get("archivo"):
        mp = RAIZ / mus["archivo"]
        entradas += ["-stream_loop", "-1", "-i", _rel(mp, pr.dir)]
        graph.append("[0:a]asplit=2[voz][sc]")
        graph.append(f"[{k}:a]atrim=0:{dur_master:.3f},volume={mus.get('volumen', 0.16)},"
                     f"afade=t=in:d=0.8,afade=t=out:st={max(dur_master-1.5,0):.3f}:d=1.5[mu]")
        graph.append("[mu][sc]sidechaincompress=threshold=0.03:ratio=8:attack=25:release=450[duck]")
        graph.append("[voz][duck]" + "".join(sfx_labels) + f"amix=inputs={2+len(sfx_labels)}:normalize=0:duration=first[mix]")
        voz, k = "[mix]", k + 1
    elif sfx_labels:
        graph.append("[0:a]" + "".join(sfx_labels) + f"amix=inputs={1+len(sfx_labels)}:normalize=0:duration=first[mix]")
        voz = "[mix]"
    graph.append(f"{voz}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")

    nombre = pr.meta.get("nombre", "video")
    salida = salida or pr.p("final", f"{pr.dir.name}_{formato}_v{pr.meta.get('version', 1)}.mp4")
    salida.parent.mkdir(parents=True, exist_ok=True)
    script = pr.p("versiones", f"final_{formato}.filtro.txt")
    script.write_text(";\n".join(graph), encoding="utf-8")
    corte = (["-ss", str(desde)] if desde else []) + (["-to", str(hasta)] if hasta else [])
    run([ffmpeg_bin(), "-y", "-v", "error", *entradas, "-filter_complex_script", _rel(script, pr.dir),
         "-map", "[vout]", "-map", "[aout]", *corte, "-r", str(FPS), *X264, *AAC, "-t", f"{dur_master:.3f}",
         _rel(salida, pr.dir)], cwd=pr.dir)
    pr.registrar(f"Render final {formato}", f"{salida.name} (subtítulos={preset}, placas={len(plan.get('placas', []))})")
    del nombre
    return salida


def previsualizar_subtitulos(pr: Proyecto, segundos: float = 6.0, desde: float | None = None) -> Path:
    """Renderiza un fragmento con cada alternativa de subtítulos y arma una lámina comparativa."""
    from PIL import Image, ImageDraw, ImageFont
    from .subtitles import PRESETS
    from .util import extraer_frame, fuente
    master = pr.p("versiones", pr.meta["master"])
    dur = probe(master)["duracion"]
    if desde is None:
        desde = min(2.0, max(dur - segundos, 0))
    carpeta = pr.p("subtitulos", "alternativas")
    carpeta.mkdir(parents=True, exist_ok=True)
    cuadros = []
    for nombre, preset in PRESETS.items():
        ass = generar_ass(pr, nombre, carpeta / f"{nombre}.ass", desde=desde, hasta=desde + segundos)
        clip = carpeta / f"{nombre}.mp4"
        run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{desde:.3f}", "-t", f"{segundos:.3f}", "-i", _rel(master, pr.dir),
             "-vf", f"ass={_rel(ass, pr.dir)}:fontsdir={_rel(FUENTES, pr.dir)}", *X264, *AAC, _rel(clip, pr.dir)], cwd=pr.dir)
        cuadros.append((preset["titulo"], extraer_frame(clip, segundos * 0.55, carpeta / f"{nombre}.jpg", ancho=360)))
    hoja = Image.new("RGB", (3 * 380 + 20, 2 * 700 + 20), "#111111")
    d = ImageDraw.Draw(hoja)
    f = ImageFont.truetype(fuente("Inter-ExtraBold.otf"), 20)
    for i, (tit, jpg) in enumerate(cuadros):
        x, y = 20 + (i % 3) * 380, 20 + (i // 3) * 700
        hoja.paste(Image.open(jpg).resize((360, 640)), (x, y))
        d.text((x, y + 648), f"{i+1}. {tit}", font=f, fill="#FFD400")
    out = carpeta / "comparativa_subtitulos.jpg"
    hoja.save(out, quality=88)
    pr.registrar("Alternativas de subtítulos generadas", ", ".join(PRESETS))
    return out
