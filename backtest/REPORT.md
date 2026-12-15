# FVG.pine BUY signals: backtest on EVLV and ARLO (analysis only, no orders)

**Small sample: about 4 weeks (Nov 20 – Dec 14, 2026, 16 trading days) on 2 tickers.** The exact port gives 2 trades,
and even with the premium / discount filter off it gives 8–11. None of these numbers can tell a good setup from a lucky
one; treat them as a check that the rules work, not as evidence of an edge.

Two runs are below:

- **Part A · exact port** of the indicator's defaults (premium / discount filter on, "Hide it").
- **Part B · same, with the premium / discount filter off** (FVG Bull Zones in PREMIUM allowed), to get enough trades to
  compare the four versions. Everything else is identical.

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
- Version 4: if both tickers signal on the same bar, the alphabetically first one (ARLO) wins the day. This mattered
  once: Nov 24 (see Part B).
- Dec 24 is after the end of the data, so the only half day in the period is Nov 27.

## Part A · exact port (premium / discount filter on)


### Results by version

| Version | Trades | Wins | Win % | Total P&L | Avg win | Avg loss | Worst trade | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 1 · Base ($10k ÷ price, nearest 100) | 2 | 2 | 100% | $520.25 | $260.12 | $0.00 | $212.50 | $0.00 |
| 2 · + $200 risk cap | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |
| 3 · + market filter | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |
| 4 · + one ticker a day | 2 | 2 | 100% | $262.03 | $131.01 | $0.00 | $102.00 | $0.00 |

### P&L by setup

| Version | Setup | Trades | Wins | Total P&L |
|---|---|---|---|---|
| 1 | FVG Bull Zone | 2 | 2 | $520.25 |
| 1 | Strong LOW | 0 | 0 | $0.00 |
| 2 | FVG Bull Zone | 2 | 2 | $262.03 |
| 2 | Strong LOW | 0 | 0 | $0.00 |
| 3 | FVG Bull Zone | 2 | 2 | $262.03 |
| 3 | Strong LOW | 0 | 0 | $0.00 |
| 4 | FVG Bull Zone | 2 | 2 | $262.03 |
| 4 | Strong LOW | 0 | 0 | $0.00 |

### Trade list, version 4

| Date | Ticker | Setup | Entry | Shares | Stop | Exits | P&L |
|---|---|---|---|---|---|---|---|
| Nov 23 | EVLV | FVG Bull Zone (x1 15m) | 10:00 @ 3.93 | 1200 | 3.77 | time 15:45 @ 4.02 ×1200 | $102.00 |
| Nov 24 | EVLV | FVG Bull Zone (x3) | 09:45 @ 3.93 | 1300 | 3.78 | time 15:45 @ 4.05 ×1300 | $160.03 |

Exit times are bar start times (a stop or target hit inside the 15:00 bar shows as 15:00).

### Signals removed by the filters (sized as version 2, simulated alone)

| Rule | Date | Ticker | Setup | Entry | Stop | Would have | P&L |
|---|---|---|---|---|---|---|---|

### All raw signals in the period (before the time window and trade rules)

- ARLO: 0 bars signalled (0 FVG Bull Zone, 0 Strong LOW), 0 inside the entry window
- EVLV: 2 bars signalled (2 FVG Bull Zone, 0 Strong LOW), 2 inside the entry window

## Part B · premium / discount filter off


### Results by version

| Version | Trades | Wins | Win % | Total P&L | Avg win | Avg loss | Worst trade | Max drawdown |
|---|---|---|---|---|---|---|---|---|
| 1 · Base ($10k ÷ price, nearest 100) | 11 | 4 | 36% | $211.25 | $342.94 | -$165.79 | -$492.00 | -$556.50 |
| 2 · + $200 risk cap | 11 | 4 | 36% | $26.03 | $164.76 | -$90.43 | -$187.50 | -$398.00 |
| 3 · + market filter | 9 | 3 | 33% | -$145.47 | $147.34 | -$97.92 | -$187.50 | -$352.50 |
| 4 · + one ticker a day | 8 | 2 | 25% | -$305.50 | $141.00 | -$97.92 | -$187.50 | -$407.50 |

### P&L by setup

| Version | Setup | Trades | Wins | Total P&L |
|---|---|---|---|---|
| 1 | FVG Bull Zone | 11 | 4 | $211.25 |
| 1 | Strong LOW | 0 | 0 | $0.00 |
| 2 | FVG Bull Zone | 11 | 4 | $26.03 |
| 2 | Strong LOW | 0 | 0 | $0.00 |
| 3 | FVG Bull Zone | 9 | 3 | -$145.47 |
| 3 | Strong LOW | 0 | 0 | $0.00 |
| 4 | FVG Bull Zone | 8 | 2 | -$305.50 |
| 4 | Strong LOW | 0 | 0 | $0.00 |

### Trade list, version 4

| Date | Ticker | Setup | Entry | Shares | Stop | Exits | P&L |
|---|---|---|---|---|---|---|---|
| Nov 23 | EVLV | FVG Bull Zone (x1 15m) | 10:00 @ 3.93 | 1200 | 3.77 | time 15:45 @ 4.02 ×1200 | $102.00 |
| Nov 24 | ARLO | FVG Bull Zone (x3) | 09:45 @ 13.21 | 200 | 12.38 | time 15:45 @ 12.60 ×200 | -$123.00 |
| Nov 27 | ARLO | FVG Bull Zone (x1 15m) | 11:00 @ 12.98 | 800 | 12.82 | time 12:45 @ 12.84 ×800 | -$112.00 |
| Dec 01 | EVLV | FVG Bull Zone (x4) | 09:45 @ 4.46 | 800 | 4.23 | time 15:45 @ 4.68 ×800 | $180.00 |
| Dec 02 | ARLO | FVG Bull Zone (x2) | 09:45 @ 13.32 | 800 | 13.17 | BE stop 10:15 @ 13.32 ×800 | $0.00 |
| Dec 03 | ARLO | FVG Bull Zone (x2) | 14:15 @ 13.95 | 700 | 13.76 | time 15:45 @ 13.82 ×700 | -$87.50 |
| Dec 07 | ARLO | FVG Bull Zone (x3) | 12:15 @ 13.97 | 500 | 13.62 | time 15:45 @ 13.81 ×500 | -$77.50 |
| Dec 09 | ARLO | FVG Bull Zone (x3) | 09:45 @ 14.15 | 500 | 13.78 | stop 14:15 @ 13.78 ×500 | -$187.50 |

Exit times are bar start times (a stop or target hit inside the 15:00 bar shows as 15:00).

### Signals removed by the filters (sized as version 2, simulated alone)

| Rule | Date | Ticker | Setup | Entry | Stop | Would have | P&L |
|---|---|---|---|---|---|---|---|
| market filter | Nov 30 | EVLV | FVG Bull Zone | 10:15 @ 4.36 | 4.23 | won (time) | $217.00 |
| market filter | Dec 04 | ARLO | FVG Bull Zone | 11:45 @ 14.39 | 13.89 | lost (time) | -$54.00 |
| market filter | Dec 07 | ARLO | FVG Bull Zone | 11:00 @ 13.93 | 13.61 | lost (time) | -$69.00 |
| one ticker a day | Nov 24 | EVLV | FVG Bull Zone | 09:45 @ 3.93 | 3.78 | won (time) | $160.03 |
| one ticker a day | Nov 24 | EVLV | FVG Bull Zone | 14:15 @ 4.09 | 4.03 | lost (stop) | -$132.00 |

### All raw signals in the period (before the time window and trade rules)

- ARLO: 15 bars signalled (15 FVG Bull Zone, 0 Strong LOW), 13 inside the entry window
- EVLV: 8 bars signalled (8 FVG Bull Zone, 0 Strong LOW), 6 inside the entry window

## Re-running

Save the five Yahoo responses as `<dir>/EVLV.json`, `ARLO.json`, `SPY.json`, `QQQ.json`, `IWM.json`
(`https://query1.finance.yahoo.com/v8/finance/chart/<TICKER>?interval=15m&range=60d&includePrePost=true`), then
`python3 backtest/backtest.py <dir>` (Part A) or `python3 backtest/backtest.py <dir> nopd` (Part B). Results change
as Yahoo's 60-day window moves.
