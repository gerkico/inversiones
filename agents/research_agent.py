"""Research Agent: Gathers and structures Chilean stock market data."""

from models.stock_data import StockData
from utils.yahoo_finance import CHILEAN_TICKERS, fetch_all_chilean_stocks


class ResearchAgent:
    """Agent that investigates Chilean stocks and produces structured data."""

    def __init__(self, tickers: dict[str, str] | None = None):
        self.tickers = tickers or CHILEAN_TICKERS

    def run(self) -> list[StockData]:
        """Execute research: fetch data for all configured Chilean stocks.

        Returns:
            List of StockData objects with available financial data.
        """
        print("\n=== AGENTE DE INVESTIGACION ===")
        print(f"Investigando {len(self.tickers)} acciones chilenas...\n")

        raw_data = fetch_all_chilean_stocks(self.tickers)

        stocks = []
        for d in raw_data:
            stock = StockData(
                ticker=d["ticker"],
                name=d["name"],
                price=d["price"],
                currency=d.get("currency", "CLP"),
                market_cap=d.get("market_cap"),
                pe_ratio=d.get("pe_ratio"),
                forward_pe=d.get("forward_pe"),
                pb_ratio=d.get("pb_ratio"),
                dividend_yield=d.get("dividend_yield"),
                eps=d.get("eps"),
                beta=d.get("beta"),
                week_52_high=d.get("week_52_high"),
                week_52_low=d.get("week_52_low"),
                avg_volume=d.get("avg_volume"),
                revenue=d.get("revenue"),
                profit_margin=d.get("profit_margin"),
                return_on_equity=d.get("return_on_equity"),
                debt_to_equity=d.get("debt_to_equity"),
                price_change_1m=d.get("price_change_1m"),
                price_change_3m=d.get("price_change_3m"),
                price_change_6m=d.get("price_change_6m"),
                price_change_1y=d.get("price_change_1y"),
                sector=d.get("sector"),
                industry=d.get("industry"),
                summary=d.get("summary"),
            )
            stocks.append(stock)

        print(f"\nDatos obtenidos exitosamente para {len(stocks)} acciones.")
        return stocks
