import sys
from pathlib import Path
import flet as ft

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from core.credit_engine import CreditScoringEngine
from core.data_generator import DATA_DIR, generate_credit_dataset, generate_reconciliation_data
from core.i18n import t
from core.pdf_memo import generate_credit_memo_pdf
from core.reconciler import reconcile_statements
from core.stress_test import run_monte_carlo_stress_test

NAVY = "#0F2342"
BG = "#F1F5F9"
CARD = "#FFFFFF"
TEXT = "#1E293B"
MUTED = "#64748B"
GREEN = "#15803D"
AMBER = "#B45309"
RED = "#B91C1C"
BLUE = "#1D4ED8"
BORDER = "#CBD5E1"


def kpi_card(title: str, value: str, color: str = NAVY, subtitle: str = "") -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(title, size=11, weight="bold", color=MUTED),
                ft.Text(value, size=20, weight="bold", color=color),
                ft.Text(subtitle, size=10, color=MUTED) if subtitle else ft.Container(),
            ],
            spacing=2,
        ),
        bgcolor=CARD,
        border=ft.Border.all(1, BORDER),
        border_radius=10,
        padding=14,
        expand=True,
    )


def ensure_demo_data() -> None:
    if not (DATA_DIR / "credit_applications.csv").exists():
        generate_credit_dataset()
    if not (DATA_DIR / "bank_statement.csv").exists():
        generate_reconciliation_data()


def main(page: ft.Page) -> None:
    page.title = "CreditPulse Desktop — Corporate Credit & Risk Workstation"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.window.width = 1220
    page.window.height = 760
    page.padding = 0
    page.scroll = "auto"

    ensure_demo_data()
    engine = CreditScoringEngine()
    metrics = engine.train()
    recon_data = reconcile_statements()
    companies_df = engine.data.head(50).reset_index(drop=True)

    state = {
        "company_idx": 0,
        "rev_shock": -10.0,
        "rate_hike": 3.0,
        "lang": "uz",
        "tab": "credit",
        "status_msg": "",
    }

    header_area = ft.Column(spacing=0)
    content_area = ft.Column(spacing=16, expand=True)

    def tr(key: str) -> str:
        return t(state["lang"], key)

    def current_row():
        return companies_df.iloc[state["company_idx"]]

    def current_score_and_stress():
        row = current_row()
        score = engine.score_company(row)
        stress = run_monte_carlo_stress_test(
            revenue=float(row["revenue"]),
            ebitda=float(row["ebitda"]),
            annual_debt_service=float(row["annual_debt_service"]),
            total_debt=float(row["total_debt"]),
            cash=float(row["cash"]),
            revenue_shock_pct=state["rev_shock"],
            rate_hike_pct=state["rate_hike"],
        )
        return score, stress

    def export_pdf(e) -> None:
        score, stress = current_score_and_stress()
        out_path = DATA_DIR / f"CreditMemo_{score['company_id']}.pdf"
        generate_credit_memo_pdf(out_path, score, stress, recon_data["summary"])
        state["status_msg"] = f"{tr('pdf_saved')}: {out_path}"
        render_all()

    def set_lang(new_lang: str) -> None:
        state["lang"] = new_lang
        state["status_msg"] = ""
        render_all()

    def switch_tab(tab_name: str) -> None:
        state["tab"] = tab_name
        render_all()

    def build_header() -> ft.Container:
        subtitle_txt = state["status_msg"] if state["status_msg"] else tr("subtitle")

        def lang_btn(code: str) -> ft.Button:
            active = state["lang"] == code
            return ft.Button(
                content=ft.Text(code.upper(), size=11, weight="bold", color=NAVY if active else "white"),
                bgcolor="white" if active else "#334155",
                on_click=lambda e, c=code: set_lang(c),
            )

        return ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("CreditPulse Desktop", size=20, weight="bold", color="white"),
                            ft.Text(subtitle_txt, size=11, color="#CBD5E1"),
                        ],
                        spacing=2,
                    ),
                    ft.Container(expand=True),
                    lang_btn("uz"),
                    lang_btn("ru"),
                    lang_btn("en"),
                    ft.Container(width=6),
                    ft.Button(
                        content=ft.Text(tr("nav_credit"), color="white"),
                        bgcolor=BLUE if state["tab"] == "credit" else "#1E3A5F",
                        on_click=lambda e: switch_tab("credit"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("nav_stress"), color="white"),
                        bgcolor=BLUE if state["tab"] == "stress" else "#1E3A5F",
                        on_click=lambda e: switch_tab("stress"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("nav_recon"), color="white"),
                        bgcolor=BLUE if state["tab"] == "recon" else "#1E3A5F",
                        on_click=lambda e: switch_tab("recon"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("export_pdf"), color="white"),
                        bgcolor=GREEN,
                        on_click=export_pdf,
                    ),
                ],
                spacing=6,
                vertical_alignment="center",
            ),
            bgcolor=NAVY,
            padding=ft.Padding.symmetric(horizontal=20, vertical=14),
        )

    def build_credit_view() -> ft.Control:
        score, stress = current_score_and_stress()
        dec = score["decision"]
        dec_color = GREEN if dec == "APPROVE" else (AMBER if dec == "REVIEW" else RED)
        r = score["ratios"]

        def on_company_select(e):
            if e.control.value is not None:
                state["company_idx"] = int(e.control.value)
                render_all()

        dropdown = ft.Dropdown(
            label=tr("select_company"),
            color=TEXT,
            bgcolor=CARD,
            border_color=BORDER,
            width=360,
            value=str(state["company_idx"]),
            options=[
                ft.dropdown.Option(key=str(i), text=f"{row['company_id']} — {row['company_name']} ({row['sector']})")
                for i, row in companies_df.iterrows()
            ],
            on_select=on_company_select,
        )

        shap_rows = []
        for d in score["shap_drivers"]:
            impact = d["shap_impact"]
            bar_color = RED if impact > 0 else GREEN
            bar_width = min(max(abs(impact) * 160, 12), 240)
            shap_rows.append(
                ft.Row(
                    [
                        ft.Text(f"{d['feature']} ({d['value']})", size=12, width=210, color=TEXT, weight="w500"),
                        ft.Container(width=bar_width, height=16, bgcolor=bar_color, border_radius=4),
                        ft.Text(f"{impact:+.4f}", size=12, weight="bold", color=bar_color),
                    ],
                    alignment="start",
                    vertical_alignment="center",
                )
            )

        ratio_items = [
            ("DSCR", f"{r['dscr']:.2f}x"),
            ("Current Ratio", f"{r['current_ratio']:.2f}x"),
            ("Debt / Equity", f"{r['debt_to_equity']:.2f}x"),
            ("EBITDA Margin", f"{r['ebitda_margin']*100:.1f}%"),
            ("Interest Coverage", f"{r['interest_coverage']:.2f}x"),
            ("Altman Z'-Score", f"{r['altman_z']:.2f}"),
            ("Collateral Cov.", f"{r['collateral_coverage']:.2f}x"),
            ("Past Due Max", f"{int(r['past_due_days_max'])} {tr('days')}"),
        ]
        ratio_grid = ft.Row(
            [
                ft.Container(
                    content=ft.Column([
                        ft.Text(k, size=10, color=MUTED, weight="bold"),
                        ft.Text(v, size=14, color=NAVY, weight="bold"),
                    ], spacing=2),
                    bgcolor=BG,
                    border_radius=8,
                    padding=10,
                    expand=True,
                )
                for k, v in ratio_items[:4]
            ],
            spacing=8,
        )
        ratio_grid_2 = ft.Row(
            [
                ft.Container(
                    content=ft.Column([
                        ft.Text(k, size=10, color=MUTED, weight="bold"),
                        ft.Text(v, size=14, color=NAVY, weight="bold"),
                    ], spacing=2),
                    bgcolor=BG,
                    border_radius=8,
                    padding=10,
                    expand=True,
                )
                for k, v in ratio_items[4:]
            ],
            spacing=8,
        )

        return ft.Column(
            [
                ft.Row([dropdown, ft.Container(expand=True), ft.Text(f"XGBoost ROC-AUC: {metrics['roc_auc']}", size=12, weight="bold", color=NAVY)]),
                ft.Row(
                    [
                        kpi_card(tr("kpi_decision"), dec, dec_color, score["rating"]),
                        kpi_card(tr("kpi_pd"), f"{score['pd_pct']:.2f}%", NAVY, "XGBoost Model"),
                        kpi_card(tr("kpi_dscr"), f"{r['dscr']:.2f}x", GREEN if r["dscr"] >= 1.25 else AMBER, tr("kpi_dscr_sub")),
                        kpi_card(tr("kpi_resilience"), stress["resilience"], RED if stress["resilience"] == "FRAGILE" else GREEN, f"DSCR<1x: {stress['breach_prob_pct']}%"),
                    ],
                    spacing=12,
                ),
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(tr("ratios_title"), size=14, weight="bold", color=NAVY),
                                    ratio_grid,
                                    ratio_grid_2,
                                ],
                                spacing=10,
                            ),
                            bgcolor=CARD,
                            border=ft.Border.all(1, BORDER),
                            border_radius=10,
                            padding=16,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(tr("shap_title"), size=14, weight="bold", color=NAVY),
                                    ft.Text(tr("shap_sub"), size=11, color=MUTED),
                                    ft.Column(shap_rows, spacing=8),
                                ],
                                spacing=8,
                            ),
                            bgcolor=CARD,
                            border=ft.Border.all(1, BORDER),
                            border_radius=10,
                            padding=16,
                            expand=True,
                        ),
                    ],
                    spacing=12,
                ),
            ],
            spacing=14,
        )

    def build_stress_view() -> ft.Control:
        score, stress = current_score_and_stress()
        res_color = GREEN if stress["resilience"] == "STRONG" else (AMBER if stress["resilience"] == "MODERATE" else RED)

        rev_label = ft.Text(f"{tr('rev_shock')}: {state['rev_shock']:.0f}%", size=13, weight="bold", color=NAVY)
        rate_label = ft.Text(f"{tr('rate_hike')}: +{state['rate_hike']:.1f}%", size=13, weight="bold", color=NAVY)

        def on_rev_change(e):
            state["rev_shock"] = round(float(e.control.value), 1)
            rev_label.value = f"{tr('rev_shock')}: {state['rev_shock']:.0f}%"
            rev_label.update()

        def on_rate_change(e):
            state["rate_hike"] = round(float(e.control.value), 1)
            rate_label.value = f"{tr('rate_hike')}: +{state['rate_hike']:.1f}%"
            rate_label.update()

        return ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(f"{tr('stress_title')} — {score['company_name']} (10,000 {tr('scenarios')})", size=15, weight="bold", color=NAVY),
                            rev_label,
                            ft.Slider(min=-40, max=20, divisions=60, value=state["rev_shock"], on_change=on_rev_change),
                            rate_label,
                            ft.Slider(min=0, max=10, divisions=20, value=state["rate_hike"], on_change=on_rate_change),
                            ft.Button(
                                content=ft.Text(tr("recalc_btn"), color="white"),
                                bgcolor=BLUE,
                                on_click=lambda e: render_all(),
                            ),
                        ],
                        spacing=8,
                    ),
                    bgcolor=CARD,
                    border=ft.Border.all(1, BORDER),
                    border_radius=10,
                    padding=18,
                ),
                ft.Row(
                    [
                        kpi_card(tr("kpi_base_dscr"), f"{stress['base_dscr']}x", NAVY),
                        kpi_card(tr("kpi_p50"), f"{stress['p50_dscr']}x", NAVY),
                        kpi_card(tr("kpi_p05"), f"{stress['p05_dscr']}x", AMBER if stress["p05_dscr"] >= 1.0 else RED),
                        kpi_card(tr("kpi_breach"), f"{stress['breach_prob_pct']}%", res_color, f"{tr('resilience_lbl')}: {stress['resilience']}"),
                    ],
                    spacing=12,
                ),
            ],
            spacing=14,
        )

    def build_recon_view() -> ft.Control:
        s = recon_data["summary"]
        df_disc = recon_data["details"]
        df_disc = df_disc[df_disc["status"] != "MATCHED"].head(20)

        rows = [
            ft.DataRow(
                cells=[
                    ft.DataCell(ft.Text(str(r["tx_ref"]), size=11, color=TEXT)),
                    ft.DataCell(ft.Text(str(r["tx_date"]), size=11, color=TEXT)),
                    ft.DataCell(ft.Text(str(r["counterparty"]), size=11, color=TEXT)),
                    ft.DataCell(ft.Text(f"${r['bank_amount']:,.2f}" if r["bank_amount"] == r["bank_amount"] else "—", size=11, color=TEXT)),
                    ft.DataCell(ft.Text(f"${r['ledger_amount']:,.2f}" if r["ledger_amount"] == r["ledger_amount"] else "—", size=11, color=TEXT)),
                    ft.DataCell(ft.Text(f"${r['variance']:,.2f}", size=11, color=RED, weight="bold")),
                    ft.DataCell(ft.Text(str(r["status"]), size=11, weight="bold", color=AMBER if "MISSING" in str(r["status"]) else RED)),
                ]
            )
            for _, r in df_disc.iterrows()
        ]

        table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text(tr("col_ref"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_date"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_cp"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_bank"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_ledger"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_var"), weight="bold", size=11, color=NAVY)),
                ft.DataColumn(ft.Text(tr("col_status"), weight="bold", size=11, color=NAVY)),
            ],
            rows=rows,
            heading_row_color=BG,
            column_spacing=18,
        )

        return ft.Column(
            [
                ft.Row(
                    [
                        kpi_card(tr("recon_total"), str(s["total_records"]), NAVY),
                        kpi_card(tr("recon_matched"), f"{s['matched']} ({s['match_rate_pct']}%)", GREEN),
                        kpi_card(tr("recon_disc"), str(s["discrepancies"]), RED),
                        kpi_card(tr("recon_var"), f"${s['net_variance_usd']:,.2f}", AMBER),
                    ],
                    spacing=12,
                ),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(tr("recon_table_title"), size=14, weight="bold", color=NAVY),
                            ft.Row([table], scroll="auto"),
                        ],
                        spacing=10,
                    ),
                    bgcolor=CARD,
                    border=ft.Border.all(1, BORDER),
                    border_radius=10,
                    padding=16,
                ),
            ],
            spacing=14,
        )

    def render_all() -> None:
        header_area.controls.clear()
        header_area.controls.append(build_header())
        content_area.controls.clear()
        if state["tab"] == "credit":
            content_area.controls.append(build_credit_view())
        elif state["tab"] == "stress":
            content_area.controls.append(build_stress_view())
        else:
            content_area.controls.append(build_recon_view())
        page.update()

    body = ft.Container(content=content_area, padding=20, expand=True)
    page.add(header_area, body)
    render_all()


if __name__ == "__main__":
    ft.run(main)
