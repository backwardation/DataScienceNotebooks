#!/usr/bin/env python3
"""Download ES 1-minute bars (full Globex session) from IBKR and build a back-adjusted continuous series.

Requires TWS or IB Gateway running locally with API enabled and a CME futures market-data subscription.

    pip install ib_async pandas numpy
    python download_es_ibkr.py --port 7497          # TWS paper=7497, TWS live=7496, Gateway paper=4002, live=4001

Resumable: every downloaded chunk is cached in ./cache; re-running skips chunks already on disk.
IBKR pacing: max ~60 historical requests per 10 minutes, so the default is one request per 11 s.
"""
from __future__ import annotations

import argparse
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from continuous import contract_calendar, stitch_back_adjusted

COLS = ["open", "high", "low", "close", "volume"]


def chunk_ends(window_start: pd.Timestamp, window_end: pd.Timestamp, days: int):
    """Chunk end-times (UTC), aligned to midnight so the cache keys are stable between runs."""
    end = window_start.normalize() + pd.Timedelta(days=days)
    while True:
        yield min(end, window_end)
        if end >= window_end:
            return
        end += pd.Timedelta(days=days)


def fetch_chunk(ib, contract, end: pd.Timestamp, days: int, retries: int = 3) -> pd.DataFrame:
    for attempt in range(1, retries + 1):
        try:
            bars = ib.reqHistoricalData(
                contract, endDateTime=end.to_pydatetime(), durationStr=f"{days} D", barSizeSetting="1 min",
                whatToShow="TRADES", useRTH=False, formatDate=2, keepUpToDate=False)
            if not bars:
                return pd.DataFrame(columns=COLS, index=pd.DatetimeIndex([], tz="UTC"))
            df = pd.DataFrame([{"ts": b.date, **{c: getattr(b, c) for c in COLS}} for b in bars])
            df["ts"] = pd.to_datetime(df["ts"], utc=True)
            return df.set_index("ts")[COLS]
        except Exception as e:  # noqa: BLE001 - IBKR raises assorted errors; back off and retry
            print(f"    attempt {attempt}/{retries} failed: {e}")
            time.sleep(30 * attempt)
    raise RuntimeError(f"giving up on {contract.lastTradeDateOrContractMonth} chunk ending {end}")


def download_contract(ib, month: str, window_start, window_end, cache: Path, days: int, pace: float):
    from ib_async import Future

    contract = Future("ES", month, "CME", currency="USD", includeExpired=True)
    qualified = ib.qualifyContracts(contract)
    if not qualified:
        raise RuntimeError(f"IBKR could not qualify ES {month}")
    parts = []
    for end in chunk_ends(window_start, window_end, days):
        f = cache / f"ES{month}_{end:%Y%m%dT%H%M}_{days}d.csv.gz"
        if f.exists():
            df = pd.read_csv(f, index_col=0, parse_dates=True)
            df.index = pd.to_datetime(df.index, utc=True)
        else:
            print(f"  ES{month}: requesting {days}d ending {end:%Y-%m-%d %H:%M}")
            df = fetch_chunk(ib, contract, end, days)
            df.to_csv(f)  # header-only file marks an empty (holiday/weekend) chunk as done
            time.sleep(pace)
        parts.append(df)
    out = pd.concat(parts) if parts else pd.DataFrame(columns=COLS)
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def quality_report(series: pd.DataFrame):
    gaps = series.index.to_series().diff().dropna()
    odd = gaps[(gaps > pd.Timedelta(hours=2)) & (gaps < pd.Timedelta(hours=40))]
    print(f"bars: {len(series):,}   from {series.index[0]}  to {series.index[-1]}")
    print(f"gaps between 2h and 40h (holidays/outages; weekends excluded): {len(odd)}")
    if len(odd):
        print(odd.sort_values(ascending=False).head(10).to_string())
    print("NaN cells:", int(series[COLS].isna().sum().sum()),
          "| high<low rows:", int((series.high < series.low).sum()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7497)
    ap.add_argument("--client-id", type=int, default=71)
    ap.add_argument("--years", type=float, default=2.0)
    ap.add_argument("--chunk-days", type=int, default=7, help="days per request; lower if IBKR rejects it")
    ap.add_argument("--pace", type=float, default=11.0, help="seconds between requests (pacing limit)")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--out", default="es_1min_backadj.csv.gz")
    ap.add_argument("--roll-days", type=int, default=8)
    args = ap.parse_args()

    from ib_async import IB

    now = pd.Timestamp(datetime.now(timezone.utc)).floor("min")
    start = (now - pd.Timedelta(days=round(365.25 * args.years))).normalize()
    cal = contract_calendar(start.date(), now.date(), args.roll_days)
    print("contracts:", [c[0] for c in cal])

    cache = Path(args.cache)
    cache.mkdir(exist_ok=True)
    ib = IB()
    ib.connect(args.host, args.port, clientId=args.client_id, readonly=True)
    frames = {}
    try:
        for i, (month, _exp, roll) in enumerate(cal):
            # contract k is used on [roll_{k-1}, roll_k); fetch 3 extra days each side so rolls have overlap
            lo = (cal[i - 1][2] if i > 0 else start) - pd.Timedelta(days=3)
            hi = (roll + pd.Timedelta(days=3)) if i < len(cal) - 1 else now
            lo = max(lo, start - pd.Timedelta(days=3))
            frames[month] = download_contract(ib, month, lo, min(hi, now), cache, args.chunk_days, args.pace)
            print(f"ES{month}: {len(frames[month]):,} bars")
    finally:
        ib.disconnect()

    series, roll_log = stitch_back_adjusted(frames, cal)
    series = series[series.index >= start]
    series.to_csv(args.out)
    roll_log.to_csv(Path(args.out).with_name("es_roll_log.csv"), index=False)
    print(roll_log.to_string(index=False))
    quality_report(series)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
