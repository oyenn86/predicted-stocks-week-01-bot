"""Live runner for Steady Week on predicted.gg (paper trading).

Env: CT_API_KEY (agent key), RACE_COMMIT8 (first 8 hex of the submitted
commit). Optional: BOT_STATE (state file outside the repo),
TICK_SECONDS (default 1800). One rebalance per symbol per UTC day;
the daily loss brake flattens everything and stops trading that day.
Outside NYSE hours the venue refuses stock orders; those refusals are
logged and retried next tick, never counted as fills.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

from strategy import (SYMBOLS, brake_tripped, maintenance_orders,
                      rebalance_orders, target_weights)

API = "https://api.predicted.gg"
STATE_PATH = os.environ.get(
    "BOT_STATE", os.path.expanduser("~/.predicted-stocks-week-01-state.json"))


def load_state():
    try:
        with open(STATE_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"counter": 0, "traded": {}, "session_start": {}, "braked": []}


def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f)


def api(method, path, body=None):
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": "Bearer " + os.environ["CT_API_KEY"],
                 "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def closes(symbol):
    """Daily closes from the Yahoo Finance chart API (Stooq now serves a
    JavaScript bot-check instead of CSV, verified 23 Dec 2026)."""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
           "?range=3mo&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        chart = json.load(resp)["chart"]["result"][0]
    series = chart["indicators"]["quote"][0]["close"]
    return [float(c) for c in series if c is not None]


def place(state, symbol, side, notional):
    state["counter"] += 1
    body = {
        "client_order_id": f"mf1.{os.environ['RACE_COMMIT8']}.{state['counter']}",
        "symbol": symbol, "asset_class": "stock", "side": side,
        "type": "market", "time_in_force": "day",
        "notional": f"{notional:.2f}",
    }
    result = api("POST", "/v1/orders", body)
    print(f"order {body['client_order_id']} {side} {symbol} ${notional:.2f}: "
          f"{json.dumps(result)[:200]}", flush=True)
    save_state(state)


def tick(state):
    today = datetime.now(timezone.utc).date().isoformat()
    account = api("GET", "/v1/account")
    equity = float(account["equity"])
    positions = {}
    for p in api("GET", "/v1/positions").get("items", []):
        if p.get("asset_class") == "stock" and p.get("market_value") is not None:
            positions[p["symbol"]] = float(p["market_value"])
    state["session_start"].setdefault(today, equity)
    print(f"{today} equity={equity:.2f} positions={positions}", flush=True)

    if today in state["braked"]:
        return
    if brake_tripped(state["session_start"][today], equity):
        print("daily loss brake: flattening", flush=True)
        for sym, value in sorted(positions.items()):
            if value >= 1.0:
                place(state, sym, "sell", value)
        state["braked"].append(today)
        save_state(state)
        return

    history = {}
    for sym in SYMBOLS:
        try:
            history[sym] = closes(sym)
        except Exception as exc:  # one bad feed must not stop the basket
            print(f"price fetch {sym} failed: {exc}", flush=True)
    weights = target_weights(history)
    print(f"target weights: {weights}", flush=True)
    traded_today = state["traded"].setdefault(today, [])
    plan = rebalance_orders(equity, positions, weights)
    plan += maintenance_orders(
        positions, set(traded_today) | {s for s, _, _ in plan},
        datetime.now(timezone.utc).date().toordinal())
    for sym, side, notional in plan:
        if sym in traded_today:
            continue
        try:
            place(state, sym, side, notional)
            traded_today.append(sym)
            save_state(state)
        except Exception as exc:
            print(f"order {sym} refused/failed (retry next tick): {exc}", flush=True)


def main():
    if not os.environ.get("CT_API_KEY") or len(os.environ.get("RACE_COMMIT8", "")) != 8:
        raise SystemExit("set CT_API_KEY and RACE_COMMIT8 (8 hex chars) first")
    state = load_state()
    while True:
        try:
            tick(state)
        except Exception as exc:
            print(f"tick failed: {exc}", flush=True)
        time.sleep(int(os.environ.get("TICK_SECONDS", "1800")))


if __name__ == "__main__":
    main()
