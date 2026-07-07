[CmdletBinding()]
param(
    [string]$Url = "https://entrycipher-front-dev.onrender.com/"
)

$ErrorActionPreference = "Stop"

Write-Host "Verificando headers públicos en: $Url" -ForegroundColor Cyan

$responseHeaders = & curl.exe -sS -D - -o NUL --max-time 20 $Url

if ($LASTEXITCODE -ne 0) {
    throw "No fue posible consultar el frontend público."
}

$headers = @{}

foreach ($line in $responseHeaders) {
    if ($line -match '^(?<Name>[^:]+):\s*(?<Value>.*)$') {
        $headers[$Matches.Name.ToLowerInvariant()] = $Matches.Value.Trim()
    }
}

$securityHeaders = @(
    @{
        Name = "strict-transport-security"
        Purpose = "Forzar el uso de HTTPS"
    },
    @{
        Name = "content-security-policy"
        Purpose = "Restringir recursos y scripts permitidos"
    },
    @{
        Name = "x-frame-options"
        Purpose = "Reducir riesgo de clickjacking"
    },
    @{
        Name = "permissions-policy"
        Purpose = "Restringir permisos del navegador"
    },
    @{
        Name = "cross-origin-opener-policy"
        Purpose = "Aislar el contexto de navegación"
    },
    @{
        Name = "cross-origin-embedder-policy"
        Purpose = "Controlar recursos embebidos"
    },
    @{
        Name = "cross-origin-resource-policy"
        Purpose = "Controlar recursos entre orígenes"
    }
)

$missing = @()

foreach ($securityHeader in $securityHeaders) {
    $name = $securityHeader.Name

    if ($headers.ContainsKey($name)) {
        Write-Host (
            "[OK] {0}: {1}" -f $name, $headers[$name]
        ) -ForegroundColor Green
    }
    else {
        Write-Host (
            "[PENDIENTE] {0} - {1}" -f $name, $securityHeader.Purpose
        ) -ForegroundColor Yellow

        $missing += $name
    }
}

if ($missing.Count -eq 0) {
    Write-Host "Todos los headers evaluados están presentes." -ForegroundColor Green
}
else {
    Write-Host ""
    Write-Host (
        "Reporte informativo: faltan {0} header(s) en el servicio público." -f $missing.Count
    ) -ForegroundColor Yellow
    Write-Host "Este script no modifica Render ni falla por headers pendientes." -ForegroundColor Yellow
}