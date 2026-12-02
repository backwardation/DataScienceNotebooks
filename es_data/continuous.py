"""ES contract calendar and back-adjusted continuous-contract stitching.

Pure pandas, no IBKR dependency, so it can be unit-tested offline.
"""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd

QUARTER_MONTHS = (3, 6, 9, 12)
ROLL_DAYS_BEFORE_EXPIRY = 8  # ES volume typically migrates ~8 days before expiry
OHLC = ["open", "high", "low", "close"]


def third_friday(year: int, month: int) -> date:
    first = date(year, month, 1)
    first_friday = first + timedelta(days=(4 - first.weekday()) % 7)
    return first_friday + timedelta(days=14)


def roll_boundary(expiry: date, days_before: int = ROLL_DAYS_BEFORE_EXPIRY) -> pd.Timestamp:
    """UTC midnight `days_before` days ahead of expiry: bars at/after it use the next contract."""
    return pd.Timestamp(expiry - timedelta(days=days_before), tz="UTC")


def contract_calendar(start: date, end: date, days_before: int = ROLL_DAYS_BEFORE_EXPIRY):
    """Contracts needed to cover [start, end], as [(yyyymm, expiry, roll_ts), ...] in order.

    A contract covers [previous contract's roll_ts, its own roll_ts).
    """
    out = []
    for year in range(start.year - 1, end.year + 2):
        for m in QUARTER_MONTHS:
            exp = third_friday(year, m)
            out.append((f"{year}{m:02d}", exp, roll_boundary(exp, days_before)))
    out.sort(key=lambda t: t[2])
    start_ts, end_ts = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    # first contract whose roll is after `start`; last one is the first whose previous roll is >= end
    first = next(i for i, c in enumerate(out) if c[2] > start_ts)
    last = next(i for i, c in enumerate(out) if c[2] > end_ts)
    return out[first : last + 1]


def stitch_back_adjusted(frames: dict[str, pd.DataFrame], calendar) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Stitch per-contract 1-min frames into one back-adjusted series.

    frames:   {yyyymm: DataFrame(index=UTC DatetimeIndex, cols open/high/low/close/volume)}
    calendar: output of contract_calendar (ordered).
    Difference (Panama) adjustment: at each roll, older prices are shifted by
    (new close - old close) at the last timestamp before the roll where both traded.
    The most recent contract is left unadjusted. Returns (series, roll_log).
    """
    months = [c[0] for c in calendar]
    missing = [m for m in months if m not in frames or frames[m].empty]
    if missing:
        raise ValueError(f"no data for contracts: {missing}")

    bounds = [c[2] for c in calendar]
    gaps, log = [], []
    for i in range(len(months) - 1):
        old, new, b = frames[months[i]], frames[months[i + 1]], bounds[i]
        common = old.index.intersection(new.index)
        common = common[common < b]
        if len(common) == 0:
            raise ValueError(f"no overlapping bars before roll {b} between {months[i]} and {months[i+1]}")
        t = common[-1]
        gap = float(new.at[t, "close"] - old.at[t, "close"])
        gaps.append(gap)
        log.append({"from": months[i], "to": months[i + 1], "roll_ts": b, "ref_ts": t, "gap": gap})

    segs = []
    for i, m in enumerate(months):
        lo = bounds[i - 1] if i > 0 else None
        hi = bounds[i] if i < len(months) - 1 else None
        f = frames[m]
        mask = pd.Series(True, index=f.index)
        if lo is not None:
            mask &= f.index >= lo
        if hi is not None:
            mask &= f.index < hi
        seg = f.loc[mask].copy()
        adj = sum(gaps[i:])  # sum of gaps from this roll forward to the latest contract
        seg["raw_close"] = seg["close"]
        seg[OHLC] = seg[OHLC] + adj
        seg["contract"] = m
        seg["adjustment"] = adj
        segs.append(seg)
    series = pd.concat(segs).sort_index()
    series = series[~series.index.duplicated(keep="last")]
    return series, pd.DataFrame(log)
