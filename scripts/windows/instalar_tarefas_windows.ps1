param(
    [string]$BackupTime = "03:00"
)

$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$StartScript = Join-Path $PSScriptRoot "iniciar_club_girassol.ps1"

if (-not (Test-Path $Python)) {
    throw "Python do backend nao encontrado em $Python."
}
if (-not (Test-Path $StartScript)) {
    throw "Script de inicializacao nao encontrado."
}

$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 15)

$startAction = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$StartScript`""

$startTrigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME

Register-ScheduledTask `
    -TaskName "ClubGirassol-Iniciar" `
    -Action $startAction `
    -Trigger $startTrigger `
    -Settings $settings `
    -Description "Inicia o servidor local do Club Girassol no logon." `
    -Force | Out-Null

$backupAction = New-ScheduledTaskAction `
    -Execute $Python `
    -Argument "-m flask --app run.py backup-db --diario" `
    -WorkingDirectory $Backend

$backupTrigger = New-ScheduledTaskTrigger -Daily -At $BackupTime

Register-ScheduledTask `
    -TaskName "ClubGirassol-BackupDiario" `
    -Action $backupAction `
    -Trigger $backupTrigger `
    -Settings $settings `
    -Description "Backup diario do banco do Club Girassol." `
    -Force | Out-Null

Write-Host "Tarefas registradas/atualizadas:"
Write-Host " - ClubGirassol-Iniciar (ao iniciar sessao)"
Write-Host " - ClubGirassol-BackupDiario (diariamente as $BackupTime)"
