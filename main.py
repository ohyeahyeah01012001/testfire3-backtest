# main.py  — Testfire 3.5
# ---------------------------------------------------------
# Auto-updating FastAPI stock ranking system
# • Pulls real Yahoo Finance data
# • Refreshes every 15 min in background
# • /ranking auto-reloads every 60 s
# • Works with Render Free + UptimeRobot
# ---------------------------------------------------------

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import yfinance as yf
import pandas as pd
import time, threading
from datetime import datetime

app = FastAPI(title="Testfire 3.5 – Auto-Updating Stock Ranking")

# =========================================================
# 1️⃣  Tickers (expandable)
# =========================================================
def generate_tickers():
    return [
        "AAPL","MSFT","GOOGL","AMZN","META","NVDA","TSLA","JPM","V","JNJ",
        "UNH","PG","HD","MA","XOM","BAC","CVX","PFE","ABBV","KO",
        "PEP","MRK","AVGO","COST","TMO","WMT","CSCO","MCD","DHR","ACN",
        "ADBE","NFLX","CRM","TXN","LIN","INTC","ABT","AMD","AMGN","NKE",
        "HON","PM","UNP","IBM","NEE","CAT","QCOM","LOW","ORCL","UPS",
        "MS","RTX","GS","BLK","AMAT","SPGI","PLD","INTU","ISRG","DE",
        "ELV","SYK","LMT","ADI","MDT","BKNG","AXP","C","GE","ADP",
        "T","ZTS","REGN","NOW","MU","GILD","CB","SCHW","TGT","MMC",
        "BA","CSX","CL","MO","SO","EQIX","DUK","BDX","PGR","NSC",
        "FDX","ETN","USB","EOG","AON","WM","SHW","APD","CCI","HCA"
    ]


# =========================================================
# 2️⃣  % change calculation
# =========================================================
def run_backtest(ticker):
    try:
        data = yf.download(ticker, period="3mo", interval="1d",
                           progress=False, auto_adjust=True)
        if data.empty:
            return None
        first_close = data["Close"].iloc[0]
        last_close = data["Close"].iloc[-1]
        pct = ((last_close - first_close) / first_close) * 100
        return {
            "Ticker": ticker,
            "Start": round(first_close, 2),
            "End": round(last_close, 2),
            "% Change": round(pct, 2)
        }
    except Exception:
        return None


# =========================================================
# 3️⃣  HTML table generator (+ auto-refresh)
# =========================================================
def make_html(df: pd.DataFrame, title: str):
    html = f"""
    <html>
    <head>
        <meta http-equiv="refresh" content="60">
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            table {{ border-collapse: collapse; margin-top: 20px; }}
            th, td {{ padding: 6px 12px; border-bottom: 1px solid #ddd; }}
            th {{ background-color: #222; color: #fff; }}
            tr:nth-child(even) {{ background: #f7f7f7; }}
            h2 {{ margin-bottom: 0; }}
        </style>
    </head>
    <body>
        <h2>{title}</h2>
        {df.to_html(index=False, justify='center', border=0)}
        <p>Last update : {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</p>
        <p><small>Page auto-refreshes every 60 seconds.</small></p>
    </body>
    </html>
    """
    return html


# =========================================================
# 4️⃣  Background refresher (every 15 min)
# =========================================================
ranking_df = None

def refresh_loop():
    global ranking_df
    while True:
        tickers = generate_tickers()
        results = []
        print("\n🔁 Refreshing data…")
        for t in tickers:
            r = run_backtest(t)
            if r:
                results.append(r)
            time.sleep(0.15)
        if results:
            df = pd.DataFrame(results).sort_values(
                by="% Change", ascending=False).reset_index(drop=True)
            ranking_df = df
            print(f"✅ Updated {len(df)} tickers @ {datetime.utcnow().strftime('%H:%M:%S UTC')}")
        else:
            print("⚠️ No data retrieved.")
        time.sleep(900)  # 15 minutes


threading.Thread(target=refresh_loop, daemon=True).start()


# =========================================================
# 5️⃣  Live ranking endpoint
# =========================================================
@app.get("/ranking", response_class=HTMLResponse)
def ranking():
    if ranking_df is None:
        return "<h3>⏳ Initializing… please wait ≈ 2 minutes for first refresh</h3>"
    return make_html(ranking_df, f"Live Ranking ({len(ranking_df)} tickers)")


# =========================================================
# 6️⃣  Root
# =========================================================
@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <h2>✅ Testfire 3.5 – Auto-Updating Stock Ranking</h2>
    <p>Refreshes automatically every 15 minutes and the page reloads every 60 seconds.</p>
    <ul>
      <li><a href="/ranking">/ranking</a> — live table</li>
      <li><a href="/docs">Swagger UI</a></li>
    </ul>
    """


# =========================================================
# 7️⃣  Local run
# =========================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
