# CreditPulse Desktop

**🌐 Language:** **English** | [Русский](README.ru.md) | [O'zbekcha](README.uz.md)
<img width="1226" height="783" alt="2026-12-27 (1)" src="https://github.com/user-attachments/assets/6b687029-4f50-4528-afbc-a4dbca4fd788" />


**Offline-first Corporate Credit Risk, Stress-Testing & Bank Reconciliation Desktop App** — built with Python, Flet 1.0, DuckDB, XGBoost, SHAP, ReportLab, and OpenPyXL.

All financial data, bank statements, and generated PDF reports stay strictly on your local computer — nothing is sent to the cloud.

## Key Features (v2.2.0 — Pro Edition)

- **Explainable ML Credit Scoring (`XGBoost` + `SHAP`):** Predicts corporate default probability (`PD%`, **test ROC-AUC = 0.8803**) and visually explains the top drivers behind every decision.
- **Automated Financial Health Ratios:** Calculates DSCR, Current Ratio, Debt/Equity, EBITDA Margin, Interest Coverage, Collateral Coverage, and Altman Z'-score proxy.
- **Manual Company Evaluation & Persistence:** Enter real company figures via **`+ New Company`**; saved locally in `~/.creditpulse_companies.json` so they persist across sessions.
- **2-Company Side-by-Side Comparison (`Compare`):** Compare any two borrowers across 11 key metrics with highlighted winners and safer-borrower recommendation.
- **3-Currency Switcher (`USD | UZS | RUB`):** Switch revenue and EBITDA displays between USD, Uzbek sum, and Russian ruble in one click.
- **Monte Carlo Crisis Stress Testing (10,000 scenarios):** Adjust revenue-drop and interest-rate sliders to measure base/median/P05 DSCR, cash-shortfall risk, and resilience (`STRONG` / `MODERATE` / `FRAGILE`).
- **DuckDB SQL Bank Reconciliation:** Upload your own **CSV or Excel (`.xlsx`)** bank statements and internal ledger files, detect `MATCHED`, `AMOUNT_MISMATCH`, `MISSING_IN_LEDGER`, `MISSING_IN_BANK`, and `DUPLICATE_IN_LEDGER`, and **export discrepancies directly to Excel**.
- **1-Click PDF Credit Memo:** Generates a formatted committee memo with SHAP and Monte Carlo charts, saved directly to your Desktop and opened automatically.
- **Modern UX & Multilingual Interface:** Smooth fade tab transitions (`ft.AnimatedSwitcher`), **Light / Dark mode**, custom `.ico` app icon, built-in **User Guide (`?`)**, and full **`UZ | RU | EN`** interface.

## Getting Started

### Option 1: Download Windows App (No Python Needed)
Download **`CreditPulseDesktop.exe`** from **[Releases (v2.2.0)](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop/releases)** and run it directly. *(If Windows SmartScreen appears, click **More info → Run anyway**.)*

### Option 2: Run from Source
```bash
git clone [https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git)
cd creditpulse-desktop
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python ui/app.py
