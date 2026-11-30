import os,re,urllib.request,urllib.parse,time
k=os.environ["DATA_GO_KR_KEY"]; kk=k if "%" in k else urllib.parse.quote(k,safe="")
u="https://apis.data.go.kr/1613000/RTMSDataSvcSilvTrade/getRTMSDataSvcSilvTrade"
tot=0
for y in (2024,2025,2026):
  for m in range(1,13):
    ym=f"{y}{m:02d}"
    if ym<"202411" or ym>"202611": continue
    q=f"{u}?serviceKey={kk}&LAWD_CD=41135&DEAL_YMD={ym}&numOfRows=100&pageNo=1"
    for t in range(3):
        try:
            with urllib.request.urlopen(q,timeout=60) as r: b=r.read().decode("utf-8","replace"); break
        except Exception as e: b=""; time.sleep(3)
    n=re.findall(r"<totalCount>(\d+)</totalCount>",b); c=re.findall(r"<resultCode>(.*?)</resultCode>",b)
    names=set(re.findall(r"<aptNm>(.*?)</aptNm>",b))
    print("분당 분양권",ym,c,n,list(names)[:3]); tot+=int(n[0]) if n else 0
print("합계",tot)
