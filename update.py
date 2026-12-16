"""weekly.csv 갱신: 한 주(월~일)에 한 줄, date = 그 주 마지막 거래일, 값 = 그날 종가,
fg_min = 그 주 CNN 공포탐욕 일별 마감값 중 최저(반올림).

동작
1. 같은 주에 여러 줄이 있으면 마지막 줄만 남긴다.
2. 마지막 줄의 주(월요일)부터 오늘까지를 Yahoo Finance와 공포탐욕 아카이브로 다시 만든다.
   (진행 중인 주는 매일 그날 종가로 덮어쓰고, 새 주가 시작되면 줄이 하나 추가된다)
"""
import csv, datetime as dt, io, json, os, sys, time, urllib.request

import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "weekly.csv")
COLS = ["date", "ndx", "vix", "fg_min", "soxl", "tqqq", "wti", "soxx", "usdkrw", "dxy", "us10y", "us3m"]
TICKERS = {"ndx": "^NDX", "vix": "^VIX", "soxl": "SOXL", "tqqq": "TQQQ", "wti": "CL=F", "soxx": "SOXX",
           "dxy": "DX-Y.NYB", "us10y": "^TNX", "us3m": "^IRX"}  # 금리는 % 단위
RATES = {"us10y", "us3m"}  # 금리는 0 이하(2020년 3개월물)도 정상 값
# 원/달러: 야후 KRW=X는 날짜가 하루 밀리거나 값이 멈추는 경우가 있어 ECB 기준환율(frankfurter.dev)을 쓴다
FX_URL = "https://api.frankfurter.dev/v1/{start}..?base=USD&symbols=KRW"
FG_URL = "https://raw.githubusercontent.com/whit3rabbit/fear-greed-data/main/fear-greed.csv"


def monday(d):
    return d - dt.timedelta(days=d.weekday())


def fmt(col, v):
    if v is None:
        return ""
    if col in ("ndx", "fg_min"):
        return str(int(round(v)))
    return f"{v:.2f}".rstrip("0").rstrip(".")


def load_rows():
    with open(CSV, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    by_week = {}
    for r in rows:  # 같은 주는 마지막 줄만 남김
        by_week[monday(dt.date.fromisoformat(r["date"]))] = r
    return [by_week[k] for k in sorted(by_week)]


def fetch_prices(start):
    # threads=False: 동시 다운로드 시 yfinance 캐시 DB가 잠겨("database is locked") 종목이 빠지는 문제 방지
    for attempt in range(3):
        df = yf.download(list(TICKERS.values()), start=start.isoformat(),
                         end=(dt.date.today() + dt.timedelta(days=1)).isoformat(),
                         auto_adjust=False, progress=False, threads=False)["Close"]
        if all(t in df and df[t].notna().any() for t in TICKERS.values()):
            break
        print("일부 종목 누락, 다시 시도", attempt + 1, file=sys.stderr)
        time.sleep(10)
    daily = {}
    for ts, row in df.iterrows():
        vals = {c: (None if row[t] != row[t] or (c not in RATES and float(row[t]) <= 0) else float(row[t]))
                for c, t in TICKERS.items()}
        if vals["ndx"] is not None:  # 나스닥100 종가가 있는 날 = 거래일
            daily[ts.date()] = vals
    return daily


def fetch_fg(start):
    with urllib.request.urlopen(FG_URL, timeout=60) as r:
        text = r.read().decode("utf-8")
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        d = dt.date.fromisoformat(r["Date"][:10])
        if d >= start and r["Fear Greed"]:
            out[d] = float(r["Fear Greed"])
    return out


def fetch_fx(start):
    url = FX_URL.format(start=(start - dt.timedelta(days=7)).isoformat())
    req = urllib.request.Request(url, headers={"User-Agent": "us-market-tracker"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return {dt.date.fromisoformat(d): v["KRW"] for d, v in data["rates"].items()}


def fx_on(fx, day):
    """그 날짜(없으면 4일 이내 직전 영업일)의 ECB 기준환율"""
    past = [d for d in fx if day - dt.timedelta(days=4) <= d <= day]
    return fx[max(past)] if past else None


def main():
    rows = load_rows()
    start = monday(dt.date.fromisoformat(rows[-1]["date"]))
    daily = fetch_prices(start)
    if not daily:
        print("새 가격 데이터 없음")
        return
    try:
        fg = fetch_fg(start)
    except Exception as e:  # 공포탐욕 실패해도 가격은 갱신
        print("공포탐욕 데이터 실패:", e, file=sys.stderr)
        fg = {}
    try:
        fx = fetch_fx(start)
    except Exception as e:  # 환율 실패해도 나머지는 갱신
        print("환율 데이터 실패:", e, file=sys.stderr)
        fx = {}

    weeks = {}
    for d in sorted(daily):
        weeks.setdefault(monday(d), []).append(d)
    keep = [r for r in rows if monday(dt.date.fromisoformat(r["date"])) < start]
    old_last = rows[-1]
    for wk in sorted(weeks):
        last = weeks[wk][-1]
        vals = daily[last]
        fgs = [v for d, v in fg.items() if wk <= d < wk + dt.timedelta(days=7)]
        new = {"date": last.isoformat(), "fg_min": fmt("fg_min", min(fgs)) if fgs else ""}
        for c in TICKERS:
            new[c] = fmt(c, vals[c])
        new["usdkrw"] = fmt("usdkrw", fx_on(fx, last))
        if wk == start and last < dt.date.fromisoformat(old_last["date"]):
            # 받아온 데이터에 최근 거래일이 빠졌으면(야후 일시 누락) 기존 줄을 되돌리지 않고 공포탐욕만 갱신
            new = dict(old_last)
            if fgs:
                new["fg_min"] = fmt("fg_min", min(fgs))
        elif wk == start:  # 기존 마지막 주: 새 값이 빠진 칸은 기존 값 유지
            for c in COLS:
                if new.get(c, "") == "" and old_last.get(c):
                    new[c] = old_last[c]
        keep.append(new)

    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(keep)
    for r in keep[-3:]:
        print(",".join(r[c] for c in COLS))


if __name__ == "__main__":
    main()
