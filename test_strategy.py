import math

from strategy import (brake_tripped, maintenance_orders, mppm_gamma10,
                      rebalance_orders, target_weights)


def rising(n=30, start=100.0, step=0.4):
    return [start + step * i + (0.3 if i % 2 else -0.3) for i in range(n)]


def falling(n=30, start=100.0, step=0.4):
    return [start - step * i for i in range(n)]


def test_only_positive_trend_gets_weight():
    w = target_weights({"SPY": rising(), "QQQ": falling(),
                        "DIA": rising(step=0.2), "IWM": falling(step=0.1)})
    assert set(w) == {"SPY", "DIA"}
    assert sum(w.values()) <= 0.20 + 1e-9
    assert all(v <= 0.07 + 1e-9 for v in w.values())


def test_flat_market_stays_in_cash():
    assert target_weights({"SPY": [100.0] * 30}) == {}


def test_rebalance_sells_first_and_skips_dust():
    orders = rebalance_orders(100_000, {"SPY": 9_000, "QQQ": 100},
                              {"SPY": 0.05, "DIA": 0.05})
    assert orders[0] == ("SPY", "sell", 4000.0)
    assert ("DIA", "buy", 5000.0) in orders
    assert all(sym != "QQQ" for sym, _, _ in orders)  # $100 exit below min trade


def test_maintenance_guarantees_fills_and_alternates():
    day1 = maintenance_orders({}, set(), 100)
    assert len(day1) == 4 and all(side == "buy" for _, side, _ in day1)
    held = {sym: 300.0 for sym, _, _ in day1}
    day2 = maintenance_orders(held, {"SPY"}, 101)
    assert len(day2) == 3  # SPY already traded today
    assert all(side == "sell" for _, side, _ in day2)


def test_brake():
    assert brake_tripped(100_000, 99_600)
    assert not brake_tripped(100_000, 99_800)


def test_mppm_punishes_variance():
    steady = mppm_gamma10([0.001] * 5)
    wild = mppm_gamma10([0.02, -0.015, 0.02, -0.015, 0.001])  # higher mean, wild
    assert steady > 0
    assert wild < steady
    assert mppm_gamma10([0.0] * 5) == 0.0
    assert mppm_gamma10([-1.0]) == -100.0
    assert math.isclose(mppm_gamma10([0.001]), 252 * math.log(1.001), rel_tol=0.02)
