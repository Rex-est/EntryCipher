# Trazabilidad de controles y pruebas

| Control | Riesgo que cubre | Archivo de prueba | Evidencia esperada |
|---|---|---|---|
| Configuración JWT | Secretos débiles o expiraciones inseguras | `Backend/tests/test_config.py` | Rechazo de secretos cortos, entornos inválidos y expiraciones fuera de rango |
| CORS | Orígenes no autorizados o malformados | `Backend/tests/test_config.py` | Rechazo de comodines, HTTP en producción, rutas, credenciales y puertos inválidos |
| Autenticación JWT | Tokens alterados, vencidos o incompletos | `Backend/tests/test_auth.py` | Rechazo de tokens sin `sub`, `jti`, emisor o audiencia válida |
| Sesiones | Uso de sesiones antiguas | `Backend/tests/test_auth.py` | Rechazo de JWT previo tras un nuevo inicio de sesión |
| Headers HTTP | Clickjacking y configuración insegura | `Backend/tests/test_http_security.py` | Headers defensivos y documentación deshabilitada en producción |
| Rate limiting | Fuerza bruta y abuso de endpoints | `Backend/tests/test_rate_limit.py` | Respuesta 429 al superar el límite |
| Roles administrativos | Escalamiento de privilegios | `Backend/tests/test_admin_security.py` | Restricción de acciones sensibles por rol |
| QR dinámico | Reutilización y fraude de entradas | `Backend/tests/test_qr_security.py` | Rechazo de QR inválido, vencido o ya utilizado |
| Pagos Sandbox | Emisión duplicada o pago vencido | Tests de PaymentIntent y ciclo de vida | Una intención válida emite una única entrada |
| Aislamiento de pruebas | Dependencia de `.env` local | `Backend/tests/conftest.py` | Sandbox activo solo durante pytest |

## Ejecución consolidada

Para correr las pruebas de seguridad principales:

    powershell -ExecutionPolicy Bypass -File .\scripts\run-backend-security-checks.ps1

## Resultado esperado

Cada control documentado debe tener al menos una evidencia automatizada o una verificación reproducible dentro del repositorio.