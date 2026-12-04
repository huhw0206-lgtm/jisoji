"""경기분석 탭용 월별 지표 수집 → data/biz.json
 - 내수경기: 통계청(KOSIS) 경기종합지수 '동행지수 순환변동치'   (환경변수 KOSIS_API_KEY)
 - 기준금리: 한국은행(ECOS) 기준금리                          (환경변수 ECOS_API_KEY)
 - 유동성  : 한국은행(ECOS) Lf(광의유동성) 전년동월대비 증가율    (환경변수 ECOS_API_KEY)
실패해도 기존 data/biz.json 을 그대로 두고 정상 종료합니다(사이트 빌드가 멈추지 않게). 진단 내용은 data/biz_log.txt."""
import time, os,sys,json,re,urllib.request,urllib.parse,datetime
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,"data","biz.json"); LOG=os.path.join(ROOT,"data","biz_log.txt")
log=[]
def say(*a): s=" ".join(str(x) for x in a); log.append(s); print(s)
def get(url,timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))
def ym_now(): k=datetime.datetime.utcnow()+datetime.timedelta(hours=9); return f"{k.year}{k.month:02d}"
def nospace(s): return re.sub(r"\s+","",str(s))
def to_f(v):
    try: return float(str(v).replace(",",""))
    except: return None

# ---------- KOSIS: 동행지수 순환변동치 ----------
def kosis(key):
    base="https://kosis.kr/openapi/"
    cands=[]
    for t in ("DT_1C8015","DT_1C8014","DT_1C8016"): cands.append(t)
    try:   # 표 이름으로도 찾아 봄
        q=urllib.parse.urlencode(dict(method="getList",apiKey=key,vwCd="MT_ZTITLE",searchNm="경기종합지수",orgId="101",format="json",jsonVD="Y",sortOrd="RANK",startCount=1,resultCount=30))
        for r in get(base+"statisticsSearch.do?"+q):
            if "경기종합지수" in r.get("TBL_NM","") and r.get("TBL_ID") not in cands: cands.append(r["TBL_ID"]); say("KOSIS 검색 표:",r.get("TBL_ID"),r.get("TBL_NM"))
    except Exception as e: say("KOSIS 표 검색 실패:",e)
    end=ym_now()
    for tbl in cands:
        got={}; ok=False
        for y0 in range(2000,int(end[:4])+1,2):   # 응답이 크면 중간에 끊기므로 2년씩 나눠 받음
            s=f"{y0}01"; e=f"{min(y0+1,int(end[:4]))}12"
            q=urllib.parse.urlencode(dict(method="getList",apiKey=key,itmId="ALL",objL1="ALL",format="json",jsonVD="Y",prdSe="M",startPrdDe=s,endPrdDe=e,orgId="101",tblId=tbl))
            rows=[]
            for _try in range(4):   # 끊김(IncompleteRead) 등은 잠시 후 재시도
                try: rows=get(base+"Param/statisticsParameterData.do?"+q); break
                except Exception as ex:
                    say("KOSIS",tbl,s,f"호출 실패({_try+1}/4):",ex); time.sleep(3*(_try+1))
            if isinstance(rows,dict): say("KOSIS",tbl,s,"응답:",str(rows)[:200]); rows=[]
            for r in rows:
                nm=nospace(" ".join(str(r.get(k,"")) for k in r if k.endswith("_NM")))
                if "동행" in nm and "순환변동치" in nm:
                    v=to_f(r.get("DT")); 
                    if v is not None: got[r["PRD_DE"]]=v; ok=True
        if ok: say("KOSIS 사용 표:",tbl,"개월수",len(got)); return got
    say("KOSIS: 동행지수 순환변동치를 찾지 못했습니다"); return {}

# ---------- ECOS ----------
def ecos_rows(key,stat,cycle,s,e,item=""):
    url=f"https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/100000/{stat}/{cycle}/{s}/{e}/{item}"
    d=get(url)
    if "StatisticSearch" not in d: say("ECOS",stat,item,"응답:",str(d)[:200]); return []
    return d["StatisticSearch"].get("row",[])
def ecos_rate(key):
    rows=ecos_rows(key,"722Y001","M","200001",ym_now(),"0101000")
    r={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rows if to_f(x["DATA_VALUE"]) is not None}
    say("기준금리 개월수",len(r)); return r

# 한국은행 보도자료 '통화 및 유동성 지표 증감률'(평잔 기준 Lf: 2026.7 7.5 / 8 7.2 / 9 6.8)에 맞는 시리즈를 찾음
LF_REF={"202609":6.8,"202608":7.2,"202607":7.5}
def lf_by_ref(key,tl):
    tabs=[t for t in tl if re.fullmatch(r"\d{3}Y\d{3}",t.get("STAT_CODE") or "") and re.search(r"유동성|통화|평잔|M2|Lf",t.get("STAT_NAME") or "")]
    say("Lf 기준값 탐색: 표",len(tabs),"개")
    best=None
    for t in tabs:
        code=t["STAT_CODE"]
        try: items=get(f"https://ecos.bok.or.kr/api/StatisticItemList/{key}/json/kr/1/1000/{code}")["StatisticItemList"]["row"]
        except Exception: continue
        for i in items:
            nm=i.get("ITEM_NAME") or ""
            if not re.search(r"Lf|금융기관\s*유동성",nm) or (i.get("CYCLE") or "M")!="M": continue
            try: rr=ecos_rows(key,code,"M","199901",ym_now(),i["ITEM_CODE"])
            except Exception: continue
            lv={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rr if to_f(x["DATA_VALUE"]) is not None}
            if not lv: continue
            yoy={}
            for m,v in lv.items():
                p=f"{int(m[:4])-1}{m[4:]}"
                if p in lv and lv[p]: yoy[m]=round((v/lv[p]-1)*100,2)
            for kind,ser in (("수준값→전년동월",yoy),("항목값 그대로",lv)):
                hit=sum(1 for m,v in LF_REF.items() if m in ser and abs(ser[m]-v)<=0.06)
                last=[(m,ser[m]) for m in sorted(ser)[-3:]]
                say("  후보",code,(t.get("STAT_NAME") or "")[-14:],nm[:24],kind,"일치",hit,last)
                if hit==len(LF_REF): 
                    say("Lf 기준값과 일치하는 시리즈:",code,t.get("STAT_NAME"),nm,kind); return dict(ser)
                if best is None or hit>best[0]: best=(hit,code,nm,kind)
    say("Lf 기준값과 일치하는 시리즈 없음. 최선:",best); return {}
def ecos_lf(key):
    # 통계표 목록에서 '유동성' 표를 찾고, 그 안에서 Lf 항목을 찾음
    try: tl=get(f"https://ecos.bok.or.kr/api/StatisticTableList/{key}/json/kr/1/10000/")["StatisticTableList"]["row"]
    except Exception as e: say("ECOS 표목록 실패:",e); return {}
    r0=lf_by_ref(key,tl)
    if r0: return r0
    tabs=[t for t in tl if "유동성" in (t.get("STAT_NAME") or "") and re.fullmatch(r"\d{3}Y\d{3}",t.get("STAT_CODE") or "")]
    # 원계열 표를 먼저, 신지표(172Y)를 구지표(112Y)보다 먼저
    tabs.sort(key=lambda t:("계절조정" in t["STAT_NAME"], not t["STAT_CODE"].startswith("172"), t["STAT_CODE"]))
    for t in tabs: say("ECOS 유동성 표:",t.get("STAT_CODE"),t.get("STAT_NAME"))
    # 진단: 표(원계열·계절조정, 신·구지표)별 Lf 전년동월 증가율 최근값을 로그에 남겨 기준 수치와 비교
    for t in tabs:
        try:
            its=get(f"https://ecos.bok.or.kr/api/StatisticItemList/{key}/json/kr/1/1000/{t['STAT_CODE']}")["StatisticItemList"]["row"]
            cand=sorted([i for i in its if re.match(r"\s*Lf",(i.get("ITEM_NAME") or ""))],key=lambda i:len(i.get("ITEM_NAME") or ""))
            if not cand: continue
            rr=ecos_rows(key,t["STAT_CODE"],"M","200001",ym_now(),cand[0]["ITEM_CODE"])
            lv={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rr if to_f(x["DATA_VALUE"]) is not None}
            ys=[(m,round((v/lv[f"{int(m[:4])-1}{m[4:]}"]-1)*100,2)) for m,v in sorted(lv.items()) if f"{int(m[:4])-1}{m[4:]}" in lv][-6:]
            say("  진단",t["STAT_CODE"],t["STAT_NAME"][-12:],ys)
        except Exception as e: say("  진단 실패",t.get("STAT_CODE"),e)
    for t in tabs:
        code=t["STAT_CODE"]
        try: items=get(f"https://ecos.bok.or.kr/api/StatisticItemList/{key}/json/kr/1/1000/{code}")["StatisticItemList"]["row"]
        except Exception as e: say("항목목록 실패",code,e); continue
        lf=[i for i in items if re.match(r"\s*Lf",(i.get("ITEM_NAME") or "")) and ((i.get("CYCLE") or "M")=="M")]
        lf.sort(key=lambda i:len(i.get("ITEM_NAME") or ""))          # 가장 큰 합계 항목(이름이 짧은 것)을 우선
        for i in lf: say("  Lf 후보:",code,i.get("ITEM_CODE"),i.get("ITEM_NAME"),i.get("CYCLE"))
        if not lf: say("  (이 표에는 Lf 항목 없음) 항목 예:",[i.get("ITEM_NAME") for i in items[:6]])
        # 증가율 항목이 있으면 우선, 없으면 수준값에서 직접 계산
        def pick(pred):
            for i in lf:
                if pred(i.get("ITEM_NAME") or ""): return i
        inc=pick(lambda n:"증감률" in n or "증가율" in n)
        if inc:
            rows=ecos_rows(key,code,"M","200001",ym_now(),inc["ITEM_CODE"])
            r={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rows if to_f(x["DATA_VALUE"]) is not None}
            if r: say("Lf 증가율 항목 사용:",inc["ITEM_NAME"],len(r)); return r
        lev=pick(lambda n:"계절" not in n) or (lf[0] if lf else None)
        if lev:
            rows=ecos_rows(key,code,"M","199901",ym_now(),lev["ITEM_CODE"])
            lv={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rows if to_f(x["DATA_VALUE"]) is not None}
            r={}
            for m,v in lv.items():
                p=f"{int(m[:4])-1}{m[4:]}"
                if p in lv and lv[p]: r[m]=round((v/lv[p]-1)*100,2)
            if r: say("Lf 수준값에서 전년동월 증가율 계산:",lev["ITEM_NAME"],len(r)); return r
    say("Lf 시리즈를 찾지 못했습니다"); return {}


# ---------- 자영업·소비 지표 (추가분) ----------
# 정확한 통계표·항목 코드를 모르는 것들은 '검색 → 이름 조건에 맞는 항목 선택' 방식으로 찾고, 후보를 로그(data/biz_log.txt)에 남김.
def kosis_find(key,label,searches,tbl_re,need,deny=(),orgs=("101",)):
    """KOSIS 통계표를 검색어로 찾아, 항목·분류 이름에 need(전부 포함)·deny(하나도 포함 안 함)를 만족하는 월별 시계열을 반환"""
    base="https://kosis.kr/openapi/"; end=ym_now(); seen=[]
    for sn in searches:
        for org in orgs:
            try:
                q=urllib.parse.urlencode(dict(method="getList",apiKey=key,vwCd="MT_ZTITLE",searchNm=sn,orgId=org,format="json",jsonVD="Y",sortOrd="RANK",startCount=1,resultCount=30))
                for r in get(base+"statisticsSearch.do?"+q):
                    if re.search(tbl_re,r.get("TBL_NM","")) and (r.get("ORG_ID"),r.get("TBL_ID")) not in seen: seen.append((r.get("ORG_ID") or org,r.get("TBL_ID")))
            except Exception as e: say(label,"검색 실패",sn,e)
    say(label,"후보 표:",seen[:8])
    for org,tbl in seen[:6]:
        got={}; names=set()
        for y0 in range(2015,int(end[:4])+1,3):
            s_=f"{y0}01"; e_=f"{min(y0+2,int(end[:4]))}12"
            q=urllib.parse.urlencode(dict(method="getList",apiKey=key,itmId="ALL",objL1="ALL",objL2="ALL",format="json",jsonVD="Y",prdSe="M",startPrdDe=s_,endPrdDe=e_,orgId=org,tblId=tbl))
            rows=[]
            for _t in range(3):
                try: rows=get(base+"Param/statisticsParameterData.do?"+q); break
                except Exception as ex: say(label,tbl,s_,f"호출 실패({_t+1}/3):",str(ex)[:100]); time.sleep(3*(_t+1))
            if isinstance(rows,dict):
                # 분류가 2단계가 아닌 표는 objL2 때문에 실패할 수 있어 objL1만으로 재시도
                q2=q.replace("&objL2=ALL","")
                try: rows=get(base+"Param/statisticsParameterData.do?"+q2)
                except Exception: rows=[]
                if isinstance(rows,dict): say(label,tbl,s_,"응답:",str(rows)[:120]); rows=[]
            for r in rows:
                nm=nospace(" ".join(str(r.get(k,"")) for k in r if k.endswith("_NM") and k not in ("TBL_NM","ORG_NM","UNIT_NM")))
                if len(names)<400: names.add(nm)
                if all(n in nm for n in need) and not any(d in nm for d in deny):
                    v=to_f(r.get("DT"))
                    if v is not None: got[r["PRD_DE"]]=v
        if got: say(label,"사용 표:",org,tbl,"개월수",len(got)); return got
        say(label,tbl,"조건에 맞는 항목 없음. 이름 예:",sorted(names)[:12])
    say(label,": 찾지 못했습니다"); return {}

def ecos_find(key,label,tbl_re,item_need,item_deny=(),cycle="M"):
    """ECOS 통계표 목록에서 이름이 tbl_re 인 표를 찾아, 항목 이름이 조건에 맞는 월별 시계열 반환"""
    try: tl=get(f"https://ecos.bok.or.kr/api/StatisticTableList/{key}/json/kr/1/10000/")["StatisticTableList"]["row"]
    except Exception as e: say(label,"표목록 실패:",e); return {}
    tabs=[t for t in tl if re.search(tbl_re,t.get("STAT_NAME") or "") and re.fullmatch(r"\d{3}Y\d{3}",t.get("STAT_CODE") or "")]
    say(label,"후보 표:",[(t["STAT_CODE"],t["STAT_NAME"][:30]) for t in tabs[:8]])
    for t in tabs[:8]:
        code=t["STAT_CODE"]
        try: items=get(f"https://ecos.bok.or.kr/api/StatisticItemList/{key}/json/kr/1/1000/{code}")["StatisticItemList"]["row"]
        except Exception: continue
        c=[i for i in items if all(n in nospace(i.get("ITEM_NAME") or "") for n in item_need) and not any(d in nospace(i.get("ITEM_NAME") or "") for d in item_deny) and (i.get("CYCLE") or cycle)==cycle]
        say(label,code,"항목 후보:",[i.get("ITEM_NAME") for i in c[:6]],"전체 항목 예:",[i.get("ITEM_NAME") for i in items[:5]])
        for i in c[:3]:
            rows=ecos_rows(key,code,cycle,"201001",ym_now(),i["ITEM_CODE"])
            r={x["TIME"]:to_f(x["DATA_VALUE"]) for x in rows if to_f(x["DATA_VALUE"]) is not None}
            if r: say(label,"사용:",code,i.get("ITEM_NAME"),len(r)); return r
    say(label,": 찾지 못했습니다"); return {}

def ecos_csi(key):      # 소비자동향조사 소비자심리지수(CCSI): 511Y002 / FME(심리지수) / 99988(전체)
    try:
        r={x["TIME"]:to_f(x["DATA_VALUE"]) for x in ecos_rows(key,"511Y002","M","200301",ym_now(),"FME/99988") if to_f(x["DATA_VALUE"]) is not None}
        if r: say("소비자심리지수 511Y002 개월수",len(r)); return r
    except Exception as e: say("소비자심리지수 직접조회 실패:",e)
    return ecos_find(key,"소비자심리지수","소비자동향",("소비자심리지수",))
def kosis_food(key): return kosis_find(key,"음식점업 생산지수",["서비스업동향지수","서비스업생산지수","서비스업동향"],r"서비스업|음식",("음식점",),("전년",))
def kosis_retail(key): return kosis_find(key,"소매판매액지수",["소매판매액지수","산업활동동향 소매판매","소매업태별"],r"소매판매|소매업",("소매판매",),("전년",))
def kosis_selfemp(key): return kosis_find(key,"자영업자(고용원 없음)",["종사상지위별 취업자","경제활동인구조사 종사상지위"],r"종사상지위",("고용원이없는",),("무급",))
def ecos_delinq(key): return ecos_find(key,"자영업(개인사업자) 연체율","연체",("개인사업자",))

def main():
    old={}
    if os.path.exists(OUT):
        try: old=json.load(open(OUT,encoding="utf-8"))
        except Exception: old={}
    new=dict(old); [new.setdefault(k_,{}) for k_ in ("coin","rate","lf","csi","food","retail","selfemp","delinq")]
    kk,ek=os.environ.get("KOSIS_API_KEY","").strip(),os.environ.get("ECOS_API_KEY","").strip()
    for name,fn,key in (("coin",kosis,kk),("rate",ecos_rate,ek),("lf",ecos_lf,ek),("csi",ecos_csi,ek),("food",kosis_food,kk),("retail",kosis_retail,kk),("selfemp",kosis_selfemp,kk),("delinq",ecos_delinq,ek)):
        if not key: say(name,": API 키가 없어 건너뜁니다"); continue
        try: r=fn(key)
        except Exception as e: say(name,"수집 실패:",e); r={}
        if r: new[name]=dict(sorted({**new.get(name,{}),**r}.items()))   # 일부 구간 호출 실패해도 기존 값은 보존
    new["updated"]=(datetime.datetime.utcnow()+datetime.timedelta(hours=9)).strftime("%Y-%m-%d")
    os.makedirs(os.path.dirname(OUT),exist_ok=True)
    json.dump(new,open(OUT,"w",encoding="utf-8"),ensure_ascii=False,separators=(",",":"))
    open(LOG,"w",encoding="utf-8").write("\n".join(log)+"\n")
    say("저장:",{k:len(v) for k,v in new.items() if isinstance(v,dict)})
if __name__=="__main__":
    try: main()
    except Exception as e: print("경기지표 수집 오류(무시하고 계속):",e)
