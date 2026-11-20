param()

$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Backend = Join-Path $Root "backend"
$Python = Join-Path $Backend ".venv\Scripts\python.exe"
$Index = Join-Path $Root "frontend\dist\index.html"
$EnvFile = Join-Path $Backend ".env"
$Url = "http://127.0.0.1:5050"
$OutLog = Join-Path $Backend "instance\club_girassol_waitress.log"
$ErrLog = Join-Path $Backend "instance\club_girassol_waitress.err.log"

function Test-ClubHealth {
    try {
        $resposta = Invoke-WebRequest -Uri "$Url/api/health" -UseBasicParsing -TimeoutSec 2
        return $resposta.StatusCode -eq 200
    } catch {
        return $false
    }
}

if (Test-ClubHealth) {
    Write-Host "Club Girassol ja esta rodando em $Url"
    Start-Process $Url
    exit 0
}

if (-not (Test-Path $Python)) {
    throw "Ambiente Python nao encontrado em $Python. Execute a instalacao do backend."
}
if (-not (Test-Path $EnvFile)) {
    throw "backend/.env nao existe. Gere as chaves com: flask --app run.py generate-secrets"
}
if (-not (Test-Path $Index)) {
    throw "frontend/dist ausente. Execute: cd frontend; npm install; npm run build"
}

$listener = Get-NetTCPConnection -LocalPort 5050 -State Listen -ErrorAction SilentlyContinue
if ($listener) {
    throw "A porta 5050 esta ocupada por outro processo. Use parar_club_girassol.ps1 ou verifique o conflito."
}

Write-Host "Iniciando Club Girassol (Waitress) em $Url ..."
$processo = Start-Process -FilePath $Python `
    -ArgumentList "wsgi.py" `
    -WorkingDirectory $Backend `
    -WindowStyle Hidden `
    -RedirectStandardOutput $OutLog `
    -RedirectStandardError $ErrLog `
    -PassThru

for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-ClubHealth) {
        Write-Host "Servidor pronto. Abrindo o navegador..."
        Start-Process $Url
        exit 0
    }
    if ($processo.HasExited) {
        throw "O servidor encerrou durante o start. Consulte $ErrLog"
    }
}

Stop-Process -Id $processo.Id -Force -ErrorAction SilentlyContinue
throw "O servidor nao respondeu em 30 segundos. Consulte $ErrLog"
