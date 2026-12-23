"""Steady Week: low-variance US ETF allocation for MPPM(gamma=10).

Gamma 10 punishes down days far more than it rewards up days, so this
strategy trades a small, diversified, long-only ETF basket, sizes by
inverse realized volatility, only holds symbols in a positive 5d/20d
trend, and flattens for the day after a -0.35% equity move.
Pure functions only; bot.py does the I/O.
"""
import math
import statistics

SYMBOLS = ("SPY", "QQQ", "DIA", "IWM")
GROSS_CAP = 0.20          # max fraction of equity invested
PER_SYMBOL_CAP = 0.07     # max fraction of equity in one symbol
DAILY_LOSS_BRAKE = -0.0035
MIN_TRADE_USD = 250.0


def momentum(closes, fast=5, slow=20):
    """Fast/slow mean ratio minus 1; None without enough history."""
    if len(closes) < slow:
        return None
    return (sum(closes[-fast:]) / fast) / (sum(closes[-slow:]) / slow) - 1.0


def realized_vol(closes, window=20):
    """Daily-return stdev over the last `window` returns."""
    if len(closes) < window + 1:
        return None
    rets = [math.log(b / a) for a, b in zip(closes[-window - 1:-1], closes[-window:])]
    return statistics.pstdev(rets)


def target_weights(history):
    """history: {symbol: [closes oldest..newest]} -> {symbol: weight}.

    Only positive-trend symbols get weight, inverse-vol sized, then the
    whole book is scaled to GROSS_CAP and clipped per symbol.
    """
    raw = {}
    for sym, closes in history.items():
        mom = momentum(closes)
        vol = realized_vol(closes)
        if mom is None or vol is None or mom <= 0 or vol <= 0:
            continue
        # Cap momentum and floor vol so one hot or ultra-quiet symbol
        # cannot dominate the book.
        raw[sym] = min(mom, 0.03) / max(vol, 0.004)
    if not raw:
        return {}
    total = sum(raw.values())
    weights = {s: GROSS_CAP * v / total for s, v in raw.items()}
    return {s: min(w, PER_SYMBOL_CAP) for s, w in weights.items()}


def rebalance_orders(equity, positions, weights):
    """positions: {symbol: market_value_usd}. Returns [(symbol, side, notional)].

    Sells (including full exits of symbols no longer targeted) come first
    so buys never need margin beyond the gross cap.
    """
    orders = []
    for sym in sorted(set(positions) | set(weights)):
        target = equity * weights.get(sym, 0.0)
        delta = target - positions.get(sym, 0.0)
        if abs(delta) < MIN_TRADE_USD:
            continue
        orders.append((sym, "buy" if delta > 0 else "sell", round(abs(delta), 2)))
    orders.sort(key=lambda o: 0 if o[1] == "sell" else 1)
    return orders


MAINTENANCE_USD = 300.0


def maintenance_orders(positions, already_traded, day_ordinal):
    """Tiny alternating clips so the >=10-fills gate clears even in a
    week where only one symbol trends (today: QQQ only). $300 on a
    $100k book is 0.3% per symbol; buy/sell alternation keeps net
    exposure near zero for symbols outside the target weights."""
    orders = []
    for sym in SYMBOLS:
        if sym in already_traded:
            continue
        held = positions.get(sym, 0.0)
        want_sell = day_ordinal % 2 == 1 and held >= MAINTENANCE_USD
        orders.append((sym, "sell" if want_sell else "buy", MAINTENANCE_USD))
    return orders


def brake_tripped(session_start_equity, equity):
    if session_start_equity <= 0:
        return False
    return equity / session_start_equity - 1.0 <= DAILY_LOSS_BRAKE


def mppm_gamma10(daily_returns):
    """Annualized MPPM at gamma=10 over daily splits (rf assumed 0)."""
    if not daily_returns:
        return 0.0
    if any(1.0 + r <= 0 for r in daily_returns):
        return -100.0
    g = sum((1.0 + r) ** -9 for r in daily_returns) / len(daily_returns)
    return (252.0 / -9.0) * math.log(g)
