import os,json,urllib.request,urllib.parse,time,ssl,datetime
KEY=os.environ["KOSIS_API_KEY"].strip(); B="https://kosis.kr/openapi/"
def get(url):
    for i in range(4):
        try:
            t=urllib.request.urlopen(url,timeout=90).read().decode("utf-8","replace")
            try: return json.loads(t)
            except Exception: return {"raw":t[:300]}
        except Exception as e: print("  재시도",i+1,e); time.sleep(3*(i+1))
    return {"err":"fail"}
def meta(tbl):
    q=urllib.parse.urlencode(dict(method="getMeta",apiKey=KEY,type="ITM",format="json",jsonVD="Y",orgId="101",tblId=tbl))
    return get(B+"statisticsData.do?"+q)
def data(tbl,s,e,prd="M",extra=None):
    p=dict(method="getList",apiKey=KEY,itmId="ALL",objL1="ALL",format="json",jsonVD="Y",prdSe=prd,startPrdDe=s,endPrdDe=e,orgId="101",tblId=tbl)
    if extra: p.update(extra)
    return get(B+"Param/statisticsParameterData.do?"+urllib.parse.urlencode(p))
def show(tag,rows):
    print("=====",tag)
    if not isinstance(rows,list): print(str(rows)[:500]); return rows
    print("행 수",len(rows)); 
    if rows: print("키:",list(rows[0].keys()))
    for k in ("PRD_DE","ITM_NM","C1_NM","C2_NM","UNIT_NM"):
        v=sorted({r.get(k) for r in rows if r.get(k)})
        print(k,len(v),v[:12])
    for r in rows[:6]: print({k:r[k] for k in ("PRD_DE","C1_NM","C2_NM","ITM_NM","DT","UNIT_NM") if k in r})
    return rows
now=datetime.date.today(); y,m=now.year,now.month
def ym(n): 
    a=y*12+m-1-n; return f"{a//12}{a%12+1:02d}"
for tbl in ("DT_1B26001_A01",):
    print(meta(tbl) if False else "")
    rows=show(tbl+" 최근 4개월",data(tbl,ym(4),ym(0)))
    if isinstance(rows,list) and rows:
        c=[r for r in rows if r.get("ITM_NM","").find("순이동")>=0 and r["PRD_DE"]==max(x["PRD_DE"] for x in rows)]
        print("가장 최근 월 순이동 행",len(c)); 
        for r in c[:12]: print(r.get("C1_NM"),r.get("C2_NM"),r.get("DT"))
        json.dump(rows,open("kosis_move_sample.json","w"),ensure_ascii=False)
# 주민등록인구 표 찾기
for nm in ("주민등록인구","행정구역(시군구)별 주민등록"):
    q=urllib.parse.urlencode(dict(method="getList",apiKey=KEY,vwCd="MT_ZTITLE",searchNm=nm,orgId="101",format="json",jsonVD="Y",sortOrd="RANK",startCount=1,resultCount=20))
    r=get(B+"statisticsSearch.do?"+q)
    print("== 검색",nm)
    if isinstance(r,list):
        for x in r: print(x.get("TBL_ID"),x.get("TBL_NM"),x.get("ORG_NM"),x.get("PRD_SE"),x.get("END_PRD_DE"))
    else: print(str(r)[:300])
for tbl in ("DT_1B040A3","DT_1B040B3"):
    rows=show(tbl+" 최근",data(tbl,ym(4),ym(0)))
    if isinstance(rows,list) and rows: json.dump(rows,open(f"kosis_pop_sample_{tbl}.json","w"),ensure_ascii=False)
