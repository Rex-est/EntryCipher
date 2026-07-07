# Controles JWT y gestión de sesiones

## Objetivo

SafeTicket utiliza JWT para autenticar solicitudes hacia la API. El token permite identificar al usuario autenticado y el backend valida sus propiedades antes de permitir acceso a recursos protegidos.

## Validaciones implementadas

- El token debe tener una firma válida.
- El token debe incluir fecha de expiración.
- El token debe contener el claim `sub`, que identifica al usuario.
- El token debe contener el claim `jti`, que identifica de forma única a la sesión.
- El token debe tener emisor (`iss`) y audiencia (`aud`) válidos.
- La duración configurada del token debe estar entre 1 y 60 minutos.
- El usuario asociado debe existir y mantenerse activo.
- El `jti` del token debe coincidir con la sesión activa registrada para el usuario.

## Control de sesiones

Cada inicio de sesión genera un nuevo `jti`. Cuando el usuario vuelve a iniciar sesión, el identificador anterior deja de ser válido. Esto reduce el riesgo de que una sesión antigua continúe funcionando después de una nueva autenticación.

También se invalida el acceso cuando una cuenta es suspendida o desactivada.

## Autorización por roles

Luego de validar el token, el backend aplica autorización según el rol del usuario:

- `USER`: acciones propias de compra y consulta de entradas.
- `OPERATOR`: validación de accesos y gestión operativa de pagos Sandbox.
- `ADMIN`: administración de usuarios, eventos y acciones privilegiadas.

## Evidencia de pruebas

Las pruebas automatizadas verifican, entre otros casos:

- Rechazo de tokens sin `sub`.
- Rechazo de tokens sin `jti`.
- Rechazo de tokens con emisor o audiencia inválidos.
- Rechazo de tokens vencidos.
- Rechazo de sesiones previas después de un nuevo inicio de sesión.
- Rechazo de usuarios suspendidos.
- Validación del límite de expiración configurado.

## Resultado esperado

Una solicitud con token inválido, vencido, incompleto, asociado a una sesión anterior o perteneciente a un usuario inactivo debe ser rechazada por el backend.