#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日更新中证银行与中证1000日线数据，输出前端可直接读取的 data.js。

数据源优先级：
1. 东方财富 push2his 行情接口（对应 https://quote.eastmoney.com/zs399986.html 等行情页）
2. 新浪财经日线接口（备用，指数点位一致）

用法：python update_data.py
环境变量：PREFER_SINA=1 可跳过东方财富直接用备用源（本地网络受限时使用）
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone, timedelta

SERIES = [
    {"key": "bank", "name": "中证银行", "code": "399986", "market": "深证",
     "em_secid": "0.399986", "sina_symbol": "sz399986", "color": "#d94841"},
    {"key": "csi1000", "name": "中证1000", "code": "000852", "market": "上证",
     "em_secid": "1.000852", "sina_symbol": "sh000852", "color": "#e08a2e"},
]

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"


def http_get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def fetch_eastmoney(secid):
    url = (
        "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        f"?secid={secid}&fields1=f1,f2,f3,f4,f5,f6"
        "&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61"
        "&klt=101&fqt=0&beg=20150101&end=20500101&lmt=100000"
    )
    raw = http_get(url)
    obj = json.loads(raw)
    klines = (obj.get("data") or {}).get("klines") or []
    result = {}
    for line in klines:
        parts = line.split(",")
        if len(parts) >= 3:
            result[parts[0]] = round(float(parts[2]), 2)
    return result


def fetch_sina(symbol):
    url = (
        "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/"
        f"CN_MarketData.getKLineData?symbol={symbol}&scale=240&ma=no&datalen=3000"
    )
    raw = http_get(url)
    rows = json.loads(raw)
    result = {}
    for row in rows:
        result[row["day"]] = round(float(row["close"]), 2)
    return result


def fetch_all(source):
    """同一批次统一使用同一数据源，避免不同来源点位口径混用。"""
    result = {}
    for meta in SERIES:
        func = fetch_eastmoney if source == "eastmoney" else fetch_sina
        arg = meta["em_secid"] if source == "eastmoney" else meta["sina_symbol"]
        last_error = None
        for retry in range(2):
            try:
                data = func(arg)
                if len(data) < 100:
                    raise ValueError(f"数据过少：{len(data)} 条")
                result[meta["key"]] = (data, source)
                print(f"  {meta['name']}: {source} 获取 {len(data)} 条", file=sys.stderr)
                break
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if retry == 0:
                    time.sleep(1)
        if meta["key"] not in result:
            raise RuntimeError(f"{source} 获取 {meta['name']} 失败：{last_error}")
    return result


def main():
    print("开始拉取指数日线数据 ...", file=sys.stderr)
    if os.environ.get("PREFER_SINA", "") == "1":
        fetched = fetch_all("sina")
    else:
        try:
            fetched = fetch_all("eastmoney")
        except Exception as exc:  # noqa: BLE001
            print(f"东方财富数据源不可用，回退新浪财经：{exc}", file=sys.stderr)
            fetched = fetch_all("sina")

    common = None
    for key, (data, _) in fetched.items():
        dates = set(data.keys())
        common = dates if common is None else common & dates
    dates = sorted(common)
    if len(dates) < 250:
        raise RuntimeError(f"对齐后交易日过少：{len(dates)}")

    series = []
    for meta in SERIES:
        data, source = fetched[meta["key"]]
        series.append({
            "key": meta["key"],
            "name": meta["name"],
            "code": meta["code"],
            "market": meta["market"],
            "color": meta["color"],
            "source": source,
            "close": [data[d] for d in dates],
        })

    now = datetime.now(timezone(timedelta(hours=8)))
    output = {
        "generatedAt": now.strftime("%Y-%m-%d %H:%M:%S"),
        "lastDate": dates[-1],
        "firstDate": dates[0],
        "tradingDays": len(dates),
        "dates": dates,
        "series": series,
        "sourceNote": "东方财富行情接口优先，失败时回退新浪财经；均为指数日收盘价，不复权。",
        "sourceLinks": {
            "bank": "https://quote.eastmoney.com/zs399986.html",
            "csi1000": "https://quote.eastmoney.com/zs000852.html",
        },
    }

    payload = json.dumps(output, ensure_ascii=False, separators=(",", ":"))
    with open("data.js", "w", encoding="utf-8") as fp:
        fp.write("window.INDEX_DATA = " + payload + ";\n")
    print(f"已写入 data.js：{len(dates)} 个交易日，{dates[0]} ~ {dates[-1]}", file=sys.stderr)


if __name__ == "__main__":
    main()
