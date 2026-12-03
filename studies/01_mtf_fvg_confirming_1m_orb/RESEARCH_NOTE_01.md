# Research Note #01: Empirical Evaluation of 15-Minute Fair Value Gaps & Final 1-Minute Confirming-Candle ORB Microstructure

**Author:** Gagik Mkoyan — GHM 1563 TH Research Lab (Yerevan, Armenia)  
**Date:** December 2026  
**Assets Tested:** Nasdaq 100 (`USTEC`), Gold (`XAUUSD`), Bitcoin (`BTCUSD`)  
**Total Sample Size:** **150,000 real 1-minute OHLC bars** (`1,324` confirmed 15-minute Fair Value Gaps)  
**Live Terminal Video Companion:** [English Walkthrough](https://www.youtube.com/watch?v=XBmbU0XVVvM) ([Part 2 Follow-Up](https://www.youtube.com/shorts/CQeBkQIxoM4)) · [Russian Walkthrough](https://www.youtube.com/watch?v=7qd1hCdovrg) ([Часть 2](https://www.youtube.com/shorts/vV227HHyD7s))

---

## 1. Abstract & Research Hypothesis

In discretionary Smart Money / ICT trading, **Fair Value Gaps (FVGs)** — three-candle liquidity imbalances — are widely plotted, yet rarely evaluated with strict causal discipline. Two practical microstructure questions arise on live multi-timeframe charts:

1. **Structural Strength Filter:** When a 15-minute FVG completes upon the close of Candle `#3`, does the **final 1-minute candle inside Candle `#3`** (the exact minute that locks in confirmation, projected horizontally as a **Confirming-Candle ORB Zone**) distinguish *strong institutional imbalances* from *fragile gaps* that rapidly fail?
2. **Multi-Timeframe Confluence vs. Execution Selection:** How does adding a causally observed **Developing 1-Hour FVG** affect gap survival and directional excursion (`MFE / MAE`), and what happens if a trader naively chases the 1-minute ORB breakout with a market order?

Using **150,000 real 1-minute OHLC bars** across three distinct asset classes with **zero lookahead bias** and realistic broker spread deducted, we find:
- **Strong, Statistically Significant Survival Separation:** On institutional-session markets, 15M FVGs whose immediate 1-minute order flow breaks *with* the Final 1M ORB exhibit **+19.6 pp** higher 60-minute structural survival on Nasdaq (`67.2%` vs `47.7%`, `z = 4.30`, **`p = 1.68 × 10⁻⁵`**) and **+22.4 pp** higher survival on Gold (`71.3%` vs `48.9%`, `z = 4.96`, **`p = 6.91 × 10⁻⁷`**), holding cleanly **Out-of-Sample**.
- **3-Layer Confluence Amplification (`1H Dev + 15M + 1M ORB`):** Requiring a same-direction developing 1H FVG alongside an aligned 1M ORB lifts 60-minute structural survival to **`82.8%`** on Nasdaq (`+39.6 pp` vs opposed) and **`80.5%`** on Gold (`+39.7 pp` vs opposed), while expanding directional excursion asymmetry (`MFE / MAE`) from **`1.00× → 1.25×`** (USTEC), **`1.07× → 1.29×`** (XAUUSD), and **`1.20× → 1.39×`** (BTCUSD).
- **Honest Execution Negative Result (Adverse Selection):** Blindly entering a market order at the stretched 1M ORB breakout bar with a tight `1.0×ATR` stop produces negative expectancy (`PF 0.75–0.88`) across all three markets, because **`63.8%–70.4%`** of confirmed 15M FVGs pull back to retest the gap within 60 minutes.

---

## 2. Dataset & Strict Zero-Repaint Methodology

| Symbol | Asset Class | 1-Minute Bars | Contiguous 15M Bars | Date Span (UTC) | Confirmed 15M FVGs (`W ≥ 0.15·ATR`) | Conservative Spread Deducted |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `USTEC` | US Equity Index (Nasdaq 100) | `50,000` | `3,333` | 2026-10-13 to 2026-12-03 | `473` | `1.50 pts` |
| `XAUUSD` | Spot Precious Metals (Gold) | `50,000` | `3,341` | 2026-10-13 to 2026-12-02 | `469` | `$0.25` |
| `BTCUSD` | 24/7 Cryptocurrency (Bitcoin) | `50,000` | `3,333` | 2026-10-14 to 2026-11-29 | `382` | `$15.00` |

### Exact Causal Definitions (Reproducible in [`reproduce_study.py`](reproduce_study.py))
1. **15-Minute FVG Confirmation:** Aggregated strictly from non-overlapping 15-minute buckets (`floor(t/900)*900`, requiring `≥12` 1m prints and contiguous 900s spacing across `C1, C2, C3`).
   - **Bullish 15M FVG (`dir = +1`):** `Low(C3) > High(C1)`, gap width `W = Low(C3) - High(C1) ≥ 0.15 × ATR₁₅(14)`.
   - **Bearish 15M FVG (`dir = -1`):** `High(C3) < Low(C1)`, gap width `W = Low(C1) - High(C3) ≥ 0.15 × ATR₁₅(14)`.
2. **Final 1-Minute Confirming-Candle ORB:** Extracted exclusively from the last 1-minute bar inside `C3` (`[ORB_Low, ORB_High]`).
3. **Causal Developing 1H FVG:** Evaluated at the exact closing timestamp of `C3` using the two previously closed 1H candles (`H1, H2`) and the *partial* live 3rd 1H candle built strictly from 1m prints up to `C3` close (zero peeking into future minutes of the hour).
4. **ORB Regime Classification (First 15 Minutes Post-Confirmation):**
   - **ORB-Aligned:** First 1-minute close outside `[ORB_Low, ORB_High]` breaks in the 15M FVG direction.
   - **ORB-Opposed:** First 1-minute close outside `[ORB_Low, ORB_High]` breaks against the 15M FVG direction.
   - All post-trigger survival, excursion (`MFE / MAE`), and barrier outcomes begin strictly on the **next 1-minute bar (`trig_idx + 1`)** after the trigger bar closes. Conservative tie-breaking assumes SL hits before TP if both barriers lie within the same 1-minute bar.

---

## 3. Core Empirical Findings

### 3.1 Structural Survival & 3-Layer Multi-Timeframe Confluence

![60-Minute 15M FVG Survival by Final 1M ORB Regime](charts/chart_01_orb_survival_and_1h_confluence.png)

| Asset | Baseline 60m Survival | 1M ORB Opposed (`N`) | 1M ORB Aligned (`N`) | Aligned vs Opposed Diff | Two-Prop `z` & `p-value` | 1H Dev + 15M + 1M ORB Aligned (`N`) | 1H Dev + 15M + 1M ORB Opposed |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **USTEC** | `57.93%` | `47.66%` (`235`) | **`67.23%`** (`238`) | **`+19.57 pp`** | `z = 4.304`, **`p = 1.68e-5`** | **`82.76%`** (`58`) | `43.14%` (`51`) |
| **XAUUSD** | `61.62%` | `48.89%` (`225`) | **`71.31%`** (`244`) | **`+22.42 pp`** | `z = 4.964`, **`p = 6.91e-7`** | **`80.49%`** (`41`) | `40.82%` (`49`) |
| **BTCUSD** | `65.71%` | `61.11%` (`198`) | **`68.31%`** (`183`) | `+7.19 pp` | `z = 1.467`, `p = 0.142` | **`71.88%`** (`32`) | `66.00%` (`50`) |

**Interpretation:**
- On session-structured institutional markets (**Nasdaq 100** and **Gold**), order flow in the minutes immediately following `C3` relative to the Final 1M ORB is a powerful predictor of whether the 15M FVG will remain uninvalidated for the next hour (`p < 10⁻⁵`).
- When a **developing 1H FVG** is simultaneously active in the same direction, survival exceeds **80%** on both Nasdaq (`82.8%`) and Gold (`80.5%`), creating a **~40 percentage-point** structural gap between ORB-Aligned and ORB-Opposed regimes.
- On 24/7 retail-heavy **Bitcoin**, the directional effect has the same positive sign (`+7.2 pp`) but lower statistical confidence (`p = 0.142`), reflecting higher 1-minute stop-run noise around round levels.

---

### 3.2 Chronological Out-of-Sample Robustness (First 50% vs. Second 50%)

![In-Sample vs Out-of-Sample Stability](charts/chart_02_is_vs_oos_stability.png)

| Asset | In-Sample (First 50%) Aligned vs Opposed | Out-of-Sample (Second 50%) Aligned vs Opposed | OOS Stability Verdict |
| :--- | :---: | :---: | :--- |
| **XAUUSD (Gold)** | `71.43%` vs `48.51%` (`+22.9 pp`) | **`71.17%` vs `49.19%`** (`+22.0 pp`) | **Exceptionally Stable** (`<0.3 pp` drift) |
| **USTEC (Nasdaq)** | `70.54%` vs `46.73%` (`+23.8 pp`) | **`63.30%` vs `48.44%`** (`+14.9 pp`) | **Consistent Positive Separation** |
| **BTCUSD (Bitcoin)** | `73.12%` vs `57.73%` (`+15.4 pp`) | `63.33%` vs `64.36%` (`-1.0 pp`) | **Regime-Dependent / Unstable on 1m** |

---

### 3.3 Excursion Asymmetry vs. Naive Breakout Chasing (Honest Execution Analysis)

![MFE/MAE Lift vs Retest Microstructure](charts/chart_03_mfe_mae_and_retest_mechanics.png)

| Asset | 60m Gap Retest Rate | Baseline MFE/MAE | 1H + 15M + ORB MFE/MAE | Naive `1R` Chase (ORB-Aligned, Spread-Adj) | Counter-Reversion `1R` (USTEC ORB-Opposed) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **USTEC** | **`68.08%`** | `0.998x` | **`1.247x`** | `43.28% WR` (`PF 0.768`) | **`54.89% WR` (`PF 1.235`, `N=235`)** |
| **XAUUSD** | **`63.75%`** | `1.071x` | **`1.293x`** | `47.95% WR` (`PF 0.877`) | `45.78% WR` (`PF 0.837`, `N=225`) |
| **BTCUSD** | **`70.42%`** | `1.196x` | **`1.385x`** | `43.72% WR` (`PF 0.746`) | `43.94% WR` (`PF 0.737`, `N=198`) |

**Why does a zone with `71%–83%` structural survival lose money (`PF 0.75–0.88`) if chased blindly?**
1. **High Retest Probability (`63.8%–70.4%`):** Roughly two out of three confirmed 15M FVGs experience a liquidity pullback back into the gap within 60 minutes.
2. **Adverse Entry Location:** Entering a market order *after* the 1M ORB breakout bar has already extended away from the gap places a tight `1.0×ATR` stop directly inside the normal retest path — getting stopped out *before* the FVG holds and continues!
3. **Actionable Microstructure Conclusion:**
   - **Do NOT use the Final 1M ORB as a blind market-chase signal.**
   - **DO use `Developing 1H FVG + Confirmed 15M FVG + Final 1M ORB` as a Structural Bias & Invalidation Filter** (where `MFE/MAE` expands to `1.25×–1.39×` and structural survival exceeds `80%`), paired with **patient pullback/limit entry into the gap** or wider structure-anchored risk.
   - Notably, on Nasdaq (`USTEC`), an immediate **ORB-Opposed breakdown** (`N = 235`) actually showed statistically interesting mean-reversion/gap-fill behavior (`54.89% WR`, `PF 1.235` after `1.50 pt` spread) — a natural candidate for **Research Note #02**!

---

## 4. Limitations & Next Research Steps

- **Sample Horizon:** Current cached 1-minute histories span ~7 weeks (`Oct–Dec 2026`, `50,000` bars per instrument). Multi-year tick/1m validation across varying VIX/volatility regimes is planned next.
- **Execution Friction:** Conservative fixed spreads were deducted (`USTEC 1.5 pts`, `XAUUSD $0.25`, `BTCUSD $15`), without dynamic news-spike slippage modeling.
- **Upcoming Study (#02):** Limit-order pullback execution inside `1H Dev + 15M + 1M ORB` regimes vs. `ORB-Opposed` Nasdaq gap-fill mean reversion across multi-month out-of-sample windows.

---

## 5. Reproducibility

Run [`reproduce_study.py`](reproduce_study.py) against any standard 1-minute OHLC JSON array (`time, open, high, low, close, volume`). Raw output metrics are archived in [`results_summary.json`](results_summary.json).
