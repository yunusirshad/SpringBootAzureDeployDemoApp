# FVG.pine BUY signals: EVLV and ARLO backtest, exact port, versions 2–4 (analysis only, no orders)

**Result: 2 trades, 2 wins, +$262.03** for each of version 2 ($200 risk cap), 3 (+ market filter) and
4 (+ one ticker a day), on 15m bars, Nov 20 – Dec 14, 2026.

**Small sample: about 4 weeks (16 trading days) on 2 tickers, and only 2 trades.** That cannot tell a working setup
from luck. Treat it as a check that the rules work, not as evidence of an edge.

The indicator (`FVG.pine`) now runs these same rules, except "one ticker a day", which a single-chart indicator cannot
see (it did not change anything in this period).

## Results by version

| Version | Trades | Wins | Win % | Total P&L | Avg win | Avg loss | Worst trade | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 2 · $200 risk cap | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |
| 3 · + market filter | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |
| 4 · + one ticker a day | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |

## P&L by setup

| Version | Setup | Trades | Wins | Total P&L |
|---|---|---|---|---|
| 2 | FVG Bull Zone | 2 | 2 | $262.03 |
| 2 | Strong LOW | 0 | 0 | $0.00 |
| 3 | FVG Bull Zone | 2 | 2 | $262.03 |
| 3 | Strong LOW | 0 | 0 | $0.00 |
| 4 | FVG Bull Zone | 2 | 2 | $262.03 |
| 4 | Strong LOW | 0 | 0 | $0.00 |

## Trade list, version 4

| Date | Ticker | Setup | Entry | Shares | Stop | Exits | P&L |
|---|---|---|---|---|---|---|---|
| Nov 23 | EVLV | FVG Bull Zone (x1 15m) | 10:00 @ 3.93 | 1200 | 3.77 | time 15:45 @ 4.02 ×1200 | $102.00 |
| Nov 24 | EVLV | FVG Bull Zone (x3) | 09:45 @ 3.93 | 1300 | 3.78 | time 15:45 @ 4.05 ×1300 | $160.03 |

Exit times are bar start times (a stop or target hit inside the 15:00 bar shows as 15:00).

## Signals removed by the filters (sized as version 2, simulated alone)

None: the market filter and the one-ticker rule removed no signal with these settings.

## All raw signals in the period (before the time window and trade rules)

- ARLO: 0 bars signalled (0 FVG Bull Zone, 0 Strong LOW), 0 inside the entry window
- EVLV: 2 bars signalled (2 FVG Bull Zone, 0 Strong LOW), 2 inside the entry window

## How it was run

- Data: Yahoo chart API, 15m, `range=60d&includePrePost=true`, for EVLV, ARLO, SPY, QQQ, IWM (Sep 21 – Dec 14; the
  weeks before Nov 20 only warm up the indicator). Times in New York. Dec 15 had not traded yet when this was run.
- The indicator runs on regular-session bars (9:30–16:00, 13:00 on Nov 27), as on a TradingView chart without extended
  hours. 1H, 4H and D bars are built from those 15m bars, session-aligned (4H = 9:30–13:30, 13:30–16:00), and a
  higher-timeframe bar is used only once it has closed (`lookahead_off` on history).
- Signals, ported from `FVG.pine`:
  - **FVG Bull Zone**: price enters a bull FVG zone the indicator would draw on that bar (×2+ zone across 15m/1H/4H/D,
    or the ×1 fallback), with all its filters: min size 0.25 ATR, max age 100, max absorbed 80%, the strongest 2
    zones, premium / discount "Hide it". Stop = zone low − 0.5 × ATR(14), rounded down to the cent.
  - **Strong LOW**: uptrend and price trades down to the STRONG LOW (swing length 50). Stop = strong low − 0.5 × ATR(14).
    It never fired in this period: both stocks trended up and the strong low stayed far below.
  - Both on one bar: FVG Bull Zone, as in the indicator.
- Entry = close of the signal bar; the entry time is that bar's close.
- Trade rules as asked: entries 9:45–14:30 (Nov 27: until 11:30), at most 2 per ticker per day; T1 at 2R sells half
  and moves the stop to breakeven; stop to breakeven at +1R (from the next bar); stop wins when a bar hits both.
- Exit: "15:50" has no price on 15m bars, so the rest is sold at the **open of the 15:45 bar** (Nov 27: open of the
  12:45 bar). A stop that gaps fills at the open.
- One open trade per ticker at a time (the indicator holds one BUY at a time). No commissions or slippage.
- Version 4: if both tickers signal on the same bar, the alphabetically first one (ARLO) wins the day (it never
  came up with these settings).
- Dec 24 is after the end of the data, so the only half day in the period is Nov 27.

## Re-running

Save the five Yahoo responses as `<dir>/EVLV.json`, `ARLO.json`, `SPY.json`, `QQQ.json`, `IWM.json`
(`https://query1.finance.yahoo.com/v8/finance/chart/<TICKER>?interval=15m&range=60d&includePrePost=true`), then
`python3 backtest/backtest.py <dir>`. Results change
as Yahoo's 60-day window moves.
