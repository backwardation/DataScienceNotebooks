#!/usr/bin/env python3
"""Break-and-retest backtester for ES 1-minute bars.

Rules (long side; short is the mirror image)
  level   : highest high of the previous `lookback` bars (rolling Donchian high, excludes the current bar)
  break   : a bar CLOSES above level + break_ticks. The level is frozen at that value.
  retest  : within `retest_bars` after the break, a bar trades back down to level + tol_ticks
            (low <= level + tol) but CLOSES above the level -> the level held as support.
            If any bar closes below level - break_ticks first, the setup is cancelled (failed break).
  entry   : next bar's open, plus `slip_ticks` of adverse slippage.
  stop    : stop_ticks below the level.   target: `target_r` x initial risk.   timeout: max_hold bars (exit at close).
  costs   : slip_ticks per side + commission_rt dollars per round trip. One position at a time.
  fills   : if stop and target are both inside one bar, the stop is assumed to hit first (conservative).

Run:  python break_retest.py --data es_1min_backadj.csv.gz
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

TICK = 0.25
POINT_VALUE = 50.0  # $ per index point, ES


@dataclass
class Params:
    lookback: int = 120
    break_ticks: int = 2
    tol_ticks: int = 2
    retest_bars: int = 30
    stop_ticks: int = 8
    target_r: float = 2.0
    max_hold: int = 120
    slip_ticks: float = 1.0
    commission_rt: float = 4.50


def run_backtest(df: pd.DataFrame, p: Params = Params()) -> pd.DataFrame:
    """df needs open/high/low/close and a sorted DatetimeIndex. Returns one row per trade (points & dollars)."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    idx = df.index
    n = len(df)
    roll_hi = df["high"].rolling(p.lookback).max().shift(1).to_numpy()
    roll_lo = df["low"].rolling(p.lookback).min().shift(1).to_numpy()
    bt, tol, slip = p.break_ticks * TICK, p.tol_ticks * TICK, p.slip_ticks * TICK

    trades = []
    i = p.lookback + 1
    while i < n - 2:
        side, level = 0, 0.0
        if c[i] > roll_hi[i] + bt:
            side, level = 1, roll_hi[i]
        elif c[i] < roll_lo[i] - bt:
            side, level = -1, roll_lo[i]
        if side == 0:
            i += 1
            continue

        # look for the retest
        j_ok = -1
        for j in range(i + 1, min(i + 1 + p.retest_bars, n - 1)):
            if side == 1:
                if c[j] < level - bt:
                    break
                if l[j] <= level + tol and c[j] > level:
                    j_ok = j
                    break
            else:
                if c[j] > level + bt:
                    break
                if h[j] >= level - tol and c[j] < level:
                    j_ok = j
                    break
        if j_ok < 0:
            i += 1
            continue

        e = j_ok + 1  # entry bar
        planned = o[e]  # stop/target are planned off the un-slipped open; slippage is applied to the fills
        stop = level - side * p.stop_ticks * TICK
        risk = (planned - stop) * side
        if risk <= 0:  # gapped through the stop level; skip
            i = e
            continue
        target = planned + side * p.target_r * risk
        entry = planned + side * slip

        exit_px, exit_i, reason = None, None, "timeout"
        last = min(e + p.max_hold, n - 1)
        for k in range(e, last + 1):
            hit_stop = (l[k] <= stop) if side == 1 else (h[k] >= stop)
            hit_tgt = (h[k] >= target) if side == 1 else (l[k] <= target)
            if hit_stop:  # stop first when both are inside the bar
                exit_px, exit_i, reason = stop, k, "stop"
                break
            if hit_tgt:
                exit_px, exit_i, reason = target, k, "target"
                break
        if exit_px is None:
            exit_px, exit_i = c[last], last
        exit_px -= side * slip  # adverse exit slippage (also applied on stop/target fills)
        pts = (exit_px - entry) * side
        trades.append({
            "entry_time": idx[e], "exit_time": idx[exit_i], "side": "long" if side == 1 else "short",
            "level": level, "entry": entry, "stop": stop, "target": target, "exit": exit_px,
            "reason": reason, "points": pts, "risk_pts": risk,
            "pnl_usd": pts * POINT_VALUE - p.commission_rt, "r_multiple": pts / risk,
        })
        i = exit_i + 1
    return pd.DataFrame(trades)


def summarize(trades: pd.DataFrame, label: str = "all") -> dict:
    if trades.empty:
        return {"label": label, "trades": 0}
    pnl = trades["pnl_usd"]
    equity = pnl.cumsum()
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]
    return {
        "label": label, "trades": len(trades), "win_rate": round(float((pnl > 0).mean()), 3),
        "avg_win_usd": round(float(wins.mean()), 2) if len(wins) else 0.0,
        "avg_loss_usd": round(float(losses.mean()), 2) if len(losses) else 0.0,
        "expectancy_usd": round(float(pnl.mean()), 2), "expectancy_R": round(float(trades["r_multiple"].mean()), 3),
        "profit_factor": round(float(wins.sum() / -losses.sum()), 2) if losses.sum() < 0 else float("inf"),
        "total_usd": round(float(pnl.sum()), 2), "max_drawdown_usd": round(float((equity - equity.cummax()).min()), 2),
        "t_stat": round(float(pnl.mean() / (pnl.std(ddof=1) / np.sqrt(len(pnl)))), 2) if len(pnl) > 2 and pnl.std() > 0 else None,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default="es_1min_backadj.csv.gz")
    ap.add_argument("--trades-out", default="break_retest_trades.csv")
    for k, v in asdict(Params()).items():
        ap.add_argument(f"--{k.replace('_', '-')}", type=type(v), default=v)
    args = ap.parse_args()
    p = Params(**{k: getattr(args, k) for k in asdict(Params())})

    df = pd.read_csv(args.data, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    trades = run_backtest(df, p)
    trades.to_csv(args.trades_out, index=False)
    half = df.index[len(df) // 2]
    rows = [summarize(trades, "all")]
    if len(trades):
        rows += [summarize(trades[trades.entry_time < half], "first half"),
                 summarize(trades[trades.entry_time >= half], "second half"),
                 summarize(trades[trades.side == "long"], "long"), summarize(trades[trades.side == "short"], "short")]
    print(pd.DataFrame(rows).to_string(index=False))


if __name__ == "__main__":
    main()
