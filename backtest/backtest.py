"""Backtest of the BUY signals of FVG.pine (FVG Bull Zone, Strong LOW) on 15m bars.
Analysis only. Ports the Pine logic bar by bar; see NOTES at the bottom of the report."""
import json, math, sys, datetime as dt
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
DATA = sys.argv[1]
START, END = dt.date(2026, 11, 20), dt.date(2026, 12, 15)
HALF_DAYS = {dt.date(2026, 11, 27), dt.date(2026, 12, 24)}
TICKERS = ["ARLO", "EVLV"]

# indicator inputs (defaults of FVG.pine)
MIN_ATR, KEEP_N, MAX_AGE, MAX_ABS, MIN_SCORE, SHOW_N = 0.25, 12, 100, 80.0, 2, 2
HL_LEN = 50
CAPITAL, MAX_RISK, LOT = 10000.0, 200.0, 100


def load(t):
    d = json.load(open(f"{DATA}/{t}.json"))["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    out = []
    for i, ts in enumerate(d["timestamp"]):
        k = dt.datetime.fromtimestamp(ts, NY)
        if k.second or k.minute % 15 or None in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            continue
        out.append(dict(t=k, o=q["open"][i], h=q["high"][i], l=q["low"][i], c=q["close"][i], v=q["volume"][i] or 0))
    return out


def rth(bars):
    res = []
    for b in bars:
        m = b["t"].hour * 60 + b["t"].minute
        close_m = 13 * 60 if b["t"].date() in HALF_DAYS else 16 * 60
        if 9 * 60 + 30 <= m < close_m:
            res.append(b)
    return res


def mins(t):
    return t.hour * 60 + t.minute


# ───── ATR (ta.atr: RMA of true range, seeded with the SMA of the first 14) ─────
class ATR:
    def __init__(s, n=14):
        s.n, s.trs, s.val, s.pc = n, [], None, None

    def update(s, h, l, c):
        tr = h - l if s.pc is None else max(h - l, abs(h - s.pc), abs(l - s.pc))
        s.pc = c
        if s.val is None:
            s.trs.append(tr)
            if len(s.trs) == s.n:
                s.val = sum(s.trs) / s.n
        else:
            s.val = (s.val * (s.n - 1) + tr) / s.n
        return s.val


# ───── tfData: bullish FVG tracking on one timeframe (bear side not needed for BUYs) ─────
class TF:
    def __init__(s):
        s.T, s.B, s.M, s.X, s.A = [], [], [], [], []
        s.atr, s.hist = ATR(), []

    def update(s, bar):
        atr = s.atr.update(bar["h"], bar["l"], bar["c"])
        for i in range(len(s.T) - 1, -1, -1):
            s.X[i] = min(s.X[i], bar["l"])
            s.A[i] += 1
            g = s.T[i] - s.B[i]
            absd = (s.T[i] - s.X[i]) / g * 100 if g > 0 else 100
            if bar["l"] <= s.B[i] or bar["c"] < s.B[i] or s.A[i] > MAX_AGE or absd > MAX_ABS:
                for a in (s.T, s.B, s.M, s.X, s.A):
                    a.pop(i)
        s.hist.append(bar)
        if atr is not None and len(s.hist) >= 3:
            h2 = s.hist[-3]["h"]
            if bar["l"] > h2 and bar["l"] - h2 >= MIN_ATR * atr:
                s.T.append(bar["l"]); s.B.append(h2); s.M.append(s.hist[-2]["t"]); s.X.append(bar["l"]); s.A.append(0)
                if len(s.T) > KEEP_N:
                    for a in (s.T, s.B, s.M, s.X, s.A):
                        a.pop(0)

    def snap(s):
        return list(zip(s.T, s.B, s.M, s.X))


def htf_key(t, tf):
    if tf == "D":
        return (t.date(),)
    m = mins(t) - (9 * 60 + 30)
    return (t.date(), m // tf)


# ───── structure(50): strong / weak high & low (port of the Pine function) ─────
def structure(bars, n):
    leg, trend = 0, 0
    sh = sl = None
    shX = slX = False
    top = bot = None
    out = []
    for i, b in enumerate(bars):
        if i >= n - 1:
            hh = max(x["h"] for x in bars[i - n + 1:i + 1])
            ll = min(x["l"] for x in bars[i - n + 1:i + 1])
        else:
            hh = ll = None
        newLeg = leg
        if i >= n and hh is not None:
            if bars[i - n]["h"] > hh:
                newLeg = 0
            elif bars[i - n]["l"] < ll:
                newLeg = 1
        if newLeg != leg and i > n:
            if newLeg == 0:
                sh, shX, top = bars[i - n]["h"], False, bars[i - n]["h"]
            else:
                sl, slX, bot = bars[i - n]["l"], False, bars[i - n]["l"]
            leg = newLeg
        if top is not None and b["h"] > top:
            top = b["h"]
        if bot is not None and b["l"] < bot:
            bot = b["l"]
        if sh is not None and not shX and b["c"] > sh:
            trend, shX = 1, True
        if sl is not None and not slX and b["c"] < sl:
            trend, slX = -1, True
        out.append((trend, top, bot))
    return out


# ───── buildZones + drawSide (bull side) ─────
def build_zones(g, need):
    edges = sorted([x for gg in g for x in (gg[0], gg[1])])
    zones = []
    cLo = cHi = ccLo = ccHi = None
    cSc = 0
    for e in range(len(edges) - 1):
        a, b = edges[e], edges[e + 1]
        if b > a:
            mid = (a + b) / 2
            flags = set(gg[4] for gg in g if gg[1] <= mid <= gg[0])
            cnt = len(flags)
            if cnt >= need:
                if cHi is not None and abs(cHi - a) < 1e-10:
                    if cnt > cSc:
                        ccLo, ccHi, cSc = a, b, cnt
                    elif cnt == cSc and abs(ccHi - a) < 1e-10:
                        ccHi = b
                    cHi = b
                else:
                    if cLo is not None:
                        zones.append((cLo, cHi, ccLo, ccHi, cSc))
                    cLo, cHi, ccLo, ccHi, cSc = a, b, a, b, cnt
            elif cLo is not None:
                zones.append((cLo, cHi, ccLo, ccHi, cSc))
                cLo = cHi = None
                cSc = 0
    if cLo is not None:
        zones.append((cLo, cHi, ccLo, ccHi, cSc))
    return zones


PD_FILTER = True


def bull_zone_hit(g, close, h, l, ph, pl, pdEq):
    """g: list of (T, B, M, X, tfIndex). Returns the low of the entered zone, or None."""
    if not PD_FILTER:
        pdEq = None
    hide = pdEq is not None
    pdok = lambda mid: True if pdEq is None else mid < pdEq
    entered = lambda lo, hi: h >= lo and l <= hi and not (ph >= lo and pl <= hi)
    zones = build_zones(g, min(MIN_SCORE, 2))
    info = []
    for (lo, hi, clo, chi, sc) in zones:
        flags, newest, newX = set(), None, None
        for gg in g:
            if gg[0] > lo and gg[1] < hi:
                flags.add(gg[4])
                if newest is None or gg[2] > newest:
                    newest, newX = gg[2], gg[3]
        top = max(flags) if flags else 0
        ab = 0.0 if newX is None else (hi - newX) / (hi - lo) * 100
        info.append((lo, hi, sc, max(0, min(100, ab)), top))
    chosen = []
    for _ in range(SHOW_N):
        best = -1
        for z, (lo, hi, sc, ab, top) in enumerate(info):
            if z in chosen or sc < MIN_SCORE or ab > MAX_ABS or (hide and not pdok((lo + hi) / 2)):
                continue
            d = abs(close - (lo + hi) / 2)
            if best < 0:
                best = z
                continue
            blo, bhi, bsc, bab, btop = info[best]
            dB = abs(close - (blo + bhi) / 2)
            if sc > bsc or (sc == bsc and (top > btop or (top == btop and (ab < bab or (ab == bab and d < dB))))):
                best = z
        if best >= 0:
            chosen.append(best)
    if not chosen and g:
        fb, fbAbs = -1, None
        for j, gg in enumerate(g):
            gap = gg[0] - gg[1]
            aj = (gg[0] - gg[3]) / gap * 100 if gap > 0 else 100
            aj = max(0, min(100, aj))
            if aj <= MAX_ABS and (not hide or pdok((gg[0] + gg[1]) / 2)):
                d = abs(close - (gg[0] + gg[1]) / 2)
                better = fb < 0
                if not better:
                    dB = abs(close - (g[fb][0] + g[fb][1]) / 2)
                    better = gg[4] > g[fb][4] or (gg[4] == g[fb][4] and (aj < fbAbs or (aj == fbAbs and d < dB)))
                if better:
                    fb, fbAbs = j, aj
        if fb >= 0 and entered(g[fb][1], g[fb][0]):
            return g[fb][1], "x1 " + ["15m", "1H", "4H", "D"][g[fb][4]]
        return None
    for c in chosen:
        lo, hi, sc, ab, top = info[c]
        if entered(lo, hi):
            return lo, f"x{sc}"
    return None


def stop_below(lvl, atr):
    return math.floor((lvl - 0.5 * atr) * 100 + 1e-6) / 100


# ───── signals per ticker ─────
def signals(t):
    allb = rth(load(t))
    st = structure(allb, HL_LEN)
    tfs = [TF(), TF(), TF(), TF()]       # 15m (chart), 60m, 240m, D
    keys = [None, 60, 240, "D"]
    pending = [[], [], [], []]           # HTF bars being built
    atrC = ATR()
    sigs = []
    for i, b in enumerate(allb):
        ac = atrC.update(b["h"], b["l"], b["c"])
        tfs[0].update(b)
        nxt = allb[i + 1] if i + 1 < len(allb) else None
        for k in (1, 2, 3):
            pending[k].append(b)
            # the HTF bar is complete on the last chart bar of its bucket (lookahead_off on history)
            if nxt is None or htf_key(nxt["t"], keys[k]) != htf_key(b["t"], keys[k]):
                p = pending[k]
                tfs[k].update(dict(t=p[0]["t"], o=p[0]["o"], h=max(x["h"] for x in p), l=min(x["l"] for x in p), c=p[-1]["c"]))
                pending[k] = []
        if i == 0 or ac is None or not (START <= b["t"].date() < END):
            continue
        pb = allb[i - 1]
        trend, top, bot = st[i]
        ptrend, ptop, pbot = st[i - 1]
        pdEq = (top + bot) / 2 if top is not None and bot is not None and top > bot else None
        g = [(T, B, M, X, k) for k in range(4) for (T, B, M, X) in tfs[k].snap()]
        hit = bull_zone_hit(g, b["c"], b["h"], b["l"], pb["h"], pb["l"], pdEq)
        sl_hit = ptrend == 1 and pbot is not None and b["l"] <= pbot
        entry = b["c"]
        # both on one bar: the indicator takes the FVG Bull Zone
        if hit is not None:
            stop = stop_below(hit[0], ac)
            sigs.append(dict(i=i, setup="FVG Bull Zone", detail=hit[1], entry=entry, stop=stop, t=b["t"] + dt.timedelta(minutes=15)))
        elif sl_hit:
            stop = stop_below(pbot, ac)
            sigs.append(dict(i=i, setup="Strong LOW", detail="", entry=entry, stop=stop, t=b["t"] + dt.timedelta(minutes=15)))
    return allb, sigs


def market_weak():
    """{bar start time: True when SPY, QQQ and IWM are all below their session VWAP (from 9:30)}"""
    below = {}
    for e in ("SPY", "QQQ", "IWM"):
        cpv = cv = 0.0
        day = None
        for b in rth(load(e)):
            if b["t"].date() != day:
                day, cpv, cv = b["t"].date(), 0.0, 0.0
            cpv += (b["h"] + b["l"] + b["c"]) / 3 * b["v"]
            cv += b["v"]
            vw = cpv / cv if cv else b["c"]
            below.setdefault(b["t"], []).append(b["c"] < vw)
    return {k: len(v) == 3 and all(v) for k, v in below.items()}


# ───── sizing ─────
def round_half_up(x):
    return math.floor(x + 0.5)


def size_base(entry, stop):
    raw = CAPITAL / entry
    return int(round_half_up(raw / LOT) * LOT) if raw >= LOT else int(math.floor(raw))


def size_cap(entry, stop):
    risk = entry - stop
    capSh = CAPITAL / entry
    riskSh = MAX_RISK / risk + 1e-9 if risk > 0 else 0.0
    byRisk = riskSh < capSh
    raw = min(capSh, riskSh)
    if raw >= LOT:
        return int((math.floor(raw / LOT) if byRisk else round_half_up(raw / LOT)) * LOT)
    return int(math.floor(raw))


# ───── trade simulation ─────
def simulate(bars, sig, sh):
    i, entry, stop = sig["i"], sig["entry"], sig["stop"]
    R = entry - stop
    t1, be_at = entry + 2 * R, entry + R
    day = bars[i]["t"].date()
    exit_m = 12 * 60 + 45 if day in HALF_DAYS else 15 * 60 + 45   # "15:50" ~ open of the 15:45 bar (no 15:50 price on 15m bars)
    half = sh // 2
    rem, pnl, t1done = sh, 0.0, False
    legs = []
    last = bars[i]
    for j in range(i + 1, len(bars)):
        b = bars[j]
        if b["t"].date() != day:
            break
        last = b
        if mins(b["t"]) >= exit_m:
            pnl += (b["o"] - entry) * rem
            legs.append(("time", b["t"], b["o"], rem))
            return pnl, legs
        if b["l"] <= stop:                       # stop first, even if the target is hit in the same bar
            px = min(b["o"], stop)
            pnl += (px - entry) * rem
            legs.append(("BE stop" if stop >= entry else "stop", b["t"], px, rem))
            return pnl, legs
        if not t1done and b["h"] >= t1:
            pnl += (t1 - entry) * half
            rem -= half
            t1done = True
            legs.append(("T1 2R", b["t"], t1, half))
            stop = max(stop, entry)
        if b["h"] >= be_at:
            stop = max(stop, entry)              # takes effect from the next bar
    pnl += (last["c"] - entry) * rem             # no bar at the exit time: last close of the day
    legs.append(("day end", last["t"], last["c"], rem))
    return pnl, legs


def in_window(t):
    m = mins(t)
    end = 11 * 60 + 30 if t.date() in HALF_DAYS else 14 * 60 + 30
    return 9 * 60 + 45 <= m <= end


def run(version, data, weak):
    """version 1..4; returns (trades, removed) — removed = [(sig, reason)]"""
    cands = sorted([(s["t"], tk, s) for tk in TICKERS for s in data[tk][1]], key=lambda x: (x[0], x[1]))
    trades, removed = [], []
    per_day, open_until, day_ticker = {}, {}, {}
    for t, tk, s in cands:
        if not in_window(t):
            continue
        bars = data[tk][0]
        if s["entry"] - s["stop"] <= 0:
            continue
        if open_until.get(tk) and t < open_until[tk]:
            continue                               # one open trade per ticker (as the indicator: one BUY at a time)
        if per_day.get((tk, t.date()), 0) >= 2:
            continue
        sh = size_base(s["entry"], s["stop"]) if version == 1 else size_cap(s["entry"], s["stop"])
        if sh <= 0:
            continue
        if version >= 3 and weak.get(bars[s["i"]]["t"], False):
            removed.append((tk, s, "market filter", sh))
            continue
        if version == 4:
            owner = day_ticker.get(t.date())
            if owner is None:
                day_ticker[t.date()] = tk
            elif owner != tk:
                removed.append((tk, s, "one ticker a day", sh))
                continue
        pnl, legs = simulate(bars, s, sh)
        per_day[(tk, t.date())] = per_day.get((tk, t.date()), 0) + 1
        open_until[tk] = legs[-1][1] + dt.timedelta(minutes=15)
        trades.append(dict(tk=tk, s=s, sh=sh, pnl=pnl, legs=legs))
    return trades, removed


def stats(trades):
    n = len(trades)
    wins = [x["pnl"] for x in trades if x["pnl"] > 0]
    losses = [x["pnl"] for x in trades if x["pnl"] <= 0]
    eq = peak = dd = 0.0
    for x in sorted(trades, key=lambda x: x["legs"][-1][1]):
        eq += x["pnl"]
        peak = max(peak, eq)
        dd = min(dd, eq - peak)
    return dict(trades=n, wins=len(wins), winp=100 * len(wins) / n if n else 0, total=sum(x["pnl"] for x in trades),
                avgw=sum(wins) / len(wins) if wins else 0, avgl=sum(losses) / len(losses) if losses else 0,
                worst=min([x["pnl"] for x in trades], default=0), dd=dd)


def money(x):
    return ("-$" if x < 0 else "$") + f"{abs(x):,.2f}"


def main():
    global PD_FILTER
    if len(sys.argv) > 2 and sys.argv[2] == "nopd":
        PD_FILTER = False
    data = {tk: signals(tk) for tk in TICKERS}
    weak = market_weak()
    out = []
    P = out.append
    P("# FVG.pine BUY signals: backtest on EVLV and ARLO, 15m, Nov 20 – Dec 14, 2026" + ("" if PD_FILTER else " · premium / discount filter OFF") + "\n")
    names = {1: "1 · Base ($10k ÷ price, nearest 100)", 2: "2 · + $200 risk cap", 3: "3 · + market filter", 4: "4 · + one ticker a day"}
    results = {}
    P("## Results by version\n")
    P("| Version | Trades | Wins | Win % | Total P&L | Avg win | Avg loss | Worst trade | Max drawdown |")
    P("|---|---|---|---|---|---|---|---|---|")
    for v in (1, 2, 3, 4):
        tr, rm = run(v, data, weak)
        results[v] = (tr, rm)
        s = stats(tr)
        P(f"| {names[v]} | {s['trades']} | {s['wins']} | {s['winp']:.0f}% | {money(s['total'])} | {money(s['avgw'])} | {money(s['avgl'])} | {money(s['worst'])} | {money(s['dd'])} |")
    P("")
    P("## P&L by setup\n")
    P("| Version | Setup | Trades | Wins | Total P&L |")
    P("|---|---|---|---|---|")
    for v in (1, 2, 3, 4):
        for setup in ("FVG Bull Zone", "Strong LOW"):
            tr = [x for x in results[v][0] if x["s"]["setup"] == setup]
            P(f"| {v} | {setup} | {len(tr)} | {sum(1 for x in tr if x['pnl'] > 0)} | {money(sum(x['pnl'] for x in tr))} |")
    P("")
    P("## Trade list, version 4\n")
    P("| Date | Ticker | Setup | Entry | Shares | Stop | Exits | P&L |")
    P("|---|---|---|---|---|---|---|---|")
    for x in sorted(results[4][0], key=lambda x: x["s"]["t"]):
        s = x["s"]
        ex = "; ".join(f"{q} {lt.strftime('%H:%M')} @ {px:.2f} ×{n}" for (lt_reason, lt, px, n) in [(l[0], l[1], l[2], l[3]) for l in x["legs"]] for q in [lt_reason])
        setup = s["setup"] + (f" ({s['detail']})" if s["detail"] else "")
        P(f"| {s['t'].strftime('%b %d')} | {x['tk']} | {setup} | {s['t'].strftime('%H:%M')} @ {s['entry']:.2f} | {x['sh']} | {s['stop']:.2f} | {ex} | {money(x['pnl'])} |")
    P("")
    P("Exit times are bar start times (a stop or target hit inside the 15:00 bar shows as 15:00).\n")
    P("## Signals removed by the filters (sized as version 2, simulated alone)\n")
    P("| Rule | Date | Ticker | Setup | Entry | Stop | Would have | P&L |")
    P("|---|---|---|---|---|---|---|---|")
    seen = set()
    for v, rule in ((3, "market filter"), (4, "one ticker a day")):
        for tk, s, why, sh in results[v][1]:
            if why != rule or (rule, tk, s["t"]) in seen:
                continue
            seen.add((rule, tk, s["t"]))
            pnl, legs = simulate(data[tk][0], s, sh)
            P(f"| {rule} | {s['t'].strftime('%b %d')} | {tk} | {s['setup']} | {s['t'].strftime('%H:%M')} @ {s['entry']:.2f} | {s['stop']:.2f} | {'won' if pnl > 0 else 'lost'} ({legs[-1][0]}) | {money(pnl)} |")
    P("")
    P("## All raw signals in the period (before the time window and trade rules)\n")
    for tk in TICKERS:
        sg = data[tk][1]
        P(f"- {tk}: {len(sg)} bars signalled ({sum(1 for s in sg if s['setup']=='FVG Bull Zone')} FVG Bull Zone, {sum(1 for s in sg if s['setup']=='Strong LOW')} Strong LOW), {sum(1 for s in sg if in_window(s['t']))} inside the entry window")
    print("\n".join(out))


if __name__ == "__main__":
    main()
