"""Data models for Chilean stock information."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StockData:
    """Raw financial data for a single Chilean stock."""

    ticker: str
    name: str
    price: float
    currency: str = "CLP"
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    forward_pe: Optional[float] = None
    pb_ratio: Optional[float] = None
    dividend_yield: Optional[float] = None
    eps: Optional[float] = None
    beta: Optional[float] = None
    week_52_high: Optional[float] = None
    week_52_low: Optional[float] = None
    avg_volume: Optional[float] = None
    revenue: Optional[float] = None
    profit_margin: Optional[float] = None
    return_on_equity: Optional[float] = None
    debt_to_equity: Optional[float] = None
    price_change_1m: Optional[float] = None
    price_change_3m: Optional[float] = None
    price_change_6m: Optional[float] = None
    price_change_1y: Optional[float] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    summary: Optional[str] = None

    def to_analysis_text(self) -> str:
        """Format stock data as readable text for the analysis agent."""
        lines = [f"## {self.name} ({self.ticker})"]
        lines.append(f"- Precio: {self.currency} {self.price:,.0f}")

        if self.market_cap:
            if self.market_cap >= 1e12:
                lines.append(f"- Cap. de mercado: {self.currency} {self.market_cap/1e12:,.1f}T")
            elif self.market_cap >= 1e9:
                lines.append(f"- Cap. de mercado: {self.currency} {self.market_cap/1e9:,.1f}B")
            else:
                lines.append(f"- Cap. de mercado: {self.currency} {self.market_cap/1e6:,.0f}M")

        if self.pe_ratio is not None:
            lines.append(f"- P/E Ratio: {self.pe_ratio:.2f}")
        if self.forward_pe is not None:
            lines.append(f"- Forward P/E: {self.forward_pe:.2f}")
        if self.pb_ratio is not None:
            lines.append(f"- P/B Ratio: {self.pb_ratio:.2f}")
        if self.dividend_yield is not None:
            lines.append(f"- Dividend Yield: {self.dividend_yield:.2%}")
        if self.eps is not None:
            lines.append(f"- EPS: {self.eps:,.2f}")
        if self.beta is not None:
            lines.append(f"- Beta: {self.beta:.2f}")
        if self.week_52_high is not None and self.week_52_low is not None:
            lines.append(f"- Rango 52 semanas: {self.week_52_low:,.0f} - {self.week_52_high:,.0f}")
            if self.week_52_high > 0:
                pct_from_high = (self.price - self.week_52_high) / self.week_52_high
                lines.append(f"- Distancia del máximo 52s: {pct_from_high:.1%}")
        if self.avg_volume is not None:
            lines.append(f"- Volumen promedio: {self.avg_volume:,.0f}")
        if self.profit_margin is not None:
            lines.append(f"- Margen de beneficio: {self.profit_margin:.2%}")
        if self.return_on_equity is not None:
            lines.append(f"- ROE: {self.return_on_equity:.2%}")
        if self.debt_to_equity is not None:
            lines.append(f"- Deuda/Patrimonio: {self.debt_to_equity:.2f}")
        if self.sector:
            lines.append(f"- Sector: {self.sector}")
        if self.industry:
            lines.append(f"- Industria: {self.industry}")

        changes = []
        if self.price_change_1m is not None:
            changes.append(f"1M: {self.price_change_1m:+.1%}")
        if self.price_change_3m is not None:
            changes.append(f"3M: {self.price_change_3m:+.1%}")
        if self.price_change_6m is not None:
            changes.append(f"6M: {self.price_change_6m:+.1%}")
        if self.price_change_1y is not None:
            changes.append(f"1Y: {self.price_change_1y:+.1%}")
        if changes:
            lines.append(f"- Rendimiento: {' | '.join(changes)}")

        if self.summary:
            lines.append(f"- Descripción: {self.summary[:200]}")

        return "\n".join(lines)


@dataclass
class StockRanking:
    """Investment ranking result for a stock."""

    ticker: str
    name: str
    short_term_score: float  # 0-100
    long_term_score: float   # 0-100
    short_term_reasoning: str
    long_term_reasoning: str
    recommendation: str  # "Comprar", "Mantener", "Vender"
    risk_level: str      # "Bajo", "Medio", "Alto"
    key_factors: list[str] = field(default_factory=list)
