import unittest

from main import Portfolio, Stock

PRICES = {"AAPL": 200, "MSFT": 400, "TSLA": 250, "NVDA": 100}


def makePortfolio(stocks, allocation, prices=PRICES):
    # precios falsos: los tests nunca llaman a yfinance
    return Portfolio(stocks, allocation, priceFetcher=prices.__getitem__)


def totalValue(portfolio):
    return sum(s.quantity * s.price for s in portfolio.stocks)


def allocationOf(portfolio, symbol):
    stock = next(s for s in portfolio.stocks if s.symbol == symbol)
    return stock.quantity * stock.price / totalValue(portfolio)


class RebalanceTest(unittest.TestCase):
    def test_already_balanced_keeps_quantities(self):
        # AAPL 2000 (50%), MSFT 2000 (50%)
        p = makePortfolio([Stock("AAPL", 10), Stock("MSFT", 5)], {"AAPL": 0.5, "MSFT": 0.5})
        p.rebalance()
        self.assertAlmostEqual(p.stocks[0].quantity, 10)
        self.assertAlmostEqual(p.stocks[1].quantity, 5)

    def test_sells_overweight_and_buys_underweight(self):
        # AAPL 3000 (75%), MSFT 1000 (25%) -> objetivo 50/50
        p = makePortfolio([Stock("AAPL", 15), Stock("MSFT", 2.5)], {"AAPL": 0.5, "MSFT": 0.5})
        p.rebalance()
        quantities = {s.symbol: s.quantity for s in p.stocks}
        self.assertAlmostEqual(quantities["AAPL"], 10)  # vendió 5
        self.assertAlmostEqual(quantities["MSFT"], 5)  # compró 2.5

    def test_total_value_is_preserved(self):
        p = makePortfolio([Stock("AAPL", 10), Stock("MSFT", 5), Stock("TSLA", 4)], {"AAPL": 0.2, "MSFT": 0.5, "TSLA": 0.3})
        before = 10 * 200 + 5 * 400 + 4 * 250
        p.rebalance()
        self.assertAlmostEqual(totalValue(p), before)

    def test_final_allocations_match_targets(self):
        target = {"AAPL": 0.4, "MSFT": 0.35, "TSLA": 0.25}
        p = makePortfolio([Stock("AAPL", 10), Stock("MSFT", 5), Stock("TSLA", 4)], dict(target))
        p.rebalance()
        for symbol, desired in target.items():
            self.assertAlmostEqual(allocationOf(p, symbol), desired)

    def test_buys_symbol_not_yet_held(self):
        p = makePortfolio([Stock("AAPL", 10)], {"AAPL": 0.5, "NVDA": 0.5})
        p.rebalance()
        quantities = {s.symbol: s.quantity for s in p.stocks}
        self.assertAlmostEqual(quantities["AAPL"], 5)
        self.assertAlmostEqual(quantities["NVDA"], 10)  # 1000 / 100

    def test_sells_everything_not_in_targets(self):
        p = makePortfolio([Stock("AAPL", 10), Stock("TSLA", 4)], {"AAPL": 1.0})
        p.rebalance()
        self.assertEqual([s.symbol for s in p.stocks], ["AAPL"])
        self.assertAlmostEqual(p.stocks[0].quantity, 15)  # 3000 / 200

    def test_fractional_quantities_allowed(self):
        p = makePortfolio([Stock("AAPL", 1), Stock("MSFT", 1)], {"AAPL": 0.7, "MSFT": 0.3})
        p.rebalance()
        self.assertAlmostEqual(p.stocks[0].quantity, 2.1)  # 600 * 0.7 / 200
        self.assertAlmostEqual(p.stocks[1].quantity, 0.45)  # 600 * 0.3 / 400

    def test_prices_are_fetched_once_per_symbol(self):
        calls = []

        def fetcher(symbol):
            calls.append(symbol)
            return PRICES[symbol]

        p = Portfolio([Stock("AAPL", 10), Stock("MSFT", 5)], {"AAPL": 0.5, "MSFT": 0.5}, priceFetcher=fetcher)
        p.rebalance()
        self.assertEqual(sorted(calls), ["AAPL", "MSFT"])

    def test_allocations_not_summing_to_one_raises(self):
        p = makePortfolio([Stock("AAPL", 10)], {"AAPL": 0.5, "MSFT": 0.3})
        with self.assertRaises(ValueError):
            p.rebalance()

    def test_empty_portfolio_value_raises(self):
        p = makePortfolio([Stock("AAPL", 0)], {"AAPL": 1.0})
        with self.assertRaises(ValueError):
            p.rebalance()

    def test_rebalance_is_idempotent(self):
        p = makePortfolio([Stock("AAPL", 10), Stock("MSFT", 5), Stock("TSLA", 4)], {"AAPL": 0.2, "MSFT": 0.5, "TSLA": 0.3})
        p.rebalance()
        first = {s.symbol: s.quantity for s in p.stocks}
        p.rebalance()
        for s in p.stocks:
            self.assertAlmostEqual(s.quantity, first[s.symbol])


if __name__ == "__main__":
    unittest.main()
