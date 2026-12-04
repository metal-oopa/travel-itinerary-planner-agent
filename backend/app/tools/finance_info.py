"""Currency exchange (Frankfurter API) and country logistics helpers."""

from __future__ import annotations

from typing import Any

import httpx

from app.tools.search import web_search

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"


async def fetch_fx_rates(
    base_currency: str,
    target_currencies: list[str],
    *,
    timeout: float = 8.0,
) -> dict[str, float]:
    """Fetch live exchange rates from Frankfurter API (1 base_currency -> target)."""
    base = base_currency.upper()
    targets = sorted({c.upper() for c in target_currencies if c and c.upper() != base})
    rates: dict[str, float] = {base: 1.0}
    if not targets:
        return rates

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(
                FRANKFURTER_URL,
                params={"base": base, "symbols": ",".join(targets)},
            )
            resp.raise_for_status()
            data = resp.json()
            for cur, val in (data.get("rates") or {}).items():
                rates[cur.upper()] = float(val)
    except Exception:
        pass
    return rates


def convert_to_budget_currency(
    amount: float,
    source_currency: str,
    budget_currency: str,
    fx_rates: dict[str, float],
) -> float:
    """Convert an amount from source_currency to budget_currency using fx_rates (1 budget -> X source)."""
    src = (source_currency or budget_currency).upper()
    dst = budget_currency.upper()
    if src == dst:
        return round(amount, 2)
    rate = fx_rates.get(src)
    if not rate or rate <= 0:
        return round(amount, 2)
    return round(amount / rate, 2)


async def search_destination_logistics(
    countries: list[str],
    nationality: str | None,
    *,
    tavily_api_key: str | None = None,
) -> list[dict[str, Any]]:
    """Search entry/visa, power plug, eSIM, tipping, and safety basics."""
    unique_countries = sorted({c for c in countries if c})
    if not unique_countries:
        return []
    joined = " ".join(unique_countries[:3])
    visa_part = f"visa requirements for {nationality} passport" if nationality else "visa entry rules"
    query = f"{joined} travel {visa_part} power plug voltage tipping eSIM emergency number"
    return await web_search(query, max_results=5, tavily_api_key=tavily_api_key)
