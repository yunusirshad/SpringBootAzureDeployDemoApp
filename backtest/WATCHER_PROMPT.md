**Prompt:**

Update the Watcher rules so the Watcher uses my FVG day-trade rules below, plus my LIQ (liquidity) levels. Long only, day trades only, 15m bars, times in New York. Don't place any orders: the Watcher only watches and alerts.

**A. BUY setups** (ported from my Pine indicator `FVG.pine`, default settings). Each BUY is tagged with its setup.

1. **FVG Bull Zone.** Price enters a bullish FVG zone that the indicator draws.
   - Zones come from 15m, 1H, 4H and D fair value gaps that overlap (×2 or more), or from the best single gap (×1) if a side has no ×2 zone.
   - Gaps are dropped when they are smaller than 0.25 × ATR(14), older than 100 candles, more than 80% absorbed, or closed through.
   - Only the strongest 2 zones count.
   - The zone must be in DISCOUNT, below the 50% of the strong/weak high–low swing range (swing length 50).
   - Stop = zone low − 0.5 × ATR(14), rounded down to the cent.
2. **Strong LOW.** In an uptrend, price trades down to the STRONG LOW. Stop = strong low − 0.5 × ATR(14), rounded down to the cent.
3. **Entry and tie-break.** Entry = the close of the signal bar. If both setups fire on one bar, take the FVG Bull Zone.

**B. Filters.** Skip the BUY, and say why, when any of these is true:

1. **Time window.** The entry time (the signal bar's close) is outside 9:45–14:30. On half days (Nov 27, Dec 24) the window ends at 11:30.
2. **Max 2 a day.** That ticker already had 2 BUYs today.
3. **One open trade.** A BUY on that ticker is still open.
4. **Market weak.** SPY, QQQ and IWM are ALL below their session VWAP (from 9:30) on the signal bar. The label is "SKIP · market weak".
5. **One ticker a day.** Another ticker already gave today's first BUY. Only the first ticker to BUY each day is traded, and a BUY skipped by a filter doesn't use up the day.
6. **Bad stop.** Entry − stop ≤ 0, or the size works out to 0 shares. The label is "SKIP · bad stop".

**C. Sizing.** $10,000 capital, capped at $200 risk.

```
risk = entry - stop
capSh = 10000 / entry
riskSh = 200 / risk + 1e-9
byRisk = riskSh < capSh
raw = min(capSh, riskSh)
if raw < 100: shares = floor(raw)
elif byRisk: shares = floor(raw / 100) * 100
else: shares = round(raw / 100) * 100
```

**D. Exits**

1. **T1.** At 2R (entry + 2 × risk), sell half and move the stop to breakeven.
2. **Breakeven at +1R.** Once price reaches +1R, move the stop to breakeven, starting from the next bar.
3. **Stop first.** If a bar hits both the stop and a target, count the stop. A gap below the stop fills at the open.
4. **End of day.** Sell the rest at 15:50, using the open of the 15:45 bar. On half days, use the open of the 12:45 bar.
5. **No market filter on exits.** The market filter never blocks an exit.

**E. LIQ (liquidity) levels.** These are the "LIQ @ price" lines from my chart: unswept swing highs and lows and equal highs/lows that price hasn't traded through. Use them as follows:

1. **Room to run.** Skip a BUY when the nearest LIQ above the entry is less than 1R away (target likely to stall). The label is "SKIP · LIQ <price> too close".
2. **T1 at LIQ.** If the nearest LIQ above is between 1R and 2R, take the T1 half just below that LIQ (one tick under) instead of at 2R. Then move the stop to breakeven as usual.
3. **Stop below LIQ.** If a LIQ below the entry is within 0.5 × ATR(14) under the stop, move the stop to 0.5 × ATR(14) below that LIQ, so a sweep of the level doesn't stop me out. Then re-size with section C. If the new size is 0, skip the BUY with "SKIP · bad stop".
4. **LIQ sweep.** When price sweeps a LIQ below (trades under it) and the bar closes back above it, mark the BUY "LIQ sweep ✓" in the alert. This is information only; it doesn't change the size.
5. **Swept levels.** Once a LIQ is swept (price traded through it), stop using it.

**F. Alerts and labels**

- **BUY:** `BUY <shares> sh @ <entry> · stop <stop> · T1 <price> (2R or LIQ) · risk $<shares × risk> · <$200 risk cap | full $10k> · <setup>`.
- **SELL:** `SELL <shares> sh @ <price> · <T1 / LIQ T1 / breakeven stop / stop / 15:50 exit> · trade P/L $<…>`.
- **Skips:** every skipped BUY gets a gray SKIP label naming the rule that blocked it.

**G. Check against the baseline.** Without the LIQ rules (section E), these rules gave 2 trades, 2 wins, +$262.03 on EVLV and ARLO from Nov 20 to Dec 14, 2026 (15m, Yahoo data). Run the same period with section E on and report:

- trades, wins, win %, total P&L, average win, average loss, worst trade and max drawdown, with and without E;
- which signals each LIQ rule removed or changed, and whether each would have won or lost.

Say plainly that 4 weeks on 2 tickers is a small sample.
