import os
import sys
import tkinter as tk
from tkinter import filedialog
import pandas as pd
from pathlib import Path
import flet as ft

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from core.credit_engine import CreditScoringEngine
from core.data_generator import DATA_DIR, generate_credit_dataset, generate_reconciliation_data
from core.help_text import HELP_DATA
from core.form_i18n import ftx
from core.pro_features import ptx, fmt_money
import json
_CUSTOM_FILE = Path.home() / '.creditpulse_companies.json'
def _load_custom():
    try: return json.loads(_CUSTOM_FILE.read_text(encoding='utf-8')) if _CUSTOM_FILE.exists() else []
    except Exception: return []
def _save_custom(items):
    try: _CUSTOM_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    except Exception: pass
def _apply_theme(dark):
    global BG, CARD, BORDER, TEXT, MUTED, NAVY, GREEN_BG, AMBER_BG, RED_BG
    if dark:
        BG, CARD, BORDER = '#0B1220', '#111B2E', '#24324B'
        TEXT, MUTED, NAVY = '#E2E8F0', '#94A3B8', '#F1F5F9'
        GREEN_BG, AMBER_BG, RED_BG = '#064E3B', '#78350F', '#7F1D1D'
    else:
        BG, CARD, BORDER = '#F1F5F9', '#FFFFFF', '#E2E8F0'
        TEXT, MUTED, NAVY = '#0F172A', '#64748B', '#0F172A'
        GREEN_BG, AMBER_BG, RED_BG = '#DCFCE7', '#FEF3C7', '#FEE2E2'
import json
_CUSTOM_FILE = Path.home() / '.creditpulse_companies.json'
def _load_custom():
    try: return json.loads(_CUSTOM_FILE.read_text(encoding='utf-8')) if _CUSTOM_FILE.exists() else []
    except Exception: return []
def _save_custom(items):
    try: _CUSTOM_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')
    except Exception: pass
def _apply_theme(dark):
    global BG, CARD, BORDER, TEXT, MUTED, NAVY, GREEN_BG, AMBER_BG, RED_BG
    if dark:
        BG, CARD, BORDER = '#0B1220', '#111B2E', '#24324B'
        TEXT, MUTED, NAVY = '#E2E8F0', '#94A3B8', '#F1F5F9'
        GREEN_BG, AMBER_BG, RED_BG = '#064E3B', '#78350F', '#7F1D1D'
    else:
        BG, CARD, BORDER = '#F1F5F9', '#FFFFFF', '#E2E8F0'
        TEXT, MUTED, NAVY = '#0F172A', '#64748B', '#0F172A'
        GREEN_BG, AMBER_BG, RED_BG = '#DCFCE7', '#FEF3C7', '#FEE2E2'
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
GREEN_BG = "#DCFCE7"
AMBER = "#B45309"
AMBER_BG = "#FEF3C7"
RED = "#B91C1C"
RED_BG = "#FEE2E2"
BLUE = "#1D4ED8"
BORDER = "#CBD5E1"


def kpi_card(title: str, value: str, color: str = NAVY, subtitle: str = "") -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(title, size=10.5, weight="bold", color=MUTED),
                ft.Text(value, size=20, weight="bold", color=color),
                ft.Text(subtitle, size=10, color=MUTED),
            ],
            spacing=3,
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
    page.title = "CreditPulse Desktop — Korporativ Kredit Tahlili"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BG
    page.window.width = 1240
    page.window.height = 790
    page.padding = 0
    page.scroll = "auto"

    ensure_demo_data()
    engine = CreditScoringEngine()
    metrics = engine.train()
    state_recon_init = reconcile_statements()
    companies_df = engine.data.head(50).reset_index(drop=True)

    state = {
        "company_idx": 0,
        "rev_shock": -10.0,
        "rate_hike": 3.0,
        "lang": "uz", "dark": False, "show_compare": False, "cmp_idx": 1, "currency": "USD",
        "tab": "credit",
        "notice": "",
        "notice_err": False,
        "bank_path": None,
        "ledger_path": None,
        "recon": None,
        "show_form": False,
        "custom_companies": _load_custom(),
    }

    state["recon"] = state_recon_init
    header_area = ft.Column(spacing=0)
    content_area = ft.Column(spacing=14, expand=True)

    def toggle_compare(e):
        state['show_compare'] = not state['show_compare']
        render_all()

    def toggle_currency(e):
        state['currency'] = {'USD': 'UZS', 'UZS': 'RUB', 'RUB': 'USD'}.get(state['currency'], 'USD')
        render_all()

    def on_pick_cmp(e):
        try: state['cmp_idx'] = int(e.control.value)
        except Exception: pass
        render_all()

    def toggle_theme(e):
        state['dark'] = not state['dark']
        _apply_theme(state['dark'])
        page.theme_mode = ft.ThemeMode.DARK if state['dark'] else ft.ThemeMode.LIGHT
        page.bgcolor = BG
        render_all()

    def tr(key: str):
        return t(state["lang"], key)

    def all_companies_df():
        if state["custom_companies"]:
            from core.credit_engine import add_financial_ratios
            custom_df = add_financial_ratios(pd.DataFrame(state["custom_companies"]))
            return pd.concat([custom_df, companies_df], ignore_index=True)
        return companies_df

    def current_row():
        return all_companies_df().iloc[state["company_idx"]]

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
        desktop = Path.home() / "Desktop"
        save_dir = desktop if desktop.exists() else Path.home()
        out_path = save_dir / f"CreditMemo_{score['company_id']}.pdf"
        generate_credit_memo_pdf(out_path, score, stress, state["recon"]["summary"])
        state["notice"] = f"{tr('pdf_saved')}: {out_path.name}"
        try:
            os.startfile(str(out_path))
        except Exception:
            pass
        render_all()

    def set_lang(new_lang: str) -> None:
        state["lang"] = new_lang
        state["notice"] = ""
        state["notice_err"] = False
        render_all()

    def switch_tab(tab_name: str) -> None:
        state["tab"] = tab_name
        state["notice"] = ""
        state["notice_err"] = False
        render_all()

    def build_header() -> ft.Column:
        def lang_btn(code: str) -> ft.Button:
            active = state["lang"] == code
            return ft.Button(
                content=ft.Text(code.upper(), size=11, weight="bold", color="#0F172A" if active else "white"),
                bgcolor="white" if active else "#334155",
                on_click=lambda e, c=code: set_lang(c),
            )

        top_bar = ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text("CreditPulse Desktop", size=20, weight="bold", color="white"),
                            ft.Text(tr("subtitle"), size=11, color="#CBD5E1"),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    lang_btn("uz"),
                    lang_btn("ru"),
                    lang_btn("en"),
                    ft.Container(width=6),
                    ft.Button(
                        content=ft.Text(tr("nav_credit"), size=12, color="white"),
                        bgcolor=BLUE if state["tab"] == "credit" else "#1E3A5F",
                        on_click=lambda e: switch_tab("credit"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("nav_stress"), size=12, color="white"),
                        bgcolor=BLUE if state["tab"] == "stress" else "#1E3A5F",
                        on_click=lambda e: switch_tab("stress"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("nav_recon"), size=12, color="white"),
                        bgcolor=BLUE if state["tab"] == "recon" else "#1E3A5F",
                        on_click=lambda e: switch_tab("recon"),
                    ),
                    ft.Button(
                        content=ft.Text("?", size=12, color="white", weight="bold"),
                        bgcolor=BLUE if state["tab"] == "help" else "#475569",
                        on_click=lambda e: switch_tab("help"),
                    ),
                    ft.Button(
                        content=ft.Text(tr("export_pdf"), size=12, color="white", weight="bold"),
                        bgcolor=GREEN,
                        on_click=export_pdf,
                    ),
                ft.IconButton(icon=ft.Icons.LIGHT_MODE if state['dark'] else ft.Icons.DARK_MODE, icon_color='white', icon_size=18, on_click=toggle_theme),
                ],
                spacing=6,
                vertical_alignment="center",
            ),
            bgcolor="#0F172A",
            padding=ft.Padding.symmetric(horizontal=20, vertical=13),
        )

        guide_text = state["notice"] if state["notice"] else tr("guide")
        guide_bg = (RED_BG if state["notice_err"] else GREEN_BG) if state["notice"] else ("#1E293B" if state["dark"] else "#E2E8F0")
        guide_color = (RED if state["notice_err"] else GREEN) if state["notice"] else NAVY
        guide_bar = ft.Container(
            content=ft.Text(guide_text, size=11.5, weight="w500", color=guide_color),
            bgcolor=guide_bg,
            padding=ft.Padding.symmetric(horizontal=20, vertical=7),
            width=float("inf"),
        )
        return ft.Column([top_bar, guide_bar], spacing=0)

    def build_credit_view() -> ft.Control:
        score, stress = current_score_and_stress()
        dec = score["decision"]

        df_all = all_companies_df()
        cmp_i = min(state["cmp_idx"], len(df_all) - 1)
        row_a = current_row()
        row_b = df_all.iloc[cmp_i]
        sc_a = score
        sc_b = engine.score_company(row_b)
        cur = state["currency"]
        lg = state["lang"]
        def _win(va, vb, lower_better=False):
            if abs(va - vb) < 1e-6: return ptx(lg, "equal"), MUTED
            a_ok = (va < vb) if lower_better else (va > vb)
            return (row_a["company_id"] if a_ok else row_b["company_id"]), (GREEN if a_ok else AMBER)
        def _crow(lbl, sa, sb, va, vb, lb=False):
            wn, wc = _win(va, vb, lb)
            return ft.DataRow(cells=[
                ft.DataCell(ft.Text(lbl, size=12, weight="bold", color=TEXT)),
                ft.DataCell(ft.Text(sa, size=12, color=TEXT)),
                ft.DataCell(ft.Text(sb, size=12, color=TEXT)),
                ft.DataCell(ft.Text(wn, size=12, weight="bold", color=wc)),
            ])
        cmp_dd = ft.Dropdown(
            label=ptx(lg, "pick_second"),
            value=str(cmp_i),
            options=[ft.dropdown.Option(str(i), f"{df_all.iloc[i]['company_id']} — {df_all.iloc[i]['company_name']}") for i in range(min(40, len(df_all)))],
            width=310,
            on_select=on_pick_cmp,
        )
        safer_id = row_a["company_id"] if sc_a["pd_pct"] <= sc_b["pd_pct"] else row_b["company_id"]
        compare_card = ft.Container(
            visible=state["show_compare"],
            bgcolor=CARD,
            border=ft.Border.all(1.5, BLUE),
            border_radius=12,
            padding=14,
            content=ft.Column([
                ft.Row([
                    ft.Text(ptx(lg, "compare_title"), size=14, weight="bold", color=NAVY),
                    ft.Container(expand=True),
                    cmp_dd,
                ], vertical_alignment="center"),
                ft.Container(
                    bgcolor=GREEN_BG, border_radius=8, padding=ft.Padding.symmetric(horizontal=12, vertical=6),
                    content=ft.Text(f"{ptx(lg, 'safer_verdict')}: {safer_id}  (PD: {min(sc_a['pd_pct'], sc_b['pd_pct']):.2f}%)", size=12, weight="bold", color=GREEN),
                ),
                ft.DataTable(
                    columns=[
                        ft.DataColumn(ft.Text(ptx(lg, "metric"), size=11.5, weight="bold", color=MUTED)),
                        ft.DataColumn(ft.Text(str(row_a["company_id"]), size=11.5, weight="bold", color=BLUE)),
                        ft.DataColumn(ft.Text(str(row_b["company_id"]), size=11.5, weight="bold", color=BLUE)),
                        ft.DataColumn(ft.Text(ptx(lg, "winner"), size=11.5, weight="bold", color=MUTED)),
                    ],
                    rows=[
                        _crow(ptx(lg, "decision"), tr(f"dec_{sc_a['decision']}"), tr(f"dec_{sc_b['decision']}"), sc_a["pd_pct"], sc_b["pd_pct"], True),
                        _crow(ptx(lg, "pd"), f"{sc_a['pd_pct']:.2f}%", f"{sc_b['pd_pct']:.2f}%", sc_a["pd_pct"], sc_b["pd_pct"], True),
                        _crow(ptx(lg, "dscr"), f"{row_a['dscr']:.2f}x", f"{row_b['dscr']:.2f}x", float(row_a["dscr"]), float(row_b["dscr"]), False),
                        _crow(ptx(lg, "cr"), f"{row_a['current_ratio']:.2f}x", f"{row_b['current_ratio']:.2f}x", float(row_a["current_ratio"]), float(row_b["current_ratio"]), False),
                        _crow(ptx(lg, "de"), f"{row_a['debt_to_equity']:.2f}x", f"{row_b['debt_to_equity']:.2f}x", float(row_a["debt_to_equity"]), float(row_b["debt_to_equity"]), True),
                        _crow(ptx(lg, "margin"), f"{row_a['ebitda_margin']*100:.1f}%", f"{row_b['ebitda_margin']*100:.1f}%", float(row_a["ebitda_margin"]), float(row_b["ebitda_margin"]), False),
                        _crow(ptx(lg, "z"), f"{row_a['altman_z']:.2f}", f"{row_b['altman_z']:.2f}", float(row_a["altman_z"]), float(row_b["altman_z"]), False),
                        _crow(ptx(lg, "coll"), f"{row_a['collateral_coverage']:.2f}x", f"{row_b['collateral_coverage']:.2f}x", float(row_a["collateral_coverage"]), float(row_b["collateral_coverage"]), False),
                        _crow(ptx(lg, "past"), f"{int(row_a['past_due_days_max'])}", f"{int(row_b['past_due_days_max'])}", float(row_a["past_due_days_max"]), float(row_b["past_due_days_max"]), True),
                        _crow(ptx(lg, "rev"), fmt_money(row_a["revenue"], cur, lg), fmt_money(row_b["revenue"], cur, lg), float(row_a["revenue"]), float(row_b["revenue"]), False),
                        _crow(ptx(lg, "ebitda"), fmt_money(row_a["ebitda"], cur, lg), fmt_money(row_b["ebitda"], cur, lg), float(row_a["ebitda"]), float(row_b["ebitda"]), False),
                    ],
                ),
            ], spacing=10),
        )

        dec_color = GREEN if dec == "APPROVE" else (AMBER if dec == "REVIEW" else RED)
        verdict_bg = GREEN_BG if dec == "APPROVE" else (AMBER_BG if dec == "REVIEW" else RED_BG)
        r = score["ratios"]

        verdict_key = f"verdict_{dec.lower()}"
        stress_note = tr("verdict_stress_warn") if stress["resilience"] == "FRAGILE" else tr("verdict_stress_ok")
        verdict_msg = f"{tr(verdict_key).format(pd=score['pd_pct'])}  {stress_note}"

        def on_company_select(e):
            if e.control.value is not None:
                state["company_idx"] = int(e.control.value)
                state["notice"] = ""
                state["notice_err"] = False
                render_all()

        dropdown = ft.Dropdown(
            label=tr("select_company"),
            color=TEXT,
            bgcolor=CARD,
            border_color=BORDER,
            width=390,
            value=str(state["company_idx"]),
            options=[
                ft.dropdown.Option(key=str(i), text=f"{row['company_id']} — {row['company_name']} ({row['sector']})")
                for i, row in all_companies_df().iterrows()
            ],
            on_select=on_company_select,
        )

        def toggle_form(e):
            state["show_form"] = not state["show_form"]
            render_all()

        tf_name = ft.TextField(label=ftx(state["lang"], "name"), value="Yangi Korxona MCHJ", width=210, text_size=12)
        tf_rev = ft.TextField(label=ftx(state["lang"], "rev"), value="1200000", width=145, text_size=12)
        tf_ebitda = ft.TextField(label=ftx(state["lang"], "ebitda"), value="240000", width=145, text_size=12)
        tf_assets = ft.TextField(label=ftx(state["lang"], "assets"), value="950000", width=145, text_size=12)
        tf_debt = ft.TextField(label=ftx(state["lang"], "debt"), value="320000", width=145, text_size=12)
        tf_cash = ft.TextField(label=ftx(state["lang"], "cash"), value="90000", width=145, text_size=12)
        tf_ads = ft.TextField(label=ftx(state["lang"], "ads"), value="110000", width=155, text_size=12)
        tf_coll = ft.TextField(label=ftx(state["lang"], "coll"), value="1.3", width=140, text_size=12)
        tf_past = ft.TextField(label=ftx(state["lang"], "past"), value="0", width=130, text_size=12)
        tf_yrs = ft.TextField(label=ftx(state["lang"], "yrs"), value="5", width=120, text_size=12)

        def submit_company(e):
            try:
                rev = float(tf_rev.value)
                ebitda = float(tf_ebitda.value)
                assets = float(tf_assets.value)
                debt = float(tf_debt.value)
                cash = float(tf_cash.value)
                ads = float(tf_ads.value)
                coll = float(tf_coll.value)
                past = int(float(tf_past.value))
                yrs = int(float(tf_yrs.value))
            except ValueError:
                state["notice_err"] = True
                state["notice"] = ftx(state["lang"], "err_num")
                render_all()
                return

            cid = f"MY-{len(state['custom_companies']) + 1:03d}"
            new_row = {
                "company_id": cid,
                "company_name": tf_name.value.strip() or cid,
                "sector": "Custom",
                "revenue": rev,
                "ebitda": ebitda,
                "net_income": ebitda * 0.65,
                "total_assets": assets,
                "current_assets": assets * 0.45,
                "current_liabilities": max(debt * 0.35, 1.0),
                "total_debt": debt,
                "cash": cash,
                "interest_expense": max(debt * 0.14, 1.0),
                "annual_debt_service": max(ads, 1.0),
                "loan_requested": max(debt * 0.5, 10000.0),
                "collateral_coverage": coll,
                "years_in_business": max(yrs, 1),
                "past_due_days_max": max(past, 0),
                "default_flag": 0,
            }
            state["custom_companies"].insert(0, new_row); _save_custom(state["custom_companies"]); _save_custom(state["custom_companies"])
            state["company_idx"] = 0
            state["show_form"] = False
            state["notice_err"] = False
            state["notice"] = f"{ftx(state['lang'], 'checked')}: {new_row['company_name']} ({cid})"
            render_all()

        new_form_card = ft.Container(
            content=ft.Column([
                ft.Text(ftx(state["lang"], "form_title"), size=13, weight="bold", color=NAVY),
                ft.Row([tf_name, tf_rev, tf_ebitda, tf_assets, tf_debt], spacing=8, wrap=True),
                ft.Row([tf_cash, tf_ads, tf_coll, tf_past, tf_yrs], spacing=8, wrap=True),
                ft.Row([
                    ft.Button(content=ft.Text(ftx(state["lang"], "submit"), color="white", weight="bold"), bgcolor=GREEN, on_click=submit_company),
                    ft.Button(content=ft.Text(ftx(state["lang"], "close"), color=MUTED), bgcolor=BG, on_click=toggle_form),
                ], spacing=8),
            ], spacing=8),
            bgcolor=CARD,
            border=ft.Border.all(1.5, BLUE),
            border_radius=10,
            padding=14,
            visible=state["show_form"],
        )

        verdict_banner = ft.Container(
            content=ft.Text(verdict_msg, size=13, weight="bold", color=dec_color),
            bgcolor=verdict_bg,
            border=ft.Border.all(1, dec_color),
            border_radius=10,
            padding=ft.Padding.symmetric(horizontal=16, vertical=11),
        )

        feat_names = tr("feat")
        shap_rows = []
        for d in score["shap_drivers"]:
            impact = d["shap_impact"]
            bar_color = RED if impact > 0 else GREEN
            bar_width = min(max(abs(impact) * 145, 14), 210)
            human_label = feat_names.get(d["feature"], d["feature"])
            shap_rows.append(
                ft.Row(
                    [
                        ft.Text(f"{human_label}: {d['value']}", size=11.5, width=230, color=TEXT, weight="w500"),
                        ft.Container(width=bar_width, height=15, bgcolor=bar_color, border_radius=4),
                        ft.Text(f"{impact:+.2f}", size=11.5, weight="bold", color=bar_color),
                    ],
                    vertical_alignment="center",
                )
            )

        ratio_items = [
            (tr("r_dscr"), f"{r['dscr']:.2f}x"),
            (tr("r_cr"), f"{r['current_ratio']:.2f}x"),
            (tr("r_de"), f"{r['debt_to_equity']:.2f}x"),
            (tr("r_em"), f"{r['ebitda_margin']*100:.1f}%"),
            (tr("r_ic"), f"{r['interest_coverage']:.2f}x"),
            (tr("r_az"), f"{r['altman_z']:.2f}"),
            (tr("r_cc"), f"{r['collateral_coverage']:.2f}x"),
            (tr("r_pd"), f"{int(r['past_due_days_max'])} {tr('days')}"),
        ]

        def make_ratio_tile(label_pair, val: str) -> ft.Container:
            title, norm = label_pair
            return ft.Container(
                content=ft.Column([
                    ft.Text(title, size=10.5, color=MUTED, weight="bold"),
                    ft.Text(val, size=15, color=NAVY, weight="bold"),
                    ft.Text(norm, size=9.5, color=MUTED),
                ], spacing=1),
                bgcolor=BG,
                border_radius=8,
                padding=10,
                expand=True,
            )

        return ft.Column(
            [
                ft.Row([
                    dropdown,
                    ft.Button(content=ft.Text(ftx(state["lang"], "btn_add"), size=12, color="white", weight="bold"), bgcolor=BLUE, on_click=toggle_form),
                    ft.Button(content=ft.Text(ptx(state["lang"], "btn_compare"), size=12, color="white", weight="bold"), bgcolor=("#1E3A8A" if state["show_compare"] else "#334155"), on_click=toggle_compare),
                    ft.Button(content=ft.Text({"USD": "USD | UZS | RUB", "UZS": "UZS | RUB | USD", "RUB": "RUB | USD | UZS"}[state["currency"]], size=12, color="white", weight="bold"), bgcolor="#0F766E", on_click=toggle_currency),
                    ft.Container(expand=True),
                    ft.Text(f"{ftx(state["lang"], "ai_acc")}: {metrics['roc_auc']}", size=11.5, weight="bold", color=MUTED),
                ], spacing=10, vertical_alignment="center"),
                new_form_card,
                compare_card,
                verdict_banner,
                ft.Row(
                    [
                        kpi_card(tr("kpi_decision"), tr(f"dec_{dec}"), dec_color, score["rating"]),
                        kpi_card(tr("kpi_pd"), f"{score['pd_pct']:.2f}%", NAVY, tr("kpi_pd_sub")),
                        kpi_card(tr("kpi_dscr"), f"{r['dscr']:.2f}x", GREEN if r["dscr"] >= 1.25 else AMBER, tr("kpi_dscr_sub")),
                        kpi_card(tr("kpi_resilience"), tr(f"res_{stress['resilience']}"), RED if stress["resilience"] == "FRAGILE" else GREEN, tr("kpi_res_sub").format(p=stress["breach_prob_pct"])),
                    ],
                    spacing=12,
                ),
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(tr("ratios_title"), size=14, weight="bold", color=NAVY),
                                    ft.Text(tr("ratios_sub"), size=11, color=MUTED),
                                    ft.Row([make_ratio_tile(k, v) for k, v in ratio_items[:4]], spacing=8),
                                    ft.Row([make_ratio_tile(k, v) for k, v in ratio_items[4:]], spacing=8),
                                ],
                                spacing=8,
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
                                    ft.Column(shap_rows, spacing=9),
                                ],
                                spacing=9,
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
            spacing=12,
        )

    def build_stress_view() -> ft.Control:
        score, stress = current_score_and_stress()
        res_color = GREEN if stress["resilience"] == "STRONG" else (AMBER if stress["resilience"] == "MODERATE" else RED)

        rev_label = ft.Text(f"{tr('rev_shock')}   {state['rev_shock']:.0f}%", size=13, weight="bold", color=NAVY)
        rate_label = ft.Text(f"{tr('rate_hike')}   +{state['rate_hike']:.1f}%", size=13, weight="bold", color=NAVY)

        def on_rev_change(e):
            state["rev_shock"] = round(float(e.control.value), 1)
            rev_label.value = f"{tr('rev_shock')}   {state['rev_shock']:.0f}%"
            rev_label.update()

        def on_rate_change(e):
            state["rate_hike"] = round(float(e.control.value), 1)
            rate_label.value = f"{tr('rate_hike')}   +{state['rate_hike']:.1f}%"
            rate_label.update()

        return ft.Column(
            [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text(f"{tr('stress_title')} — {score['company_name']}", size=16, weight="bold", color=NAVY),
                            ft.Text(tr("stress_desc"), size=12, color=MUTED),
                            rev_label,
                            ft.Slider(min=-40, max=20, divisions=60, value=state["rev_shock"], on_change=on_rev_change),
                            rate_label,
                            ft.Slider(min=0, max=10, divisions=20, value=state["rate_hike"], on_change=on_rate_change),
                            ft.Button(
                                content=ft.Text(tr("recalc_btn"), color="white", weight="bold"),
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
                        kpi_card(tr("kpi_base_dscr"), f"{stress['base_dscr']}x", NAVY, tr("kpi_base_sub")),
                        kpi_card(tr("kpi_p50"), f"{stress['p50_dscr']}x", NAVY, tr("kpi_base_sub")),
                        kpi_card(tr("kpi_p05"), f"{stress['p05_dscr']}x", AMBER if stress["p05_dscr"] >= 1.0 else RED, tr("kpi_base_sub")),
                        kpi_card(tr("kpi_breach"), f"{stress['breach_prob_pct']}%", res_color, tr(f"res_{stress['resilience']}")),
                    ],
                    spacing=12,
                ),
            ],
            spacing=14,
        )

    def pick_file(title: str) -> str | None:
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[("Excel / CSV", "*.xlsx *.xls *.csv"), ("All files", "*.*")],
        )
        root.destroy()
        return path if path else None

    def run_custom_recon(kind: str) -> None:
        chosen = pick_file("Bank ko'chirmasini tanlang" if kind == "bank" else "Buxgalteriya (Ledger) faylini tanlang")
        if not chosen:
            return
        old_bank, old_ledger = state["bank_path"], state["ledger_path"]
        if kind == "bank":
            state["bank_path"] = chosen
        else:
            state["ledger_path"] = chosen
        try:
            state["recon"] = reconcile_statements(state["bank_path"], state["ledger_path"])
            state["notice_err"] = False
            state["notice"] = f"Yuklandi: {Path(chosen).name}  ({state['recon']['summary']['discrepancies']} farq topildi)"
        except Exception as ex:
            state["bank_path"], state["ledger_path"] = old_bank, old_ledger
            state["notice_err"] = True
            state["notice"] = f"Xato: {ex}"
        render_all()

    def save_templates(e) -> None:
        desktop = Path.home() / "Desktop"
        save_dir = desktop if desktop.exists() else Path.home()
        bank_tpl = pd.DataFrame([
            {"tx_ref": "TX-001", "tx_date": "2026-12-01", "counterparty": "Mijoz A", "amount": 15000.00},
            {"tx_ref": "TX-002", "tx_date": "2026-12-02", "counterparty": "Yetkazuvchi B", "amount": -4200.50},
        ])
        ledger_tpl = pd.DataFrame([
            {"tx_ref": "TX-001", "posting_date": "2026-12-01", "counterparty": "Mijoz A", "amount": 15000.00},
            {"tx_ref": "TX-002", "posting_date": "2026-12-02", "counterparty": "Yetkazuvchi B", "amount": -4200.00},
        ])
        bank_tpl.to_excel(save_dir / "Bank_Template.xlsx", index=False)
        ledger_tpl.to_excel(save_dir / "Ledger_Template.xlsx", index=False)
        state["notice_err"] = False
        state["notice"] = "Namuna fayllar Desktop'ga saqlandi: Bank_Template.xlsx va Ledger_Template.xlsx"
        render_all()

    def reset_demo_recon(e) -> None:
        state["bank_path"] = None
        state["ledger_path"] = None
        state["recon"] = reconcile_statements()
        state["notice_err"] = False
        state["notice"] = "Demo ma'lumotlar qayta yuklandi"
        render_all()

    def export_recon_excel(e) -> None:
        desktop = Path.home() / "Desktop"
        save_dir = desktop if desktop.exists() else Path.home()
        df_all = state["recon"]["details"]
        df_err = df_all[df_all["status"] != "MATCHED"].copy()
        df_err["status_label"] = df_err["status"].apply(lambda x: tr(f"st_{x}"))
        out_path = save_dir / "Reconciliation_Errors.xlsx"
        with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
            df_err.to_excel(writer, sheet_name="Discrepancies", index=False)
            df_all.to_excel(writer, sheet_name="All_Records", index=False)
        state["notice_err"] = False
        state["notice"] = f"Excel Desktop'ga saqlandi: {out_path.name} ({len(df_err)} ta xato)"
        try:
            os.startfile(str(out_path))
        except Exception:
            pass
        render_all()

    def build_recon_view() -> ft.Control:
        s = state["recon"]["summary"]
        df_disc = state["recon"]["details"]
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
                    ft.DataCell(ft.Text(tr(f"st_{r['status']}"), size=11, weight="bold", color=AMBER if "MISSING" in str(r["status"]) else RED)),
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
                ft.Container(
                    content=ft.Column([
                        ft.Text(tr("recon_desc"), size=12, color=TEXT),
                        ft.Row([
                            ft.Button(content=ft.Text("1. Bank CSV/Excel", size=11.5, color="white"), bgcolor=BLUE, on_click=lambda e: run_custom_recon("bank")),
                            ft.Button(content=ft.Text("2. Ledger CSV/Excel", size=11.5, color="white"), bgcolor=BLUE, on_click=lambda e: run_custom_recon("ledger")),
                            ft.Button(content=ft.Text("Namuna Excel", size=11.5, color=NAVY), bgcolor=("#1E293B" if state["dark"] else ("#1E293B" if state["dark"] else "#E2E8F0")), on_click=save_templates),
                            ft.Button(content=ft.Text("Demo", size=11.5, color=MUTED), bgcolor=BG, on_click=reset_demo_recon),
                            ft.Button(content=ft.Text("Xatolarni Excel'ga saqlash", size=11.5, color="white", weight="bold"), bgcolor=GREEN, on_click=export_recon_excel),
                        ], spacing=8, wrap=True),
                    ], spacing=8),
                    bgcolor=CARD,
                    border=ft.Border.all(1, BORDER),
                    border_radius=10,
                    padding=12,
                ),
                ft.Row(
                    [
                        kpi_card(tr("recon_total"), str(s["total_records"]), NAVY, "DuckDB SQL"),
                        kpi_card(tr("recon_matched"), f"{s['matched']} ({s['match_rate_pct']}%)", GREEN, tr("st_MATCHED")),
                        kpi_card(tr("recon_disc"), str(s["discrepancies"]), RED, tr("recon_table_title")),
                        kpi_card(tr("recon_var"), f"${s['net_variance_usd']:,.2f}", AMBER, "USD"),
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
            spacing=12,
        )

    def build_help_view() -> ft.Control:
        title, sections = HELP_DATA.get(state["lang"], HELP_DATA["uz"])
        cards = [
            ft.Container(
                content=ft.Column(
                    [ft.Text(h, size=14, weight="bold", color=NAVY)]
                    + [ft.Text(line, size=12.5, color=TEXT) for line in lines],
                    spacing=5,
                ),
                bgcolor=CARD,
                border=ft.Border.all(1, BORDER),
                border_radius=10,
                padding=14,
            )
            for h, lines in sections
        ]
        return ft.Column([ft.Text(title, size=18, weight="bold", color=NAVY)] + cards, spacing=10)

    def render_all() -> None:
        header_area.controls.clear()
        header_area.controls.append(build_header())
        content_area.controls.clear()
        if state["tab"] == "credit":
            content_area.controls.append(build_credit_view())
        elif state["tab"] == "stress":
            content_area.controls.append(build_stress_view())
        else:
            content_area.controls.append((build_help_view() if state["tab"] == "help" else build_recon_view()))
        switcher.content = ft.Column(
            controls=list(content_area.controls),
            spacing=14,
            expand=True,
            key=f"{state['tab']}_{state['lang']}",
        )
        content_area.controls.clear()
        page.update()

    switcher = ft.AnimatedSwitcher(
        content=ft.Container(content=ft.Text(""), key="init"),
        transition=ft.AnimatedSwitcherTransition.FADE,
        duration=280,
        reverse_duration=180,
        switch_in_curve=ft.AnimationCurve.EASE_IN_OUT,
        switch_out_curve=ft.AnimationCurve.EASE_IN_OUT,
    )
    body = ft.Container(content=switcher, padding=18, expand=True)
    page.add(header_area, body)
    render_all()


if __name__ == "__main__":
    ft.run(main)
