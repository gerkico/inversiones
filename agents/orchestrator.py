"""Orchestrator: Coordinates the Research and Investment agents."""

from datetime import datetime

from agents.research_agent import ResearchAgent
from agents.investment_agent import InvestmentAgent
from models.stock_data import StockRanking


class Orchestrator:
    """Coordinates the multi-agent pipeline for Chilean stock analysis."""

    def __init__(self, tickers: dict[str, str] | None = None, model: str = "claude-sonnet-4-20250514"):
        self.research_agent = ResearchAgent(tickers=tickers)
        self.investment_agent = InvestmentAgent(model=model)

    def run(self) -> list[StockRanking]:
        """Execute the full analysis pipeline.

        1. Research Agent gathers stock data
        2. Investment Agent analyzes and ranks

        Returns:
            Sorted list of StockRanking results.
        """
        print("=" * 60)
        print("  SISTEMA DE ANALISIS DE ACCIONES CHILENAS")
        print(f"  Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 60)

        # Step 1: Research
        stocks = self.research_agent.run()
        if not stocks:
            print("\nNo se pudieron obtener datos de acciones. Abortando.")
            return []

        # Step 2: Analysis & Ranking
        rankings = self.investment_agent.analyze(stocks)

        # Step 3: Display results
        self._display_results(rankings)

        return rankings

    def _display_results(self, rankings: list[StockRanking]) -> None:
        """Display formatted ranking results."""
        if not rankings:
            print("\nNo se generaron rankings.")
            return

        print("\n" + "=" * 70)
        print("  RANKING DE ACCIONES CHILENAS POR POTENCIAL DE INVERSION")
        print("=" * 70)

        # Summary table
        print(f"\n{'#':<4} {'Acción':<30} {'CP':<6} {'LP':<6} {'Comb.':<7} {'Recom.':<10} {'Riesgo':<8}")
        print("-" * 70)

        for i, r in enumerate(rankings, 1):
            combined = 0.4 * r.short_term_score + 0.6 * r.long_term_score
            print(
                f"{i:<4} {r.name[:28]:<30} {r.short_term_score:<6.0f} "
                f"{r.long_term_score:<6.0f} {combined:<7.1f} "
                f"{r.recommendation:<10} {r.risk_level:<8}"
            )

        # Detailed analysis
        print("\n" + "=" * 70)
        print("  ANALISIS DETALLADO")
        print("=" * 70)

        for i, r in enumerate(rankings, 1):
            combined = 0.4 * r.short_term_score + 0.6 * r.long_term_score
            print(f"\n{'─' * 60}")
            print(f"  #{i} {r.name} ({r.ticker})")
            print(f"  Score combinado: {combined:.1f}/100 | "
                  f"Recomendación: {r.recommendation} | Riesgo: {r.risk_level}")
            print(f"\n  Corto plazo ({r.short_term_score:.0f}/100):")
            print(f"    {r.short_term_reasoning}")
            print(f"\n  Largo plazo ({r.long_term_score:.0f}/100):")
            print(f"    {r.long_term_reasoning}")
            if r.key_factors:
                print(f"\n  Factores clave:")
                for factor in r.key_factors:
                    print(f"    - {factor}")

        # Top picks summary
        top_buys = [r for r in rankings if r.recommendation == "Comprar"][:5]
        if top_buys:
            print(f"\n{'=' * 70}")
            print("  TOP PICKS - RECOMENDACIONES DE COMPRA")
            print("=" * 70)
            for i, r in enumerate(top_buys, 1):
                combined = 0.4 * r.short_term_score + 0.6 * r.long_term_score
                print(f"\n  {i}. {r.name} ({r.ticker}) - Score: {combined:.1f}")
                if r.key_factors:
                    print(f"     {' | '.join(r.key_factors[:3])}")

        print(f"\n{'=' * 70}")
        print("  DISCLAIMER: Este análisis es informativo y no constituye")
        print("  asesoría financiera. Consulte a un profesional antes de invertir.")
        print("=" * 70)
