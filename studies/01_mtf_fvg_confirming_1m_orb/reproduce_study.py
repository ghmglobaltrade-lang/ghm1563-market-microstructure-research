#!/usr/bin/env python3
"""
GHM 1563 TH Research Lab — Study #01 (Strict Zero-Repaint Empirical Analysis)
Topic: Multi-Timeframe 15M Fair Value Gaps & Final 1-Minute Confirming-Candle ORB Microstructure
Datasets: 150,000 real 1-minute OHLC bars across USTEC (Nasdaq 100), XAUUSD (Gold), and BTCUSD (Bitcoin).
Strict Causal Discipline:
  - Zero lookahead: 15M FVG is only observed after 15M Candle #3 closes.
  - Developing 1H FVG uses strictly 1m bars up to C3 close.
  - ORB Regime split triggers on the first 1m close outside [ORB_Low, ORB_High] within 15m;
    all forward returns, survival, MFE/MAE, and barrier simulations begin strictly on the NEXT bar
    after trigger close (with realistic broker spread deducted).
"""
import datetime as dt
import json
import math
from pathlib import Path
import numpy as np

CACHE_DIR = Path(r"C:\Users\User\AppData\Local\GHM1563\GHM1563_TH\candle_cache")
OUT_DIR = Path(r"C:\Users\User\.gemini\antigravity\brain\23bc7d0f-bb65-4ba9-9d22-f2e699ef101f\scratch\research_study_01")
OUT_DIR.mkdir(parents=True, exist_ok=True)

ASSETS = [
    {"symbol": "USTEC",  "label": "Nasdaq 100 (USTEC)", "file": "mt5_USTEC_1m.json",  "spread": 1.50},
    {"symbol": "XAUUSD", "label": "Gold (XAUUSD)",      "file": "mt5_XAUUSD_1m.json", "spread": 0.25},
    {"symbol": "BTCUSD", "label": "Bitcoin (BTCUSD)",   "file": "mt5_BTCUSD_1m.json", "spread": 15.0},
]


def norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def two_prop_ztest(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1, p2 = k1 / n1, k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2)))
    z = (p1 - p2) / se
    pval = 2.0 * (1.0 - norm_cdf(abs(z)))
    return z, pval


def welch_ttest(a: list[float], b: list[float]) -> tuple[float, float]:
    if len(a) < 5 or len(b) < 5:
        return 0.0, 1.0
    xa, xb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    va, vb = float(np.var(xa, ddof=1)), float(np.var(xb, ddof=1))
    se = math.sqrt(max(1e-12, va / len(xa) + vb / len(xb)))
    t = (float(np.mean(xa)) - float(np.mean(xb))) / se
    # Large-N normal approximation (N > 200 per bucket)
    pval = 2.0 * (1.0 - norm_cdf(abs(t)))
    return t, pval


def session_of_utc_hour(h: int) -> str:
    if 0 <= h < 7:
        return "Asian"
    if 7 <= h < 13:
        return "London"
    if 13 <= h < 21:
        return "NewYork"
    return "AfterHours"


def build_tf_bars(bars_1m: list[dict], tf_sec: int, min_count: int) -> list[dict]:
    buckets = {}
    order = []
    for idx, b in enumerate(bars_1m):
        bt = (int(b["time"]) // tf_sec) * tf_sec
        if bt not in buckets:
            buckets[bt] = {
                "time": bt,
                "open": float(b["open"]),
                "high": float(b["high"]),
                "low": float(b["low"]),
                "close": float(b["close"]),
                "count": 1,
                "first_1m_idx": idx,
                "last_1m_idx": idx,
            }
            order.append(bt)
        else:
            bk = buckets[bt]
            bk["high"] = max(bk["high"], float(b["high"]))
            bk["low"] = min(bk["low"], float(b["low"]))
            bk["close"] = float(b["close"])
            bk["count"] += 1
            bk["last_1m_idx"] = idx
    return [buckets[bt] for bt in order if buckets[bt]["count"] >= min_count]


def compute_atr(bars: list[dict], period: int = 14) -> list[float]:
    trs = []
    atrs = []
    for i, b in enumerate(bars):
        if i == 0:
            tr = b["high"] - b["low"]
        else:
            pc = bars[i - 1]["close"]
            tr = max(b["high"] - b["low"], abs(b["high"] - pc), abs(b["low"] - pc))
        trs.append(tr)
        if i < period:
            atrs.append(float(np.mean(trs)))
        else:
            atrs.append((atrs[-1] * (period - 1) + tr) / period)
    return atrs


def eval_barrier(bars_1m: list[dict], start_idx: int, direction: int, entry_px: float,
                 tp_dist: float, sl_dist: float, spread: float, max_bars: int = 120) -> dict:
    """Strictly causal 1-minute barrier evaluation starting at start_idx (after entry bar close)."""
    # Deduct full spread at entry (conservative: entry worsened by spread)
    eff_entry = entry_px + direction * spread
    tp_px = eff_entry + direction * tp_dist
    sl_px = eff_entry - direction * sl_dist
    end_idx = min(len(bars_1m), start_idx + max_bars)
    for j in range(start_idx, end_idx):
        hi = float(bars_1m[j]["high"])
        lo = float(bars_1m[j]["low"])
        if direction == 1:
            hit_sl = lo <= sl_px
            hit_tp = hi >= tp_px
        else:
            hit_sl = hi >= sl_px
            hit_tp = lo <= tp_px
        # Conservative tie-breaker: if both hit in same 1m bar, count as SL
        if hit_sl:
            return {"outcome": "SL", "r": -1.0, "bars": j - start_idx + 1}
        if hit_tp:
            return {"outcome": "TP", "r": tp_dist / sl_dist, "bars": j - start_idx + 1}
    # Time-exit at horizon close
    exit_px = float(bars_1m[end_idx - 1]["close"])
    pnl = direction * (exit_px - eff_entry)
    return {"outcome": "TIME", "r": pnl / max(sl_dist, 1e-9), "bars": end_idx - start_idx}


def summarize_trades(rs: list[float]) -> dict:
    n = len(rs)
    if n == 0:
        return {"n": 0, "win_rate": 0.0, "avg_r": 0.0, "pf": 0.0}
    wins = [r for r in rs if r > 0]
    losses = [-r for r in rs if r < 0]
    pf = (sum(wins) / sum(losses)) if sum(losses) > 1e-9 else 99.0
    return {
        "n": n,
        "win_rate": round(100.0 * len(wins) / n, 2),
        "avg_r": round(float(np.mean(rs)), 4),
        "pf": round(pf, 3),
    }


def analyze_asset(cfg: dict) -> dict:
    raw = json.loads((CACHE_DIR / cfg["file"]).read_text(encoding="utf-8"))
    # Sort strictly ascending & deduplicate by timestamp
    seen = {}
    for b in raw:
        seen[int(b["time"])] = b
    bars_1m = [seen[t] for t in sorted(seen.keys())]
    n_1m = len(bars_1m)
    t_start_str = dt.datetime.fromtimestamp(bars_1m[0]["time"], dt.timezone.utc).strftime("%Y-%m-%d")
    t_end_str = dt.datetime.fromtimestamp(bars_1m[-1]["time"], dt.timezone.utc).strftime("%Y-%m-%d")

    bars_15m = build_tf_bars(bars_1m, 900, min_count=12)
    atr_15m = compute_atr(bars_15m, 14)

    # Pre-index closed 1H bars for causal developing-1H-FVG lookup
    bars_1h = build_tf_bars(bars_1m, 3600, min_count=45)
    h1_by_time = {b["time"]: i for i, b in enumerate(bars_1h)}

    # Pre-map 1m bucket -> prefix highs/lows per 1h hour for exact developing 1H candle #3 up to any 1m idx
    hour_prefix = {}
    cur_h, run_hi, run_lo = None, -1e18, 1e18
    for idx, b in enumerate(bars_1m):
        ht = (int(b["time"]) // 3600) * 3600
        if ht != cur_h:
            cur_h = ht
            run_hi = float(b["high"])
            run_lo = float(b["low"])
        else:
            run_hi = max(run_hi, float(b["high"]))
            run_lo = min(run_lo, float(b["low"]))
        hour_prefix[idx] = (ht, run_hi, run_lo)

    events = []
    spread = cfg["spread"]

    for i in range(16, len(bars_15m) - 10):
        c1, c2, c3 = bars_15m[i - 2], bars_15m[i - 1], bars_15m[i]
        # Require contiguous 15m sequence (no weekend/session breaks inside the 3-candle pattern)
        if (c2["time"] - c1["time"] != 900) or (c3["time"] - c2["time"] != 900):
            continue
        atr = atr_15m[i]
        if atr <= 0:
            continue

        direction = 0
        gap_near = 0.0
        gap_far = 0.0
        gap_w = 0.0
        if c3["low"] > c1["high"]:
            direction = 1
            gap_near = c3["low"]
            gap_far = c1["high"]
            gap_w = gap_near - gap_far
        elif c3["high"] < c1["low"]:
            direction = -1
            gap_near = c3["high"]
            gap_far = c1["low"]
            gap_w = gap_far - gap_near
        else:
            continue

        # Filter tiny 1-tick micro-gaps (< 15% of 15M ATR)
        if gap_w < 0.15 * atr:
            continue

        c3_end_idx = c3["last_1m_idx"]
        # Need at least 140 forward 1m bars for full evaluation
        if c3_end_idx + 140 >= n_1m:
            continue

        # Exact final 1-minute confirming candle inside C3
        c_orb = bars_1m[c3_end_idx]
        orb_hi = float(c_orb["high"])
        orb_lo = float(c_orb["low"])
        orb_mid = 0.5 * (orb_hi + orb_lo)
        orb_rng = orb_hi - orb_lo
        c3_close = float(c_orb["close"])

        # Causal developing 1H FVG check at exact moment C3 closes
        ht_cur, h3_hi, h3_lo = hour_prefix[c3_end_idx]
        h1_idx = h1_by_time.get(ht_cur - 3600)
        dev_1h_aligned = False
        if h1_idx is not None and h1_idx >= 1:
            h_prev2 = bars_1h[h1_idx - 1]
            h_prev1 = bars_1h[h1_idx]
            if (h_prev1["time"] - h_prev2["time"] == 3600) and (ht_cur - h_prev1["time"] == 3600):
                if direction == 1 and h3_lo > h_prev2["high"]:
                    dev_1h_aligned = True
                elif direction == -1 and h3_hi < h_prev2["low"]:
                    dev_1h_aligned = True

        # Baseline 60m survival & retest starting at c3_end_idx + 1
        survived_60m = True
        retested_60m = False
        mfe_60 = 0.0
        mae_60 = 0.0
        for j in range(c3_end_idx + 1, c3_end_idx + 61):
            bj = bars_1m[j]
            hi, lo, cl = float(bj["high"]), float(bj["low"]), float(bj["close"])
            if direction == 1:
                if lo <= gap_near:
                    retested_60m = True
                if cl < gap_far:
                    survived_60m = False
                mfe_60 = max(mfe_60, hi - c3_close)
                mae_60 = max(mae_60, c3_close - lo)
            else:
                if hi >= gap_near:
                    retested_60m = True
                if cl > gap_far:
                    survived_60m = False
                mfe_60 = max(mfe_60, c3_close - lo)
                mae_60 = max(mae_60, hi - c3_close)
        ret_60_base_atr = direction * (float(bars_1m[c3_end_idx + 60]["close"]) - c3_close) / atr

        # Baseline barrier (1.5 ATR TP vs 1.0 ATR SL, and 1.0 ATR symmetric)
        b_base_sym = eval_barrier(bars_1m, c3_end_idx + 1, direction, c3_close, 1.0 * atr, 1.0 * atr, spread, 120)
        b_base_15r = eval_barrier(bars_1m, c3_end_idx + 1, direction, c3_close, 1.5 * atr, 1.0 * atr, spread, 120)

        # Core Hypothesis: Final 1-Minute Confirming-Candle ORB Regime Split within first 15m
        orb_regime = "INSIDE"
        trig_idx = None
        for j in range(c3_end_idx + 1, c3_end_idx + 16):
            cl = float(bars_1m[j]["close"])
            if direction == 1:
                if cl > orb_hi:
                    orb_regime = "ALIGNED"
                    trig_idx = j
                    break
                if cl < orb_lo:
                    orb_regime = "OPPOSED"
                    trig_idx = j
                    break
            else:
                if cl < orb_lo:
                    orb_regime = "ALIGNED"
                    trig_idx = j
                    break
                if cl > orb_hi:
                    orb_regime = "OPPOSED"
                    trig_idx = j
                    break

        post_surv_60 = None
        post_ret_30_atr = None
        post_ret_60_atr = None
        post_mfe_60_atr = None
        post_mae_60_atr = None
        post_sym_r = None
        post_15r_r = None
        post_rev_sym_r = None  # Counter-trend (FVG fill / reversal trade when ORB is OPPOSED)

        if trig_idx is not None:
            trig_close = float(bars_1m[trig_idx]["close"])
            psurv = True
            pmfe, pmae = 0.0, 0.0
            for j in range(trig_idx + 1, trig_idx + 61):
                bj = bars_1m[j]
                hi, lo, cl = float(bj["high"]), float(bj["low"]), float(bj["close"])
                if direction == 1:
                    if cl < gap_far:
                        psurv = False
                    pmfe = max(pmfe, hi - trig_close)
                    pmae = max(pmae, trig_close - lo)
                else:
                    if cl > gap_far:
                        psurv = False
                    pmfe = max(pmfe, trig_close - lo)
                    pmae = max(pmae, hi - trig_close)
            post_surv_60 = psurv
            post_ret_30_atr = direction * (float(bars_1m[trig_idx + 30]["close"]) - trig_close) / atr
            post_ret_60_atr = direction * (float(bars_1m[trig_idx + 60]["close"]) - trig_close) / atr
            post_mfe_60_atr = pmfe / atr
            post_mae_60_atr = pmae / atr
            post_sym_r = eval_barrier(bars_1m, trig_idx + 1, direction, trig_close, 1.0 * atr, 1.0 * atr, spread, 120)["r"]
            post_15r_r = eval_barrier(bars_1m, trig_idx + 1, direction, trig_close, 1.5 * atr, 1.0 * atr, spread, 120)["r"]
            post_rev_sym_r = eval_barrier(bars_1m, trig_idx + 1, -direction, trig_close, 1.0 * atr, 1.0 * atr, spread, 120)["r"]

        utc_h = dt.datetime.fromtimestamp(c_orb["time"], dt.timezone.utc).hour
        events.append({
            "time": c_orb["time"],
            "session": session_of_utc_hour(utc_h),
            "dir": direction,
            "gap_w_atr": gap_w / atr,
            "orb_rng_atr": orb_rng / atr,
            "dev_1h_aligned": dev_1h_aligned,
            "survived_60m": survived_60m,
            "retested_60m": retested_60m,
            "mfe_60_atr": mfe_60 / atr,
            "mae_60_atr": mae_60 / atr,
            "ret_60_base_atr": ret_60_base_atr,
            "base_sym_r": b_base_sym["r"],
            "base_15r_r": b_base_15r["r"],
            "orb_regime": orb_regime,
            "post_surv_60": post_surv_60,
            "post_ret_30_atr": post_ret_30_atr,
            "post_ret_60_atr": post_ret_60_atr,
            "post_mfe_60_atr": post_mfe_60_atr,
            "post_mae_60_atr": post_mae_60_atr,
            "post_sym_r": post_sym_r,
            "post_15r_r": post_15r_r,
            "post_rev_sym_r": post_rev_sym_r,
        })

    n_ev = len(events)
    aligned = [e for e in events if e["orb_regime"] == "ALIGNED"]
    opposed = [e for e in events if e["orb_regime"] == "OPPOSED"]
    aligned_1h = [e for e in aligned if e["dev_1h_aligned"]]
    opposed_1h = [e for e in opposed if e["dev_1h_aligned"]]

    # Hypothesis tests: Survival rate & Post-trigger 60m return & MFE/MAE ratio (Aligned vs Opposed)
    s_a = sum(1 for e in aligned if e["post_surv_60"])
    s_o = sum(1 for e in opposed if e["post_surv_60"])
    z_surv, p_surv = two_prop_ztest(s_a, len(aligned), s_o, len(opposed))

    ret_a = [e["post_ret_60_atr"] for e in aligned]
    ret_o = [e["post_ret_60_atr"] for e in opposed]
    t_ret, p_ret = welch_ttest(ret_a, ret_o)

    # Full-window survival (includes ORB breakout bar -> overall FVG survival given ORB behavior)
    fs_a = sum(1 for e in aligned if e["survived_60m"])
    fs_o = sum(1 for e in opposed if e["survived_60m"])
    z_fs, p_fs = two_prop_ztest(fs_a, len(aligned), fs_o, len(opposed))

    # Chronological In-Sample (first 50%) vs Out-of-Sample (second 50%)
    mid = n_ev // 2
    def split_stats(subset):
        al = [e for e in subset if e["orb_regime"] == "ALIGNED"]
        op = [e for e in subset if e["orb_regime"] == "OPPOSED"]
        return {
            "n_total": len(subset),
            "n_aligned": len(al),
            "n_opposed": len(op),
            "aligned_surv_pct": round(100.0 * sum(1 for e in al if e["post_surv_60"]) / max(1, len(al)), 2),
            "opposed_surv_pct": round(100.0 * sum(1 for e in op if e["post_surv_60"]) / max(1, len(op)), 2),
            "aligned_mfe_mae": round(float(np.mean([e["post_mfe_60_atr"] for e in al])) / max(1e-9, float(np.mean([e["post_mae_60_atr"] for e in al]))), 3) if al else 0.0,
            "opposed_mfe_mae": round(float(np.mean([e["post_mfe_60_atr"] for e in op])) / max(1e-9, float(np.mean([e["post_mae_60_atr"] for e in op]))), 3) if op else 0.0,
            "aligned_ret60_atr": round(float(np.mean([e["post_ret_60_atr"] for e in al])), 4) if al else 0.0,
            "opposed_ret60_atr": round(float(np.mean([e["post_ret_60_atr"] for e in op])), 4) if op else 0.0,
            "aligned_sym": summarize_trades([e["post_sym_r"] for e in al]),
            "opposed_sym": summarize_trades([e["post_sym_r"] for e in op]),
        }

    # Session breakdown
    sessions = {}
    for sess in ("Asian", "London", "NewYork", "AfterHours"):
        sub = [e for e in events if e["session"] == sess]
        if sub:
            sessions[sess] = split_stats(sub)

    res = {
        "symbol": cfg["symbol"],
        "label": cfg["label"],
        "bars_1m": n_1m,
        "bars_15m": len(bars_15m),
        "date_range": f"{t_start_str} to {t_end_str}",
        "spread_used": spread,
        "total_15m_fvgs": n_ev,
        "baseline": {
            "surv_60m_pct": round(100.0 * sum(1 for e in events if e["survived_60m"]) / max(1, n_ev), 2),
            "retest_60m_pct": round(100.0 * sum(1 for e in events if e["retested_60m"]) / max(1, n_ev), 2),
            "mean_mfe_60_atr": round(float(np.mean([e["mfe_60_atr"] for e in events])), 3),
            "mean_mae_60_atr": round(float(np.mean([e["mae_60_atr"] for e in events])), 3),
            "mfe_mae_ratio": round(float(np.mean([e["mfe_60_atr"] for e in events])) / max(1e-9, float(np.mean([e["mae_60_atr"] for e in events]))), 3),
            "mean_ret60_atr": round(float(np.mean([e["ret_60_base_atr"] for e in events])), 4),
            "barrier_1r": summarize_trades([e["base_sym_r"] for e in events]),
            "barrier_15r": summarize_trades([e["base_15r_r"] for e in events]),
        },
        "orb_split": {
            "n_aligned": len(aligned),
            "n_opposed": len(opposed),
            "n_inside_15m": sum(1 for e in events if e["orb_regime"] == "INSIDE"),
            "aligned_post_surv_pct": round(100.0 * s_a / max(1, len(aligned)), 2),
            "opposed_post_surv_pct": round(100.0 * s_o / max(1, len(opposed)), 2),
            "surv_diff_pp": round(100.0 * (s_a / max(1, len(aligned)) - s_o / max(1, len(opposed))), 2),
            "surv_z": round(z_surv, 3),
            "surv_p": float(f"{p_surv:.4e}"),
            "aligned_full_surv_pct": round(100.0 * fs_a / max(1, len(aligned)), 2),
            "opposed_full_surv_pct": round(100.0 * fs_o / max(1, len(opposed)), 2),
            "full_surv_p": float(f"{p_fs:.4e}"),
            "aligned_mfe_60_atr": round(float(np.mean([e["post_mfe_60_atr"] for e in aligned])), 3),
            "aligned_mae_60_atr": round(float(np.mean([e["post_mae_60_atr"] for e in aligned])), 3),
            "aligned_mfe_mae": round(float(np.mean([e["post_mfe_60_atr"] for e in aligned])) / max(1e-9, float(np.mean([e["post_mae_60_atr"] for e in aligned]))), 3),
            "opposed_mfe_60_atr": round(float(np.mean([e["post_mfe_60_atr"] for e in opposed])), 3),
            "opposed_mae_60_atr": round(float(np.mean([e["post_mae_60_atr"] for e in opposed])), 3),
            "opposed_mfe_mae": round(float(np.mean([e["post_mfe_60_atr"] for e in opposed])) / max(1e-9, float(np.mean([e["post_mae_60_atr"] for e in opposed]))), 3),
            "aligned_ret60_atr": round(float(np.mean(ret_a)), 4),
            "opposed_ret60_atr": round(float(np.mean(ret_o)), 4),
            "ret60_t": round(t_ret, 3),
            "ret60_p": float(f"{p_ret:.4e}"),
            "aligned_barrier_1r": summarize_trades([e["post_sym_r"] for e in aligned]),
            "opposed_barrier_1r": summarize_trades([e["post_sym_r"] for e in opposed]),
            "opposed_counter_1r": summarize_trades([e["post_rev_sym_r"] for e in opposed]),
            "aligned_barrier_15r": summarize_trades([e["post_15r_r"] for e in aligned]),
            "opposed_barrier_15r": summarize_trades([e["post_15r_r"] for e in opposed]),
        },
        "confluence_1h": {
            "n_1h_aligned_total": sum(1 for e in events if e["dev_1h_aligned"]),
            "n_1h_plus_orb_aligned": len(aligned_1h),
            "n_1h_plus_orb_opposed": len(opposed_1h),
            "surv_1h_orb_aligned_pct": round(100.0 * sum(1 for e in aligned_1h if e["post_surv_60"]) / max(1, len(aligned_1h)), 2),
            "surv_1h_orb_opposed_pct": round(100.0 * sum(1 for e in opposed_1h if e["post_surv_60"]) / max(1, len(opposed_1h)), 2),
            "mfe_mae_1h_orb_aligned": round(float(np.mean([e["post_mfe_60_atr"] for e in aligned_1h])) / max(1e-9, float(np.mean([e["post_mae_60_atr"] for e in aligned_1h]))), 3) if aligned_1h else 0.0,
            "barrier_1r_1h_orb_aligned": summarize_trades([e["post_sym_r"] for e in aligned_1h]),
        },
        "in_sample_first_50": split_stats(events[:mid]),
        "out_of_sample_second_50": split_stats(events[mid:]),
        "sessions": sessions,
    }
    return res


def main():
    all_res = []
    for cfg in ASSETS:
        r = analyze_asset(cfg)
        all_res.append(r)
        print(f"\n================ {r['label']} ({r['bars_1m']:,} 1m bars | {r['date_range']}) ================")
        print(f"  15M FVGs (W>=0.15*ATR): N={r['total_15m_fvgs']} | Base 60m Survival={r['baseline']['surv_60m_pct']}% | Base 60m Retest={r['baseline']['retest_60m_pct']}% | Base MFE/MAE={r['baseline']['mfe_mae_ratio']}")
        os_ = r["orb_split"]
        print(f"  ORB Split (15m window): Aligned N={os_['n_aligned']}, Opposed N={os_['n_opposed']}, Inside={os_['n_inside_15m']}")
        print(f"  60m Post-Trigger FVG Survival: Aligned={os_['aligned_post_surv_pct']}% vs Opposed={os_['opposed_post_surv_pct']}% (diff={os_['surv_diff_pp']:+.2f} pp, z={os_['surv_z']}, p={os_['surv_p']})")
        print(f"  60m Post-Trigger MFE/MAE:      Aligned={os_['aligned_mfe_mae']} ({os_['aligned_mfe_60_atr']}/{os_['aligned_mae_60_atr']}) vs Opposed={os_['opposed_mfe_mae']} ({os_['opposed_mfe_60_atr']}/{os_['opposed_mae_60_atr']})")
        print(f"  60m Post-Trigger Ret (ATR):    Aligned={os_['aligned_ret60_atr']:+.4f} vs Opposed={os_['opposed_ret60_atr']:+.4f} (t={os_['ret60_t']}, p={os_['ret60_p']})")
        print(f"  1R Barrier (spread-adj):       Base={r['baseline']['barrier_1r']} | ORB-Aligned={os_['aligned_barrier_1r']} | ORB-Opposed={os_['opposed_barrier_1r']} | Opposed-Counter={os_['opposed_counter_1r']}")
        print(f"  IS vs OOS Survival (Al vs Op): IS={r['in_sample_first_50']['aligned_surv_pct']}% vs {r['in_sample_first_50']['opposed_surv_pct']}% | OOS={r['out_of_sample_second_50']['aligned_surv_pct']}% vs {r['out_of_sample_second_50']['opposed_surv_pct']}%")
        print(f"  1H Dev + 15M + ORB-Aligned:    N={r['confluence_1h']['n_1h_plus_orb_aligned']} | Surv={r['confluence_1h']['surv_1h_orb_aligned_pct']}% (vs Opposed {r['confluence_1h']['surv_1h_orb_opposed_pct']}%) | MFE/MAE={r['confluence_1h']['mfe_mae_1h_orb_aligned']}")

    (OUT_DIR / "results_summary.json").write_text(json.dumps(all_res, indent=2), encoding="utf-8")
    print("\nSTUDY_01_COMPUTE_DONE")


if __name__ == "__main__":
    main()
