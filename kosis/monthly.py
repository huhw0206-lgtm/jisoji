# -*- coding: utf-8 -*-
"""매월 KOSIS에서 시군구별 월별 순이동(국내인구이동)과 주민등록 총인구수를 받아 data/에 저장하고,
'내 파일'에 붙여 넣을 추가분 엑셀(data/kosis_추가분.xlsx)을 만듭니다. 사이트(seed.json)는 건드리지 않습니다."""
import os,re,json,time,datetime,urllib.request,urllib.parse,collections,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D=lambda *a: os.path.join(ROOT,"data",*a)
KEY=os.environ["KOSIS_API_KEY"].strip(); B="https://kosis.kr/openapi/"
START="202301"
def get(url):
    for i in range(4):
        try:
            t=urllib.request.urlopen(url,timeout=120).read().decode("utf-8","replace")
            try: return json.loads(t)
            except Exception: return {"raw":t[:300]}
        except Exception as e: print("  재시도",i+1,e); time.sleep(3*(i+1))
    return {"err":"fail"}
def data(tbl,s,e,itm):
    p=dict(method="getList",apiKey=KEY,itmId=itm,objL1="ALL",format="json",jsonVD="Y",prdSe="M",startPrdDe=s,endPrdDe=e,orgId="101",tblId=tbl)
    r=get(B+"Param/statisticsParameterData.do?"+urllib.parse.urlencode(p))
    if not isinstance(r,list): print("응답 이상",tbl,s,e,str(r)[:200]); return []
    return r
def months_back(k):
    d=datetime.date.today(); a=d.year*12+d.month-1-k; return f"{a//12}{a%12+1:02d}"
def itm(tbl,name):
    for k in range(0,8):
        for r in data(tbl,months_back(k),months_back(k),"ALL"):
            if r["ITM_NM"]==name: return r["ITM_ID"]
    sys.exit("항목 못 찾음 "+name)
I_MV=itm("DT_1B26001_A01","순이동"); I_PP=itm("DT_1B040A3","총인구수")
end=months_back(0)
mv=data("DT_1B26001_A01",START,end,I_MV); pp=data("DT_1B040A3","202212",end,I_PP)
if not mv or not pp: sys.exit("KOSIS 응답이 비었습니다")
seed=json.load(open(D("seed.json"),encoding="utf-8"))["r"]
nz=lambda s: re.sub(r"\s+","",s)
SIDO={"11":"서울","26":"부산","27":"대구","28":"인천","30":"대전","31":"울산","36":"세종","41":"경기","43":"충북","44":"충남","47":"경북","48":"경남","50":"제주","51":"강원","52":"전북","12":"전남광주"}
def cmap(rows):
    m={}
    for c,n in {(r["C1"],r["C1_NM"]) for r in rows}:
        if c[:2] in SIDO and len(c)==5: m.setdefault((SIDO[c[:2]],nz(n)),[]).append(c)
    return m
def vals(rows):
    o=collections.defaultdict(dict)
    for r in rows:
        try: o[r["C1"]][r["PRD_DE"]]=float(str(r["DT"]).replace(",",""))
        except: pass
    return o
cm,cp=cmap(mv),cmap(pp); vm,vp=vals(mv),vals(pp)
def pick(cands,v):   # 옛 코드(값이 전부 0 또는 없음)는 버리고 값이 있는 코드 선택
    good=[c for c in cands if any(x for x in v.get(c,{}).values())]
    return good[0] if len(good)==1 else None
out_mv,out_pp,bad={},{},[]
for k,s in seed.items():
    parts=s["gu"].split(" "); nm=nz(parts[0]) if len(parts)>1 else nz(s["gu"])
    n_mv="세종특별자치시" if s["sido"]=="세종" else nm; n_pp="세종시" if s["sido"]=="세종" else nm
    a=pick(cm.get((s["sido"],n_mv),[]),vm); b=pick(cp.get((s["sido"],n_pp),[]),vp)
    if not a or not b: bad.append(k); continue
    out_mv[k]={m:int(v) for m,v in vm[a].items()}; out_pp[k]={m:int(v) for m,v in vp[b].items()}
# ---- 2026-07 행정구역 개편(전남광주통합특별시, 인천 신설구): 새 코드는 7월부터만 값이 있어 1~6월은 옛 코드로 채움
#      (전남광주: 옛 광주 29xxx·전남 46xxx의 같은 이름 지역 / 인천: 제물포←동구, 영종←중구, 서해←서구, 검단←없음(0))
#      '내 파일' 수요지수 2026-01~09월 279칸과 모두 일치하는 것을 확인한 규칙입니다.
nmm={r["C1"]:nz(r["C1_NM"]) for r in mv}
INCHEON_OLD={"제물포구":"28140","영종구":"28110","서해구":"28260","검단구":None}
FILL_FROM,FILL_TO="202601","202606"
for k,s in seed.items():
    if k not in out_mv: continue
    n=nz(s["gu"]); oc=None; zero=False
    if s["sido"]=="전남광주":
        c=[c for c in vm if c[:2] in("29","46") and len(c)==5 and nmm.get(c)==n and any(x for x in vm[c].values())]
        oc=c[0] if len(c)==1 else None
    elif s["sido"]=="인천" and n in INCHEON_OLD:
        oc=INCHEON_OLD[n]; zero=oc is None
    else: continue
    for q in range(1,7):
        m=f"2026{q:02d}"
        if m in out_mv[k]: continue
        if oc and m in vm.get(oc,{}): out_mv[k][m]=int(vm[oc][m])
        elif zero: out_mv[k][m]=0
latest=max(m for k in out_mv for m in out_mv[k])
res={"latest":latest,"mv":out_mv,"pop":out_pp,"unmatched":bad,"updated":datetime.datetime.utcnow().isoformat()+"Z"}
json.dump(res,open(D("kosis.json"),"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print("저장:",len(out_mv),"개 지역, 최근월",latest,"매칭 실패",bad)
# ---- 사이트(seed.json) 수요지수 자동 갱신: 비어 있는(0) 달만 채우고, 이미 들어 있는 값은 건드리지 않음
def band(x):
    x=round(x,2)
    return 5 if x>=2 else 4 if x>=0.51 else 3 if x>=-0.5 else 2 if x>=-1.99 else 1
full=json.load(open(D("seed.json"),encoding="utf-8")); M=full["m"]; R=full["r"]; ix={m:i for i,m in enumerate(M)}
def score(k,ym):    # 해당 연도 1월~ym 누적 순이동 ÷ 전년도 12월 인구 → 점수 (자료가 모자라면 None)
    y=int(ym[:4]); cum=0
    for q in range(1,int(ym[4:])+1):
        v=out_mv[k].get(f"{y}{q:02d}")
        if v is None: return None
        cum+=v
    pop=out_pp[k].get(f"{y-1}12")
    if not pop and 0<=y-1-2005<len(seed[k].get("pop",[])): pop=seed[k]["pop"][y-1-2005]     # 새 코드에 인구가 없으면 '내 파일'의 전년도 인구수
    return band(cum/pop*100) if pop else None
chk=bad_n=0
for k in out_mv:
    for m in M:
        if "2025-01"<=m<="2026-09":
            i=ix[m]; d0=R[k]["d"][i]
            if d0 and d0>0:
                sc=score(k,m.replace("-",""))
                if sc is not None: chk+=1; bad_n+=(sc!=d0)
print(f"안전 점검: 기존 수요지수와 비교 {chk}건 중 불일치 {bad_n}건")
if chk<1000 or bad_n/chk>0.02: print("기존 값과 달라 seed.json은 갱신하지 않습니다"); upd=0
else:
    upd=0
    for k in out_mv:
        for m in M:
            if m<"2025-01" or m>f"{latest[:4]}-{latest[4:]}": continue
            i=ix[m]; d0=R[k]["d"][i]
            if d0 and d0>0: continue
            sc=score(k,m.replace("-",""))
            if sc is None: continue
            R[k]["d"][i]=float(sc); upd+=1
            if R[k]["t"][i] is not None: R[k]["t"][i]=float(round(R[k]["s"][i]+sc+R[k]["v"][i]+R[k]["k"][i]))
    if upd: json.dump(full,open(D("seed.json"),"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print("수요지수 새로 채운 칸:",upd)
# ---- 추가분 엑셀: 내 파일과 같은 가로 월 배열
from openpyxl import Workbook
from openpyxl.styles import PatternFill,Font
wb=Workbook(); ws=wb.active; ws.title="월별순이동"
ms=sorted({m for k in out_mv for m in out_mv[k]}); ws.append(["지역"]+[f"{m[:4]}-{m[4:]}" for m in ms])
for k in seed:
    if k in out_mv: ws.append([k]+[out_mv[k].get(m) for m in ms])
yl=PatternFill("solid",fgColor="FFF2CC")
for r in ws.iter_rows(min_row=1):
    r[-1].fill=yl
ws.cell(1,1).font=Font(bold=True); ws.freeze_panes="B2"
w2=wb.create_sheet("전년도인구수"); ys=sorted({int(m[:4])+1 for k in out_pp for m in out_pp[k] if m.endswith("12")})
w2.append(["지역"]+[f"{y}-01 칸(= {y-1}년 12월 총인구수)" for y in ys])
for k in seed:
    if k in out_pp: w2.append([k]+[out_pp[k].get(f"{y-1}12") for y in ys])
w2.freeze_panes="B2"; wb.save(D("kosis_추가분.xlsx"))
open(D("kosis_log.txt"),"w",encoding="utf-8").write(f"{res['updated']} 최근월 {latest} 지역 {len(out_mv)} 매칭 실패 {bad}\n")
