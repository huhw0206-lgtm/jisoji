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

# ================= 지역 매칭 + 수요지수 검산 =================
import re
def nz(s): return re.sub(r"\s+","",s)
SIDO_CODE={"11":"서울","26":"부산","27":"대구","28":"인천","30":"대전","31":"울산","36":"세종","41":"경기","43":"충북","44":"충남","47":"경북","48":"경남","50":"제주","51":"강원","52":"전북","12":"전남광주"}
def code_of(rows):
    out={}   # (sido, 이름) -> [코드...]
    for c,n in {(r["C1"],r["C1_NM"]) for r in rows}:
        if c[:2] in SIDO_CODE and len(c)==5: out.setdefault((SIDO_CODE[c[:2]],nz(n)),[]).append(c)
    return out
cm=code_of(mv); cp=code_of(pp)
def find(cmap,sido,gu):
    parts=gu.split(" ")
    nm=nz(parts[0]) if len(parts)>1 else nz(gu)      # 구가 나뉜 시는 상위 시
    if sido=="세종": nm="세종시" if cmap is cp else "세종특별자치시"
    return cmap.get((sido,nm),[])
data_mv=collections.defaultdict(dict)   # code -> {ym: 값}
for r in mv:
    try: data_mv[r["C1"]][r["PRD_DE"]]=float(str(r["DT"]).replace(",",""))
    except: pass
data_pp=collections.defaultdict(dict)
for r in pp:
    try: data_pp[r["C1"]][r["PRD_DE"]]=float(str(r["DT"]).replace(",",""))
    except: pass
miss=[]; mapping={}
for k,v in R.items():
    a=find(cm,v["sido"],v["gu"]); b=find(cp,v["sido"],v["gu"])
    # 코드가 여러 개(옛 코드 포함)면 최근월 값이 있는 쪽
    a=[c for c in a if last_ok(c)] if False else a
    ca=[c for c in a if data_mv.get(c,{}).get("202610") is not None]; cb=[c for c in b if data_pp.get(c,{}).get("202610") is not None]
    if len(ca)!=1 or len(cb)!=1: miss.append((k,a,b,ca,cb))
    else: mapping[k]=(ca[0],cb[0])
print("== 매칭 성공",len(mapping),"/",len(R)); 
for x in miss: print("  매칭 실패",x)
def band(x):
    x=round(x,2)
    return 5 if x>=2 else 4 if x>=0.51 else 3 if x>=-0.5 else 2 if x>=-1.99 else 1
idx={m:i for i,m in enumerate(M)}
ok=tot=0; badreg=collections.Counter(); ex=[]
mon=[m for m in M if "2025-01"<=m<="2026-09"]
for k,(cmv,cpp) in mapping.items():
    d=R[k]["d"]
    for m in mon:
        y=int(m[:4]); mm=int(m[5:])
        cum=0; fine=True
        for q in range(1,mm+1):
            v=data_mv[cmv].get(f"{y}{q:02d}")
            if v is None: fine=False; break
            cum+=v
        pop=data_pp[cpp].get(f"{y-1}12")
        if not fine or not pop: continue
        sc=band(cum/pop*100); got=d[idx[m]]; tot+=1
        if got==sc: ok+=1
        else:
            badreg[k]+=1
            if len(ex)<25: ex.append((k,m,round(cum),pop,round(cum/pop*100,2),sc,got))
print(f"== 수요지수 검산(2025-01~2026-10): 일치 {ok}/{tot} ({ok/tot*100:.1f}%)")
print("불일치 많은 지역:",badreg.most_common(15))
for e in ex: print("  예시",e)

print("== 창원 코드 비교")
for c in ("48110","48120"): print(c,{m:data_mv[c].get(m) for m in ("202508","202509","202510","202609","202610")}, {m:data_pp[c].get(m) for m in ("202412","202512","202610")})
print("2026-10 값이 이미 내 파일에 있는 지역 수:",sum(1 for k in mapping if R[k]["d"][idx["2026-10"]]))
print("pop 배열 정렬 점검(종로구):",R["서울 종로구"]["pop"][:25], data_pp[mapping["서울 종로구"][1]].get("202412"),data_pp[mapping["서울 종로구"][1]].get("202512"))
