# Deco Store AI Video Studio — instalador para Windows
# Uso (PowerShell, dentro de la carpeta del proyecto):
#   Set-ExecutionPolicy -Scope Process Bypass
#   .\instalar.ps1
$ErrorActionPreference = "Stop"
Write-Host "== Deco Store AI Video Studio: instalación ==" -ForegroundColor Yellow

function Tiene($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }

if (-not (Tiene "winget")) {
    Write-Host "Falta 'winget' (App Installer). Instalalo desde Microsoft Store y volvé a ejecutar." -ForegroundColor Red
    exit 1
}
if (-not (Tiene "python")) {
    Write-Host "Instalando Python 3.12..."
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
}
if (-not (Tiene "ffmpeg")) {
    Write-Host "Instalando FFmpeg..."
    winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
}
# refrescar PATH de esta sesión
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")

Write-Host "Creando entorno de Python (.venv)..."
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "Descargando modelo de transcripción (solo la primera vez, ~480 MB)..."
& .\.venv\Scripts\python.exe -c "from faster_whisper import WhisperModel; WhisperModel('small', device='auto', compute_type='int8'); print('Modelo listo')"

Write-Host "Verificando..."
ffmpeg -hide_banner -version | Select-Object -First 1
& .\.venv\Scripts\python.exe -m studio --help | Select-Object -First 3
# acceso directo en el escritorio
$escritorio = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell
$acceso = $ws.CreateShortcut("$escritorio\Deco Store Video Studio.lnk")
$acceso.TargetPath = (Resolve-Path ".\Abrir Video Studio.bat").Path
$acceso.WorkingDirectory = (Get-Location).Path
$acceso.Save()
Write-Host "Listo. Doble clic en 'Deco Store Video Studio' (escritorio) para abrir la interfaz," -ForegroundColor Green
Write-Host "o abrí Claude Code en esta carpeta con:  claude" -ForegroundColor Green
Write-Host "(Claude usará .venv\Scripts\python.exe para ejecutar el motor.)"
