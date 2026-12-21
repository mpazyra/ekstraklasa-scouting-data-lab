# PKO BP Ekstraklasa 26/27 — Data Lab

Interactive Streamlit scouting and decision-support application for **PKO BP Ekstraklasa (2026/27)** built on **FotMob** player statistics.

> **Data snapshot:** Statistics reflect **23.11 (after Matchday 15)**.

## Overview

The app ranks players using a **100-point weighted percentile scoring model** rather than a black-box machine learning model. It is designed as a standalone tooling/decision-support repository (separate from static BI reports) to filter cohorts, test custom tactical profiles, inspect score breakdowns, and export BI-ready CSV files.

## How the Scoring Model Works

1. **Data loading & parsing**
   - Combines the primary CSV (and an optional secondary CSV uploaded via *Add another league*).
   - Parses numeric metrics (stripping spaces, `%`, non-breaking spaces, and normalizing decimal separators).
   - **Missing-value handling:** Metrics outside `Goalkeeping` are imputed to `0` where appropriate; `Goalkeeping` metrics keep missing values un-imputed during parsing so outfield players are not artificially penalized.
2. **Benchmark pool**
   - Built from active **position**, **position match mode** (`Main position only`, `Main or alternative`, `Alternative positions only`), and **minutes played** filters.
   - **Team** and **player name** filters are *not* applied to the benchmark pool, so a single player or club view is still evaluated against the broader cohort.
3. **Group percentiles (`compute_group_percentile`)**
   - For each active metric with weight $w_i > 0$ ($\sum w_i = 100$), computes each player's percentile rank $p_i \in [0, 1]$ against the sorted benchmark values (using mid-rank averaging on ties).
   - If **Less = better** is selected, inverts the percentile to $1 - p_i$.
4. **Weighted `⭐ Scouting score` & breakdown**
   - Computes the final score on a `0–100` scale:
     $$\text{Score} = \sum w_i \cdot p_i$$
   - Outputs both `(pts / w)` (point contribution to the total score) and `(pct)` (percentile rank in the benchmark group).

## Key Limitations & Methodological Notes

- **No automatic per-90 enforcement:** The scorer does not check whether a column is per-90 or cumulative; mixing raw totals and per-90 metrics in weights reflects input design choices.
- **Zero imputation outside Goalkeeping:** Low-minute or missing entries can create ties at `0` in non-GK metrics.
- **Filtered ranking:** `Rank` (`1..N`) is assigned after filtering and sorting by `⭐ Scouting score` descending.

## Example Workflow: Pressing / Box-Threat Striker (Snapshot: 23.11, after Matchday 15)

1. **Cohort & Filters (`assets/01-filters-cohort.png`)**
   - Position: `ST` with **Main or alternative** matching (`n = 56` in the benchmark pool).
   - Minutes slider set to `400–1350` (players near the lower edge, e.g., `414` minutes, can appear depending on source values/rounding).
   - Team and name filters left open to keep a league-wide benchmark.

   ![Filters and benchmark cohort](assets/01-filters-cohort.png)

2. **Metric Selection & 100-Point Weights (`assets/02-weights-100pts.png`)**
   - Selected 4 metrics (`More = better`) totaling **100 / 100 pts**:
     - `Possession won final 3rd per 90` — **50 pts**
     - `Defensive actions per 90` — **25 pts**
     - `Shots on target per 90` — **15 pts**
     - `Expected goals (xG) per 90` — **10 pts**

   ![Weighted scouting score setup](assets/02-weights-100pts.png)

3. **Custom Table Layout & Ranking (`assets/03-ranking-table.png`)**
   - Customized visible columns via FotMob section tiles (`Top stats`, `Attack`, `Defense`), adding `Goals per 90` alongside the scored metrics.
   - Displays color-coded section legend, `⭐ Scouting score`, and CSV export (`ekstraklasa_scouting_main.csv`).

   ![Main ranking table](assets/03-ranking-table.png)

4. **Score Breakdown & Percentiles (`assets/04-score-breakdown.png`)**
   - Breaks down each player's total into `(pts / w)` and `(pct)` inside the `ST` benchmark group, with CSV export (`ekstraklasa_scouting_breakdown.csv`).

   ![Score breakdown by metric](assets/04-score-breakdown.png)

## Repository Structure

```text
.
├── app.py                  # Streamlit application (or python/app.py if nested)
├── requirements.txt
├── .gitignore
├── README.md
└── assets/
    ├── 01-filters-cohort.png
    ├── 02-weights-100pts.png
    ├── 03-ranking-table.png
    └── 04-score-breakdown.png
```

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

*(If you place the app inside a `python/` folder, run `streamlit run python/app.py` and keep any local CSV/legend files in the expected relative location.)*

## Data Attribution & Disclaimer

- **Non-commercial use only** — independent analytical and scouting portfolio project.
- Player statistics reference **FotMob** (snapshot: **23.11, after Matchday 15**).
- Code was written with AI assistance and manually reviewed and verified.
