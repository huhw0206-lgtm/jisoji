import os,urllib.request,urllib.parse,urllib.error
k=os.environ["DATA_GO_KR_KEY"]
print("키 길이",len(k),"%포함",("%" in k))
kk=k if "%" in k else urllib.parse.quote(k,safe="")
U={"상세(Dev)":"https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev",
"일반":"https://apis.data.go.kr/1613000/RTMSDataSvcAptTrade/getRTMSDataSvcAptTrade",
"전월세상세":"https://apis.data.go.kr/1613000/RTMSDataSvcAptRentDev/getRTMSDataSvcAptRentDev",
"전월세일반":"https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent",
"분양권":"https://apis.data.go.kr/1613000/RTMSDataSvcSilvTrade/getRTMSDataSvcSilvTrade",
"단지목록":"https://apis.data.go.kr/1613000/AptListService3/getSigunguAptList3"}
for n,u in U.items():
    for lawd,ym in (("11680","202610"),("48330","202609"),("11680","202411")):
        q=f"{u}?serviceKey={kk}&LAWD_CD={lawd}&DEAL_YMD={ym}&numOfRows=3&pageNo=1&sigunguCode={lawd}"
        try:
            with urllib.request.urlopen(q,timeout=30) as r: b=r.read().decode("utf-8","replace"); print(n,lawd,r.status,b[:260].replace("\n"," "))
        except urllib.error.HTTPError as e: print(n,lawd,"HTTP",e.code,e.read().decode("utf-8","replace")[:260].replace("\n"," "))
        except Exception as e: print(n,lawd,"ERR",e)
