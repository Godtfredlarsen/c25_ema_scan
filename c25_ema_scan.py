import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

import pandas as pd
import yfinance as yf

TICKERS = {
    "A.P. Møller - Mærsk A": "MAERSK-A.CO",
    "A.P. Møller - Mærsk B": "MAERSK-B.CO",
    "AL Sydbank": "ALSYDB.CO",
    "Ambu B": "AMBU-B.CO",
    "Carlsberg B": "CARL-B.CO",
    "Coloplast B": "COLO-B.CO",
    "Danske Bank": "DANSKE.CO",
    "Demant": "DEMANT.CO",
    "DSV": "DSV.CO",
    "FLSmidth": "FLS.CO",
    "Genmab": "GMAB.CO",
    "GN Store Nord": "GN.CO",
    "ISS": "ISS.CO",
    "Jyske Bank": "JYSK.CO",
    "NKT": "NKT.CO",
    "Nordea Bank (DK)": "NDA-DK.CO",
    "Novo Nordisk": "NOVO-B.CO",
    "Novonesis B": "NSIS-B.CO",
    "Ørsted": "ORSTED.CO",
    "Pandora": "PNDORA.CO",
    "Rockwool B": "ROCK-B.CO",
    "Royal Unibrew": "RBREW.CO",
    "Tryg": "TRYG.CO",
    "Vestas Wind Systems": "VWS.CO",
    "Zealand Pharma": "ZEAL.CO",
    "Rockwool A": "ROCK-A.CO",
    "H. Lundbeck B": "HLUN B.CO",
    "H. Lundbeck A": "HLUN A.CO",
    "Netcompany": "NETC.CO",
    "Ringkjøbing Landbobank": "RILBA.CO",
    "Scandinavian Tobacco Group": "STG.CO",
    "Alm. Brand": "ALMB.CO",
    "ALK-Abelló B": "ALK-B.CO",
    "Bavarian Nordic": "BAVA.CO",
    "ChemoMetec": "CHEMM.CO",
    "D/S Norden": "DNORD.CO",
    "Schouw & Co.": "SCHO.CO",
    "Better Collective": "BETCO DKK.CO",  
}

above_ema50 = []   # liste af dicts
crossed_today = []
errors = []

print("Starter C25 EMA50 scan...")

for company, ticker in TICKERS.items():
    try:
        print(f"Scanner {company} ({ticker})")

        df = yf.download(
            ticker,
            period="6mo",
            interval="1d",
            auto_adjust=True,
            progress=False
        )

        if df.empty:
            errors.append(f"{company}: Ingen data modtaget")
            continue

        if len(df) < 60:
            errors.append(f"{company}: For få kursdata")
            continue

        close = df["Close"]

        if isinstance(close, pd.DataFrame):
            close = close.iloc[:, 0]

        ema50 = close.ewm(span=50, adjust=False).mean()

        close_today = float(close.iloc[-1])
        close_yesterday = float(close.iloc[-2])

        ema_today = float(ema50.iloc[-1])
        ema_yesterday = float(ema50.iloc[-2])

        # Hvor mange procent kursen er over (+) eller under (-) EMA50
        pct_over_ema = (close_today / ema_today - 1) * 100

        row = {
            "Aktie": company,
            "Ticker": ticker,
            "Kurs": close_today,
            "EMA50": ema_today,
            "Over EMA50 %": pct_over_ema,
        }

        if close_today > ema_today:
            above_ema50.append(row)

        if close_yesterday <= ema_yesterday and close_today > ema_today:
            crossed_today.append(row)

    except Exception as e:
        errors.append(f"{company} ({ticker}): {str(e)}")


# ---------- Formatering ----------

def sort_rows(rows):
    """Sorter så aktien længst over EMA50 står øverst."""
    return sorted(rows, key=lambda r: r["Over EMA50 %"], reverse=True)


def text_table(rows):
    """Tabel i ren tekst med kolonner med fast bredde."""
    if not rows:
        return "Ingen aktier fundet"

    header = f"{'Aktie':<18}{'Ticker':<12}{'Kurs':>10}{'EMA50':>10}{'Over EMA50':>13}"
    line = "-" * len(header)
    out = [header, line]
    for r in sort_rows(rows):
        out.append(
            f"{r['Aktie']:<18}{r['Ticker']:<12}"
            f"{r['Kurs']:>10.2f}{r['EMA50']:>10.2f}"
            f"{r['Over EMA50 %']:>12.2f}%"
        )
    return "\n".join(out)


def html_table(rows):
    """Tabel i HTML."""
    if not rows:
        return "<p>Ingen aktier fundet</p>"

    th = "style='text-align:{a};padding:6px 12px;border-bottom:2px solid #333;background:#f2f2f2;'"
    td = "style='text-align:{a};padding:6px 12px;border-bottom:1px solid #ddd;'"

    html = ["<table style='border-collapse:collapse;font-family:Arial,sans-serif;font-size:14px;'>"]
    html.append(
        "<tr>"
        f"<th {th.format(a='left')}>Aktie</th>"
        f"<th {th.format(a='left')}>Ticker</th>"
        f"<th {th.format(a='right')}>Kurs</th>"
        f"<th {th.format(a='right')}>EMA50</th>"
        f"<th {th.format(a='right')}>Over EMA50</th>"
        "</tr>"
    )
    for r in sort_rows(rows):
        html.append(
            "<tr>"
            f"<td {td.format(a='left')}>{r['Aktie']}</td>"
            f"<td {td.format(a='left')}>{r['Ticker']}</td>"
            f"<td {td.format(a='right')}>{r['Kurs']:.2f}</td>"
            f"<td {td.format(a='right')}>{r['EMA50']:.2f}</td>"
            f"<td {td.format(a='right')}>{r['Over EMA50 %']:.2f}%</td>"
            "</tr>"
        )
    html.append("</table>")
    return "\n".join(html)


today = f"{datetime.now():%Y-%m-%d}"

# ---------- Tekst-version ----------
report = []
report.append(f"C25 EMA50 Scan - {today}")
report.append("")
report.append("AKTIER OVER EMA50")
report.append("=================")
report.append(text_table(above_ema50))
report.append("")
report.append("KRYDSER OP OVER EMA50")
report.append("=====================")
report.append(text_table(crossed_today))

if errors:
    report.append("")
    report.append("FEJL")
    report.append("====")
    report.extend(errors)

body_text = "\n".join(report)

# ---------- HTML-version ----------
html_parts = [
    "<html><body>",
    f"<h2>C25 EMA50 Scan - {today}</h2>",
    "<h3>Aktier over EMA50</h3>",
    html_table(above_ema50),
    "<h3>Krydser op over EMA50</h3>",
    html_table(crossed_today),
]

if errors:
    html_parts.append("<h3>Fejl</h3><ul>")
    html_parts.extend(f"<li>{e}</li>" for e in errors)
    html_parts.append("</ul>")

html_parts.append("</body></html>")
body_html = "\n".join(html_parts)

print(body_text)

# ---------- Send mail ----------
EMAIL = "mgl@godtfredlarsen.com"
TO_EMAIL = "mgl@godtfredlarsen.com"
PASSWORD = os.environ.get("EMAIL_PASSWORD")

if not PASSWORD:
    raise ValueError("EMAIL_PASSWORD mangler")

msg = MIMEMultipart("alternative")
msg["Subject"] = f"C25 EMA50 Scan {today}"
msg["From"] = EMAIL
msg["To"] = TO_EMAIL

# Den sidst tilføjede del foretrækkes af mailklienten
msg.attach(MIMEText(body_text, "plain", "utf-8"))
msg.attach(MIMEText(body_html, "html", "utf-8"))

try:
    server = smtplib.SMTP("send.one.com", 587)
    server.starttls()
    server.login(EMAIL, PASSWORD)
    server.sendmail(EMAIL, TO_EMAIL, msg.as_string())
    server.quit()
    print("MAIL SENDT ✅")
except Exception as e:
    print("MAIL FEJL ❌")
    print(str(e))
    raise
