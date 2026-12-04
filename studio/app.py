"""Fase 6 — Interfaz privada de Deco Store AI Video Studio.

Se abre en el navegador de tu PC (http://localhost:8765) y solo es accesible desde tu computadora.
Permite: subir videos, elegir objetivo y estilo, revisar la transcripción, ver alternativas de
subtítulos, elegir portada, revisar el storyboard, pedir cambios en lenguaje natural (los aplica
Claude Code), renderizar y descargar cada versión por red social.

Uso:  python -m studio.app        (en Windows: .venv\\Scripts\\python.exe -m studio.app)
"""
from __future__ import annotations

import json
import mimetypes
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .util import CONFIG, MEMORIA, PROYECTOS, RAIZ, Proyecto, ahora, escribir_json, leer_json

PUERTO = int(os.environ.get("DECO_PUERTO", "8765"))
HTML = Path(__file__).with_name("app.html")
SUBIDAS = PROYECTOS / "_subidas"
PY = [sys.executable, "-m", "studio"]

# ---------------------------------------------------------------- cola de trabajos (uno a la vez)
_cola: "queue.Queue[dict]" = queue.Queue()
_estado = {"actual": None, "ultimo": None, "pendientes": 0}
_lock = threading.Lock()


def _trabajador():
    while True:
        t = _cola.get()
        with _lock:
            _estado["actual"] = {**t, "inicio": ahora()}
            _estado["pendientes"] = _cola.qsize()
        log = Path(t["log"])
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"\n=== {ahora()} · {t['titulo']} ===\n")
            f.flush()
            env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
            p = subprocess.run(t["cmd"], cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT, env=env)
            f.write(f"=== fin (código {p.returncode}) ===\n")
        with _lock:
            _estado["ultimo"] = {**t, "fin": ahora(), "ok": p.returncode == 0}
            _estado["actual"] = None
            _estado["pendientes"] = _cola.qsize()


def encolar(titulo: str, cmd: list[str], proyecto: str | None = None):
    log = (PROYECTOS / proyecto / "trabajo.log") if proyecto else (PROYECTOS / "_trabajo.log")
    _cola.put({"titulo": titulo, "cmd": cmd, "proyecto": proyecto, "log": str(log)})
    with _lock:
        _estado["pendientes"] = _cola.qsize()


# ---------------------------------------------------------------- helpers
def proyectos() -> list[dict]:
    out = []
    for p in sorted(PROYECTOS.glob("*/proyecto.json"), reverse=True):
        if p.parent.name.startswith("_"):
            continue
        m = leer_json(p)
        out.append({"id": p.parent.name, "nombre": m.get("nombre"), "estado": m.get("estado"),
                    "estilo": m.get("estilo"), "actualizado": m.get("actualizado")})
    return out


def _seguro(base: Path, rel: str) -> Path:
    destino = (base / rel).resolve()
    if base.resolve() not in destino.parents and destino != base.resolve():
        raise PermissionError(rel)
    return destino


def detalle(pid: str) -> dict:
    pr = Proyecto(_seguro(PROYECTOS, pid))
    d = {"id": pid, "meta": pr.meta}
    rev = pr.p("transcripcion_revisar.txt")
    d["transcripcion"] = rev.read_text(encoding="utf-8") if rev.exists() else None
    d["tecnico"] = (leer_json(pr.p("analisis", "tecnico.json"), {}) or {}).get("diagnostico")
    c = leer_json(pr.p("cortes.json"))
    if c:
        d["cortes"] = {"original": c["duracion_original"], "final": c["duracion_final"],
                       "eliminados": [e for e in c["eliminados"] if e["motivo"] != "silencio"]}
    alt = pr.p("subtitulos", "alternativas")
    d["subtitulos"] = sorted(x.stem for x in alt.glob("*.mp4")) if alt.exists() else []
    d["portadas"] = sorted(x.name for x in pr.p("portadas").glob("portada_*.jpg"))
    d["titulos"] = leer_json(pr.p("portadas", "titulos.json"))
    d["storyboard"] = pr.p("storyboard", "storyboard.html").exists()
    d["master"] = pr.meta.get("master")
    d["datos_comerciales"] = leer_json(pr.p("datos_comerciales.json"))
    d["qc"] = {f.stem.replace("informe_", ""): f.read_text(encoding="utf-8") for f in pr.p("qc").glob("informe_*.md")}
    entregas = sorted(pr.p("final").glob("entrega_v*"), key=lambda x: int(re.sub(r"\D", "", x.name) or 0))
    d["entregas"] = [{"carpeta": e.name, "archivos": sorted(f.name for f in e.iterdir() if f.is_file())} for e in entregas]
    pedidos = pr.p("pedidos.md")
    d["pedidos"] = pedidos.read_text(encoding="utf-8") if pedidos.exists() else ""
    log = pr.p("trabajo.log")
    d["log"] = log.read_text(encoding="utf-8")[-4000:] if log.exists() else ""
    return d


def _claude() -> str | None:
    return shutil.which("claude")


def pedido_a_claude(pid: str, texto: str):
    """Pedido en lenguaje natural → Claude Code lo aplica siguiendo las skills de Deco Store."""
    pr = Proyecto(_seguro(PROYECTOS, pid))
    with open(pr.p("pedidos.md"), "a", encoding="utf-8") as f:
        f.write(f"\n## {ahora()}\n{texto}\n")
    pr.registrar("Pedido de cambios", texto)
    instruccion = (
        f"Proyecto: proyectos/{pid}. Pedido del dueño de Deco Store (aplicalo, sin preguntar salvo que falte un "
        f"dato comercial): «{texto}». Seguí la skill editar-video-deco (y direccion-creativa-deco si es creativo). "
        "Si es una corrección de estilo, registrala con 'aprender'. Nunca inventes precios ni condiciones: si el "
        "pedido requiere un dato que no está en datos_comerciales.json y no lo dijo, NO lo agregues y anotalo en "
        "pedidos.md. Al terminar regenerá el storyboard. No renderices el final salvo que lo pida. "
        "Respondé en una o dos líneas qué cambiaste.")
    cl = _claude()
    if not cl:
        return False
    py = ".venv\\Scripts\\python.exe" if (RAIZ / ".venv").exists() and os.name == "nt" else "python"
    permitidas = ",".join(["Read", "Edit", "Write", "Glob", "Grep", f"Bash({py} -m studio:*)", "Bash(python -m studio:*)",
                           "Bash(python3 -m studio:*)"])
    encolar(f"Claude aplica: {texto[:60]}", [cl, "-p", instruccion, "--allowedTools", permitidas,
                                              "--permission-mode", "acceptEdits"], pid)
    return True


# ---------------------------------------------------------------- servidor HTTP
class Manejador(BaseHTTPRequestHandler):
    server_version = "DecoStudio/1.0"

    def log_message(self, *a):  # silencioso
        pass

    def _json(self, data, codigo=200):
        cuerpo = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def _cuerpo(self) -> bytes:
        n = int(self.headers.get("Content-Length", 0))
        return self.rfile.read(n) if n else b""

    def _archivo(self, ruta: Path):
        if not ruta.is_file():
            return self._json({"error": "no existe"}, 404)
        tam = ruta.stat().st_size
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        rango = self.headers.get("Range")
        ini, fin = 0, tam - 1
        if rango and (m := re.match(r"bytes=(\d*)-(\d*)", rango)):
            if m.group(1):
                ini = int(m.group(1))
                fin = int(m.group(2)) if m.group(2) else tam - 1
            else:
                ini = tam - int(m.group(2))
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {ini}-{fin}/{tam}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fin - ini + 1))
        self.send_header("Cache-Control", "no-cache")
        if "descargar=1" in self.path:
            self.send_header("Content-Disposition", f'attachment; filename="{ruta.name}"')
        self.end_headers()
        with open(ruta, "rb") as f:
            f.seek(ini)
            restante = fin - ini + 1
            while restante > 0:
                bloque = f.read(min(1 << 20, restante))
                if not bloque:
                    break
                try:
                    self.wfile.write(bloque)
                except (BrokenPipeError, ConnectionResetError):
                    return
                restante -= len(bloque)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        partes = [urllib.parse.unquote(x) for x in u.path.strip("/").split("/") if x]
        try:
            if not partes:
                return self._archivo(HTML)
            if partes == ["api", "proyectos"]:
                return self._json(proyectos())
            if partes == ["api", "estado"]:
                with _lock:
                    return self._json({**_estado, "claude": bool(_claude())})
            if partes == ["api", "estilos"]:
                return self._json({x.stem: leer_json(x).get("nombre") for x in sorted((CONFIG / "estilos").glob("*.json"))})
            if partes == ["api", "memoria"]:
                man = MEMORIA / "manual_editorial.md"
                inf = MEMORIA / "informe_metricas.md"
                return self._json({"manual": man.read_text(encoding="utf-8") if man.exists() else "",
                                   "metricas": inf.read_text(encoding="utf-8") if inf.exists() else ""})
            if len(partes) == 3 and partes[:2] == ["api", "proyecto"]:
                return self._json(detalle(partes[2]))
            if partes[0] == "archivo" and len(partes) >= 3:
                base = _seguro(PROYECTOS, partes[1])
                return self._archivo(_seguro(base, "/".join(partes[2:])))
            return self._json({"error": "ruta desconocida"}, 404)
        except PermissionError:
            return self._json({"error": "acceso denegado"}, 403)
        except SystemExit as e:
            return self._json({"error": str(e)}, 400)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        partes = [urllib.parse.unquote(x) for x in u.path.strip("/").split("/") if x]
        try:
            if partes == ["api", "subir"]:
                nombre = Path(urllib.parse.unquote(self.headers.get("X-Nombre", "video.mp4"))).name
                nombre = re.sub(r"[^\w.\- ]", "_", nombre)
                SUBIDAS.mkdir(parents=True, exist_ok=True)
                destino = SUBIDAS / nombre
                n = int(self.headers.get("Content-Length", 0))
                with open(destino, "wb") as f:
                    while n > 0:
                        bloque = self.rfile.read(min(1 << 20, n))
                        if not bloque:
                            break
                        f.write(bloque)
                        n -= len(bloque)
                return self._json({"ruta": str(destino)})
            datos = json.loads(self._cuerpo() or b"{}")
            if partes == ["api", "nuevo"]:
                videos = [str(_seguro(SUBIDAS, Path(v).name)) for v in datos["videos"]]
                cmd = PY + ["nuevo", *videos, "--objetivo", datos.get("objetivo", ""),
                            "--estilo", datos.get("estilo") or "auto"]
                if datos.get("nombre"):
                    cmd += ["--nombre", datos["nombre"]]
                encolar(f"Nuevo proyecto: {datos.get('nombre') or Path(videos[0]).stem}", cmd)
                return self._json({"ok": True})
            if len(partes) == 4 and partes[:2] == ["api", "proyecto"]:
                pid, accion = partes[2], partes[3]
                pr = Proyecto(_seguro(PROYECTOS, pid))
                if accion == "transcripcion":
                    pr.p("transcripcion_revisar.txt").write_text(datos["texto"], encoding="utf-8")
                    encolar("Aplicar transcripción corregida", PY + ["revisar", pid], pid)
                elif accion == "subtitulos":
                    encolar("Alternativas de subtítulos", PY + ["subtitulos", pid], pid)
                elif accion == "portadas":
                    if datos.get("titulos"):
                        escribir_json(pr.p("portadas", "titulos.json"), datos["titulos"])
                    cmd = PY + ["portadas", pid]
                    if pr.p("portadas", "titulos.json").exists():
                        cmd += ["--titulos", str(pr.p("portadas", "titulos.json"))]
                    encolar("Portadas", cmd, pid)
                elif accion == "storyboard":
                    encolar("Storyboard", PY + ["storyboard", pid] + (["--regenerar"] if datos.get("regenerar") else []), pid)
                elif accion == "elegir":
                    from .memory import elegir
                    elegir(pr, datos["tipo"], str(datos["valor"]), datos.get("motivo", ""))
                elif accion == "datos":
                    escribir_json(pr.p("datos_comerciales.json"), datos["datos"])
                    pr.registrar("Datos comerciales actualizados por Deco Store")
                elif accion == "aprobar":
                    plan = leer_json(pr.p("plan.json"), {}) or {}
                    plan["aprobado"] = True
                    escribir_json(pr.p("plan.json"), plan)
                    pr.registrar("Storyboard aprobado")
                    encolar("Storyboard", PY + ["storyboard", pid], pid)
                elif accion == "pedido":
                    if not pedido_a_claude(pid, datos["texto"]):
                        return self._json({"ok": False, "mensaje": "Pedido guardado en pedidos.md. Claude Code no está "
                                           "instalado en esta PC: abrilo en la carpeta del proyecto y decile 'aplicá los pedidos pendientes'."})
                elif accion == "render":
                    encolar("Render final + control de calidad", PY + ["render", pid, "--formatos", datos.get("formatos", "todos")], pid)
                elif accion == "ideas":
                    if not pedido_a_claude(pid, "Proponé las ideas de montaje momento a momento (etapa Ideas) y volcá la "
                                                "mejor propuesta en plan.json para que yo la revise en el storyboard."):
                        return self._json({"ok": False, "mensaje": "Claude Code no está instalado en esta PC."})
                else:
                    return self._json({"error": "acción desconocida"}, 404)
                return self._json({"ok": True})
            return self._json({"error": "ruta desconocida"}, 404)
        except PermissionError:
            return self._json({"error": "acceso denegado"}, 403)
        except (SystemExit, KeyError, ValueError) as e:
            return self._json({"error": str(e)}, 400)


def main():
    threading.Thread(target=_trabajador, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", PUERTO), Manejador)
    url = f"http://localhost:{PUERTO}"
    print(f"Deco Store AI Video Studio → {url}  (Ctrl+C para cerrar)")
    if not os.environ.get("DECO_SIN_NAVEGADOR"):
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
