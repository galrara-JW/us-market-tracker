# 미국 증시 트래커 (나스닥100 · VIX · 공포탐욕 · SOXL · TQQQ)

## 파일
- `index.html` — 트래커 화면. `weekly.csv`, `scenarios.json`을 같은 폴더에서 읽어 그립니다.
- `weekly.csv` — 주간 데이터(2018-01 ~). 열: date, ndx, vix, fg_min, soxl, tqqq, wti, soxx, usdkrw, dxy, us10y, us3m
  - 한 주(월~일)에 한 줄, date = 그 주 마지막 거래일, 값 = 그날 종가
  - fg_min = 그 주 CNN 공포탐욕 일별 마감값 중 최저
  - wti = WTI 유가 근월물 선물(CL=F) 종가, 달러/배럴
  - soxx = iShares 반도체 ETF(SOXX) 종가(분할 조정)
  - usdkrw = 원/달러 ECB 기준환율(frankfurter.dev). 야후 KRW=X는 값이 하루 밀리는 경우가 있어 쓰지 않음
  - dxy = 달러지수(DX-Y.NYB) 종가
  - us10y, us3m = 미국 국채 10년물(^TNX)·3개월물(^IRX) 금리, % 단위. 2020년 3개월물은 0 이하 값도 있음
  - 출처: Yahoo Finance(분할 조정 종가), CNN Fear & Greed 아카이브(github.com/whit3rabbit/fear-greed-data)
- `scenarios.json` — 시나리오 값. 과거 하락 4번(2018·2020·2022·2025)의 고점 후 같은 주차부터 움직인 비율을 현재 가격에 적용(예측 아님).
- `scenarios.py` — 위 시나리오를 만드는 스크립트. w = 마지막 행 - 고점 행(2026-10-09).
- `update.py` — weekly.csv 갱신. 같은 주 줄은 하나로 합치고, 마지막 주부터 오늘까지를 Yahoo Finance 종가와 공포탐욕 아카이브로 다시 채웁니다.
- `.github/workflows/update.yml` — 매일 한국시간 06:15와 06:50(예약 지연을 감안해 8시 전에 끝나도록)에 `update.py` → `scenarios.py`를 실행하고 바뀐 파일을 커밋합니다. Actions 탭에서 "Run workflow"로 바로 돌릴 수도 있어요.

## 내 컴퓨터에서 보기
브라우저로 index.html을 바로 열면 보안 정책 때문에 데이터가 안 읽힐 수 있어요. 폴더에서 `python3 -m http.server` 실행 후 http://localhost:8000 으로 여세요.

## Claude Code에서 시작할 때 붙여넣을 요청 예시
> 이 폴더는 미국 증시 트래커야. README를 읽고,
> 1) GitHub 저장소를 만들고 GitHub Pages로 공개해줘.
> 2) 매일 한국시간 아침 8시에 GitHub Actions로 weekly.csv를 최신 종가와 공포탐욕 값으로 갱신하고(한 주 한 줄 규칙), scenarios.py를 고쳐 scenarios.json을 다시 계산해서 커밋하게 해줘.
> 3) 마지막 두 줄(같은 주) 정리와, scenarios.py의 w 계산을 '마지막 행 - 고점 행'으로 바꾸는 것도 해줘.
