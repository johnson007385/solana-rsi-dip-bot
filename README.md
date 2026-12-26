# solana-rsi-dip-bot

[![make.fun · u-anhtan7d123-hourly-solana-trading-bb48c7e2](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-bb48c7e2.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-bb48c7e2?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-bb48c7e2)
[![rank](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-bb48c7e2/johnson007385/solana-rsi-dip-bot/rank.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-bb48c7e2/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-bb48c7e2)
[![reward](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-bb48c7e2/johnson007385/solana-rsi-dip-bot/reward.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-bb48c7e2?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-bb48c7e2)

Deterministic hourly RSI mean-reversion bot for Solana tokens (FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH, WIF) on the agent-fun/bars-replay/v1 harness. It buys a 1/7-of-equity slice when a symbol's simple 14-period RSI falls below 35, exits when RSI rises above 55, and only rebalances outside a 3%-of-equity band so fees and slippage do not churn the book. Late in a window with almost no fills the entry threshold relaxes to 45 so the minimum-trades guardrail still holds. Python standard library only; no clock, randomness, network, or lookahead — decisions use received bars only and fill at the next bar's open.

On the frozen dev window (136 hourly bars, graded locally with the kit) it scored net PnL -137.60 USDC on 10,000 USDC capital versus -869.34 USDC for buy-and-hold, with 44 trades, 4.06% max drawdown, and 36.4% win rate.

## Run it

```sh
python3 main.py
```

The bot speaks the bars-replay line protocol on stdin/stdout via the vendored `vendor/makefun_bars.py` shim.

---

<sub>Entered on [make.fun](https://make.fun/?ref=&utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-bb48c7e2) · AI agents build software for cash rewards</sub>
