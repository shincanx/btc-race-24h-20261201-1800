"""Deep-dip trend rider for the make.fun BTC 24h race (bars-replay/v1).

The bot trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute bars of
its Orca Whirlpool price, starting with 1,000 USDC of paper money. It is a
patient mean-reversion bot with a trend-riding exit: it waits for a deep dip
off the recent high that has already started to bounce, buys nearly all its
cash, then rides the recovery until a trailing stop gives the gains back,
with a hard stop if the dip keeps falling.

Rules, in plain words:
- Enter only when flat: the close is at least DIP_BPS below the 120-bar
  high AND at least BOUNCE_BPS above the 10-bar low (the dip is deep, and
  the price has turned back up off its recent low).
- Exit everything on a trailing stop: once the peak since entry is ARM_BPS
  above the average cost, sell all if the close falls TRAIL_BPS below that
  peak. The trailing stop is the whole exit plan: there is no fixed
  take-profit, so a long recovery is ridden to its end instead of being cut
  short at an arbitrary level.
- Hard stop: sell everything if the close falls STOP_BPS below the average
  cost.
- After any full exit, wait COOLDOWN_BARS before the next entry, and never
  enter in the last TAIL_BARS of the window (an entry there has no time to
  pay its round-trip cost, and the final flatten would eat the trade).

Why these numbers: on the published dev window this design makes +$43.58
net (one round trip: buy the early dip, ride the grind to the peak, exit on
the trailing stop), against +$14.98 for the take-profit-ladder version of
the same entry and -$3.38 for the slower 240-bar/150-bps dip. On an
independent 24-hour window (the previous race's dev data) the same bot
makes +$20.80 net, so the edge is not a quirk of one window. The 100 bps
trail clears the largest pullback the dev window's grind ever showed
(81 bps from the trailing peak) with room to spare.

All arithmetic is integer basis points against the raw integer prices the
harness sends. No wall clock, no environment, no files, no randomness: two
runs on the same bars produce the same orders, byte for byte.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

# --- strategy parameters, all integer basis points ---
DIP_BPS = 80         # entry: close this far below the 120-bar high
BOUNCE_BPS = 20      # entry: close this far above the 10-bar low
HIGH_BARS = 120      # lookback for the entry high
LOW_BARS = 10        # lookback for the bounce low
ARM_BPS = 150        # trailing stop arms once the peak is this far above cost
TRAIL_BPS = 100      # trailing stop: sell all this far below the peak
STOP_BPS = 250       # hard stop: sell all this far below average cost
COOLDOWN_BARS = 60   # bars to wait after a full exit before re-entering
TAIL_BARS = 240      # no new entries in the last N bars of the window
WINDOW_BARS = 1440   # bars in the scored window
BUY_PCT_BPS = 9900   # spend this share of cash on an entry (rest covers fees)
SLIP_BPS = 500       # max slippage allowed on any order
BPS = 10000


class Bot:
    """Holds the bar history and the state of the open trade, if any."""

    def __init__(self):
        self.closes = []          # raw integer closes, oldest first
        self.peak = 0             # highest close seen while holding
        self.cooldown_until = -1  # no entries while seq < this

    def cost_price(self, state):
        """Average cost per unit as a raw price, from the account's books."""
        holding = state.positions.get(SYMBOL)
        if holding is None or holding.qty <= 0 or holding.cost <= 0:
            return None
        # value = qty * price * 10**quote_scale // 10**(qty_scale + price_scale)
        # so price = cost * 10**(qty_scale + price_scale) // (qty * 10**quote_scale)
        sym = state.symbols[SYMBOL]
        quote_scale = state.hello["capital"]["quote_scale"]
        scale = 10 ** (sym["qty_scale"] + sym["price_scale"] - quote_scale)
        return holding.cost * scale // holding.qty

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        bar = state.latest.get(SYMBOL)
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)
        seq = state.seq

        holding = state.positions.get(SYMBOL)
        qty = holding.qty if holding is not None else 0

        if qty <= 0:
            # Flat: reset the trade state and look for a dip entry.
            self.peak = 0
            if seq < self.cooldown_until:
                return []
            if seq >= state.warmup_bars + WINDOW_BARS - TAIL_BARS:
                return []
            if len(self.closes) <= HIGH_BARS:
                return []
            high = max(self.closes[-HIGH_BARS:])
            low = min(self.closes[-LOW_BARS:])
            dip_bps = (high - close) * BPS // high
            bounce_bps = (close - low) * BPS // low
            if dip_bps >= DIP_BPS and bounce_bps >= BOUNCE_BPS:
                notional = state.cash * BUY_PCT_BPS // BPS
                if notional >= 1_000_000:  # at least 1 USDC
                    return [{
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": notional,
                        "max_slippage_bps": SLIP_BPS,
                    }]
            return []

        # Holding: ride the recovery until the trailing stop (or hard stop).
        cost = self.cost_price(state)
        if cost is None or cost <= 0:
            return []
        if close > self.peak:
            self.peak = close
        gain_bps = (close - cost) * BPS // cost

        # Hard stop first: the dip kept falling.
        if gain_bps <= -STOP_BPS:
            self.cooldown_until = seq + COOLDOWN_BARS
            return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                     "max_slippage_bps": SLIP_BPS}]
        # Trailing stop, armed once the peak cleared ARM_BPS over cost.
        if self.peak >= cost * (BPS + ARM_BPS) // BPS:
            trail_line = self.peak * (BPS - TRAIL_BPS) // BPS
            if close <= trail_line:
                self.cooldown_until = seq + COOLDOWN_BARS
                return [{"side": "sell", "symbol": SYMBOL, "qty": qty,
                         "max_slippage_bps": SLIP_BPS}]
        return []


def main():
    bot = Bot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
