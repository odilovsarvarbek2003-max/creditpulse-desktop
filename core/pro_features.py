# -*- coding: utf-8 -*-
USD_TO_UZS = 12850.0
USD_TO_RUB = 92.0

PRO_TEXT = {
    "uz": {
        "btn_compare": "Taqqoslash",
        "compare_title": "2 ta korxonani yonma-yon taqqoslash",
        "pick_second": "2-korxonani tanlang",
        "metric": "Ko'rsatkich",
        "winner": "Ustunlik",
        "decision": "Qaror",
        "pd": "To'lamay qolish xavfi (PD)",
        "dscr": "Qarz to'lash kuchi (DSCR)",
        "cr": "Tezkor to'lov kuchi",
        "de": "Qarz / Kapital",
        "margin": "Foyda marjasi",
        "z": "Altman Z' indeksi",
        "coll": "Garov qoplami",
        "past": "Kechikish (kun)",
        "rev": "Yillik savdo",
        "ebitda": "EBITDA / Foyda",
        "equal": "Teng",
        "safer_verdict": "Xavfsizroq korxona",
        "unit_mlrd": "mlrd so'm",
        "unit_mln": "mln so'm",
    },
    "ru": {
        "btn_compare": "Сравнить",
        "compare_title": "Сравнение 2 компаний рядом",
        "pick_second": "Выберите 2-ю компанию",
        "metric": "Показатель",
        "winner": "Лучше",
        "decision": "Решение",
        "pd": "Риск невозврата (PD)",
        "dscr": "Погашение долга (DSCR)",
        "cr": "Ликвидность",
        "de": "Долг / Капитал",
        "margin": "Маржа прибыли",
        "z": "Индекс Альтмана (Z')",
        "coll": "Покрытие залогом",
        "past": "Просрочка (дней)",
        "rev": "Годовая выручка",
        "ebitda": "EBITDA / Прибыль",
        "equal": "Равно",
        "safer_verdict": "Более надёжная компания",
        "unit_mlrd": "млрд сум",
        "unit_mln": "млн сум",
    },
    "en": {
        "btn_compare": "Compare",
        "compare_title": "Side-by-side comparison of 2 companies",
        "pick_second": "Select 2nd company",
        "metric": "Metric",
        "winner": "Better",
        "decision": "Decision",
        "pd": "Default risk (PD)",
        "dscr": "DSCR",
        "cr": "Current Ratio",
        "de": "Debt / Equity",
        "margin": "EBITDA Margin",
        "z": "Altman Z'-score",
        "coll": "Collateral",
        "past": "Max past due (days)",
        "rev": "Annual revenue",
        "ebitda": "EBITDA / Profit",
        "equal": "Tie",
        "safer_verdict": "Safer borrower",
        "unit_mlrd": "B UZS",
        "unit_mln": "M UZS",
    },
}


def ptx(lang: str, key: str) -> str:
    return PRO_TEXT.get(lang, PRO_TEXT["uz"]).get(key, key)


def fmt_money(amount_usd: float, currency: str, lang: str = "uz") -> str:
    if currency == "UZS":
        uzs = float(amount_usd) * USD_TO_UZS
        if abs(uzs) >= 1_000_000_000:
            return f"{uzs / 1_000_000_000:,.2f} {ptx(lang, 'unit_mlrd')}"
        return f"{uzs / 1_000_000:,.1f} {ptx(lang, 'unit_mln')}"
    if currency == "RUB":
        rub = float(amount_usd) * USD_TO_RUB
        if abs(rub) >= 1_000_000_000:
            return f"{rub / 1_000_000_000:,.2f}B RUB"
        return f"{rub / 1_000_000:,.1f}M RUB"
    return f"${float(amount_usd):,.0f}"