$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
Write-Host "Instalando KENO AUTOMATION..." -ForegroundColor Cyan
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python 3.11+ não encontrado. Instale em https://www.python.org/downloads/ e marque Add Python to PATH." }
if (-not (Test-Path ".venv")) { py -3 -m venv .venv }
& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".venv\Scripts\python.exe" -m playwright install chromium
$Startup = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $Startup "KENO AUTOMATION.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = Join-Path $Root "run.bat"
$Shortcut.WorkingDirectory = $Root
$Shortcut.Description = "Iniciar KENO AUTOMATION"
$Shortcut.Save()
Write-Host "Instalado. O KENO iniciará com o Windows no próximo login." -ForegroundColor Green
Write-Host "Execute run.bat para abrir agora."
