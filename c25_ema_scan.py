
import os
import smtplib
import sys
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pandas as pd
import yfinance as yf

TICKERS = {
    "A.P. Møller - Mærsk A": "MAERSK-A.CO",
    "A.P. Møller - Mærsk B": "MAERSK-B.CO",
    "Sydbank": "ALSYDB.CO",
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
    "Novo Nordisk B": "NOVO-B.CO",
    "Novonesis B": "NSIS-B.CO",
    "Ørsted": "ORSTED.CO",
    "Pandora": "PNDORA.CO",
    "Rockwool B": "ROCK-B.CO",
    "Rockwool A": "ROCK-A.CO",
    "Royal Unibrew": "RBREW.CO",
    "Tryg": "TRYG.CO",
    "Vestas Wind Systems": "VWS.CO",
    "Zealand Pharma": "ZEAL.CO",
    "H. Lundbeck B": "HLUN-B.CO",
    "H. Lundbeck A": "HLUN-A.CO",
    "Netcompany": "NETC.CO",
    "Ringkjøbing Landbobank": "RILBA.CO",
    "Scandinavian Tobacco Group": "STG.CO",
    "Alm. Brand": "ALMB.CO",
    "ALK-Abelló B": "ALK-B.CO",
    "Bavarian Nordic": "BAVA.CO",
    "ChemoMetec": "CHEMM.CO",
    "D/S Norden": "DNORD.CO",
    "Schouw & Co.": "SCHO.CO",
    "Better Collective": "BETCO-DKK.CO",
}

MIN_DAYS = 60

above_ema50 = []
crossed_today = []
errors = []
last_dates = []
ok_count = 0


# ---------- Datahentning ----------

def download_all():
    """Hent alle tickers i ét kald (undgår rate limiting)."""
    try:
        return yf.download(
            list(TICKERS.values()),
            period="1y",
            interval="1d",
            auto_adjust=True,
            progress=False,
            group_by="ticker",
            threads=False,
        )
    except Exception as e:
        print(f"Samlet download fejlede: {e}")
        return None


def prices_from_batch(data, ticker):
    """Træk Open og Close for én ticker ud af den samlede download."""
    if data is None or data.empty:
        return None
    try:
        df = data[ticker][["Open", "Close"]]
    except (KeyError, TypeError):
        return None
    df = df.dropna()
    return df if not df.empty else None


def prices_individual(ticker):
    """Fallback: hent én ticker alene."""
    try:
        hist = yf.Ticker(ticker).history(period="1y", interval="1d", auto_adjust=True)
        if hist is None or hist.empty:
            return None
        df = hist[["Open", "Close"]].dropna()
        return df if not df.empty else None
    except Exception as e:
        print(f"Fallback fejlede for {ticker}: {e}")
        return None


print("Starter EMA50 scan...")
batch = download_all()

for company, ticker in TICKERS.items():
    try:
        prices = prices_from_batch(batch, ticker)

        if prices is None:
            print(f"Prøver fallback for {company} ({ticker})")
            time.sleep(1)
            prices = prices_individual(ticker)

        if prices is None:
            errors.append(f"{company} ({ticker}): Ingen data modtaget")
            continue

        close = prices["Close"]
        open_ = prices["Open"]

        if len(close) < MIN_DAYS:
            errors.append(f"{company} ({ticker}): For få kursdata ({len(close)} dage)")
            continue

        ema50 = close.ewm(span=50, adjust=False).mean()

        close_today = float(close.iloc[-1])
        open_today = float(open_.iloc[-1])
        close_yesterday = float(close.iloc[-2])
        ema_today = float(ema50.iloc[-1])
        ema_yesterday = float(ema50.iloc[-2])

        pct_over_ema = (close_today / ema_today - 1) * 100

        # Antal handelsdage i træk med lukkekurs over EMA50
        days_above = 0
        for is_above in (close > ema50).values[::-1]:
            if is_above:
                days_above += 1
            else:
                break

        row = {
            "Aktie": company,
            "Ticker": ticker,
            "Kurs": close_today,
            "EMA50": ema_today,
            "Over EMA50 %": pct_over_ema,
            "Dage over": days_above,
        }

        ok_count += 1
        last_dates.append(pd.Timestamp(close.index[-1]).date())

        # Kursen skal både åbne og lukke over EMA50 for at komme på listen
        open_and_close_above = open_today > ema_today and close_today > ema_today

        if open_and_close_above:
            above_ema50.append(row)

        if close_yesterday <= ema_yesterday and open_and_close_above:
            crossed_today.append(row)

    except Exception as e:
        errors.append(f"{company} ({ticker}): {e}")


# ---------- Status ----------

total = len(TICKERS)
latest_date = max(last_dates) if last_dates else None
status_line = f"Data hentet for {ok_count} af {total} aktier"
if latest_date:
    status_line += f" | Seneste kursdato: {latest_date}"

too_many_errors = ok_count < total / 2
warning = None
if too_many_errors:
    warning = (
        "ADVARSEL: Over halvdelen af aktierne fejlede. "
        "Resultatet er IKKE retvisende."
    )


# ---------- Formatering ----------

def sort_rows(rows):
    """Aktien længst over EMA50 (i %) står øverst."""
    return sorted(rows, key=lambda r: r["Over EMA50 %"], reverse=True)


def text_table(rows, empty_msg):
    if not rows:
        return empty_msg

    header = (
        f"{'Aktie':<28}{'Ticker':<14}"
        f"{'Kurs':>10}{'EMA50':>10}{'Over EMA50':>13}{'Dage over':>11}"
    )
    out = [header, "-" * len(header)]
    for r in sort_rows(rows):
        out.append(
            f"{r['Aktie']:<28}{r['Ticker']:<14}"
            f"{r['Kurs']:>10.2f}{r['EMA50']:>10.2f}"
            f"{r['Over EMA50 %']:>12.2f}%{r['Dage over']:>11d}"
        )
    return "\n".join(out)


def html_table(rows, empty_msg):
    if not rows:
        return f"<p>{empty_msg}</p>"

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
        f"<th {th.format(a='right')}>Dage over</th>"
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
            f"<td {td.format(a='right')}>{r['Dage over']}</td>"
            "</tr>"
        )
    html.append("</table>")
    return "\n".join(html)


today = f"{datetime.now():%Y-%m-%d}"
EMPTY_ABOVE = "Ingen aktier er over EMA50"
EMPTY_CROSS = "Ingen aktier har krydset op over EMA50 i dag"

# Tekst-version
report = [f"EMA50 Scan - {today}", status_line]
if warning:
    report += ["", warning]
report += [
    "",
    "AKTIER OVER EMA50",
    "=================",
    text_table(above_ema50, EMPTY_ABOVE),
    "",
    "KRYDSER OP OVER EMA50",
    "=====================",
    text_table(crossed_today, EMPTY_CROSS),
]
if errors:
    report += ["", "FEJL", "===="] + errors
body_text = "\n".join(report)

# HTML-version
html_parts = [
    "<html><body>",
    f"<h2>EMA50 Scan - {today}</h2>",
    f"<p>{status_line}</p>",
]
if warning:
    html_parts.append(f"<p style='color:#b00020;font-weight:bold;'>{warning}</p>")
html_parts += [
    "<h3>Aktier over EMA50</h3>",
    html_table(above_ema50, EMPTY_ABOVE),
    "<h3>Krydser op over EMA50</h3>",
    html_table(crossed_today, EMPTY_CROSS),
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

subject = f"EMA50 Scan {today}"
if too_many_errors:
    subject = "[DATAFEJL] " + subject

msg = MIMEMultipart("alternative")
msg["Subject"] = subject
msg["From"] = EMAIL
msg["To"] = TO_EMAIL

# Den sidst tilføjede del foretrækkes af mailklienten
msg.attach(MIMEText(body_text, "plain", "utf-8"))
msg.attach(MIMEText(body_html, "html", "utf-8"))

try:
    with smtplib.SMTP("send.one.com", 587, timeout=30) as server:
        server.starttls()
        server.login(EMAIL, PASSWORD)
        server.sendmail(EMAIL, TO_EMAIL, msg.as_string())
    print("MAIL SENDT ✅")
except Exception as e:
    print("MAIL FEJL ❌")
    print(str(e))
    raise

# Gør kørslen rød i GitHub, hvis dataene ikke var brugbare
if too_many_errors:
    sys.exit(1)
