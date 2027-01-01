# -*- coding: utf-8 -*-
"""매월 1일: 부동산지인 지역 표(시도별 시트) 엑셀 1개를 data/seed.json의 해당 월(YYYY-MM) 칸에 입력합니다.
사용: python scripts/ingest_month.py <엑셀> <YYYY-MM>
입력 칸: p(매매시세) mk(시장강도 매매) vol(매매 거래량) avg(월평균 거래량=거래량÷비율) rt(전세율×100) cp(인구수)
계산 칸: k(매수심리 지수) v(거래량 지수) s(공급지수=연 입주/수요 구간 − 월 입주/연 입주) d(수요지수는 KOSIS 월간 수집이 채움, 여기선 건드리지 않음) t(합계)"""
import json,re,sys,os,openpyxl
from collections import defaultdict
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F,YM=sys.argv[1],sys.argv[2]
SP=os.path.join(ROOT,"data","seed.json"); seed=json.load(open(SP,encoding="utf-8")); R=seed["r"]; M=seed["m"]
if YM not in M: M.append(YM); [[R[k][f].append(None) for f in R[k] if isinstance(R[k][f],list) and len(R[k][f])==len(M)-1 and f not in("bm","sm","cm","ph","bmk","smk","bw","sw")] for k in R]
j=M.index(YM)
SIDO=["서울","전남광주","부산","대구","인천","대전","울산","세종","경기","충북","충남","경북","경남","제주","강원","전북"]
def num(x):
    if x is None: return None
    if isinstance(x,(int,float)): return float(x)
    try: return float(str(x).replace(",","").strip())
    except: return None
wb=openpyxl.load_workbook(F,data_only=True)
idx=defaultdict(list)
for k,x in R.items(): idx[(x["sido"],x["gu"])].append(k)
ipm=json.load(open(os.path.join(ROOT,"data","ipju_monthly.json"),encoding="utf-8"))["r"]
kb=lambda x:5 if x>=101 else 4 if x>=51 else 3 if x>=1 else 2 if x>=-49 else 1
vb=lambda p:5 if p>=130 else 4 if p>=110 else 3 if p>=90 else 2 if p>=70 else 1
def sb(yi,yd):
    if not yd: return None
    x=yi/yd*100; return 5 if x<1 else 4 if x<=50 else 3 if x<=150 else 2 if x<=200 else 1
done=set(); skipped=[]
for n,ws in enumerate(wb.worksheets):
    sido=SIDO[n] if n<len(SIDO) else None
    for r in list(ws.iter_rows(values_only=True))[2:]:
        if not r[3]: continue
        nm=re.match(r"(.+?)\((\d+)\)",str(r[3])).group(1).strip()
        if sido=="세종": nm="세종특별자치시"
        c=idx.get((sido,nm),[])
        if len(c)!=1: skipped.append((ws.title,nm)); continue
        k=c[0]; x=R[k]
        mk=num(r[4]); pop=num(r[6]); yd=num(r[7]); yi=num(r[8]); p=num(r[11]); rt=num(r[13])
        vm=re.match(r"([\d,]+)\(([\d.]+)%\)",str(r[9]).replace(" ",""))
        if not vm or p is None or mk is None: skipped.append((ws.title,nm,"값 없음")); continue
        vol=float(vm.group(1).replace(",","")); vp=float(vm.group(2))
        x["p"][j]=int(p); x["mk"][j]=int(mk); x["vol"][j]=int(vol); x["avg"][j]=int(round(vol/(vp/100))) if vp else x["avg"][j]
        x["k"][j]=float(kb(mk)); x["v"][j]=float(vb(vp))
        if rt is not None: x["rt"][j]=int(round(rt*100))
        if pop: x["cp"][j]=int(pop)
        b=sb(yi,yd) if yi is not None else None
        if b is not None:
            mon=(ipm.get(k,{}).get("k",{}).get(YM.replace("-",""),0) or 0)+(ipm.get(k,{}).get("p",{}).get(YM.replace("-",""),0) or 0)
            x["s"][j]=round(b-(mon/yi if yi else 0),2)
        d=x["d"][j] or 0; x["d"][j]=float(d)
        x["t"][j]=float(round(x["s"][j]+d+x["v"][j]+x["k"][j]))
        # 상승장/하락장 막대가 기준월까지 이어지게: 직전 달에 끝나던 구간은 같은 방향일 때 한 달 연장
        ph=x.get("ph") or []
        if ph and ph[-1][2]==j-1 and x["p"][j-1] and x["p"][j]:
            if (ph[-1][0]=="U" and x["p"][j]>=x["p"][j-1]) or (ph[-1][0]=="D" and x["p"][j]<=x["p"][j-1]): ph[-1][2]=j
        done.add(k)
json.dump(seed,open(SP,"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
print(YM,"입력",len(done),"개 지역 / 표에서 건너뜀",skipped); print("표에 없는 지역:",[k for k in R if k not in done])
