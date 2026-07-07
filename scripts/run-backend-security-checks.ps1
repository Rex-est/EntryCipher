[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$repositoryRoot = Split-Path -Parent $PSScriptRoot
$backendPath = Join-Path $repositoryRoot "Backend"

if (-not (Test-Path $backendPath)) {
    throw "No se encontró la carpeta Backend."
}

$securityTests = @(
    "tests/test_config.py",
    "tests/test_auth.py",
    "tests/test_http_security.py",
    "tests/test_rate_limit.py",
    "tests/test_qr_security.py",
    "tests/test_admin_security.py",
    "tests/test_payment_intent_service.py",
    "tests/test_payment_lifecycle_service.py",
    "tests/test_payment_operator_routes.py",
    "tests/test_payment_routes.py"
)

Write-Host "Ejecutando validaciones de seguridad del backend..." `
    -ForegroundColor Cyan

Push-Location $backendPath

try {
    & python -m pytest @securityTests -q

    if ($LASTEXITCODE -ne 0) {
        throw "La suite de seguridad terminó con errores."
    }

    Write-Host "Suite de seguridad completada correctamente." `
        -ForegroundColor Green
}
finally {
    Pop-Location
}