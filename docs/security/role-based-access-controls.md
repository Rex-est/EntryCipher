# Control de acceso basado en roles

## Objetivo

SafeTicket aplica autorización basada en roles para limitar las acciones disponibles según el tipo de usuario autenticado.

La autenticación valida quién es el usuario mediante JWT. La autorización valida qué acciones puede realizar después de autenticarse.

## Roles definidos

### USER

Representa al cliente de la plataforma.

Acciones permitidas:

- Registrarse e iniciar sesión.
- Consultar eventos disponibles.
- Crear una intención de pago Sandbox.
- Consultar sus propias operaciones de pago.
- Consultar sus propias entradas.
- Generar QR dinámico para una entrada propia.

### OPERATOR

Representa al personal encargado del control operativo.

Acciones permitidas:

- Consultar operaciones de pago pendientes.
- Detectar pagos Sandbox.
- Registrar confirmaciones de pago.
- Validar QR de acceso.
- Marcar una entrada como utilizada después de autorizar el ingreso.

### ADMIN

Representa al usuario con privilegios administrativos.

Acciones permitidas:

- Gestionar eventos, zonas y precios.
- Consultar información administrativa.
- Gestionar usuarios permitidos.
- Suspender o reactivar cuentas cuando corresponde.
- Ejecutar acciones operativas disponibles para OPERATOR.

## Restricción de privilegios

El backend usa dependencias de autorización para validar el rol antes de ejecutar rutas sensibles.

Un token válido no es suficiente para ejecutar una acción privilegiada. El usuario debe tener el rol requerido.

Ejemplos:

- Un USER no puede confirmar pagos.
- Un USER no puede validar entradas en puerta.
- Un OPERATOR no puede realizar acciones exclusivas de administración.
- Un usuario suspendido no puede acceder aunque conserve un token anterior.

## Principio de mínimo privilegio

Cada rol recibe únicamente los permisos necesarios para su función. Esto reduce el impacto si una cuenta es comprometida.

## Evidencia de pruebas

Las pruebas automatizadas verifican:

- Rechazo de usuarios sin rol administrativo en rutas protegidas.
- Rechazo de usuarios suspendidos.
- Restricción de acceso a pagos propios.
- Restricción de operaciones de pago a OPERATOR o ADMIN.
- Restricción de validación de QR a OPERATOR o ADMIN.

## Resultado esperado

Una solicitud autenticada pero realizada con un rol insuficiente debe ser rechazada con respuesta 403 Forbidden.