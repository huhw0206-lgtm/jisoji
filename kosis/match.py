"""KOSIS 순이동·인구 → 내 파일 256개 지역 매칭 + 수요지수 검산(2025-01~최근, 내 파일 d값과 비교)"""
import os,json,urllib.request,urllib.parse,time,datetime,collections
KEY=os.environ["KOSIS_API_KEY"].strip(); B="https://kosis.kr/openapi/"
def get(url):
    for i in range(4):
        try:
            t=urllib.request.urlopen(url,timeout=120).read().decode("utf-8","replace")
            try: return json.loads(t)
            except Exception: return {"raw":t[:300]}
        except Exception as e: print("  재시도",i+1,e); time.sleep(3*(i+1))
    return {"err":"fail"}
def data(tbl,s,e,itm="ALL"):
    p=dict(method="getList",apiKey=KEY,itmId=itm,objL1="ALL",format="json",jsonVD="Y",prdSe="M",startPrdDe=s,endPrdDe=e,orgId="101",tblId=tbl)
    r=get(B+"Param/statisticsParameterData.do?"+urllib.parse.urlencode(p))
    if not isinstance(r,list): print("응답 이상",tbl,s,e,str(r)[:200]); return []
    return r
seed=json.load(open("data/seed.json")); M=seed["m"]; R=seed["r"]
last=M[-1].replace("-","")
def itm(tbl,name):
    for k in range(0,6):
        d=datetime.date.today(); a=d.year*12+d.month-1-k; ym=f"{a//12}{a%12+1:02d}"
        rr=data(tbl,ym,ym,"ALL")
        for r in rr:
            if r["ITM_NM"]==name: return r["ITM_ID"]
    raise SystemExit("항목 못 찾음 "+name)
I_MV=itm("DT_1B26001_A01","순이동"); I_PP=itm("DT_1B040A3","총인구수"); print("항목 ID",I_MV,I_PP)
mv=data("DT_1B26001_A01","202412",last,I_MV); pp=data("DT_1B040A3","202412",last,I_PP)
print("순이동 행",len(mv),"인구 행",len(pp),"최근월",max(r["PRD_DE"] for r in mv),max(r["PRD_DE"] for r in pp))
# 계층 파싱: 같은 월 기준 행 순서대로 (시도 → 시군구, 시 아래 구)
SIDO={"서울":"서울특별시","부산":"부산광역시","대구":"대구광역시","인천":"인천광역시","대전":"대전광역시","울산":"울산광역시","세종":"세종특별자치시","경기":"경기도","강원":"강원특별자치도","충북":"충청북도","충남":"충청남도","전북":"전북특별자치도","경북":"경상북도","경남":"경상남도","제주":"제주특별자치도","전남광주":"전남광주통합특별시"}
def tree(rows):
    mon=max(r["PRD_DE"] for r in rows); cur=[r for r in rows if r["PRD_DE"]==mon]
    out=[]; sido=None; city=None
    for r in cur:
        n=r["C1_NM"]; c=r["C1"]
        out.append((c,n))
    return out
t_mv=tree(mv); t_pp=tree(pp)
print("== 순이동 표 행정구역 목록(최근월, 코드|이름)"); print(" ".join(f"{c}|{n}" for c,n in t_mv))
print("== 인구 표 행정구역 목록(최근월)"); print(" ".join(f"{c}|{n}" for c,n in t_pp))
json.dump({"mv":mv,"pp":pp},open("kosis_raw.json","w"),ensure_ascii=False)
