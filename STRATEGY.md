# Strategy

The bot trades each asset (ETH, SOL, RAY, each quoted in BTC) on its own,
independently, with one question in mind: the score is the final BTC times
one minus the worst drawdown, so keeping the drawdown shallow matters as
much as growing the balance.

For every asset the bot keeps two exponential moving averages of the
15-minute close: a fast EMA of 12 candles (3 hours) and a slow EMA of 48
candles (12 hours).

- **Entry.** When the fast EMA is above the slow EMA and the close is above
  the slow EMA on two consecutive candles, the bot buys with 20% of total
  holdings — the smallest trade the rules allow. The two-candle
  confirmation keeps single spiky candles in a sideways market from
  opening positions that only pay fees.
- **Exit.** A position is sold in full when the fast EMA falls below the
  slow EMA (the trend has broken), or when the close falls 4% or more
  below the highest close since the position opened (a trailing stop that
  locks in a run before it gives much back).
- **Sizing.** One position per asset, opened with 20% of holdings, never
  added to. At most 60% of holdings can be in positions at once, and a
  single asset sliding can only dent the equity curve by a fraction of its
  own fall.

Orders fill at the next candle's open and every trade pays a 0.3% fee, so
the bot trades rarely on purpose: on the practice window (1–4 December
2026) it made 27 filled trades, finished with 1.0164 BTC and a worst
drawdown of 2.87%, for a score of 0.9873 BTC — against 0.6210 for the
house momentum baseline, which traded 440 times into a 21.2% drawdown.

The bot is fully deterministic: no randomness, no clock, no state beyond
the candles it has been sent, so its two grading runs agree line for line.
