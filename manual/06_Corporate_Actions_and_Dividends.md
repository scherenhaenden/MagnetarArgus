# Capítulo 6: Acciones Corporativas y Dividendos

Este es uno de los temas más complejos de manejar en un bot automatizado.

## 1. Dividendos
eToro paga dividendos por posiciones en largo y los cobra por posiciones en corto.

- **Detección:** Los dividendos no modifican el precio de entrada de tu posición. En su lugar, el dinero se inyecta/resta del balance general (`RealizedEquity`).
- **Registro:** Generan una entrada en `GET /v1/history` con `ActionType = Dividend`.
- **Retención Fiscal (Withholding Tax):** El monto pagado ya viene con los impuestos retenidos en origen (ej. 30% en EE.UU.).

## 2. Stock Splits (División de Acciones)
Cuando una empresa hace un split (ej. 4 a 1):
1. La API **Cierra** tus posiciones actuales un día antes del evento (a efectos lógicos).
2. Abre **Nuevas posiciones** con un nuevo precio base y multiplicando las unidades.
3. El `PositionID` de tus operaciones originales **DESAPARECERÁ** y será reemplazado.
4. *Regla de Bot:* Tu software NUNCA debe asumir que un `PositionID` es eterno. Debes manejar el evento `CorporateAction` que avisa de estos cierres y reaperturas forzadas.

## 3. Delisting (Desliste de Activos)
Si un activo es sacado del mercado:
- Las posiciones de CFD se liquidan automáticamente al último precio conocido.
- Tus bots deben manejar `HTTP 403 Forbidden` o un error indicando que el `InstrumentID` ya no está en `IsTradable: true` si intentas consultarlo.
