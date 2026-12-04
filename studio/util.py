"""Utilidades comunes: rutas, configuración, ffmpeg/ffprobe y proyectos."""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"
ASSETS = RAIZ / "assets"
FUENTES = ASSETS / "fuentes"
MEMORIA = RAIZ / "memoria"
PROYECTOS = RAIZ / "proyectos"

W, H = 1080, 1920  # formato vertical principal


# ---------------------------------------------------------------- config
def leer_json(path: Path, defecto=None):
    path = Path(path)
    if not path.exists():
        return defecto
    return json.loads(path.read_text(encoding="utf-8"))


def escribir_json(path: Path, data) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def marca() -> dict:
    return leer_json(CONFIG / "marca.json", {})


def plataformas() -> dict:
    return leer_json(CONFIG / "plataformas.json", {})


def estilo(nombre: str) -> dict:
    p = CONFIG / "estilos" / f"{nombre}.json"
    if not p.exists():
        disponibles = [x.stem for x in (CONFIG / "estilos").glob("*.json")]
        raise SystemExit(f"Estilo '{nombre}' no existe. Disponibles: {', '.join(disponibles)}")
    return json.loads(p.read_text(encoding="utf-8"))


def fuente(nombre_archivo: str) -> str:
    """Ruta absoluta a una fuente incluida en assets/fuentes."""
    p = FUENTES / nombre_archivo
    if not p.exists():
        raise SystemExit(f"Fuente no encontrada: {p}")
    return str(p)


# ---------------------------------------------------------------- ffmpeg
def ffmpeg_bin() -> str:
    b = shutil.which("ffmpeg")
    if not b:
        raise SystemExit("FFmpeg no está instalado o no está en el PATH. Ver docs/04-instalacion-windows.md")
    return b


def run(cmd: list[str], cwd: Path | None = None, quiet: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-25:])
        raise RuntimeError(f"Falló el comando:\n{' '.join(cmd)}\n---\n{tail}")
    if not quiet:
        print(r.stdout)
    return r


def probe(path: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    info = {"duracion": float(d["format"].get("duration", 0)), "tiene_audio": a is not None}
    if v:
        w, h = int(v["width"]), int(v["height"])
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
        if "tags" in v and "rotate" in v["tags"]:
            rot = int(v["tags"]["rotate"])
        if abs(rot) in (90, 270):
            w, h = h, w
        num, den = (v.get("avg_frame_rate") or "30/1").split("/")
        fps = float(num) / float(den) if float(den) else 30.0
        info.update({"ancho": w, "alto": h, "fps": round(fps, 3), "codec": v.get("codec_name"),
                     "rotacion": rot, "hdr": v.get("color_transfer") in ("smpte2084", "arib-std-b67")})
    if a:
        info.update({"audio_hz": int(a.get("sample_rate", 0)), "audio_canales": a.get("channels")})
    return info


def extraer_audio_np(path: Path, sr: int = 16000):
    """Decodifica el audio a numpy float32 mono (evita dependencias frágiles de PyAV)."""
    import numpy as np
    r = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
                        "-f", "s16le", "-"], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace")[-2000:])
    return np.frombuffer(r.stdout, dtype=np.int16).astype("float32") / 32768.0


def extraer_frame(video: Path, t: float, salida: Path, ancho: int | None = None) -> Path:
    salida.parent.mkdir(parents=True, exist_ok=True)
    vf = ["-vf", f"scale={ancho}:-2"] if ancho else []
    run([ffmpeg_bin(), "-y", "-v", "error", "-ss", f"{max(t, 0):.3f}", "-i", str(video),
         "-frames:v", "1", *vf, "-q:v", "2", str(salida)])
    return salida


# ---------------------------------------------------------------- texto
def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:40] or "video"


def normalizar(palabra: str) -> str:
    t = unicodedata.normalize("NFKD", palabra.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9%$]", "", t)


def ahora() -> str:
    return _dt.datetime.now().isoformat(timespec="seconds")


def tc(seg: float) -> str:
    m, s = divmod(max(seg, 0), 60)
    return f"{int(m):02d}:{s:05.2f}"


# ---------------------------------------------------------------- proyectos
class Proyecto:
    """Carpeta de un proyecto: conserva originales, transcripción, decisiones, versiones y finales."""

    def __init__(self, carpeta: Path):
        self.dir = Path(carpeta).resolve()
        if not (self.dir / "proyecto.json").exists():
            raise SystemExit(f"No es un proyecto válido: {self.dir}")

    # rutas estándar
    def p(self, *partes) -> Path:
        return self.dir.joinpath(*partes)

    @property
    def meta(self) -> dict:
        return leer_json(self.p("proyecto.json"))

    def guardar_meta(self, meta: dict):
        escribir_json(self.p("proyecto.json"), meta)

    def actualizar(self, **kw):
        m = self.meta
        m.update(kw)
        m["actualizado"] = ahora()
        self.guardar_meta(m)

    def registrar(self, evento: str, detalle: str = ""):
        """Bitácora de decisiones creativas y correcciones del proyecto."""
        with open(self.p("decisiones.md"), "a", encoding="utf-8") as f:
            f.write(f"- **{ahora()}** — {evento}{(': ' + detalle) if detalle else ''}\n")

    @property
    def original(self) -> Path:
        return self.p("original", self.meta["original"])

    @staticmethod
    def crear(video, objetivo: str = "", estilo: str = "auto", nombre: str | None = None) -> "Proyecto":
        """Crea el proyecto. `video` puede ser una ruta o una lista de rutas (se unen en orden)."""
        videos = [Path(v).resolve() for v in (video if isinstance(video, (list, tuple)) else [video])]
        for v in videos:
            if not v.exists():
                raise SystemExit(f"No existe el video: {v}")
        fecha = _dt.date.today().isoformat()
        base = PROYECTOS / f"{fecha}_{slug(nombre or videos[0].stem)}"
        carpeta, i = base, 2
        while carpeta.exists():
            carpeta = Path(f"{base}-{i}")
            i += 1
        for sub in ["original", "analisis", "subtitulos", "portadas", "storyboard", "versiones", "final", "qc"]:
            (carpeta / sub).mkdir(parents=True, exist_ok=True)
        copias = []
        for v in videos:
            destino = carpeta / "original" / v.name
            shutil.copy2(v, destino)
            copias.append(destino)
        principal = copias[0].name
        if len(copias) > 1:
            principal = unir_videos(copias, carpeta / "original" / "combinado.mp4").name
        escribir_json(carpeta / "proyecto.json", {
            "nombre": nombre or videos[0].stem, "creado": ahora(), "actualizado": ahora(),
            "original": principal, "originales": [c.name for c in copias], "objetivo": objetivo,
            "estilo": estilo, "estado": "creado", "version": 0,
        })
        # datos comerciales SOLO los que provee Deco Store (precios, cuotas, promos)
        escribir_json(carpeta / "datos_comerciales.json", {
            "_nota": "Completar SOLO con datos confirmados por Deco Store. El sistema nunca inventa precios.",
            "productos": [], "promociones": [], "financiacion": []})
        (carpeta / "decisiones.md").write_text(
            f"# Bitácora del proyecto {nombre or videos[0].stem}\n\n", encoding="utf-8")
        (carpeta / "instrucciones.md").write_text(
            f"# Instrucciones del proyecto\n\n- Objetivo comercial: {objetivo or '(sin indicar)'}\n"
            f"- Estilo pedido: {estilo}\n- Videos: {', '.join(c.name for c in copias)}\n", encoding="utf-8")
        pr = Proyecto(carpeta)
        pr.registrar("Proyecto creado", f"objetivo='{objetivo}', estilo='{estilo}', videos={len(copias)}")
        return pr


def unir_videos(videos: list[Path], salida: Path) -> Path:
    """Une varios clips en orden (misma orientación que el primero, sin recortar contenido)."""
    info = probe(videos[0])
    w, h = info.get("ancho", 1080), info.get("alto", 1920)
    args, filtros = [], []
    for i, v in enumerate(videos):
        args += ["-i", str(v)]
        tiene_audio = probe(v).get("tiene_audio")
        filtros.append(f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,"
                       f"setsar=1,fps=30,format=yuv420p[v{i}]")
        if tiene_audio:
            filtros.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        else:
            d = probe(v)["duracion"]
            filtros.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{d:.3f}[a{i}]")
    filtros.append("".join(f"[v{i}][a{i}]" for i in range(len(videos))) + f"concat=n={len(videos)}:v=1:a=1[v][a]")
    run([ffmpeg_bin(), "-y", "-v", "error", *args, "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "256k", str(salida)])
    return salida
