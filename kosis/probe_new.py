import os,sys,json,re,collections
sys.argv=["x"]; os.environ.setdefault("KOSIS_API_KEY","")
exec(open("kosis/probe_match.py",encoding="utf-8").read().split("# 계층 파싱")[0].replace('mv=data("DT_1B26001_A01","202412",last,I_MV); pp=data("DT_1B040A3","202412",last,I_PP)','mv=data("DT_1B26001_A01","202412","202610",I_MV); pp=data("DT_1B040A3","202412","202610",I_PP)'))
nz=lambda s:re.sub(r"\s+","",s)
vm=collections.defaultdict(dict); vp=collections.defaultdict(dict); nm={}
for r in mv:
    nm[r["C1"]]=r["C1_NM"]
    try: vm[r["C1"]][r["PRD_DE"]]=float(r["DT"])
    except: pass
for r in pp:
    nm.setdefault(r["C1"],r["C1_NM"])
    try: vp[r["C1"]][r["PRD_DE"]]=float(r["DT"])
    except: pass
def band(x):
    x=round(x,2); return 5 if x>=2 else 4 if x>=0.51 else 3 if x>=-0.5 else 2 if x>=-1.99 else 1
print("== 인천/광주/전남 코드별 2026 월별 순이동, 2025-12 인구")
for c in sorted(vm):
    if c[:2] in("28","29","46","12") and len(c)==5:
        print(c,nm[c],[int(vm[c].get(f"2026{q:02d}")) if vm[c].get(f"2026{q:02d}") is not None else None for q in range(1,11)],"| 인구202512",vp.get(c,{}).get("202512"),"202412",vp.get(c,{}).get("202412"))
M=seed["m"]; ix={m:i for i,m in enumerate(M)}
# 가설: 전남광주 = 1~6월은 옛 광주(29xxx)/전남(46xxx) 같은 이름 지역, 7월~ 새 코드
old={}
for c in vm:
    if c[:2] in("29","46") and len(c)==5: old.setdefault(nz(nm[c]),[]).append(c)
tot=okc=0; badr=collections.Counter()
for k,v in R.items():
    if v["sido"]!="전남광주": continue
    n=nz(v["gu"]); 
    newc=[c for c in vm if c[:2]=="12" and len(c)==5 and nz(nm[c])==n][0]
    if n in("동구","서구","남구","북구"): oc=[c for c in old.get(n,[]) if c[:2]=="29"][0]
    elif n=="광산구": oc=[c for c in old.get(n,[]) if c[:2]=="29"][0]
    else: oc=[c for c in old.get(n,[]) if c[:2]=="46"][0]
    pop=vp[oc].get("202512")
    cum=0
    for q in range(1,10):
        cum+=vm[oc if q<7 else newc].get(f"2026{q:02d}",0)
        sc=band(cum/pop*100) if pop else None; got=v["d"][ix[f"2026-{q:02d}"]]; tot+=1
        if sc==got: okc+=1
        else: badr[k]+=1
print(f"== 전남광주 가설(1~6월 옛코드+7월~새코드) 일치 {okc}/{tot}",badr.most_common(8))
# 인천 신설구: 2025 인구(내 파일)로 1~9월 누적 구간을 역산
print("== 인천 신설구: 내 파일 수요지수로 역산한 1~6월 누적 구간(전년도 인구 기준)")
for k in ["인천 제물포구","인천 영종구","인천 서해구","인천 검단구"]:
    v=R[k]; pop=v["pop"][20]
    jul=sum(vm[[c for c in vm if c[:2]=="28" and nz(nm[c])==nz(v["gu"])][0]].get(f"2026{q:02d}",0) for q in range(7,10))
    print(k,"내 파일 2025인구",pop,"d(6월)",v["d"][ix["2026-06"]],"d(9월)",v["d"][ix["2026-09"]],"7~9월 새코드 합",jul)
