"""Yahoo Finance data fetcher for Chilean stocks (Bolsa de Santiago)."""

import time
from datetime import datetime, timedelta

import numpy as np
import requests

# Main Chilean stocks traded on the Santiago Exchange (.SN suffix for Yahoo Finance)
CHILEAN_TICKERS = {
    "BSANTANDER.SN": "Banco Santander Chile",
    "CHILE.SN": "Banco de Chile",
    "SQM-B.SN": "SQM (Sociedad Química y Minera)",
    "FALABELLA.SN": "Falabella",
    "CENCOSUD.SN": "Cencosud",
    "COPEC.SN": "Empresas Copec",
    "ENELAM.SN": "Enel Américas",
    "CCU.SN": "CCU (Compañía Cervecerías Unidas)",
    "CMPC.SN": "CMPC (Empresas CMPC)",
    "COLBUN.SN": "Colbún",
    "IAM.SN": "IAM (Inversiones Aguas Metropolitanas)",
    "ENELCHILE.SN": "Enel Chile",
    "CAP.SN": "CAP S.A.",
    "VAPORES.SN": "CSAV (Compañía Sudamericana de Vapores)",
    "PARAUCO.SN": "Parque Arauco",
    "LTM.SN": "LATAM Airlines",
    "ILC.SN": "ILC (Inversiones La Construcción)",
    "ANDINA-B.SN": "Embotelladora Andina",
    "SECURITY.SN": "Grupo Security",
    "RIPLEY.SN": "Ripley Corp",
    "SMU.SN": "SMU S.A.",
    "ECL.SN": "Engie Energía Chile",
    "SONDA.SN": "Sonda S.A.",
    "ITAUCL.SN": "Itaú Corpbanca",
    "MALLPLAZA.SN": "Mallplaza",
    "BCI.SN": "Banco BCI",
    "QUINENCO.SN": "Quiñenco",
    "NUEVAPOLAR.SN": "La Polar",
    "HABITAT.SN": "AFP Habitat",
    "AGUAS-A.SN": "Aguas Andinas",
}

_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
}


def _get_quote_summary(ticker: str) -> dict | None:
    """Fetch quote summary from Yahoo Finance v8 API."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    params = {"range": "1y", "interval": "1d", "includePrePost": "false"}
    try:
        resp = requests.get(url, headers=_HEADERS, params=params, timeout=15)
        if resp.status_code != 200:
            return None
        return resp.json()
    except (requests.RequestException, ValueError):
        return None


def _get_quote_data(ticker: str) -> dict | None:
    """Fetch detailed quote data from Yahoo Finance v10 API."""
    modules = "price,summaryDetail,defaultKeyStatistics,financialData,assetProfile"
    url = f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{ticker}"
    params = {"modules": modules}
    try:
        resp = requests.get(url, headers=_HEADERS, params=params, timeout=15)
        if resp.status_code != 200:
            return None
        data = resp.json()
        result = data.get("quoteSummary", {}).get("result", [])
        return result[0] if result else None
    except (requests.RequestException, ValueError, IndexError):
        return None


def _safe_get(d: dict, *keys, default=None):
    """Safely traverse nested dicts, handling Yahoo's {raw: x, fmt: y} pattern."""
    current = d
    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
        if current is None:
            return default
    if isinstance(current, dict) and "raw" in current:
        return current["raw"]
    return current


def _compute_price_changes(chart_data: dict) -> dict:
    """Compute price changes over different periods from chart data."""
    changes = {}
    try:
        result = chart_data["chart"]["result"][0]
        timestamps = result["timestamp"]
        closes = result["indicators"]["quote"][0]["close"]

        # Filter out None values and pair with timestamps
        valid = [(t, c) for t, c in zip(timestamps, closes) if c is not None]
        if not valid:
            return changes

        current_price = valid[-1][1]
        now = valid[-1][0]

        for label, days in [("1m", 30), ("3m", 90), ("6m", 180), ("1y", 365)]:
            target_ts = now - days * 86400
            # Find closest timestamp
            closest = min(valid, key=lambda x: abs(x[0] - target_ts))
            if closest[1] > 0:
                changes[label] = (current_price - closest[1]) / closest[1]
    except (KeyError, IndexError, TypeError):
        pass
    return changes


def fetch_stock_data(ticker: str, name: str) -> dict | None:
    """Fetch all available data for a single stock.

    Returns a dict with fields matching StockData, or None on failure.
    """
    chart = _get_quote_summary(ticker)
    quote = _get_quote_data(ticker)

    if chart is None and quote is None:
        return None

    data = {"ticker": ticker, "name": name}

    # Extract price from chart
    if chart:
        try:
            meta = chart["chart"]["result"][0]["meta"]
            data["price"] = meta.get("regularMarketPrice", 0)
            data["currency"] = meta.get("currency", "CLP")
        except (KeyError, IndexError):
            pass

        changes = _compute_price_changes(chart)
        for label, key in [("1m", "price_change_1m"), ("3m", "price_change_3m"),
                           ("6m", "price_change_6m"), ("1y", "price_change_1y")]:
            if label in changes:
                data[key] = changes[label]

    # Extract fundamentals from quote summary
    if quote:
        price_mod = quote.get("price", {})
        summary = quote.get("summaryDetail", {})
        key_stats = quote.get("defaultKeyStatistics", {})
        financials = quote.get("financialData", {})
        profile = quote.get("assetProfile", {})

        if "price" not in data:
            data["price"] = _safe_get(price_mod, "regularMarketPrice", default=0)

        data["currency"] = _safe_get(price_mod, "currency", default="CLP")
        data["market_cap"] = _safe_get(price_mod, "marketCap")
        data["pe_ratio"] = _safe_get(summary, "trailingPE")
        data["forward_pe"] = _safe_get(summary, "forwardPE") or _safe_get(key_stats, "forwardPE")
        data["pb_ratio"] = _safe_get(key_stats, "priceToBook")
        data["dividend_yield"] = _safe_get(summary, "dividendYield")
        data["eps"] = _safe_get(key_stats, "trailingEps")
        data["beta"] = _safe_get(summary, "beta") or _safe_get(key_stats, "beta")
        data["week_52_high"] = _safe_get(summary, "fiftyTwoWeekHigh")
        data["week_52_low"] = _safe_get(summary, "fiftyTwoWeekLow")
        data["avg_volume"] = _safe_get(summary, "averageVolume")
        data["revenue"] = _safe_get(financials, "totalRevenue")
        data["profit_margin"] = _safe_get(financials, "profitMargins")
        data["return_on_equity"] = _safe_get(financials, "returnOnEquity")
        data["debt_to_equity"] = _safe_get(financials, "debtToEquity")
        data["sector"] = _safe_get(profile, "sector")
        data["industry"] = _safe_get(profile, "industry")
        data["summary"] = _safe_get(profile, "longBusinessSummary")

    return data


def fetch_all_chilean_stocks(tickers: dict[str, str] | None = None,
                             delay: float = 0.5) -> list[dict]:
    """Fetch data for all Chilean stocks.

    Args:
        tickers: Dict of {ticker: name}. Defaults to CHILEAN_TICKERS.
        delay: Delay between requests to avoid rate limiting.

    Returns:
        List of stock data dicts.
    """
    if tickers is None:
        tickers = CHILEAN_TICKERS

    results = []
    total = len(tickers)

    for i, (ticker, name) in enumerate(tickers.items(), 1):
        print(f"  [{i}/{total}] Obteniendo datos de {name} ({ticker})...")
        data = fetch_stock_data(ticker, name)
        if data and data.get("price", 0) > 0:
            results.append(data)
        else:
            print(f"    ⚠ Sin datos disponibles para {ticker}")
        if i < total:
            time.sleep(delay)

    return results
