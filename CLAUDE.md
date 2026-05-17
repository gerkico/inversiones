# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Multi-agent CLI that analyzes Chilean stocks (Bolsa de Santiago, `.SN` suffix on Yahoo Finance) and produces a ranked investment recommendation using Claude. There is no web service, no database, no test suite — it is a single-shot pipeline invoked from `main.py`.

## Commands

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY='...'        # required; InvestmentAgent raises on missing key

python main.py                         # analyze all 30 tickers in CHILEAN_TICKERS
python main.py --top 10                # first N from CHILEAN_TICKERS (insertion order, not market cap despite the help text)
python main.py --tickers SQM-B.SN FALABELLA.SN
python main.py --model claude-sonnet-4-20250514
python main.py --output rankings.json  # also write structured results
python main.py --list-tickers          # print the ticker universe and exit
```

No linter, formatter, or test runner is configured. `*.json` is gitignored (except `requirements.txt`), so `--output` artifacts will not be accidentally committed.

## Architecture

Pipeline is strictly sequential, orchestrated by `agents/orchestrator.py:Orchestrator.run()`:

1. **`ResearchAgent`** (`agents/research_agent.py`) — calls `utils.yahoo_finance.fetch_all_chilean_stocks`, which hits Yahoo's public `v8/finance/chart` (price history) and `v10/finance/quoteSummary` (fundamentals) endpoints per ticker with a 0.5s delay between requests. Results are wrapped in `StockData` dataclasses. Stocks whose `price <= 0` are silently dropped.
2. **`InvestmentAgent`** (`agents/investment_agent.py`) — formats every `StockData` via `to_analysis_text()` into a single prompt, sends one Claude `messages.create` call (max_tokens=8000) with a system prompt that demands a JSON array response, and parses the result into `StockRanking` objects. Tolerates ```` ```json ```` and ```` ``` ```` code fences when parsing. All stocks are analyzed in a single API call — there is no batching, retry, or streaming.
3. **`Orchestrator._display_results`** — prints a Spanish-language summary table, detailed per-stock breakdown, and a "Top Picks" section filtered to `recommendation == "Comprar"`.

Final ranking key everywhere in the codebase: `0.4 * short_term_score + 0.6 * long_term_score`. If you change this weighting, update it in three places: `investment_agent._parse_response` (sort), `orchestrator._display_results` (display), and `main.py` (JSON output `combined_score`).

### Data flow types

- `models/stock_data.py:StockData` — raw fundamentals + price-change history. Every field except `ticker`, `name`, `price`, `currency` is optional because Yahoo coverage of `.SN` tickers is patchy. `_safe_get` in `yahoo_finance.py` unwraps Yahoo's `{raw, fmt}` pattern.
- `models/stock_data.py:StockRanking` — Claude's per-stock verdict (scores 0–100, recommendation ∈ {Comprar, Mantener, Vender}, risk ∈ {Bajo, Medio, Alto}).

### Ticker universe

`utils/yahoo_finance.py:CHILEAN_TICKERS` is the source of truth — a 30-entry dict of `{ticker: display_name}`. When `--tickers` includes a symbol not in this dict, `main.py` still accepts it and synthesizes a display name by stripping `.SN`.

## Conventions

- **Language**: all user-facing output (prints, prompts to Claude, recommendation strings, error messages) is in **Spanish**. Internal docstrings and code comments are in English. Preserve this split when adding features.
- **Claude prompts** in `investment_agent.py` are module-level constants (`ANALYSIS_SYSTEM_PROMPT`, `ANALYSIS_USER_PROMPT`). The user prompt uses `.format(stock_data=...)` — any `{` literals must be escaped as `{{`.
- **Default model**: `claude-sonnet-4-20250514`, defined in two places (`main.py` argparse default and `InvestmentAgent.__init__` default). Keep them in sync.
- **No retries**: network failures in `yahoo_finance.py` return `None` and the ticker is skipped; Claude API failures bubble up uncaught. If you add resilience, do it at these boundaries.
