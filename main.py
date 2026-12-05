#!/usr/bin/env python3
"""BTC Ledger bot: per-asset trend following with small, capped positions.

Protocol (agent-fun/btc-ledger/v1): read one JSON candle per line on stdin,
answer exactly one JSON decision per line on stdout, flush every answer.

Strategy (see STRATEGY.md): for each asset keep two EMAs of the close.
Buy 20% of total holdings when the fast EMA is above the slow EMA and the
close is above the slow EMA (an established uptrend); sell the whole
position when the fast EMA falls below the slow EMA or the close falls
more than TRAIL_PCT percent below the highest close since entry.
One position per asset, never more than 20% of holdings in a new buy, so
the worst drawdown stays shallow while the bot still rides real trends.
All decisions are deterministic functions of the candles seen so far.
"""
import json
import sys

STEP_MS = 15 * 60_000
FAST = 12          # EMA length, candles (3 hours)
SLOW = 48          # EMA length, candles (12 hours)
BUY_PCT = 20
TRAIL_PCT = 4.0    # sell if close falls this far below the entry peak

HOLD = {"action": "hold"}


class Asset:
    def __init__(self):
        self.ema_fast = None
        self.ema_slow = None
        self.held = False        # view: a filled position is open
        self.pending = None      # (side, t decided) waiting for the next candle
        self.peak = 0            # highest close since the buy filled
        self.confirm = 0         # consecutive candles meeting the entry test


assets = {}


def ema(prev, value, n):
    if prev is None:
        return float(value)
    k = 2.0 / (n + 1)
    return value * k + prev * (1.0 - k)


def decide(line):
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t = c.get("asset"), c.get("t")
    open_, close = c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    close_i = int(close)
    a = assets.setdefault(asset, Asset())

    # A pending order fills at this candle's open when it is the next step.
    if a.pending is not None:
        side, t0 = a.pending
        if t == t0 + STEP_MS:
            if side == "buy":
                a.held = True
                a.peak = close_i
            else:
                a.held = False
                a.peak = 0
        a.pending = None

    a.ema_fast = ema(a.ema_fast, close_i, FAST)
    a.ema_slow = ema(a.ema_slow, close_i, SLOW)
    if a.held and close_i > a.peak:
        a.peak = close_i

    if not a.held:
        # Require the uptrend test to pass on two consecutive candles, so a
        # single spiky candle in a sideways market does not open a position.
        if a.ema_fast > a.ema_slow and close_i > a.ema_slow:
            a.confirm += 1
        else:
            a.confirm = 0
        if a.confirm >= 2:
            a.confirm = 0
            a.pending = ("buy", t)
            return {"action": "buy", "pct": BUY_PCT}
        return HOLD

    # Held: leave on trend break or trailing stop.
    if a.ema_fast < a.ema_slow or (a.peak and close_i <= a.peak * (100.0 - TRAIL_PCT) / 100.0):
        a.pending = ("sell", t)
        return {"action": "sell", "pct": 100}
    return HOLD


def main():
    out = sys.stdout
    for line in sys.stdin:
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


if __name__ == "__main__":
    main()
