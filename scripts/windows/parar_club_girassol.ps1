param()

$ErrorActionPreference = "Stop"
$Url = "http://127.0.0.1:5050"
$listeners = Get-NetTCPConnection -LocalPort 5050 -State Listen -ErrorAction SilentlyContinue

if (-not $listeners) {
    Write-Host "Club Girassol nao esta rodando na porta 5050."
    exit 0
}

foreach ($listener in $listeners) {
    $processo = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
    $comando = [string]$processo.CommandLine

    if ($comando -match "wsgi\.py" -or $comando -match "ClubGirassol") {
        Write-Host "Encerrando Club Girassol (PID $($listener.OwningProcess))..."
        Stop-Process -Id $listener.OwningProcess -Force
    } else {
        throw "A porta 5050 pertence a outro processo (PID $($listener.OwningProcess)). Nada foi encerrado."
    }
}

Start-Sleep -Seconds 2
if (Get-NetTCPConnection -LocalPort 5050 -State Listen -ErrorAction SilentlyContinue) {
    throw "A porta 5050 ainda esta em uso apos o encerramento."
}

Write-Host "Club Girassol encerrado com seguranca."
