<img width="1226" height="783" alt="2026-12-27 (5)" src="https://github.com/user-attachments/assets/d5c4d3d3-207b-466a-b31d-6847ac91319a" />
# CreditPulse Desktop

**🌐 Til:** [English](README.md) | [Русский](README.ru.md) | **O'zbekcha**

**Internetsiz (offline) ishlaydigan korporativ kredit xavfini tekshirish, stress-test va bank solishtirma dasturi** — Python, Flet 1.0, DuckDB, XGBoost, SHAP, ReportLab va OpenPyXL yordamida yaratilgan.

Barcha moliyaviy ma'lumotlar, bank ko'chirmalari va PDF hisobotlar faqat sizning kompyuteringizda qoladi — bulutga yuborilmaydi.

## Asosiy imkoniyatlar (v2.2.0 — Pro Edition)

- **Tushuntiriladigan ML Kredit Skoring (`XGBoost` + `SHAP`):** defolt ehtimolini (`PD%`, **test ROC-AUC = 0.8803**) hisoblaydi va qaror sabablarini grafikda ko'rsatadi.
- **Avtomatik moliyaviy ko'rsatkichlar:** DSCR, tezkor to'lov kuchi, Qarz/Kapital, EBITDA marjasi, foiz qoplami, garov qoplami va Altman Z' indeksi.
- **Qo'lda korxona kiritish va saqlash:** **`+ Yangi korxona`** orqali kiritilgan ma'lumotlar `~/.creditpulse_companies.json` da saqlanib qoladi.
- **2 ta korxonani yonma-yon taqqoslash (`Taqqoslash`):** 11 ta ko'rsatkich bo'yicha solishtirish va xavfsizroq korxonani aniqlash.
- **3 ta valyuta (`USD | UZS | RUB`):** savdo va EBITDA ni bir tugma bilan dollar, so'm yoki rublda ko'rish.
- **Monte Carlo inqiroz stress-testi (10 000 ssenariy):** tushum pasayishi va foiz o'sishida biznes chidamliligini baholash (`KUCHLI` / `O'RTACHA` / `ZAIF`).
- **DuckDB SQL Bank solishtirma:** **CSV / Excel (`.xlsx`)** yuklash, farq va takroriy yozuvlarni topish, **xatolarni Excel'ga saqlash**.
- **1-klikda PDF Hisobot:** SHAP va Monte Carlo grafiklari bilan tayyor hisobotni Ish stoliga saqlab darhol ochadi.
- **Zamonaviy interfeys:** yumshoq fade animatsiya, **Kunduzgi / Tungi rejim**, maxsus `.ico` ikonka, dastur ichidagi **Qo'llanma (`?`)** va **`UZ | RU | EN`** tillari.

## Ishga tushirish

### 1-usul: Tayyor Windows dasturi (Python shart emas)
**[Releases (v2.2.0)](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop/releases)** bo'limidan **`CreditPulseDesktop.exe`** ni yuklab olib ishga tushiring. *(Windows SmartScreen chiqsa: **Подробнее → Выполнить в любом случае**.)*

### 2-usul: Koddan ishga tushirish
```bash
git clone [https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git](https://github.com/odilovsarvarbek2003-max/creditpulse-desktop.git)
cd creditpulse-desktop
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python ui/app.py
