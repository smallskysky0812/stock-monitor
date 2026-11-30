import json
from datetime import datetime
import yfinance as yf

symbols = {
    "日經 225": "^N225",
    "KOSPI": "^KS11",
    "台灣加權指數": "^TWII",
}

results = []
for name, symbol in symbols.items():
    hist = yf.Ticker(symbol).history(period="5d")
    last = float(hist["Close"].iloc[-1])
    prev = float(hist["Close"].iloc[-2])
    change = (last - prev) / prev * 100
    results.append({
        "name": name,
        "symbol": symbol,
        "price": round(last, 2),
        "change_pct": round(change, 2),
        "date": str(hist.index[-1].date()),
    })
    print(name, round(last, 2), f"{change:+.2f}%")

output = {
    "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "data": results,
}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("已存成 data.json")