import json
import time
from datetime import datetime, timezone, timedelta
import yfinance as yf

TW = timezone(timedelta(hours=8))

# (分組, 名稱, Yahoo 代號)
SYMBOLS = [
    ("亞洲市場", "日經 225", "^N225"),
    ("亞洲市場", "KOSPI", "^KS11"),
    ("亞洲市場", "台灣加權指數", "^TWII"),
    ("美股與恐慌指數", "S&P 500", "^GSPC"),
    ("美股與恐慌指數", "那斯達克", "^IXIC"),
    ("美股與恐慌指數", "費城半導體", "^SOX"),
    ("美股與恐慌指數", "VIX 恐慌指數", "^VIX"),
    ("半導體與科技個股", "台積電 ADR (TSM)", "TSM"),
    ("半導體與科技個股", "輝達 NVIDIA", "NVDA"),
    ("半導體與科技個股", "美光 Micron", "MU"),
    ("半導體與科技個股", "SpaceX", "SPCX"),
    ("匯率", "美元/台幣", "TWD=X"),
    ("匯率", "美元/日圓", "JPY=X"),
    ("匯率", "美元/韓元", "KRW=X"),
]


def get_history(symbol):
    """最多重試 3 次；失敗時換較長的資料區間再試。"""
    last_error = None
    for attempt, period in enumerate(["7d", "1mo", "1mo"], start=1):
        try:
            hist = yf.Ticker(symbol).history(period=period)
            hist = hist.dropna(subset=["Close"])
            if len(hist) >= 2:
                return hist
            last_error = ValueError("資料筆數不足")
        except Exception as e:
            last_error = e
        if attempt < 3:
            time.sleep(3)
    raise last_error


results = []
failed = []

for group, name, symbol in SYMBOLS:
    try:
        hist = get_history(symbol)

        last = hist.iloc[-1]
        prev = hist.iloc[-2]
        digits = 4 if group == "匯率" else 2

        prev_close = float(prev["Close"])
        close = float(last["Close"])
        high = float(last["High"])
        low = float(last["Low"])
        change = (close - prev_close) / prev_close * 100
        amplitude = (high - low) / prev_close * 100
        volume = int(last["Volume"]) if last["Volume"] and last["Volume"] > 0 else None

        results.append({
            "group": group,
            "name": name,
            "symbol": symbol,
            "price": round(close, digits),
            "change_pct": round(change, 2),
            "open": round(float(last["Open"]), digits),
            "high": round(high, digits),
            "low": round(low, digits),
            "amplitude_pct": round(amplitude, 2),
            "volume": volume,
            "date": str(hist.index[-1].date()),
        })
        print(f"{name:<14} {close:>12,.{digits}f}  {change:+.2f}%")
    except Exception as e:
        failed.append({"name": name, "symbol": symbol, "error": str(e)})
        print(f"{name} 抓取失敗：{e}")

output = {
    "updated": datetime.now(TW).strftime("%Y-%m-%d %H:%M") + "（台灣時間）",
    "data": results,
    "failed": failed,
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"已存成 data.json（成功 {len(results)} 筆，失敗 {len(failed)} 筆）")
