import io
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0F2342")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
GREEN = colors.HexColor("#15803D")
AMBER = colors.HexColor("#B45309")
RED = colors.HexColor("#B91C1C")


def _make_shap_chart(drivers: list[dict]) -> io.BytesIO:
    labels = [d["feature"] for d in drivers][::-1]
    vals = [d["shap_impact"] for d in drivers][::-1]
    bar_colors = ["#B91C1C" if v > 0 else "#15803D" for v in vals]

    fig, ax = plt.subplots(figsize=(6.2, 2.5))
    ax.barh(labels, vals, color=bar_colors, height=0.55)
    ax.axvline(0, color="#334155", linewidth=0.9)
    ax.set_title("SHAP Risk Drivers (Negative = Lower Default Risk)", fontsize=9.5, fontweight="bold", color="#0F2342")
    ax.tick_params(labelsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def _make_mc_chart(sim_dscr: np.ndarray, p05: float) -> io.BytesIO:
    clipped = np.clip(sim_dscr, -0.5, 4.0)
    fig, ax = plt.subplots(figsize=(6.2, 2.5))
    ax.hist(clipped, bins=45, color="#1D4ED8", alpha=0.80, edgecolor="white", linewidth=0.3)
    ax.axvline(1.0, color="#B91C1C", linestyle="--", linewidth=1.4, label="DSCR = 1.0x Breach")
    ax.axvline(p05, color="#B45309", linestyle=":", linewidth=1.4, label=f"P05 = {p05:.2f}x")
    ax.set_title("Monte Carlo DSCR Distribution (10,000 Scenarios)", fontsize=9.5, fontweight="bold", color="#0F2342")
    ax.set_xlabel("DSCR (x)", fontsize=8)
    ax.set_ylabel("Frequency", fontsize=8)
    ax.legend(fontsize=7.5, frameon=False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150)
    plt.close(fig)
    buf.seek(0)
    return buf


def generate_credit_memo_pdf(
    output_path: str | Path,
    score_result: dict,
    stress_result: dict,
    recon_summary: dict | None = None,
) -> Path:
    """Export an executive, bank-ready Credit Underwriting Memo PDF."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(out),
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.3 * cm,
        bottomMargin=1.3 * cm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleNavy", parent=styles["Title"], textColor=colors.white, fontSize=16, leading=20, alignment=0)
    sub_style = ParagraphStyle("SubLight", parent=styles["Normal"], textColor=colors.HexColor("#CBD5E1"), fontSize=9)
    h2_style = ParagraphStyle("H2Navy", parent=styles["Heading2"], textColor=NAVY, fontSize=11.5, spaceBefore=10, spaceAfter=4)
    normal_style = ParagraphStyle("Body", parent=styles["Normal"], textColor=SLATE, fontSize=9, leading=12)

    decision = score_result["decision"]
    dec_color = GREEN if decision == "APPROVE" else (AMBER if decision == "REVIEW" else RED)

    story = []

    # Header banner
    header_tbl = Table(
        [[
            Paragraph(
                f"CREDITPULSE DESKTOP — CREDIT UNDERWRITING MEMO<br/>"
                f"<font size='10' color='#CBD5E1'>{score_result['company_name']} ({score_result['company_id']}) | "
                f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}</font>",
                title_style,
            )
        ]],
        colWidths=[18 * cm],
    )
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Executive KPI summary table
    kpi_data = [
        ["DECISION", "DEFAULT PROB. (PD)", "RISK RATING", "STRESS RESILIENCE", "DSCR < 1.0x RISK"],
        [
            Paragraph(f"<b><font color='{dec_color.hexval()}'>{decision}</font></b>", normal_style),
            f"{score_result['pd_pct']:.2f}%",
            score_result["rating"],
            stress_result["resilience"],
            f"{stress_result['breach_prob_pct']:.2f}%",
        ],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[3.4 * cm, 3.6 * cm, 3.8 * cm, 3.6 * cm, 3.6 * cm])
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 7.5),
        ("FONTSIZE", (0, 1), (-1, 1), 10),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(kpi_tbl)
    story.append(Spacer(1, 0.25 * cm))

    # Financial ratios table
    story.append(Paragraph("1. Key Financial & Credit Ratios", h2_style))
    r = score_result["ratios"]
    ratio_data = [
        ["DSCR", "Current Ratio", "Debt / Equity", "EBITDA Margin", "Altman Z'-Score"],
        [f"{r['dscr']:.2f}x", f"{r['current_ratio']:.2f}x", f"{r['debt_to_equity']:.2f}x", f"{r['ebitda_margin']*100:.1f}%", f"{r['altman_z']:.2f}"],
        ["Interest Coverage", "Collateral Cov.", "Years Active", "Max Past Due", "Loan / Revenue"],
        [f"{r['interest_coverage']:.2f}x", f"{r['collateral_coverage']:.2f}x", f"{int(r['years_in_business'])} yrs", f"{int(r['past_due_days_max'])} days", f"{r['loan_to_revenue']*100:.1f}%"],
    ]
    ratio_tbl = Table(ratio_data, colWidths=[3.6 * cm] * 5)
    ratio_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
        ("BACKGROUND", (0, 2), (-1, 2), LIGHT_BG),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(ratio_tbl)

    # SHAP chart
    story.append(Paragraph("2. Explainable AI — Top Credit Risk Drivers (SHAP)", h2_style))
    shap_buf = _make_shap_chart(score_result["shap_drivers"])
    story.append(Image(shap_buf, width=16.5 * cm, height=6.6 * cm))

    # Monte Carlo chart
    story.append(Paragraph("3. Cash Flow & DSCR Stress-Test (10,000 Monte Carlo Scenarios)", h2_style))
    story.append(Paragraph(
        f"Base DSCR: <b>{stress_result['base_dscr']}x</b> | Median (P50): <b>{stress_result['p50_dscr']}x</b> | "
        f"Worst 5% (P05): <b>{stress_result['p05_dscr']}x</b> | "
        f"Cash Shortfall Prob.: <b>{stress_result['cash_shortfall_prob_pct']}%</b>",
        normal_style,
    ))
    story.append(Spacer(1, 0.1 * cm))
    mc_buf = _make_mc_chart(stress_result["simulated_dscr"], stress_result["p05_dscr"])
    story.append(Image(mc_buf, width=16.5 * cm, height=6.6 * cm))

    # Reconciliation summary
    if recon_summary:
        story.append(Paragraph("4. Bank Statement Reconciliation Check (DuckDB SQL)", h2_style))
        story.append(Paragraph(
            f"Total Records: <b>{recon_summary['total_records']}</b> | "
            f"Matched: <b>{recon_summary['matched']} ({recon_summary['match_rate_pct']}%)</b> | "
            f"Discrepancies: <b>{recon_summary['discrepancies']}</b> | "
            f"Net Variance: <b>${recon_summary['net_variance_usd']:,.2f}</b>",
            normal_style,
        ))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "<font size='7.5' color='#64748B'>Generated locally offline by CreditPulse Desktop. "
        "Confidential internal underwriting document — no financial data left this device.</font>",
        normal_style,
    ))

    doc.build(story)
    return out


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from core.credit_engine import CreditScoringEngine
    from core.reconciler import reconcile_statements
    from core.stress_test import run_monte_carlo_stress_test

    engine = CreditScoringEngine()
    engine.train()
    row = engine.data.iloc[0]
    score = engine.score_company(row)
    stress = run_monte_carlo_stress_test(
        revenue=float(row["revenue"]),
        ebitda=float(row["ebitda"]),
        annual_debt_service=float(row["annual_debt_service"]),
        total_debt=float(row["total_debt"]),
        cash=float(row["cash"]),
    )
    recon = reconcile_statements()["summary"]

    pdf_path = generate_credit_memo_pdf("data/credit_memo_sample.pdf", score, stress, recon)
    print(f"PDF TAYYOR: {pdf_path.resolve()}")