"""Daily snapshot of all listed Deribit options for BTC and ETH.

Writes one parquet file per currency per day:
    data/deribit/<CURRENCY>/<YYYY-MM-DD>.parquet

Uses Deribit's public REST API (no key needed). Prices are quoted in the
underlying coin; multiply by underlying_price for USD.
"""
from __future__ import annotations

import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

BASE_URL = "https://www.deribit.com/api/v2/public"
CURRENCIES = ["BTC", "ETH"]
OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "deribit"


def get(endpoint: str, params: dict, retries: int = 4) -> list[dict]:
    for attempt in range(retries):
        try:
            r = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=30)
            r.raise_for_status()
            return r.json()["result"]
        except (requests.RequestException, KeyError) as exc:
            if attempt == retries - 1:
                raise
            wait = 2 ** attempt * 5
            print(f"{endpoint} failed ({exc}); retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError("unreachable")


def snapshot(currency: str, snapshot_time: datetime) -> pd.DataFrame:
    # Book summary: prices, IV, open interest, volume for every live option.
    book = pd.DataFrame(get("get_book_summary_by_currency",
                            {"currency": currency, "kind": "option"}))
    # Instrument metadata: strike, expiry, call/put.
    inst = pd.DataFrame(get("get_instruments",
                            {"currency": currency, "kind": "option", "expired": "false"}))
    inst = inst[["instrument_name", "strike", "option_type", "expiration_timestamp"]]

    df = book.merge(inst, on="instrument_name", how="inner")
    df["expiry"] = pd.to_datetime(df["expiration_timestamp"], unit="ms", utc=True)
    df["snapshot_time"] = pd.Timestamp(snapshot_time)
    df["currency"] = currency

    cols = [
        "snapshot_time", "currency", "instrument_name", "expiry", "strike",
        "option_type", "underlying_index", "underlying_price", "mark_price",
        "mark_iv", "bid_price", "ask_price", "mid_price", "last",
        "open_interest", "volume", "volume_usd", "interest_rate",
        "estimated_delivery_price",
    ]
    df = df[[c for c in cols if c in df.columns]]
    return df.sort_values(["expiry", "strike", "option_type"]).reset_index(drop=True)


def main() -> int:
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y-%m-%d")
    for currency in CURRENCIES:
        df = snapshot(currency, now)
        if df.empty:
            print(f"{currency}: no rows returned", file=sys.stderr)
            return 1
        out = OUT_DIR / currency / f"{date_str}.parquet"
        out.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(out, index=False)
        print(f"{currency}: {len(df)} rows, {df['expiry'].nunique()} expiries -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
