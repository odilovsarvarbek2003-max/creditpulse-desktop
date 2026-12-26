from pathlib import Path
import duckdb
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

REQUIRED_BANK_COLS = {"tx_ref", "tx_date", "counterparty", "amount"}
REQUIRED_LEDGER_COLS = {"tx_ref", "posting_date", "counterparty", "amount"}


def _load_table(file_path: Path) -> pd.DataFrame:
    ext = file_path.suffix.lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        df = pd.read_csv(file_path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def reconcile_statements(
    bank_path: str | Path | None = None,
    ledger_path: str | Path | None = None,
    tolerance: float = 0.01,
) -> dict:
    """Reconcile bank statement against internal ERP ledger (CSV or Excel) using DuckDB SQL."""
    bank_file = Path(bank_path) if bank_path else DATA_DIR / "bank_statement.csv"
    ledger_file = Path(ledger_path) if ledger_path else DATA_DIR / "internal_ledger.csv"

    bank_df = _load_table(bank_file)
    ledger_df = _load_table(ledger_file)

    missing_bank = REQUIRED_BANK_COLS - set(bank_df.columns)
    if missing_bank:
        raise ValueError(f"Bank faylida ustunlar yetishmayapti: {', '.join(sorted(missing_bank))}")

    missing_ledger = REQUIRED_LEDGER_COLS - set(ledger_df.columns)
    if missing_ledger:
        raise ValueError(f"Ledger faylida ustunlar yetishmayapti: {', '.join(sorted(missing_ledger))}")

    bank_df["tx_ref"] = bank_df["tx_ref"].astype(str).str.strip()
    bank_df["tx_date"] = bank_df["tx_date"].astype(str).str.strip()
    bank_df["amount"] = pd.to_numeric(bank_df["amount"], errors="coerce").fillna(0.0)

    ledger_df["tx_ref"] = ledger_df["tx_ref"].astype(str).str.strip()
    ledger_df["posting_date"] = ledger_df["posting_date"].astype(str).str.strip()
    ledger_df["amount"] = pd.to_numeric(ledger_df["amount"], errors="coerce").fillna(0.0)

    con = duckdb.connect(database=":memory:")
    con.register("bank", bank_df)
    con.register("ledger", ledger_df)

    query = f"""
    WITH ledger_numbered AS (
        SELECT
            tx_ref,
            posting_date,
            counterparty,
            amount,
            COUNT(*) OVER (PARTITION BY tx_ref) AS ref_count,
            ROW_NUMBER() OVER (PARTITION BY tx_ref ORDER BY posting_date) AS rn
        FROM ledger
    ),
    ledger_dedup AS (
        SELECT * FROM ledger_numbered WHERE rn = 1
    ),
    joined AS (
        SELECT
            COALESCE(b.tx_ref, l.tx_ref) AS tx_ref,
            COALESCE(b.tx_date, l.posting_date) AS tx_date,
            COALESCE(b.counterparty, l.counterparty) AS counterparty,
            b.amount AS bank_amount,
            l.amount AS ledger_amount,
            ROUND(COALESCE(b.amount, 0) - COALESCE(l.amount, 0), 2) AS variance,
            COALESCE(l.ref_count, 0) AS ledger_count,
            CASE
                WHEN b.tx_ref IS NULL THEN 'MISSING_IN_BANK'
                WHEN l.tx_ref IS NULL THEN 'MISSING_IN_LEDGER'
                WHEN l.ref_count > 1 THEN 'DUPLICATE_IN_LEDGER'
                WHEN ABS(b.amount - l.amount) > {tolerance} THEN 'AMOUNT_MISMATCH'
                ELSE 'MATCHED'
            END AS status
        FROM bank b
        FULL OUTER JOIN ledger_dedup l ON b.tx_ref = l.tx_ref
    )
    SELECT * FROM joined
    ORDER BY
        CASE status
            WHEN 'MATCHED' THEN 5
            WHEN 'AMOUNT_MISMATCH' THEN 1
            WHEN 'MISSING_IN_LEDGER' THEN 2
            WHEN 'DUPLICATE_IN_LEDGER' THEN 3
            ELSE 4
        END,
        tx_date DESC;
    """

    details = con.execute(query).df()
    con.close()

    total = len(details)
    counts = details["status"].value_counts().to_dict()
    matched = int(counts.get("MATCHED", 0))
    discrepancies = total - matched
    match_rate = (matched / total * 100.0) if total else 0.0
    net_variance = float(details.loc[details["status"] != "MATCHED", "variance"].sum())

    summary = {
        "total_records": total,
        "matched": matched,
        "discrepancies": discrepancies,
        "match_rate_pct": round(match_rate, 2),
        "net_variance_usd": round(net_variance, 2),
        "by_status": {k: int(v) for k, v in counts.items()},
    }

    return {"summary": summary, "details": details}


if __name__ == "__main__":
    res = reconcile_statements()
    s = res["summary"]
    print(f"OK! Jami: {s['total_records']} | Mos: {s['matched']} ({s['match_rate_pct']}%) | Farq: {s['discrepancies']}")
