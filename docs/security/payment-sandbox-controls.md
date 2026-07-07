# Controles de SafeTicket Pay Sandbox

## Alcance

SafeTicket Pay funciona como una simulación de pago con USDT Demo. No procesa dinero real, no requiere wallet, no utiliza claves privadas y no realiza transacciones blockchain reales.

El objetivo es representar un flujo de pago verificable antes de emitir una entrada.

## Flujo seguro

1. El cliente selecciona un evento y una zona.
2. El backend crea una `PaymentIntent`.
3. Se bloquean el precio en PEN, el equivalente USDT Demo, la referencia y la fecha de expiración.
4. El frontend muestra la referencia y el QR de pago Sandbox.
5. Un operador detecta el pago Demo.
6. Se registran confirmaciones progresivas.
7. Solo al alcanzar la cantidad requerida de confirmaciones, el backend emite una entrada.
8. La entrada emitida queda vinculada a la operación de pago.

## Controles implementados

- El Sandbox debe estar habilitado explícitamente para crear pagos.
- Cada `PaymentIntent` contiene una referencia única.
- El precio queda bloqueado al momento de crear la intención de pago.
- Las operaciones expiradas no pueden continuar en el flujo.
- La emisión de entradas ocurre únicamente después de las confirmaciones requeridas.
- Una misma intención de pago no debe emitir más de una entrada.
- Las acciones operativas requieren rol `OPERATOR` o `ADMIN`.
- Los tests ejecutan el Sandbox en un entorno aislado de pytest.

## Riesgos mitigados

| Riesgo | Control aplicado |
|---|---|
| Emisión de entrada sin validación | Confirmaciones requeridas antes de emitir |
| Repetición de confirmaciones | Control de idempotencia |
| Precio alterado después del checkout | Precio bloqueado en PaymentIntent |
| Pago vencido procesado | Validación de expiración |
| Acceso de usuario no autorizado | Roles OPERATOR y ADMIN |
| Dependencia del entorno local | Configuración aislada para pruebas |

## Evidencia de pruebas

Las pruebas automatizadas verifican:

- Creación de PaymentIntent.
- Avance de confirmaciones por operador.
- Emisión de una sola entrada.
- Rechazo de operaciones expiradas.
- Restricción de lectura a la intención de pago propia.
- Aislamiento de `PAYMENTS_DEMO_MODE` durante pytest.

## Resultado esperado

Una entrada solo debe emitirse una vez, luego de validar una operación Sandbox vigente y confirmada por el flujo autorizado.