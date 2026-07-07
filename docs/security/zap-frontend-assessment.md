# Evaluación de seguridad ZAP del frontend

## Alcance

La evaluación DAST se realiza sobre el frontend público:

https://entrycipher-front-dev.onrender.com/

El objetivo es identificar configuraciones y headers de seguridad visibles desde Internet.

## Evidencia actual

La verificación HTTP confirmó que el frontend público responde con el header:

Strict-Transport-Security: max-age=315360000; includeSubdomains; preload

Por ello, el uso de HTTPS ya se encuentra reforzado en el servicio público.

## Headers pendientes de configuración

La verificación actual no detectó los siguientes headers en el frontend estático:

- Content-Security-Policy
- X-Frame-Options
- Permissions-Policy
- Cross-Origin-Opener-Policy
- Cross-Origin-Embedder-Policy
- Cross-Origin-Resource-Policy

Estos headers deben configurarse en la capa que publica Angular, porque los headers definidos en FastAPI solo aplican al backend y no se transfieren automáticamente al hosting estático.

## Consideraciones funcionales

El proyecto utiliza cámara para el escaneo de códigos QR. Por ello, una futura Permissions-Policy no debe bloquear indiscriminadamente el permiso de cámara.

La aplicación también consume recursos externos, como la API de eventos y algunas imágenes. Por esta razón, una futura Content Security Policy debe considerar los dominios realmente utilizados por el frontend.

## Estado

Los hallazgos de headers del frontend se mantienen como pendientes de remediación en la configuración del servicio estático de Render.

No se consideran corregidos solo por ocultarlos mediante reglas de ZAP.

## Verificación reproducible

El repositorio incluye el script:

scripts/check-frontend-security-headers.ps1

Para ejecutarlo:

powershell -ExecutionPolicy Bypass -File .\scripts\check-frontend-security-headers.ps1

El script es informativo: no modifica Render ni falla el flujo por headers pendientes.