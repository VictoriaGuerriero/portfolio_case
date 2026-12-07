# Portfolio Rebalancer

Mantiene un portafolio de acciones en los porcentajes deseados. Dado el valor de mercado actual de cada acción, calcula cuántas acciones comprar o vender para que cada una vuelva a su porcentaje objetivo, usando siempre el valor total del portafolio (no se agrega ni se retira dinero).

## Cómo funciona

### Clases

- **`Stock(symbol, quantity, price=0)`**: una posición. `currentPrice(newPrice)` actualiza el precio de la acción.
- **`Portfolio(stocks, allocatedStocks, priceFetcher=fetchMarketPrice)`**:
  - `stocks`: lista de `Stock` que tienes hoy.
  - `allocatedStocks`: diccionario `{symbol: porcentaje deseado}`. Los porcentajes son fracciones entre 0 y 1 y **deben sumar 1.0**.
  - `priceFetcher`: función `symbol -> precio`. Por defecto usa [yfinance](https://pypi.org/project/yfinance/); se puede reemplazar (por ejemplo en los tests).

### `rebalance()`

1. Valida que `allocatedStocks` sume 1.0.
2. Agrega con cantidad 0 los symbols deseados que aún no tienes, para poder comprarlos.
3. Obtiene el precio actual de cada acción (una sola vez por symbol).
4. Calcula el valor total del portafolio (`Σ cantidad × precio`).
5. Para cada acción compara su allocation actual con el deseado:
   - **Igual**: no hace nada.
   - **Mayor al deseado**: vende acciones.
   - **Menor al deseado**: compra acciones.
   - La cantidad se calcula como `(deseado − actual) × valor total / precio`.
6. Quita del portafolio las acciones que quedaron en cantidad 0.

### Reglas

- Se permiten cantidades fraccionarias de acciones.
- Una acción que tienes pero no está en `allocatedStocks` se vende por completo.
- Si el portafolio tiene valor 0 o los porcentajes no suman 1.0, `rebalance()` lanza `ValueError`.

## Cómo correrlo

Requiere Python 3.9 o superior.

```bash
python -m venv .venv
source .venv/bin/activate  # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`main.py` incluye un ejemplo al final (`AAPL`, `GOOGL`, `META`) que rebalancea y muestra las cantidades finales. Para usar tu propio portafolio, edita ese bloque:

```python
portfolio = Portfolio(
    [Stock("AAPL", 10), Stock("GOOGL", 5)],
    {"AAPL": 0.6, "GOOGL": 0.4},
)
portfolio.rebalance()
```

Con `fetchMarketPrice` se necesita conexión a internet para consultar los precios.

## Tests

Los tests de `rebalance()` usan precios falsos, así que no necesitan internet.

```bash
python -m unittest -v
```

Cubren: portafolio ya balanceado, venta y compra, valor total preservado, porcentajes finales, symbol nuevo, symbol fuera del objetivo, cantidades fraccionarias, una consulta de precio por symbol, errores de validación e idempotencia.
