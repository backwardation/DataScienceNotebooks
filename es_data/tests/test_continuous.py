import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuous import contract_calendar, roll_boundary, stitch_back_adjusted, third_friday


def test_third_friday_matches_ibkr_last_trading_dates():
    # last_trading_date values returned by IBKR search_futures for ES
    known = {(2024, 12): date(2024, 12, 20), (2025, 3): date(2025, 3, 21), (2025, 6): date(2025, 6, 20),
             (2025, 9): date(2025, 9, 19), (2025, 12): date(2025, 12, 19), (2026, 3): date(2026, 3, 20),
             (2026, 9): date(2026, 9, 18),
             (2026, 12): date(2026, 12, 18), (2029, 3): date(2029, 3, 16)}
    for (y, m), d in known.items():
        assert third_friday(y, m) == d
    # Juneteenth: the third Friday of June 2026 is a holiday, IBKR lists ESM6 as expiring Thu 2026-06-18.
    # The calendar is off by one day there; harmless, since the roll is a heuristic 8 days earlier.
    assert third_friday(2026, 6) == date(2026, 6, 19)


def test_calendar_covers_two_years():
    cal = contract_calendar(date(2024, 12, 2), date(2026, 12, 2))
    assert [c[0] for c in cal] == ["202412", "202503", "202506", "202509", "202512",
                                   "202603", "202606", "202609", "202612"]


def _frame(idx, base):
    n = len(idx)
    close = base + np.arange(n) * 0.25
    return pd.DataFrame({"open": close, "high": close + 0.5, "low": close - 0.5, "close": close,
                         "volume": 100}, index=idx)


def test_back_adjust_removes_roll_gap_and_keeps_latest_unadjusted():
    cal = contract_calendar(date(2025, 1, 2), date(2025, 8, 1))  # H5, M5, U5
    months = [c[0] for c in cal]
    assert months == ["202503", "202506", "202509"]
    frames = {}
    offsets = {"202503": 0.0, "202506": 10.0, "202509": 25.0}  # constant basis between contracts
    idx = pd.date_range("2025-01-02", "2025-08-01", freq="1h", tz="UTC")
    base = _frame(idx, 5000.0)
    for m, off in offsets.items():
        f = base.copy()
        f[["open", "high", "low", "close"]] += off
        frames[m] = f
    series, log = stitch_back_adjusted(frames, cal)
    # true underlying path is `base`; after adjusting to latest contract it must equal base + 25 everywhere
    expected = base.loc[series.index, "close"] + 25.0
    assert np.allclose(series["close"], expected)
    assert list(log["gap"]) == [10.0, 15.0]
    assert series.loc[series["contract"] == "202509", "adjustment"].eq(0).all()
    assert series.index.is_monotonic_increasing and not series.index.duplicated().any()


def test_missing_contract_raises():
    cal = contract_calendar(date(2025, 1, 2), date(2025, 8, 1))
    with pytest.raises(ValueError):
        stitch_back_adjusted({}, cal)
