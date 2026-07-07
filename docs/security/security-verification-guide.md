# Guía de verificación de seguridad

## Propósito

Esta guía reúne los comandos usados para verificar controles de seguridad, pruebas automatizadas y configuración pública del proyecto SafeTicket.

## Pruebas del backend

Para ejecutar todas las pruebas del backend:

    cd Backend
    python -m pytest -q

Las pruebas cubren autenticación JWT, roles, CORS, headers HTTP, rate limiting, QR dinámico, pagos Sandbox, eventos y tickets.

## Pruebas focalizadas

Configuración y validadores:

    cd Backend
    python -m pytest tests/test_config.py -q

Autenticación y sesiones JWT:

    cd Backend
    python -m pytest tests/test_auth.py -q

Headers HTTP y CORS:

    cd Backend
    python -m pytest tests/test_http_security.py -q

QR dinámico:

    cd Backend
    python -m pytest tests/test_qr_security.py -q

Pagos Sandbox:

    cd Backend
    python -m pytest tests/test_payment_intent_service.py tests/test_payment_lifecycle_service.py tests/test_payment_operator_routes.py tests/test_payment_routes.py -q

## Entorno de pruebas

Las pruebas utilizan una base SQLite local y una configuración aislada definida en `Backend/tests/conftest.py`.

El modo Sandbox de pagos se activa únicamente dentro de pytest. Esto evita que los resultados dependan de valores locales de `.env` y no modifica la pasarela real.

## Verificación del frontend

Para generar el build del frontend:

    cd Frontend
    npm run build

Un build exitoso confirma que Angular puede compilar la aplicación con las dependencias bloqueadas por `package-lock.json`.

## Verificación de headers públicos

Para consultar los headers expuestos por el frontend público:

    powershell -ExecutionPolicy Bypass -File .\scripts\check-frontend-security-headers.ps1

El script es informativo. No modifica Render ni detiene el flujo cuando detecta headers pendientes.

## Interpretación de warnings

Los warnings de deprecación de FastAPI o Pydantic no equivalen a una prueba fallida. Sin embargo, deben registrarse como deuda técnica para una futura actualización de librerías.

## Buenas prácticas

- No incluir archivos `.env` en commits.
- No subir credenciales, tokens ni claves privadas.
- Ejecutar las pruebas relevantes antes de crear un Pull Request.
- Revisar `git diff --check` antes de cada commit.
- Validar los cambios públicos de Render mediante una nueva verificación HTTP o un escaneo DAST.