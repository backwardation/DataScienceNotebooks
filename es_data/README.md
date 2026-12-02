# ES 1-minute data + break-and-retest backtest

## 1. Download (run on your own machine)
Needs TWS or IB Gateway running with the API enabled, and CME futures data on the account.

    pip install -r requirements.txt
    python download_es_ibkr.py --port 7497     # TWS paper 7497 / live 7496, Gateway paper 4002 / live 4001

- Full Globex session (`useRTH=False`), TRADES bars, UTC timestamps.
- One request per contract-week, paced at 11 s (IBKR allows ~60 per 10 min). Expect roughly 30-60 min.
- Resumable: chunks are cached in `cache/`. If IBKR rejects 7-day requests, try `--chunk-days 1`.
- Rolls 8 days before expiry; back-adjusted by the price difference at each roll (latest contract unadjusted).
- Output: `es_1min_backadj.csv.gz` (OHLCV + `raw_close`, `contract`, `adjustment`), `es_roll_log.csv`, and a data-quality printout.
- Back-adjusted prices are for returns/points, not for absolute price levels (older prices shift by the cumulative gaps).

## 2. Backtest
    python break_retest.py --data es_1min_backadj.csv.gz [--lookback 120 --target-r 2 ...]

Rules and defaults are in the `break_retest.py` docstring. Costs: 1 tick slippage per side + $4.50 round turn.

## 3. Tests
    python -m pytest tests -q
