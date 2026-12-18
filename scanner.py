
import json
import time
import urllib.request
import urllib.parse

BASE = "https://api.toobit.com"

COINS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT",
    "SUIUSDT", "ZECUSDT", "UNIUSDT",
    "RAVEUSDT", "TRADOORUSDT",
    "LIGHTUSDT", "POWERUSDT", "PIPPINUSDT"
]

def get_klines(symbol, interval):
    now = int(time.time() * 1000)
    duration = 4 * 60 * 60 * 1000 if interval == "4h" else 60 * 60 * 1000

    params = {
        "symbol": symbol,
        "interval": interval,
        "startTime": now - 110 * duration,
        "endTime": now,
        "limit": 100
    }

    url = BASE + "/quote/v1/klines?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": "ToobitScanner/1.0"
    })

    with urllib.request.urlopen(req, timeout=20) as response:
        data = json.loads(response.read().decode())

    if not isinstance(data, list) or len(data) < 55:
        raise ValueError("Not enough candle data")

    data.sort(key=lambda x: int(x[0]))
    return data[:-1]


def ema(values, period):
    result = sum(values[:period]) / period
    multiplier = 2 / (period + 1)

    for price in values[period:]:
        result = price * multiplier + result * (1 - multiplier)

    return result


def rsi(values, period=14):
    changes = [
        values[i] - values[i - 1]
        for i in range(1, len(values))
    ]

    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]

    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period

    if avg_loss == 0:
        return 100 if avg_gain > 0 else 50

    return 100 - 100 / (1 + avg_gain / avg_loss)


def analyze(symbol):
    c4 = get_klines(symbol, "4h")
    c1 = get_klines(symbol, "1h")

    close4 = [float(x[4]) for x in c4]
    close1 = [float(x[4]) for x in c1]
    volume1 = [float(x[5]) for x in c1]

    trend = ema(close4, 20) > ema(close4, 50)
    rsi4 = rsi(close4)
    rsi1 = rsi(close1)

    avg_volume = sum(volume1[-21:-1]) / 20
    volume_ok = volume1[-1] > avg_volume * 1.1

    signal = (
        trend
        and 45 <= rsi4 <= 68
        and rsi1 > 50
        and close1[-1] > close1[-2]
        and volume_ok
    )

    return {
        "coin": symbol,
        "price": close1[-1],
        "RSI_4H": round(rsi4, 2),
        "RSI_1H": round(rsi1, 2),
        "trend_4H": trend,
        "volume": volume_ok,
        "signal": "POTENTIAL_LONG" if signal else "WAIT"
    }


def main():
    print("TOOBIT SCANNER STARTED")

    for coin in COINS:
        try:
            print(json.dumps(analyze(coin)))
        except Exception as error:
            print(coin, "ERROR:", str(error))

        time.sleep(0.3)

    print("SCAN FINISHED")


if __name__ == "__main__":
    main()
