#!/usr/bin/env python3
"""
Fetch latest QQQ daily chart from Yahoo Finance and update qqq_ma200.json.
Runs daily in GitHub Actions or locally.
"""
import urllib.request
import json
import datetime
import os
import sys

def main():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_json = os.path.join(repo_root, 'qqq_ma200.json')

    url = "https://query1.finance.yahoo.com/v8/finance/chart/QQQ?interval=1d&range=2y"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except Exception as e:
        print(f"Failed to fetch Yahoo Finance QQQ: {e}", file=sys.stderr)
        sys.exit(1)

    quotes = data['chart']['result'][0]
    ts = quotes['timestamp']
    indicators = quotes['indicators']['quote'][0]
    closes = indicators['close']
    highs = indicators.get('high') or [None] * len(closes)
    lows = indicators.get('low') or [None] * len(closes)

    valid = []
    for t, h, l, c in zip(ts, highs, lows, closes):
        if c is not None:
            dt = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%d')
            c_val = round(float(c), 2)
            h_val = round(float(h), 2) if h is not None else c_val
            l_val = round(float(l), 2) if l is not None else c_val
            valid.append({'t': t, 'd': dt, 'h': h_val, 'l': l_val, 'c': c_val})

    if len(valid) < 200:
        print(f"Error: valid trading days ({len(valid)}) < 200", file=sys.stderr)
        sys.exit(1)

    recent = valid[-min(250, len(valid)):]
    history_250 = [x['c'] for x in recent]
    last_200_items = valid[-200:]
    last_200 = [x['c'] for x in last_200_items]
    ma200 = round(sum(last_200) / 200, 2)
    latest = valid[-1]
    ratio = round(latest['c'] / ma200, 4)

    peak_idx = max(range(len(last_200_items)), key=lambda i: last_200_items[i]['h'])
    peak_item = last_200_items[peak_idx]
    trough_item = min(last_200_items[peak_idx:], key=lambda x: x['l'])

    consecutive_below = 0
    for idx in range(len(valid) - 1, 198, -1):
        rolling_ma = sum(x['c'] for x in valid[idx - 199:idx + 1]) / 200
        if valid[idx]['c'] < rolling_ma:
            consecutive_below += 1
        else:
            break

    payload = {
        "symbol": "QQQ",
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "latest_date": latest['d'],
        "latest_close": latest['c'],
        "ma200": ma200,
        "ratio": ratio,
        "status": "BULL_CRUISE" if ratio >= 1.00 else "BEAR_DEFENSE",
        "status_text": "多頭巡航 (安全)" if ratio >= 1.00 else "破位預警 (防禦)",
        "consecutive_below_ma200": consecutive_below,
        "peak_high_200": peak_item['h'],
        "peak_date_200": peak_item['d'],
        "post_peak_low_200": trough_item['l'],
        "post_peak_low_date": trough_item['d'],
        "history_200": last_200,
        "history_250": history_250
    }

    with open(target_json, 'w', encoding='utf-8') as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Successfully updated {target_json}")
    print(
        f"Date: {latest['d']} | Close: {latest['c']} | MA200: {ma200} | "
        f"Ratio: {ratio} | StreakBelow: {consecutive_below} | "
        f"Peak200: {peak_item['h']} ({peak_item['d']}) | PostLow: {trough_item['l']} ({trough_item['d']})"
    )

if __name__ == '__main__':
    main()
