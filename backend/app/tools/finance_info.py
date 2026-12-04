"""Currency exchange (Frankfurter API) and country logistics helpers."""

from __future__ import annotations

import httpx

FRANKFURTER_URL = "https://api.frankfurter.dev/v1/latest"


async def fetch_fx_rates(
    base_currency: str,
    target_currencies: list[str],
    *,
    timeout: float = 8.0,
) -> dict[str, float]:
    """Fetch live exchange rates from Frankfurter API (1 base_currency -> target)."""
    targets = sorted({c.upper() for c in target_currencies if c and c.upper() != base_currency.upper()})
    rates: dict[str, float] = {base_currency.upper(): 1.0}
    if not targets:
        return rates

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(
                FRANKFURTER_URL,
                params={"base": base_currency.upper(), "symbols": ",".join(targets)},
            )
            resp.raise_for_status()
            data = resp.json()
            for cur, val in (data.get("rates") or {}).items():
                rates[cur.upper()] = float(val)
    except Exception:
        pass
    return rates
