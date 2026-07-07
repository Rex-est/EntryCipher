# Modelo de amenazas de SafeTicket

## Activos protegidos

- Cuentas y roles de usuarios.
- Tokens JWT y sesiones activas.
- Entradas digitales y códigos QR dinámicos.
- PaymentIntent y confirmaciones de SafeTicket Pay Sandbox.
- Información de eventos, zonas y precios.
- Configuración sensible mediante variables de entorno.

## Amenazas y controles

| Amenaza | Riesgo | Control aplicado |
|---|---|---|
| Token JWT alterado o vencido | Acceso no autorizado | Validación de firma, expiración, `iss`, `aud`, `sub` y `jti` |
| Reutilización de sesión anterior | Acceso con token antiguo | Validación de `jti` contra la sesión activa |
| Escalamiento de privilegios | Acceso a funciones de operador o administrador | Autorización por roles USER, OPERATOR y ADMIN |
| Ataques repetitivos a login o registro | Fuerza bruta o abuso de recursos | Rate limiting por dirección de origen |
| Origen web no autorizado | Llamadas desde sitios externos | CORS con orígenes explícitos y sin comodines |
| QR copiado o reutilizado | Ingreso fraudulento | Token dinámico, expiración y validación de uso único |
| Confirmación repetida de pago | Emisión duplicada de entradas | Confirmaciones progresivas e idempotencia |
| Pago vencido | Emisión de ticket fuera de vigencia | Validación de expiración de PaymentIntent |
| Exposición de secretos | Compromiso de base de datos o JWT | Variables de entorno y exclusión de `.env` |
| Manipulación del frontend | Alteración de precios o estados | Backend como fuente de verdad para reglas de negocio |

## Frontera de confianza

El frontend Angular se considera una capa de interacción. No decide precios, roles, emisión de entradas ni validación de accesos.

FastAPI centraliza las decisiones de seguridad y reglas de negocio. PostgreSQL conserva el estado de usuarios, pagos, eventos y entradas.

## Riesgos residuales

Los headers de seguridad del frontend estático dependen de la configuración del servicio de Render que publica Angular. El repositorio incluye una verificación informativa para evidenciar su estado, pero la corrección requiere acceso a la configuración del servicio activo.

## Resultado esperado

Un atacante que intente alterar el frontend, reutilizar un QR, usar un token vencido, escalar privilegios o repetir una confirmación de pago debe ser bloqueado por una o más capas de control.