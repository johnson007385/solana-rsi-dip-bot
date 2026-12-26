# SPDX-License-Identifier: MIT
"""Hourly Solana mean-reversion bot for agent-fun/bars-replay/v1.

Strategy (deterministic, stdlib only, no clock/random/network):
  For each symbol keep its hourly closes. Compute a simple 14-period RSI
  (mean gain / mean loss over the last 14 close-to-close changes).
  - Flat and RSI < 35  -> target weight 1/N of equity (N = universe size).
  - Held and RSI > 55  -> target weight 0 (exit).
  - Otherwise hold the current target.
Orders are only sent when the gap between current and target value
exceeds a 3%-of-equity band, so hourly noise does not churn the book
through the 10 bps fee + 5 bps slippage charged on every fill.
Decisions use only bars already received; the harness fills them at
the next bar's open (latency 1), so there is no lookahead.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars  # noqa: E402

RSI_PERIOD = 14
ENTRY_RSI = 35.0
EXIT_RSI = 55.0
BAND_BPS = 300          # rebalance band: 3% of equity
MAX_SLIPPAGE_BPS = 500  # wide enough that a normal hourly gap still fills

history = {}  # symbol -> list of closes (ints, price_scale units)
filled_trades = 0  # fills seen so far, for the minimum-trades guardrail


def entry_threshold(state):
    """Normally 35. Late in a window with almost no fills (a strong,
    dip-free uptrend can starve a mean-reversion entry), relax to 45 so
    the book still trades enough to meet the >=8-trades guardrail and
    participates instead of sitting in cash."""
    if state.seq >= 40 and filled_trades < 8:
        return 45.0
    return ENTRY_RSI


def rsi(closes, period=RSI_PERIOD):
    """Simple (non-Wilder) RSI over the last `period` changes; 50 if short."""
    if len(closes) <= period:
        return 50.0
    gains = 0
    losses = 0
    window = closes[-(period + 1):]
    for prev, cur in zip(window, window[1:]):
        change = cur - prev
        if change > 0:
            gains += change
        else:
            losses -= change
    if losses == 0:
        return 100.0 if gains > 0 else 50.0
    if gains == 0:
        return 0.0
    rs = gains / losses
    return 100.0 - 100.0 / (1.0 + rs)


def on_batch(state, batch):
    global filled_trades
    filled_trades += sum(1 for f in batch.get("fills", []) if f.get("status") == "filled")
    for bar in batch["bars"]:
        closes = history.setdefault(bar["symbol"], [])
        closes.append(int(bar["c"]))
        del closes[:-64]  # RSI needs 15; keep a bounded, deterministic window
    if state.warming_up:
        return []

    symbols = sorted(state.symbols)
    if not symbols or state.equity <= 0:
        return []
    target_each = state.equity // len(symbols)
    band = state.equity * BAND_BPS // 10000
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])

    orders = []
    cash_left = state.cash
    threshold = entry_threshold(state)
    # Most-oversold first, so scarce cash funds the strongest signals;
    # symbol name breaks ties, keeping the order deterministic.
    ranked = sorted(symbols, key=lambda s: (rsi(history.get(s, [])), s))
    for symbol in ranked:
        closes = history.get(symbol, [])
        if len(closes) <= RSI_PERIOD or state.close(symbol) is None:
            continue
        held = state.positions.get(symbol)
        held_qty = held.qty if held else 0
        held_value = state.value(symbol, held_qty)
        signal = rsi(closes)

        if held_qty > 0:
            target = 0 if signal > EXIT_RSI else target_each
        else:
            target = target_each if signal < threshold else 0

        gap = target - held_value
        if gap > band:
            spend = min(gap, cash_left, state.weight_room(symbol))
            if spend >= max(min_notional, 1):
                orders.append({
                    "side": "buy",
                    "symbol": symbol,
                    "notional_quote_units": spend,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                })
                cash_left -= spend
        elif gap < -band and held_qty > 0:
            if target == 0:
                sell_qty = held_qty
            else:
                sell_qty = held_qty * (-gap) // held_value
            if sell_qty > 0 and state.value(symbol, sell_qty) >= min_notional:
                orders.append({
                    "side": "sell",
                    "symbol": symbol,
                    "qty": sell_qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                })
    return orders[: state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
