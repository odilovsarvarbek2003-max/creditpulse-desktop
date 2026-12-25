from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def generate_reconciliation_data(
    n_base: int = 240, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate realistic bank statement and internal ERP ledger with intentional discrepancies."""
    rng = np.random.default_rng(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    start_date = pd.Timestamp("2026-07-01")
    counterparties = [
        "UzAuto Suppliers LLC",
        "Navoi Energy Corp",
        "Tashkent Logistics Group",
        "SilkRoad Retail LLC",
        "Samarkand Agro Trade",
        "Hamkor Leasing",
        "State Tax Committee",
        "Payroll Batch",
        "Bank Service Fee",
        "Orient Wholesale",
    ]

    bank_rows = []
    ledger_rows = []

    for i in range(1, n_base + 1):
        tx_date = start_date + pd.Timedelta(days=int(rng.integers(0, 120)))
        cp = str(rng.choice(counterparties))
        tx_ref = f"TX-{2026}{i:05d}"

        if cp in ("SilkRoad Retail LLC", "Samarkand Agro Trade", "Orient Wholesale"):
            amount = round(float(rng.uniform(5_000, 120_000)), 2)
            tx_type = "CREDIT"
        elif cp == "Bank Service Fee":
            amount = round(-float(rng.uniform(15, 350)), 2)
            tx_type = "DEBIT"
        else:
            amount = round(-float(rng.uniform(1_500, 65_000)), 2)
            tx_type = "DEBIT"

        bank_rows.append(
            {
                "tx_ref": tx_ref,
                "tx_date": tx_date.strftime("%Y-%m-%d"),
                "counterparty": cp,
                "amount": amount,
                "currency": "USD",
                "tx_type": tx_type,
                "description": f"{cp} settlement {tx_ref}",
            }
        )

        # Introduce realistic reconciliation discrepancies
        roll = rng.random()
        if roll < 0.04:
            # Missing in ledger (e.g., unbooked bank fee / FX charge)
            continue
        elif roll < 0.08:
            # Amount mismatch (e.g., FX fee deduction or rounding/typo)
            diff = round(float(rng.uniform(12.5, 480.0)) * rng.choice([-1, 1]), 2)
            ledger_amount = round(amount + diff, 2)
        else:
            ledger_amount = amount

        ledger_rows.append(
            {
                "tx_ref": tx_ref,
                "posting_date": (tx_date + pd.Timedelta(days=int(rng.integers(0, 2)))).strftime("%Y-%m-%d"),
                "counterparty": cp,
                "amount": ledger_amount,
                "currency": "USD",
                "account_code": "5110" if tx_type == "CREDIT" else "6010",
                "description": f"ERP entry for {cp}",
            }
        )

        # Occasional duplicate entry in internal ledger
        if roll >= 0.98:
            ledger_rows.append(
                {
                    "tx_ref": tx_ref,
                    "posting_date": tx_date.strftime("%Y-%m-%d"),
                    "counterparty": cp,
                    "amount": ledger_amount,
                    "currency": "USD",
                    "account_code": "6010",
                    "description": f"ERP duplicate entry for {cp}",
                }
            )

    # Extra ledger-only rows (in transit / pending bank clearing)
    for j in range(1, 9):
        tx_date = start_date + pd.Timedelta(days=int(rng.integers(90, 120)))
        ledger_rows.append(
            {
                "tx_ref": f"TX-PEND-{j:03d}",
                "posting_date": tx_date.strftime("%Y-%m-%d"),
                "counterparty": str(rng.choice(counterparties)),
                "amount": round(-float(rng.uniform(2_000, 18_000)), 2),
                "currency": "USD",
                "account_code": "6010",
                "description": "Pending bank transfer (not yet cleared)",
            }
        )

    bank_df = pd.DataFrame(bank_rows)
    ledger_df = pd.DataFrame(ledger_rows)

    bank_df.to_csv(DATA_DIR / "bank_statement.csv", index=False)
    ledger_df.to_csv(DATA_DIR / "internal_ledger.csv", index=False)
    return bank_df, ledger_df


def generate_credit_dataset(n_companies: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Generate realistic corporate credit underwriting dataset for XGBoost + SHAP."""
    rng = np.random.default_rng(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    sectors = ["Manufacturing", "Retail", "Logistics", "Agribusiness", "IT Services", "Construction"]

    revenue = rng.lognormal(mean=14.3, sigma=0.8, size=n_companies)  # ~$0.5M - $15M
    ebitda_margin = np.clip(rng.normal(0.18, 0.08, size=n_companies), -0.05, 0.45)
    ebitda = revenue * ebitda_margin
    net_income = ebitda * np.clip(rng.normal(0.62, 0.15, size=n_companies), 0.1, 0.9)

    total_assets = revenue * rng.uniform(0.7, 2.2, size=n_companies)
    current_assets = total_assets * rng.uniform(0.25, 0.65, size=n_companies)
    debt_ratio = np.clip(rng.beta(2.2, 2.8, size=n_companies), 0.05, 0.92)
    total_debt = total_assets * debt_ratio
    current_liabilities = current_assets / np.clip(rng.normal(1.55, 0.65, size=n_companies), 0.35, 4.5)
    cash = current_assets * rng.uniform(0.08, 0.45, size=n_companies)

    interest_expense = total_debt * rng.uniform(0.09, 0.19, size=n_companies)
    annual_debt_service = total_debt * rng.uniform(0.18, 0.36, size=n_companies)
    loan_requested = np.clip(revenue * rng.uniform(0.08, 0.45, size=n_companies), 50_000, 5_000_000)
    collateral_coverage = np.clip(rng.normal(1.25, 0.45, size=n_companies), 0.25, 2.8)
    years_in_business = rng.integers(1, 22, size=n_companies)
    past_due_days = np.where(
        rng.random(n_companies) < 0.72,
        0,
        rng.integers(5, 120, size=n_companies),
    )

    # Financial ratios
    dscr = ebitda / np.maximum(annual_debt_service, 1.0)
    current_ratio = current_assets / np.maximum(current_liabilities, 1.0)
    debt_to_equity = total_debt / np.maximum(total_assets - total_debt, 1.0)

    # Realistic latent default probability (economic intuition preserved for SHAP)
    logit = (
        -0.8
        - 1.15 * np.clip(dscr, 0, 5)
        - 0.65 * np.clip(current_ratio, 0, 4)
        - 0.85 * np.clip(collateral_coverage, 0, 2.5)
        + 0.42 * np.clip(debt_to_equity, 0, 6)
        + 0.032 * past_due_days
        - 0.055 * years_in_business
        + rng.normal(0, 0.55, size=n_companies)
    )
    prob_default = 1.0 / (1.0 + np.exp(-logit))
    default_flag = (rng.random(n_companies) < prob_default).astype(int)

    df = pd.DataFrame(
        {
            "company_id": [f"CMP-{i:04d}" for i in range(1, n_companies + 1)],
            "company_name": [f"Enterprise {i:04d} LLC" for i in range(1, n_companies + 1)],
            "sector": rng.choice(sectors, size=n_companies),
            "revenue": np.round(revenue, 2),
            "ebitda": np.round(ebitda, 2),
            "net_income": np.round(net_income, 2),
            "total_assets": np.round(total_assets, 2),
            "current_assets": np.round(current_assets, 2),
            "current_liabilities": np.round(current_liabilities, 2),
            "total_debt": np.round(total_debt, 2),
            "cash": np.round(cash, 2),
            "interest_expense": np.round(interest_expense, 2),
            "annual_debt_service": np.round(annual_debt_service, 2),
            "loan_requested": np.round(loan_requested, 2),
            "collateral_coverage": np.round(collateral_coverage, 2),
            "years_in_business": years_in_business,
            "past_due_days_max": past_due_days,
            "default_flag": default_flag,
        }
    )

    df.to_csv(DATA_DIR / "credit_applications.csv", index=False)
    return df


if __name__ == "__main__":
    bank_df, ledger_df = generate_reconciliation_data()
    credit_df = generate_credit_dataset()
    print(f"bank_statement.csv:      {len(bank_df)} qator")
    print(f"internal_ledger.csv:     {len(ledger_df)} qator")
    print(f"credit_applications.csv: {len(credit_df)} korxona (Default: {credit_df['default_flag'].mean():.1%})")