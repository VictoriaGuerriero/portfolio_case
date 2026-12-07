import math
import yfinance as yf


def fetchMarketPrice(symbol):
    # obtiene el último precio de mercado de la acción desde yfinance con fast_info para obtener solamente el último precio
    price = yf.Ticker(symbol).fast_info["last_price"]
    # validamos ya que yfinance puede devolver None si no encuentra el símbolo o si hay un error de red
    if price is None or price <= 0:
        raise ValueError(f"No se pudo obtener un precio válido para {symbol}")
    return price


class Stock:
    def __init__(self, symbol, quantity, price=0):
        self.symbol = symbol
        self.quantity = quantity
        self.price = price

    def currentPrice(self, newPrice):
        self.price = newPrice
        return newPrice


class Portfolio:
    def __init__(self, stocks: list[Stock], allocatedStocks: dict, priceFetcher=fetchMarketPrice):
        self.stocks = stocks
        # en el diccionario guardaremos symbol de la acción y el % allocated deseado (fracción 0-1), no porcentajes
        self.allocatedStocks = allocatedStocks
        # función symbol -> precio, inyectable para poder testear sin red
        self.priceFetcher = priceFetcher

    def rebalance(self):
        # los porcentajes deben sumar 1.0; abs_tol es la diferencia máxima tolerada por el redondeo de los floats
        if not math.isclose(sum(self.allocatedStocks.values()), 1.0, abs_tol=1e-9):
            raise ValueError("Los porcentajes de allocatedStocks deben sumar 1.0")

        # los symbols deseados que aún no tengo se agregan con cantidad 0 para poder comprarlos
        heldSymbols = {stock.symbol for stock in self.stocks}
        for symbol in self.allocatedStocks:
            if symbol not in heldSymbols:
                self.stocks.append(Stock(symbol, 0))

        # actualizar el precio de cada acción una sola vez, para que todos los cálculos usen el mismo precio
        for stock in self.stocks:
            stock.currentPrice(self.priceFetcher(stock.symbol))

        # primero calcular el valor total actual del portafolio para saber cuánto dinero hay para rebalancear
        # el valor total es la base de todos los % ya que en este caso no se agrega ni quita dinero del portafolio,
        # lo que se vende financia lo que se compra
        totalPortfolioValue = sum(stock.quantity * stock.price for stock in self.stocks)
        if totalPortfolioValue <= 0:
            raise ValueError("El portafolio no tiene valor; no hay nada que rebalancear")

        for stock in self.stocks:
            # lo que no está en el diccionario tiene allocation deseado 0 (se vende todo)
            desiredAllocation = self.allocatedStocks.get(stock.symbol, 0)
            # calcular el allocation actual de la acción para saber qué porcentaje ocupa del portafolio total
            currentAllocation = (stock.quantity * stock.price) / totalPortfolioValue
            print(f"Rebalanceando {stock.symbol}: allocation actual {currentAllocation:.4f}, allocation deseado {desiredAllocation:.4f}")
            if math.isclose(currentAllocation, desiredAllocation, abs_tol=1e-9):
                # el allocation se mantiene con isclose para evitar problemas de redondeo
                # ya que el allocation puede no ser exactamente igual al deseado
                # abs_tol es necesario porque el allocation deseado puede ser 0 y la tolerancia relativa no sirve con 0
                print(f"  No se necesita rebalancear {stock.symbol}")
                continue
            # diferencia de valor (en dinero) necesaria para llegar al allocation deseado;
            # positiva = comprar, negativa = vender
            valueDifference = (desiredAllocation - currentAllocation) * totalPortfolioValue
            print(f"  Diferencia de valor para {stock.symbol}: {valueDifference:.2f}")
            stock.quantity += valueDifference / stock.price
            print(f"  Nueva cantidad de {stock.symbol}: {stock.quantity:.2f} acciones")

        # no dejamos en la lista acciones que quedaron en cero ya que no debería aparecer en el portafolio si es 
        # que ya está todo vendido
        # abs_tol: al vender todo puede quedar un residuo como 1e-15 en vez de 0 exacto
        self.stocks = [stock for stock in self.stocks if not math.isclose(stock.quantity, 0, abs_tol=1e-12)]


# Ejemplos para probar el código
if __name__ == "__main__":
    appleStock = Stock("AAPL", 10, 100)
    googleStock = Stock("GOOGL", 5, 150)
    metaStock = Stock("META", 8, 200)
    myPortfolio = Portfolio([appleStock, googleStock, metaStock], {"AAPL": 0.5, "GOOGL": 0.3, "META": 0.2})
    myPortfolio.rebalance()
    for stock in myPortfolio.stocks:
        print(f"{stock.symbol}: {stock.quantity:.2f} shares at ${stock.price:.2f} each")
