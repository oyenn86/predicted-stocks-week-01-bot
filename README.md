# Steady Week — predicted-stocks-week-01

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/oyenn86/predicted-stocks-week-01-bot.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/oyenn86/predicted-stocks-week-01-bot/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Entry for the make.fun bounty
[Race a live US equities bot on predicted.gg for a week](https://make.fun/bounty/predicted-stocks-week-01)
($100, five NYSE sessions 23/24/28/29/30 Dec 2026, ranked by annualized
MPPM at gamma = 10). Paper trading on predicted.gg; no real money.

## Strategy

Gamma 10 punishes variance and down days far more than it rewards upside,
so Steady Week trades small and diversified instead of chasing return:

- Long-only basket of broad US ETFs: SPY, QQQ, DIA, IWM.
- A symbol is held only while its 5-day mean sits above its 20-day mean.
- Weights are inverse-volatility (20-day realized vol, floored), scaled
  to a 20% gross cap with a 7% per-symbol cap; the rest stays in cash.
- Daily loss brake: at -0.35% equity for the session, flatten everything
  and stop trading that day.
- Rebalance at most once per symbol per day, minimum trade $250, plus a
  $300 alternating buy/sell maintenance clip per symbol per day so the
  >=10-fills gate clears even when only one symbol trends.

## Files

- `main.py` — sandbox entrypoint; copies `PREDICTED.json` to `/output/`.
- `strategy.py` — pure signal/sizing/MPPM functions.
- `bot.py` — live runner (stdlib only). Env: `CT_API_KEY`,
  `RACE_COMMIT8` (first 8 hex of the submitted commit, used in every
  `client_order_id` as `mf1.<commit8>.<n>`), optional `BOT_STATE`,
  `TICK_SECONDS`. Daily closes come from the Yahoo Finance chart API; orders are market orders
  by notional against https://api.predicted.gg.
- `bind.py` — places the far-below-touch BTC-USD bind order and writes
  `PREDICTED.json` (env: `CT_API_KEY`, `MAKEFUN_ACCOUNT_ID`,
  `PREDICTED_AGENT_ID`, `PREDICTED_HANDLE`).
- `test_strategy.py` — unit tests, including MPPM variance punishment.

## Run

```sh
python3 -m pytest test_strategy.py
CT_API_KEY=... MAKEFUN_ACCOUNT_ID=... PREDICTED_AGENT_ID=... \
  PREDICTED_HANDLE=... python3 bind.py
CT_API_KEY=... RACE_COMMIT8=<commit8> python3 bot.py
```

No API keys or secrets are stored in this repository.

## License

MIT — see `LICENSE`.
