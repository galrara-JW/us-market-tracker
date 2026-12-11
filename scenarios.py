import csv,json,datetime as dt,os
HERE=os.path.dirname(os.path.abspath(__file__))
rows=list(csv.DictReader(open(os.path.join(HERE,'weekly.csv'),encoding='utf-8')))
n=len(rows)
PEAK="2026-10-09"
ANALOGS={"2018":"2018-08-31","2020":"2020-02-14","2022":"2021-11-19","2025":"2025-02-14"}
dates=[r['date'] for r in rows]
p=dates.index(PEAK); w=(n-1)-p   # weeks from peak row to the latest row (one row per week)
out=[]
for asset in ['ndx','soxl','tqqq']:
    now=float(rows[-1][asset])
    for name,start in ANALOGS.items():
        pa=dates.index(start)
        if pa+w+52>=n: continue   # not enough history after this analog's peak
        base=float(rows[pa+w][asset])
        for j in range(53):
            day=dt.date.fromisoformat(rows[-1]['date'])+dt.timedelta(days=7*j)
            out.append({"step":j,"date":day.isoformat(),"asset":asset,"scenario":name,"value":round(now*float(rows[pa+w+j][asset])/base,2)})
code=open(__file__,encoding='utf-8').read()
json.dump({"rows":out,"meta":[{"label":"scenarios.py","value":code,"type":"code","lang":"python"},{"label":"Input","value":"weekly.csv"},{"label":"Method","value":"From the Nasdaq-100 peak week (2026-10-09), take how many weeks have passed. For each past episode, start the same number of weeks after its peak and apply the weekly ratios that followed to today's price. A simulation, not a forecast."}]},open(os.path.join(HERE,'scenarios.json'),'w',encoding='utf-8'),ensure_ascii=False)
print(len(out))
