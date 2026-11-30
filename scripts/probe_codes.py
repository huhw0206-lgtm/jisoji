import os,urllib.request,urllib.parse
k=os.environ["DATA_GO_KR_KEY"]; kk=k if "%" in k else urllib.parse.quote(k,safe="")
for name,u in (("매매상세","https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev"),("분양권","https://apis.data.go.kr/1613000/RTMSDataSvcSilvTrade/getRTMSDataSvcSilvTrade")):
  for cd in ("12330","29200","12210","29110","12110","46110"):
    q=f"{u}?serviceKey={kk}&LAWD_CD={cd}&DEAL_YMD=202610&numOfRows=2&pageNo=1"
    try:
        with urllib.request.urlopen(q,timeout=60) as r: b=r.read().decode("utf-8","replace")
        import re; print(name,cd,re.findall(r"<resultCode>(.*?)</resultCode>|<totalCount>(.*?)</totalCount>",b)[:3],re.findall(r"<sggCd>(.*?)</sggCd>|<umdNm>(.*?)</umdNm>",b)[:2])
    except Exception as e: print(name,cd,"ERR",e)
