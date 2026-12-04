import os
import smtplib
import sys
import time
import traceback
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape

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

EMAIL = "mgl@godtfredlarsen.com"
TO_EMAIL = "mgl@godtfredlarsen.com"
SMTP_HOST = "send.one.com"
SMTP_PORT = 587

EMPTY_ABOVE = "Ingen aktier er over EMA50"
EMPTY_CROSS = "Ingen aktier har krydset op over EMA50 i dag"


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


# ---------- Selve scanningen ----------

def scan():
    above_ema50 = []
    crossed_today = []
    errors = []
    last_dates = []
    ok_count = 0

    print("Starter EMA50 scan...")
    batch = download_all()

if __name__ == "__main__":
    main()
