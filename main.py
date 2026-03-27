#!/usr/bin/env python3
"""Chilean Stock Investment Analysis System.

Multi-agent system that:
1. Researches Chilean stocks from Yahoo Finance (Research Agent)
2. Analyzes and ranks them using Claude AI (Investment Agent)

Usage:
    python main.py                  # Analyze all 30 tracked stocks
    python main.py --top 10         # Analyze top 10 by market cap
    python main.py --tickers SQM-B.SN FALABELLA.SN  # Specific tickers
    python main.py --model claude-sonnet-4-20250514    # Use specific model

Requires:
    export ANTHROPIC_API_KEY='your-api-key'
"""

import argparse
import json
import sys
from datetime import datetime

from agents.orchestrator import Orchestrator
from utils.yahoo_finance import CHILEAN_TICKERS


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Análisis de acciones chilenas con agentes de IA"
    )
    parser.add_argument(
        "--tickers",
        nargs="+",
        help="Tickers específicos a analizar (ej: SQM-B.SN FALABELLA.SN)",
    )
    parser.add_argument(
        "--top",
        type=int,
        help="Analizar solo los top N tickers del listado",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-4-20250514",
        help="Modelo de Claude a usar (default: claude-sonnet-4-20250514)",
    )
    parser.add_argument(
        "--output",
        help="Guardar resultados en archivo JSON",
    )
    parser.add_argument(
        "--list-tickers",
        action="store_true",
        help="Listar todos los tickers disponibles y salir",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.list_tickers:
        print("\nAcciones chilenas disponibles:")
        print("-" * 45)
        for ticker, name in sorted(CHILEAN_TICKERS.items(), key=lambda x: x[1]):
            print(f"  {ticker:<20} {name}")
        print(f"\nTotal: {len(CHILEAN_TICKERS)} acciones")
        return

    # Determine which tickers to analyze
    tickers = None
    if args.tickers:
        tickers = {}
        for t in args.tickers:
            if t in CHILEAN_TICKERS:
                tickers[t] = CHILEAN_TICKERS[t]
            else:
                tickers[t] = t.replace(".SN", "")
    elif args.top:
        items = list(CHILEAN_TICKERS.items())[:args.top]
        tickers = dict(items)

    # Run the pipeline
    orchestrator = Orchestrator(tickers=tickers, model=args.model)
    rankings = orchestrator.run()

    # Save to JSON if requested
    if args.output and rankings:
        output = {
            "date": datetime.now().isoformat(),
            "model": args.model,
            "rankings": [
                {
                    "rank": i,
                    "ticker": r.ticker,
                    "name": r.name,
                    "short_term_score": r.short_term_score,
                    "long_term_score": r.long_term_score,
                    "combined_score": round(0.4 * r.short_term_score + 0.6 * r.long_term_score, 1),
                    "recommendation": r.recommendation,
                    "risk_level": r.risk_level,
                    "short_term_reasoning": r.short_term_reasoning,
                    "long_term_reasoning": r.long_term_reasoning,
                    "key_factors": r.key_factors,
                }
                for i, r in enumerate(rankings, 1)
            ],
        }
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"\nResultados guardados en: {args.output}")


if __name__ == "__main__":
    main()
