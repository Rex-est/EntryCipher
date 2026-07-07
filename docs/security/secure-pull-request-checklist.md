# Checklist de Pull Request seguro

## Antes de crear el Pull Request

- [ ] Confirmar que la rama destino sea la acordada por el equipo.
- [ ] Revisar `git status` y confirmar que no existan archivos inesperados.
- [ ] Ejecutar `git diff --check`.
- [ ] Verificar que no se incluyan `.env`, tokens, contraseñas, claves privadas o certificados.
- [ ] Confirmar que cada commit tenga un propósito claro.
- [ ] Ejecutar las pruebas relacionadas con el cambio.
- [ ] Actualizar la documentación si se modifica un control de seguridad.

## Revisión técnica

- [ ] Verificar que la lógica sensible permanezca en el backend.
- [ ] Confirmar que un USER no obtenga permisos de OPERATOR o ADMIN.
- [ ] Revisar cambios en JWT, CORS, roles, QR, pagos y configuración.
- [ ] Confirmar que los cambios de pagos mantengan idempotencia y expiración.
- [ ] Confirmar que los cambios de QR mantengan validación dinámica y uso único.
- [ ] No ocultar hallazgos de seguridad sin documentar su alcance y pendiente de remediación.

## Validación recomendada

Pruebas de seguridad del backend:

    powershell -ExecutionPolicy Bypass -File .\scripts\run-backend-security-checks.ps1

Verificación de archivos sensibles rastreados:

    powershell -ExecutionPolicy Bypass -File .\scripts\check-tracked-sensitive-files.ps1

Verificación informativa de headers del frontend:

    powershell -ExecutionPolicy Bypass -File .\scripts\check-frontend-security-headers.ps1

Build del frontend:

    cd Frontend
    npm run build

## Aprobación y despliegue

- [ ] Crear el Pull Request sin realizar merge directo.
- [ ] Solicitar revisión del responsable del repositorio.
- [ ] Confirmar que CI complete correctamente.
- [ ] Validar el despliegue solo después de la aprobación y merge.
- [ ] Registrar cualquier hallazgo pendiente de infraestructura o hosting.

## Criterio de cierre

Un Pull Request está listo para revisión cuando no expone secretos, mantiene los controles de autorización, pasa las pruebas relevantes y documenta los riesgos o pendientes conocidos.