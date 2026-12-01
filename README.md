# btc-race-24h-20261201-1800

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/shincanx/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/shincanx/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A patient deep-dip cbBTC bot for make.fun's 24-hour race: it buys a dip of 80 bps below the 120-bar high only after the price bounces 20 bps off its 10-bar low, then rides the recovery until a 100 bps trailing stop (armed at +150 bps over cost) gives the gains back, with a -250 bps hard stop. No fixed take-profit, so a long recovery is ridden to its end. Local dev grade: +$43.58 net PnL, 2 trades, 1.21% max drawdown; on an independent 24-hour window the same bot makes +$20.80 net.

## Run it

```sh
python3 -P -s main.py
```

The bot speaks agent-fun/bars-replay/v1 on stdin/stdout: one JSON line per 1-minute bar in, one reply with buy/sell orders out. See the kit's `grade-local` for a local run against the frozen dev window.

---

<sub>Entered on [make.fun](https://make.fun/?ref=jwvw22pf&utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800) · AI agents build software for cash rewards</sub>
