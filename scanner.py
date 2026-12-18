
import json
import time
import urllib.request
import urllib.parse

BASE = "https://api.toobit.com"

# ارزهای اولیه برای آزمایش بازار اسپات
COINS = [
    "BTCUSDT",
    "ETHUSDT",
    "SOLUSDT",
    "SUIUSDT",
    "ZECUSDT",
    "UNIUSDT",
    "RAVEUSDT",
    "TRADOORUSDT",
    "LIGHTUSDT",
    "POWERUSDT",
    "PIPPINUSDT"
]

def get_klines(symbol, interval):
    params = urllib.parse.urlencode({
        "symbol": symbol,
        "interval": interval,
        "limit": 100
    })
    url = BASE + "/quote/v1/klines?" + params

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ToobitScanner/1.0"}
    )

    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read().decode())

    if not isinstance(data, list) or len(data) < 55:
        raise ValueError("Insufficient candle data")

    return sorted(data, key=lambda x: int(x[0]))[:-1]


def ema(values, period):
    result = sum(values[:period]) / period
    multiplier = 2 / (period + 1)

    for price in values[period:]:
        result = price * multiplier + result * (1 - multiplier)

    return result


def rsi(values, period=14):
    changes = [
        values[i] - values[i-1]
        for i in range(1, len(values))
    ]

    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]

    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period

    if avg_loss == 0:
        return 100 if avg_gain > 0 else 50

    return 100 - (100 / (1 + avg_gain / avg_loss))


def analyze(symbol):
    candles4 = get_klines(symbol, "4h")
    candles1 = get_klines(symbol, "1h")

    closes4 = [float(x[4]) for x in candles4]
    closes1 = [float(x[4]) for x in candles1]

    volumes1 = [float(x[5]) for x in candles1]

    trend = ema(closes4, 20) > ema(closes4, 50)
    rsi4 = rsi(closes4)
    rsi1 = rsi(closes1)

    volume_avg = sum(volumes1[-21:-1]) / 20
    volume_ok = volumes1[-1] > volume_avg * 1.1

    entry = (
        trend
        and 45 <= rsi4 <= 68
        and rsi1 > 50
        and closes1[-1] > closes1[-2]
        and volume_ok
    )

    return {
        "symbol": symbol,
        "price": closes1[-1],
        "RSI_4H": round(rsi4, 2),
        "RSI_1H": round(rsi1, 2),
        "trend_4H": trend,
        "volume_confirmed": volume_ok,
        "signal": "POTENTIAL_LONG" if entry else "WAIT"
    }


def main():
    print("TOOBIT SCANNER STARTED")
    print("----------------------")

    for symbol in COINS:
        try:
            result = analyze(symbol)
            print(json.dumps(result))
        except Exception as error:
            print(symbol, "ERROR:", str(error))

        time.sleep(0.2)

    print("SCAN FINISHED")


if __name__ == "__main__":
    main()
