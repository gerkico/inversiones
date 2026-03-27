"""Investment Decision Agent: Analyzes stocks using Claude and ranks them."""

import json
import os

import anthropic

from models.stock_data import StockData, StockRanking

ANALYSIS_SYSTEM_PROMPT = """\
Eres un analista financiero experto especializado en el mercado bursátil chileno \
(Bolsa de Santiago). Tu tarea es analizar acciones chilenas y rankearlas por \
potencial de inversión a corto plazo (1-3 meses) y largo plazo (1-3 años).

Criterios de evaluación:

**Corto plazo (1-3 meses):**
- Momentum de precio (tendencia reciente 1M, 3M)
- Posición relativa al rango de 52 semanas
- Volumen de transacción
- Beta (volatilidad vs mercado)
- Señales técnicas implícitas en el movimiento de precios

**Largo plazo (1-3 años):**
- Valoración fundamental (P/E, P/B, Forward P/E)
- Calidad de negocio (ROE, márgenes de beneficio)
- Solidez financiera (deuda/patrimonio)
- Dividend yield y sostenibilidad
- Posicionamiento sectorial en la economía chilena
- Potencial de crecimiento

Debes responder EXCLUSIVAMENTE en formato JSON válido, sin texto adicional."""

ANALYSIS_USER_PROMPT = """\
Analiza las siguientes acciones chilenas y devuelve un ranking.

{stock_data}

Responde con un JSON array donde cada elemento tiene esta estructura exacta:
{{
  "ticker": "TICKER.SN",
  "name": "Nombre de la empresa",
  "short_term_score": <número 0-100>,
  "long_term_score": <número 0-100>,
  "short_term_reasoning": "<explicación breve en español>",
  "long_term_reasoning": "<explicación breve en español>",
  "recommendation": "<Comprar|Mantener|Vender>",
  "risk_level": "<Bajo|Medio|Alto>",
  "key_factors": ["factor1", "factor2", "factor3"]
}}

Ordena el array por un score combinado (40% corto plazo + 60% largo plazo), \
de mayor a menor. Asegúrate de incluir TODAS las acciones proporcionadas."""


class InvestmentAgent:
    """Agent that uses Claude to analyze and rank Chilean stocks."""

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "Se requiere la variable de entorno ANTHROPIC_API_KEY. "
                "Configúrala con: export ANTHROPIC_API_KEY='tu-api-key'"
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def analyze(self, stocks: list[StockData]) -> list[StockRanking]:
        """Analyze stocks using Claude and return ranked results.

        Args:
            stocks: List of StockData objects from the Research Agent.

        Returns:
            List of StockRanking objects sorted by combined score.
        """
        print("\n=== AGENTE DE DECISION DE INVERSION ===")
        print(f"Analizando {len(stocks)} acciones con Claude ({self.model})...\n")

        # Prepare stock data text
        stock_texts = [stock.to_analysis_text() for stock in stocks]
        stock_data_str = "\n\n".join(stock_texts)

        # Call Claude for analysis
        message = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            system=ANALYSIS_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": ANALYSIS_USER_PROMPT.format(stock_data=stock_data_str),
                }
            ],
        )

        response_text = message.content[0].text
        rankings = self._parse_response(response_text)

        print(f"Análisis completado. {len(rankings)} acciones rankeadas.")
        return rankings

    def _parse_response(self, response_text: str) -> list[StockRanking]:
        """Parse Claude's JSON response into StockRanking objects."""
        # Try to extract JSON from the response
        text = response_text.strip()

        # Handle markdown code blocks
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            print(f"Error parseando respuesta de Claude: {e}")
            print(f"Respuesta recibida:\n{response_text[:500]}")
            return []

        rankings = []
        for item in data:
            ranking = StockRanking(
                ticker=item["ticker"],
                name=item["name"],
                short_term_score=float(item["short_term_score"]),
                long_term_score=float(item["long_term_score"]),
                short_term_reasoning=item["short_term_reasoning"],
                long_term_reasoning=item["long_term_reasoning"],
                recommendation=item["recommendation"],
                risk_level=item["risk_level"],
                key_factors=item.get("key_factors", []),
            )
            rankings.append(ranking)

        # Sort by combined score (40% short + 60% long)
        rankings.sort(
            key=lambda r: 0.4 * r.short_term_score + 0.6 * r.long_term_score,
            reverse=True,
        )
        return rankings
