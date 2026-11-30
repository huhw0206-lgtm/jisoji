import os,re,json,urllib.request,urllib.parse,collections,xml.etree.ElementTree as ET
k=os.environ["DATA_GO_KR_KEY"]; kk=k if "%" in k else urllib.parse.quote(k,safe="")
def call(u,pg,n=1000):
    q=f"{u}?serviceKey={kk}&pageNo={pg}&numOfRows={n}&_type=json"
    import time
    for t in range(5):
        try:
            with urllib.request.urlopen(q,timeout=90) as r: b=r.read().decode("utf-8","replace"); break
        except Exception as e: print("재시도",pg,e); time.sleep(5)
    else: return None,[]
    try: j=json.loads(b); body=j["response"]["body"]; it=body.get("items",{}); it=it.get("item",it) if isinstance(it,dict) else it; return body.get("totalCount"),it if isinstance(it,list) else [it]
    except Exception: print("파싱실패",b[:300]); return None,[]
for u in ("https://apis.data.go.kr/1613000/AptListService4/getTotalAptList4","https://apis.data.go.kr/1613000/AptListService3/getTotalAptList3"):
    tot,it=call(u,1); print(u.split("/")[-1],"total",tot,"첫행",it[:1])
    if not it: continue
    C=collections.Counter(); S={}
    pg=1
    while True:
        tot,it=call(u,pg)
        if not it: break
        for x in it:
            b=str(x.get("bjdCode") or "")
            key=(b[:5],x.get("as1"),x.get("as2")); C[key]+=1
        pg+=1
        if pg>60: break
    for (c,a1,a2),n in sorted(C.items()):
        if re.search(r"광주|전남|전라남|통합",str(a1)+str(a2)) and not str(a1).startswith("경기"): print(c,a1,a2,n)
    break
