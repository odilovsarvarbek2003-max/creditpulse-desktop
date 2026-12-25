from pathlib import Path
import duckdb
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def reconcile_statements(
    bank_path: str | Path | None = None,
    ledger_path: str | Path | None = None,
    tolerance: float = 0.01,
) -> dict:
    """Reconcile bank statement against internal ERP ledger using DuckDB SQL."""
    bank_csv = Path(bank_path) if bank_path else DATA_DIR / "bank_statement.csv"
    ledger_csv = Path(ledger_path) if ledger_path else DATA_DIR / "internal_ledger.csv"

    con = duckdb.connect(database=":memory:")
    con.execute(
        f"CREATE TABLE bank AS SELECT * FROM read_csv_auto('{bank_csv.as_posix()}');"
    )
    con.execute(
        f"CREATE TABLE ledger AS SELECT * FROM read_csv_auto('{ledger_csv.as_posix()}');"
    )

    query = f"""
    WITH ledger_numbered AS (
        SELECT
            tx_ref,
            posting_date,
            counterparty,
            amount,
            currency,
            account_code,
            description,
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
    result = reconcile_statements()
    s = result["summary"]
    print("=== DUCKDB RECONCILIATION NATIJASI ===")
    print(f"Jami yozuvlar:   {s['total_records']}")
    print(f"Mos kelgan:      {s['matched']} ({s['match_rate_pct']}%)")
    print(f"Farqlar soni:    {s['discrepancies']}")
    print(f"Net farq (USD):  ${s['net_variance_usd']:,.2f}")
    print("Holat bo'yicha:", s["by_status"])