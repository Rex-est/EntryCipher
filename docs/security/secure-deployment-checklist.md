# Checklist de despliegue seguro

## Antes de crear un Pull Request

- [ ] Revisar `git status` y confirmar que no existan archivos inesperados.
- [ ] Ejecutar `git diff --check`.
- [ ] Confirmar que no se incluyan archivos `.env`, credenciales, tokens ni claves.
- [ ] Ejecutar las pruebas relacionadas con el cambio realizado.
- [ ] Verificar que los commits tengan un propósito claro y mensajes descriptivos.
- [ ] Revisar que los cambios no alteren la lógica de pagos, tickets o QR sin pruebas.

## Validación del backend

- [ ] Ejecutar `python -m pytest -q` desde `Backend`.
- [ ] Verificar autenticación JWT, roles, CORS, QR, pagos Sandbox y rate limiting.
- [ ] Confirmar que los warnings no sean fallos de pruebas.
- [ ] Validar que la configuración de producción no permita localhost ni HTTP en CORS.

## Validación del frontend

- [ ] Ejecutar `npm ci` desde `Frontend`.
- [ ] Ejecutar `npm run build`.
- [ ] Revisar warnings de tamaño de bundle o dependencias CommonJS.
- [ ] Confirmar que el frontend use la URL correcta de la API.

## Validación de despliegue

- [ ] Confirmar que el despliegue sea realizado desde una rama aprobada.
- [ ] Verificar que las variables sensibles estén configuradas fuera del repositorio.
- [ ] Consultar el endpoint de salud del backend después del despliegue.
- [ ] Verificar que el frontend cargue correctamente por HTTPS.
- [ ] Ejecutar la verificación pública de headers:

    powershell -ExecutionPolicy Bypass -File .\scripts\check-frontend-security-headers.ps1

## Después del despliegue

- [ ] Confirmar que el inicio de sesión funcione.
- [ ] Confirmar que un usuario normal no acceda a funciones de operador o administrador.
- [ ] Confirmar que una entrada no pueda ser validada dos veces.
- [ ] Confirmar que una PaymentIntent solo emita una entrada.
- [ ] Registrar hallazgos pendientes de infraestructura o hosting.

## Regla principal

Un cambio no se considera listo solo porque compila. Debe pasar pruebas, no exponer secretos, conservar controles de autorización y validar el comportamiento público después del despliegue.