# Instala el robot en tu ordenador Windows y lo programa cada 3 horas.
# Requisitos: Python 3.11 o superior (https://www.python.org, marca "Add python.exe to PATH").
# Uso: abre PowerShell en la carpeta del proyecto y ejecuta:
#   powershell -ExecutionPolicy Bypass -File deploy\instalar_windows.ps1
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

# 1. Entorno de Python con las dependencias y el navegador para Retabet
if (-not (Test-Path ".venv")) { python -m venv .venv }
& .venv\Scripts\python.exe -m pip install -r requirements.txt
& .venv\Scripts\python.exe -m playwright install chromium

# 2. Fichero de configuracion con tus claves (no se sube a GitHub)
if (-not (Test-Path ".env")) {
@"
ODDS_API_KEY=pon_aqui_tu_clave
TELEGRAM_BOT_TOKEN=pon_aqui_tu_token
TELEGRAM_CHAT_ID=pon_aqui_tu_chat_id
MIN_EV=0.03
"@ | Set-Content -Encoding UTF8 ".env"
    Write-Host ">> Rellena tus claves en el fichero .env (se abre ahora en el Bloc de notas)."
    notepad .env
}

# 3. Tarea programada: una pasada cada 3 horas mientras el ordenador este encendido
$Python = Join-Path $Root ".venv\Scripts\pythonw.exe"
$Action = New-ScheduledTaskAction -Execute $Python -Argument "-m gambler.main" -WorkingDirectory $Root
$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Hours 3)
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries
Register-ScheduledTask -TaskName "GAMBLER roboadvisor" -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null

Write-Host ">> Listo. La tarea 'GAMBLER roboadvisor' se ejecuta cada 3 horas."
Write-Host ">> Prueba manual:  .venv\Scripts\python.exe -m gambler.main"
Write-Host ">> Para quitarla:  Unregister-ScheduledTask -TaskName 'GAMBLER roboadvisor'"
