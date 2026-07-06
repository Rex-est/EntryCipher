# Checklist de pruebas manuales - Checkout

## Flujo principal
- [ ] Entrar a un evento desde el dashboard del cliente.
- [ ] Seleccionar una zona disponible.
- [ ] Presionar "COMPRAR AHORA".
- [ ] Verificar redirección a `/checkout/:eventId/:zoneId`.
- [ ] Completar titular, tarjeta demo, expiración y CVV.
- [ ] Confirmar compra simulada.
- [ ] Verificar mensaje de éxito.
- [ ] Confirmar redirección a "Mis Entradas".

## Validaciones esperadas
- [ ] No permitir compra sin nombre de titular.
- [ ] No permitir tarjeta con menos de 16 dígitos.
- [ ] No permitir fecha inválida.
- [ ] No permitir CVV menor a 3 dígitos.
- [ ] Mostrar mensaje seguro si ocurre error.
