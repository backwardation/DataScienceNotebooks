import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from break_retest import Params, run_backtest, summarize

P = Params(lookback=5, break_ticks=2, tol_ticks=2, retest_bars=5, stop_ticks=8, target_r=2.0,
           max_hold=20, slip_ticks=0.0, commission_rt=0.0)


def bars(rows, start="2025-01-06 15:00"):
    """rows: (open, high, low, close). 5 flat warm-up bars at 100 are prepended (range 99.5-100.5 -> level 100.5)."""
    warm = [(100, 100.5, 99.5, 100)] * 6
    df = pd.DataFrame(warm + list(rows), columns=["open", "high", "low", "close"])
    df["volume"] = 1
    df.index = pd.date_range(start, periods=len(df), freq="1min", tz="UTC")
    return df


def test_long_break_retest_hits_target():
    # level=100.5. break: close 101.5 (> 100.5+0.5). retest: low 100.5 (<= level+0.5), close 101 (> level).
    # entry next open 101.0; stop = 100.5-2 = 98.5; risk 2.5; target = 101+5 = 106
    t = run_backtest(bars([
        (100.5, 101.6, 100.4, 101.5),   # break
        (101.5, 101.6, 100.5, 101.0),   # retest holds
        (101.0, 102.0, 100.9, 101.8),   # entry bar
        (101.8, 106.5, 101.7, 106.0),   # target
    ]), P)
    assert len(t) == 1
    r = t.iloc[0]
    assert (r.side, r.reason) == ("long", "target")
    assert r.entry == 101.0 and r.stop == 98.5 and r.target == 106.0
    assert np.isclose(r.points, 5.0) and np.isclose(r.r_multiple, 2.0) and np.isclose(r.pnl_usd, 250.0)


def test_long_stopped_out():
    t = run_backtest(bars([
        (100.5, 101.6, 100.4, 101.5), (101.5, 101.6, 100.5, 101.0),
        (101.0, 101.2, 98.0, 98.5),   # entry bar trades through the 98.5 stop
    ]), P)
    r = t.iloc[0]
    assert r.reason == "stop" and np.isclose(r.points, -2.5) and np.isclose(r.r_multiple, -1.0)


def test_stop_wins_when_stop_and_target_in_same_bar():
    t = run_backtest(bars([
        (100.5, 101.6, 100.4, 101.5), (101.5, 101.6, 100.5, 101.0),
        (101.0, 107.0, 98.0, 101.0),
    ]), P)
    assert t.iloc[0].reason == "stop"


def test_failed_break_cancels_setup():
    # break, then close back below level - break_ticks (100.0) before any retest -> no trade
    t = run_backtest(bars([(100.5, 101.6, 100.4, 101.5), (101.5, 101.5, 99.0, 99.5), (99.5, 101.0, 99.4, 100.9)]), P)
    assert t.empty


def test_no_retest_no_trade():
    rows = [(100.5, 101.6, 100.4, 101.5)] + [(102 + k, 103 + k, 101.9 + k, 102.5 + k) for k in range(8)]
    assert run_backtest(bars(rows), P).empty


def test_short_mirror():
    # warm-up low 99.5 -> level 99.5. break: close 98.5 (< 99.5-0.5). retest: high 99.5, close 99.0 (< level).
    # entry open 99.0; stop = 99.5+2 = 101.5; risk 2.5; target = 99-5 = 94
    t = run_backtest(bars([
        (99.5, 99.6, 98.4, 98.5), (98.5, 99.5, 98.4, 99.0),
        (99.0, 99.1, 97.0, 98.0), (98.0, 98.1, 93.5, 94.0)]), P)
    r = t.iloc[0]
    assert r.side == "short" and r.reason == "target" and np.isclose(r.points, 5.0)


def test_costs_applied_exactly():
    rows = [(100.5, 101.6, 100.4, 101.5), (101.5, 101.6, 100.5, 101.0),
            (101.0, 102.0, 100.9, 101.8), (101.8, 106.5, 101.7, 106.0)]
    gross = run_backtest(bars(rows), P).iloc[0]
    net = run_backtest(bars(rows), Params(**{**P.__dict__, "slip_ticks": 1.0, "commission_rt": 4.5})).iloc[0]
    # same planned stop/target; entry fills 0.25 worse and exit fills 0.25 worse => 0.5 pt = $25, plus $4.50
    assert (net.stop, net.target) == (gross.stop, gross.target)
    assert np.isclose(gross.pnl_usd - net.pnl_usd, 25.0 + 4.5)


def test_random_walk_has_no_edge_after_costs():
    rng = np.random.default_rng(0)
    n = 60_000
    close = 5000 + np.cumsum(rng.normal(0, 0.5, n)).round(2)
    close = np.round(close / 0.25) * 0.25
    op = np.r_[close[0], close[:-1]]
    hi = np.maximum(op, close) + np.abs(rng.normal(0, 0.25, n)).round(2)
    lo = np.minimum(op, close) - np.abs(rng.normal(0, 0.25, n)).round(2)
    df = pd.DataFrame({"open": op, "high": hi, "low": lo, "close": close, "volume": 1},
                      index=pd.date_range("2025-01-06", periods=n, freq="1min", tz="UTC"))
    s = summarize(run_backtest(df, Params()))
    assert s["trades"] > 50
    assert s["expectancy_usd"] < 0  # costs make a no-edge market lose money
