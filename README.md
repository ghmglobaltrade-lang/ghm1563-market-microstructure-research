# GHM 1563 TH — Quantitative Market Microstructure & Trading Systems Research

**Founder & Independent Researcher:** Gagik Mkoyan (Yerevan, Armenia)  
**Research Platform:** [ghm1563th.com](https://ghm1563th.com) · **YouTube (EN):** [@GHM1563_TH](https://www.youtube.com/@GHM1563_TH) · **YouTube (RU):** [@GHM1563_TH_Terminal](https://www.youtube.com/@GHM1563_TH_Terminal)  
**Institutional / R&D / Sponsorship Contact (Written EN / RU / HY):** `support@ghm1563th.com`

---

## Research Philosophy

Most retail trading content promotes black-box arrows, cherry-picked screenshots, or repainting indicators. **GHM 1563 TH Research Lab** operates on three strict empirical rules:

1. **Strict Zero-Repaint & Causal Execution:** Every indicator and backtest is evaluated strictly *after* bar confirmation with zero lookahead bias and explicit spread deduction.
2. **Honest Reporting (Including Negative Results):** We publish structural edges alongside honest execution failures (e.g., why chasing stretched breakout bars underperforms despite high structural survival).
3. **Cross-Asset & Out-of-Sample Validation:** Hypotheses are tested across independent asset classes (**Equity Indices, Precious Metals, Cryptocurrencies**) and split chronologically into In-Sample and Out-of-Sample halves.

> *Note: Proprietary desktop terminal source code for the GHM 1563 TH workstation (MT5 Local Bridge, Crypto 1:1 Level-2 DOM, NinjaTrader 8 CME L2) remains closed-source. This public repository contains transparent empirical research notes, statistical tables, charts, and standalone methodology scripts for peer review and collaboration.*

---

## Published Empirical Studies

### 📊 [Research Note #01: Multi-Timeframe 15M Fair Value Gaps & Final 1-Minute Confirming-Candle ORB Microstructure](studies/01_mtf_fvg_confirming_1m_orb/RESEARCH_NOTE_01.md)
*Evaluated across **150,000 real 1-minute OHLC bars** (`50,000` USTEC Nasdaq 100 · `50,000` XAUUSD Gold · `50,000` BTCUSD Bitcoin | `N = 1,324` confirmed 15M FVGs).*

![15M FVG Survival by Final 1M ORB Regime](studies/01_mtf_fvg_confirming_1m_orb/charts/chart_01_orb_survival_and_1h_confluence.png)

| Asset (50,000 1m bars each) | Confirmed 15M FVGs | 1M ORB Opposed (60m Survival) | 1M ORB Aligned (60m Survival) | Separation & p-value | 1H Dev + 15M + 1M ORB Survival | MFE / MAE Lift |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Nasdaq 100 (`USTEC`)** | `473` | `47.7%` | **`67.2%`** | **`+19.6 pp`** (`p = 1.7e-5`) | **`82.8%`** (`N=58`) | `1.00x → 1.25x` |
| **Gold (`XAUUSD`)** | `469` | `48.9%` | **`71.3%`** | **`+22.4 pp`** (`p = 6.9e-7`) | **`80.5%`** (`N=41`) | `1.07x → 1.29x` |
| **Bitcoin (`BTCUSD`)** | `382` | `61.1%` | **`68.3%`** | `+7.2 pp` (`p = 0.14`) | **`71.9%`** (`N=32`) | `1.20x → 1.39x` |

**Core Takeaways:**
- The final 1-minute candle closing a 3-candle 15M FVG (**Confirming-Candle ORB**) produces a highly significant structural survival separation on institutional session markets (**Nasdaq `p = 1.7×10⁻⁵`**, **Gold `p = 6.9×10⁻⁷`**) that holds cleanly **Out-of-Sample** (Gold: `71.4%` IS vs `71.2%` OOS).
- Layering a causal **Developing 1H FVG** on top pushes 60-minute survival to **80.5%–82.8%** and lifts directional excursion asymmetry (`MFE / MAE`) to **1.25×–1.39×** across all three markets.
- **Honest Execution Warning:** Blindly chasing the 1-minute ORB breakout with a tight `1.0×ATR` market order yields negative expectancy (`PF 0.75–0.88`) because **63.8%–70.4%** of 15M FVGs retest the gap within 60 minutes. The Confirming-Candle ORB is therefore validated as a **Structural Regime & Invalidation Filter**, not a blind market-chase trigger.

▶ **Watch the Live Terminal Walkthrough & Real-Time Follow-Up:**
- English (Full Part 1): [Multi-TF FVG Mechanics, 3-Candle Boxes & Final 1-Min ORB Strength Zone (USTEC)](https://www.youtube.com/watch?v=XBmbU0XVVvM) · [Live Follow-Up (+282 pts Continuation)](https://www.youtube.com/shorts/CQeBkQIxoM4)
- Russian (Full Part 1): [Как проверить силу 15M FVG? Секрет последней 1M свечи (ORB) и 3-свечные боксы](https://www.youtube.com/watch?v=7qd1hCdovrg) · [Живое продолжение (+282 пункта)](https://www.youtube.com/shorts/vV227HHyD7s)

---

## Live Analytical Workstation Architecture (`GHM 1563 TH v2.5.0`)

To study market microstructure without browser latency or repainting scripts, we engineered a zero-custody Windows desktop workstation suite:
- **GHM 1563 TH (MT5 Local Bridge):** Direct local IPC feed for Forex, Indices (`USTEC`), and Commodities (`XAUUSD`), up to 50,000 deep historical candles.
- **GHM 1563 Crypto TH:** Live 1:1 Level-2 Order Book (DOM) for Binance, Bybit, OKX, and MEXC.
- **GHM 1563 NT8 TH:** Real CME Futures Level-2 integration via local NinjaTrader 8.
- **Security & Integrity:** Zero custody of broker passwords or funds, Ed25519 + SHA-256 binary verification, local Windows DPAPI encryption.

---

## Collaboration & Contact

Feedback, statistical critiques, replication checks, and institutional research discussions are always welcome via GitHub Issues, YouTube comments, or written email (`support@ghm1563th.com`).

*Disclaimer: All research notes and software tools published by GHM 1563 TH are strictly for educational, statistical, and analytical research purposes and do not constitute investment advice.*
