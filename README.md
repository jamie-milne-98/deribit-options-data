# deribit-options-data

Daily snapshots of every listed BTC and ETH option on [Deribit](https://www.deribit.com),
collected automatically by GitHub Actions for options / implied-volatility research.

- **Collection started:** 2026-12-09
- **Frequency:** once a day at 08:17 UTC, just after Deribit's 08:00 UTC expiry
  (GitHub may start scheduled runs 10 to 30+ minutes late). **This is not intraday data.**
- **Source:** Deribit public REST API (`get_book_summary_by_currency` + `get_instruments`), no API key.

## Layout

```
data/deribit/BTC/YYYY-MM-DD.parquet
data/deribit/ETH/YYYY-MM-DD.parquet
```

One row per option contract per day (roughly 800 to 1,100 rows per currency).

| column | meaning |
|---|---|
| `snapshot_time` | UTC time the snapshot was taken |
| `instrument_name` | e.g. `BTC-26DEC26-100000-C` |
| `expiry` | expiry time (UTC, 08:00) |
| `strike`, `option_type` | strike and `call` / `put` |
| `underlying_index`, `underlying_price` | the future (or index) the option is priced off, and its price in USD |
| `mark_price`, `bid_price`, `ask_price`, `mid_price`, `last` | option prices **in BTC/ETH**, not USD |
| `mark_iv` | Deribit mark implied vol, **in percent** (e.g. 55.3 = 55.3%) |
| `open_interest`, `volume`, `volume_usd` | open interest and 24h volume |
| `interest_rate`, `estimated_delivery_price` | rate used in pricing, current index (spot) estimate |

## Notes for analysis

- USD price = coin price × `underlying_price`.
- Greeks are not stored. Compute them from `mark_iv`, `strike`, `expiry` and `underlying_price`.
- History can't be backfilled from the free API, so the dataset starts on the date above.

## Running locally

```bash
pip install -r requirements.txt
python scripts/fetch_deribit.py
```
