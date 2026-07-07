# Controles de seguridad del QR dinámico

## Objetivo

El QR dinámico reduce el riesgo de reutilización, captura de pantalla y validación de entradas fuera del flujo autorizado.

El código mostrado por el cliente no se acepta por sí solo. La validación final siempre se realiza en el backend.

## Flujo de validación

1. El usuario consulta una entrada válida.
2. El backend genera un token dinámico asociado a esa entrada.
3. El cliente muestra el QR para el acceso.
4. El operador escanea el código.
5. El scanner envía la información al backend.
6. El backend valida el token dinámico, el estado de la entrada y si esta ya fue utilizada.
7. Si la validación es correcta, se autoriza el acceso y la entrada queda marcada como usada.

## Controles implementados

- Rechazo de tokens dinámicos inválidos.
- Rechazo de tokens dinámicos vencidos.
- Una entrada usada no puede volver a ser validada.
- Una entrada usada no puede generar un nuevo QR dinámico.
- La validación de acceso requiere rol `OPERATOR` o `ADMIN`.
- La lógica de validación se mantiene en FastAPI y no depende solo del frontend.

## Riesgos mitigados

| Riesgo | Control aplicado |
|---|---|
| Captura de pantalla de un QR | Token dinámico validado por backend |
| Reutilización de una entrada | Estado de uso controlado por backend |
| Token vencido | Validación de expiración |
| Manipulación desde frontend | Reglas de negocio centralizadas en API |
| Validación por usuario no autorizado | Autorización por roles |

## Evidencia de pruebas

Las pruebas automatizadas verifican:

- Token dinámico inválido retorna rechazo.
- Token dinámico vencido retorna rechazo.
- Una entrada solo puede utilizarse una vez.
- Una entrada usada no puede generar un nuevo QR.
- El acceso operativo requiere autorización.

## Resultado esperado

Un QR copiado, vencido, alterado o asociado a una entrada ya utilizada no debe autorizar el ingreso.