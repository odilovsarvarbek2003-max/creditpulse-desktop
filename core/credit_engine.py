from pathlib import Path
import numpy as np
import pandas as pd
import shap
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

FEATURE_COLS = [
    "dscr",
    "current_ratio",
    "debt_to_equity",
    "ebitda_margin",
    "interest_coverage",
    "altman_z",
    "collateral_coverage",
    "years_in_business",
    "past_due_days_max",
    "loan_to_revenue",
]


def add_financial_ratios(df: pd.DataFrame) -> pd.DataFrame:
    """Compute core corporate credit underwriting ratios & Altman Z'-Score."""
    out = df.copy()
    out["dscr"] = np.clip(out["ebitda"] / np.maximum(out["annual_debt_service"], 1.0), -2, 15)
    out["current_ratio"] = np.clip(out["current_assets"] / np.maximum(out["current_liabilities"], 1.0), 0, 10)
    equity = np.maximum(out["total_assets"] - out["total_debt"], 1.0)
    out["debt_to_equity"] = np.clip(out["total_debt"] / equity, 0, 15)
    out["ebitda_margin"] = out["ebitda"] / np.maximum(out["revenue"], 1.0)
    out["interest_coverage"] = np.clip(out["ebitda"] / np.maximum(out["interest_expense"], 1.0), -5, 25)
    out["loan_to_revenue"] = out["loan_requested"] / np.maximum(out["revenue"], 1.0)

    # Altman Z'-Score proxy (private manufacturing/corporate)
    working_capital = out["current_assets"] - out["current_liabilities"]
    assets = np.maximum(out["total_assets"], 1.0)
    retained_est = out["net_income"] * np.minimum(out["years_in_business"], 5) * 0.4
    out["altman_z"] = (
        0.717 * (working_capital / assets)
        + 0.847 * (retained_est / assets)
        + 3.107 * (out["ebitda"] / assets)
        + 0.420 * (equity / np.maximum(out["total_debt"], 1.0))
        + 0.998 * (out["revenue"] / assets)
    )
    return out


class CreditScoringEngine:
    def __init__(self) -> None:
        self.model: XGBClassifier | None = None
        self.explainer: shap.TreeExplainer | None = None
        self.roc_auc: float = 0.0
        self.data: pd.DataFrame | None = None

    def train(self, csv_path: str | Path | None = None) -> dict:
        path = Path(csv_path) if csv_path else DATA_DIR / "credit_applications.csv"
        df = pd.read_csv(path)
        df = add_financial_ratios(df)
        self.data = df

        X = df[FEATURE_COLS]
        y = df["default_flag"]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.25, random_state=42, stratify=y
        )

        # Handle class imbalance cleanly
        pos_weight = float((y_train == 0).sum() / max((y_train == 1).sum(), 1))

        self.model = XGBClassifier(
            n_estimators=180,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=pos_weight,
            eval_metric="logloss",
            random_state=42,
        )
        self.model.fit(X_train, y_train)

        test_probs = self.model.predict_proba(X_test)[:, 1]
        self.roc_auc = float(roc_auc_score(y_test, test_probs))
        self.explainer = shap.TreeExplainer(self.model)

        return {
            "rows": len(df),
            "default_rate_pct": round(float(y.mean() * 100), 2),
            "roc_auc": round(self.roc_auc, 4),
        }

    def score_company(self, company_row: pd.Series | dict) -> dict:
        if self.model is None or self.explainer is None:
            raise RuntimeError("Model hali o'qitilmagan. Avval .train() ni chaqiring.")

        row_df = pd.DataFrame([company_row])
        if "dscr" not in row_df.columns:
            row_df = add_financial_ratios(row_df)

        X_one = row_df[FEATURE_COLS]
        pd_prob = float(self.model.predict_proba(X_one)[0, 1])

        shap_vals = self.explainer.shap_values(X_one)
        if isinstance(shap_vals, list):
            vals = shap_vals[1][0]
        else:
            vals = shap_vals[0]

        contributions = [
            {
                "feature": col,
                "value": round(float(X_one.iloc[0][col]), 2),
                "shap_impact": round(float(val), 4),
            }
            for col, val in zip(FEATURE_COLS, vals)
        ]
        contributions.sort(key=lambda x: abs(x["shap_impact"]), reverse=True)

        if pd_prob < 0.15:
            rating, decision = "A / Low Risk", "APPROVE"
        elif pd_prob < 0.35:
            rating, decision = "BBB / Medium Risk", "REVIEW"
        else:
            rating, decision = "B / High Risk", "DECLINE"

        return {
            "company_id": str(row_df.iloc[0].get("company_id", "N/A")),
            "company_name": str(row_df.iloc[0].get("company_name", "N/A")),
            "pd_pct": round(pd_prob * 100, 2),
            "rating": rating,
            "decision": decision,
            "ratios": {k: round(float(X_one.iloc[0][k]), 2) for k in FEATURE_COLS},
            "shap_drivers": contributions[:5],
        }


if __name__ == "__main__":
    engine = CreditScoringEngine()
    metrics = engine.train()
    print("=== XGBOOST + SHAP NATIJASI ===")
    print(f"Korxonalar soni: {metrics['rows']}")
    print(f"Defolt ulushi:   {metrics['default_rate_pct']}%")
    print(f"Test ROC-AUC:    {metrics['roc_auc']}")

    sample = engine.score_company(engine.data.iloc[0])
    print(f"\nNamuna: {sample['company_name']} -> PD: {sample['pd_pct']}% | {sample['rating']} | {sample['decision']}")
    print("Top SHAP omillar:")
    for d in sample["shap_drivers"]:
        print(f"  - {d['feature']}: {d['value']} (ta'siri: {d['shap_impact']:+.4f})")