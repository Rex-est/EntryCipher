[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"

$trackedFiles = & git ls-files

if ($LASTEXITCODE -ne 0) {
    throw "No fue posible obtener los archivos rastreados por Git."
}

$allowedFiles = @(
    ".env.example",
    ".env.sample",
    ".env.template"
)

$forbiddenPatterns = @(
    '(^|/)\.env$',
    '(^|/)\.env\..+$',
    '(^|/)(id_rsa|id_dsa|id_ecdsa|id_ed25519)$',
    '\.(pem|key|p12|pfx)$'
)

$sensitiveFiles = foreach ($file in $trackedFiles) {
    $normalizedFile = $file -replace '\\', '/'
    $fileName = Split-Path $normalizedFile -Leaf

    if ($allowedFiles -contains $fileName) {
        continue
    }

    foreach ($pattern in $forbiddenPatterns) {
        if ($normalizedFile -match $pattern) {
            $normalizedFile
            break
        }
    }
}

if ($sensitiveFiles) {
    Write-Host "Se detectaron archivos sensibles rastreados:" `
        -ForegroundColor Red

    $sensitiveFiles | ForEach-Object {
        Write-Host " - $_" -ForegroundColor Red
    }

    exit 1
}

Write-Host (
    "No se detectaron archivos sensibles rastreados por Git."
) -ForegroundColor Green