# Matriz de controles de seguridad

| Área | Control implementado | Evidencia técnica | Prueba o verificación |
|---|---|---|---|
| Configuración | Secretos y valores sensibles mediante variables de entorno | `Backend/app/core/config.py` | `tests/test_config.py` |
| JWT | Validación de firma, expiración, `sub`, `jti`, emisor y audiencia | `Backend/shared/security/dependencies.py` | `tests/test_auth.py` |
| Sesiones | Invalidación de sesiones anteriores mediante `jti` | `Backend/shared/security/dependencies.py` | `tests/test_auth.py` |
| Roles | Restricción de acciones para USER, OPERATOR y ADMIN | `Backend/shared/security/dependencies.py` | Tests de rutas protegidas |
| CORS | Orígenes explícitos, sin comodines y validados como URLs válidas | `Backend/app/core/config.py` | `tests/test_config.py` y `tests/test_http_security.py` |
| Headers backend | Headers HTTP defensivos y ocultamiento de documentación en producción | `Backend/main.py` | `tests/test_http_security.py` |
| Rate limiting | Limitación de solicitudes por dirección de origen | `Backend/shared/security/rate_limit.py` | `tests/test_rate_limit.py` |
| QR dinámico | Validación de token, expiración y uso único de entrada | Módulo de tickets | `tests/test_qr_security.py` |
| Pagos Sandbox | Confirmaciones progresivas e idempotencia de emisión de entradas | Módulo de pagos | Tests de PaymentIntent y ciclo de vida |
| CI/CD | Pruebas, análisis estático y escaneo DAST automatizado | `.github/workflows/ci.yml` | GitHub Actions |
| Frontend público | Verificación reproducible de headers expuestos por Render | `scripts/check-frontend-security-headers.ps1` | Ejecución manual HTTP |

## Estado de headers del frontend

El frontend público actualmente expone HSTS. Los demás headers detectados como pendientes deben configurarse en el servicio estático de Render, porque los headers del backend FastAPI no se transfieren automáticamente al frontend Angular.

## Uso en la sustentación

La seguridad se aplica por capas: configuración segura, autenticación JWT, control de sesiones, autorización por roles, validación de reglas de negocio, rate limiting, QR dinámico, pruebas automatizadas y verificación DAST.