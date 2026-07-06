# Flujo de checkout simulado

## Ruta creada
`/checkout/:eventId/:zoneId`

## Flujo implementado
1. El usuario entra al detalle de un evento.
2. Selecciona una zona disponible.
3. Presiona "COMPRAR AHORA".
4. El frontend redirige al checkout simulado.
5. El usuario completa datos ficticios de tarjeta.
6. El sistema valida formato básico.
7. Se simula el procesamiento del pago.
8. Si el backend confirma la compra, se genera la entrada.
9. El usuario es redirigido a "Mis Entradas".

## Consideración de seguridad
La pantalla no procesa pagos reales ni almacena datos bancarios. Solo representa el paso visual solicitado para el flujo de compra.
