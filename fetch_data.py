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


def get_history(symbol, periods=("7d", "1mo", "1mo"), min_rows=2):
    """最多重試 3 次；失敗時換較長的資料區間再試。"""
    last_error = None
    for attempt, period in enumerate(periods, start=1):
        try:
            hist = yf.Ticker(symbol).history(period=period)
            hist = hist.dropna(subset=["Close"])
            if len(hist) >= min_rows:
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


# 台股加權指數的月線、年線
ma_info = None
try:
    tw_hist = get_history("^TWII", periods=("2y", "2y", "2y"), min_rows=250)
    closes = tw_hist["Close"]
    price = float(closes.iloc[-1])
    lines = []
    for label, days in (("月線（20 日）", 20), ("年線（240 日）", 240)):
        value = float(closes.tail(days).mean())
        dist = (price - value) / value * 100
        if abs(dist) <= 1:
            status = "貼近均線（±1%），留意守得住或跌破"
        elif dist > 0:
            status = "站在均線之上，可視為下方支撐參考"
        else:
            status = "跌破均線，轉為上方壓力參考"
        lines.append({
            "name": label,
            "value": round(value, 2),
            "distance_pct": round(dist, 2),
            "status": status,
        })
        print(f"{label}  {value:,.2f}  現價距離 {dist:+.2f}%")
    ma_info = {
        "price": round(price, 2),
        "date": str(tw_hist.index[-1].date()),
        "lines": lines,
    }
except Exception as e:
    print(f"均線計算失敗：{e}")

output = {
    "updated": datetime.now(TW).strftime("%Y-%m-%d %H:%M") + "（台灣時間）",
    "data": results,
    "failed": failed,
    "ma": ma_info,
}

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"已存成 data.json（成功 {len(results)} 筆，失敗 {len(failed)} 筆）")
