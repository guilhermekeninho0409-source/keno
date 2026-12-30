$Startup = [Environment]::GetFolderPath("Startup")
$ShortcutPath = Join-Path $Startup "KENO AUTOMATION.lnk"
if (Test-Path $ShortcutPath) { Remove-Item $ShortcutPath -Force }
Write-Host "Inicialização automática removida. Os dados pessoais do KENO foram preservados."
