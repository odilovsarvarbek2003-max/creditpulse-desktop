# CreditPulse Desktop

**Internetsiz (offline) ishlaydigan Korporativ Kreditlash va Risk-Tahlil Desktop Dasturi** — Python, Flet 1.0, DuckDB, XGBoost, SHAP va ReportLab yordamida yaratilgan.

Barcha moliyaviy ma'lumotlar, bank ko'chirmalari va PDF hisobotlar foydalanuvchining o'z kompyuterida qoladi — bulutga yoki tashqi serverga yuborilmaydi.

## Asosiy imkoniyatlar

- **Tushuntiriladigan ML Kredit Skoring (`XGBoost` + `SHAP`):** Korxonaning defolt ehtimolini (`PD%`, test **ROC-AUC = 0.8803**) hisoblaydi va har bir qarorga qaysi omillar ta'sir qilganini SHAP grafiklari orqali ko'rsatadi.
- **Moliyaviy koeffitsientlar va Altman Z'-Score:** DSCR, Current Ratio, Debt/Equity, EBITDA Margin, Interest Coverage, Collateral Coverage va Altman Z'-Score ko'rsatkichlarini avtomatik chiqaradi.
- **Monte Carlo Stress-Test (10 000 ta ssenariy):** Tushum kamayishi va foiz stavkasi oshishi bo'yicha jonli slayderlar yordamida bazaviy/median/P05 DSCR, naqd pul yetishmasligi xavfi va barqarorlik bahosini (`STRONG` / `MODERATE` / `FRAGILE`) hisoblaydi.
- **Bank ko'chirmalarini SQL orqali solishtirish (`DuckDB`):** `MATCHED`, `AMOUNT_MISMATCH`, `MISSING_IN_LEDGER`, `MISSING_IN_BANK` va `DUPLICATE_IN_LEDGER` holatlarini soniyadan kam vaqtda topadi.
- **1-klikda Bank PDF Credit Memo:** SHAP va Monte Carlo grafiklari qo'shilgan tayyor kredit qo'mitasi hisobotini (`PDF`) yaratadi.
- **Ko'p tilli interfeys (`UZ | RU | EN`):** O'zbek, rus va ingliz tillariga bir klikda o'tish.

## Loyiha tuzilmasi

```text
creditpulse-desktop/
├── core/
│   ├── data_generator.py   # Demo bank va korxona ma'lumotlarini yaratish
│   ├── reconciler.py       # DuckDB SQL reconciliation dvigateli
│   ├── credit_engine.py    # Koeffitsientlar, Altman Z', XGBoost + SHAP
│   ├── stress_test.py      # 10 000 ssenariyli Monte Carlo stress-test
│   ├── pdf_memo.py         # Bank PDF Credit Memo yaratish
│   └── i18n.py             # UZ | RU | EN tillar lug'ati
├── ui/
│   └── app.py              # Flet 1.0 desktop interfeysi
└── requirements.txt
```

## Ishga tushirish

### 1-usul: Tayyor dasturni yuklab olish (Windows)
GitHub'dagi **Releases** bo'limidan **`CreditPulseDesktop.exe`** faylini yuklab olib, to'g'ridan-to'g'ri ishga tushiring — Python o'rnatish shart emas.
*(Agar Windows SmartScreen ogohlantirish chiqarsa: **More info → Run anyway** ni bosing.)*

### 2-usul: Koddan ishga tushirish
```bash
git clone [https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git)
cd creditpulse-desktop
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python ui/app.py
```

## Texnologiyalar
- **Desktop UI:** Flet 1.0
- **Ichki SQL baza:** DuckDB
- **ML va tushuntirish:** XGBoost, SHAP, Scikit-learn
- **Simulyatsiya va ma'lumotlar:** NumPy, Pandas
- **Hisobot (PDF):** ReportLab, Matplotlib
- **Yig'ish (.exe):** PyInstaller

## Muallif
**Sarvarbek Odilov** — korporativ kredit skoring, SQL bank reconciliation, cash-flow stress-test va risk-tahlilni bitta yuklab olinadigan offline desktop dasturda birlashtirgan.
