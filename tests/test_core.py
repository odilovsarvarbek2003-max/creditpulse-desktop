import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.credit_engine import CreditScoringEngine, add_financial_ratios
from core.reconciler import reconcile_statements
from core.stress_test import run_monte_carlo_stress_test


def test_reconciler_detects_discrepancies():
    result = reconcile_statements()
    s = result["summary"]
    assert s["total_records"] > 0
    assert s["matched"] > 0
    assert s["discrepancies"] > 0
    assert s["matched"] + s["discrepancies"] == s["total_records"]
    statuses = set(s["by_status"].keys())
    assert "MATCHED" in statuses
    assert "AMOUNT_MISMATCH" in statuses
    assert "MISSING_IN_LEDGER" in statuses


def test_financial_ratios_calculation():
    df = pd.DataFrame([{
        "revenue": 1_000_000,
        "ebitda": 200_000,
        "net_income": 120_000,
        "total_assets": 800_000,
        "current_assets": 300_000,
        "current_liabilities": 150_000,
        "total_debt": 250_000,
        "interest_expense": 25_000,
        "annual_debt_service": 100_000,
        "loan_requested": 150_000,
        "collateral_coverage": 1.3,
        "years_in_business": 6,
        "past_due_days_max": 0,
    }])
    out = add_financial_ratios(df)
    assert round(float(out.iloc[0]["dscr"]), 2) == 2.00
    assert round(float(out.iloc[0]["current_ratio"]), 2) == 2.00
    assert float(out.iloc[0]["altman_z"]) > 0


def test_credit_engine_roc_auc_and_shap():
    engine = CreditScoringEngine()
    metrics = engine.train()
    assert metrics["roc_auc"] >= 0.78
    sample = engine.score_company(engine.data.iloc[0])
    assert sample["decision"] in ("APPROVE", "REVIEW", "DECLINE")
    assert 0.0 <= sample["pd_pct"] <= 100.0
    assert len(sample["shap_drivers"]) == 5


def test_monte_carlo_stress_test():
    res = run_monte_carlo_stress_test(
        revenue=2_000_000,
        ebitda=400_000,
        annual_debt_service=200_000,
        total_debt=800_000,
        cash=150_000,
        revenue_shock_pct=-10.0,
        rate_hike_pct=3.0,
        n_simulations=5000,
    )
    assert res["base_dscr"] == 2.0
    assert 0.0 <= res["breach_prob_pct"] <= 100.0
    assert res["resilience"] in ("STRONG", "MODERATE", "FRAGILE")
