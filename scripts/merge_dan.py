import re,sys,json,os
# 지역분석 표 지역유형·인구감소지역 열 포함 (2026-11-25 재배포, 게시 전 대기 추가)
from datetime import datetime,timedelta
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J=lambda *p:os.path.join(ROOT,*p)
SITE=open(J("templates","tpl15.html"),encoding="utf-8").read()
DAN=open(J("templates","tpl_dan3.html"),encoding="utf-8").read()
# ---- 기준일·분석기간 문구를 오늘 날짜에 맞게 바꿈 (build_region.py 의 창 계산과 같은 규칙)
_k=datetime.utcnow()+timedelta(hours=9)
CUR=os.environ.get("ASOF_YM") or f"{_k.year}{_k.month:02d}"
def _mm(c,k):
    n=int(c[:4])*12+int(c[4:])-1+k; return f"{n//12}{n%12+1:02d}"
def _lab(a,b):
    a,b=_mm(CUR,a),_mm(CUR,b)
    return f"{a[:4]}-{a[4:]}~{b[4:]}" if a[:4]==b[:4] else f"{a[:4]}-{a[4:]}~{b[:4]}-{b[4:]}"
def _one(k):
    z=_mm(CUR,k); return f"{z[:4]}-{z[4:]}"
for old,new in (("@@V@@",_lab(-6,0)),("@@N@@",_one(-1)),("@@O@@",_one(-6)),("2026-08~10",_lab(-3,-1)),("2026-03~05",_lab(-8,-6))):
    DAN=DAN.replace(old,new)
assert 'const ASOF="2026-11-14";' in DAN
DAN=DAN.replace('const ASOF="2026-11-14";','const ASOF="%s";'%_k.strftime("%Y-%m-%d"))
NAMES="btnrow pinfo bar fld row chk file tab rg badge spacer panel bk gr meta count msg err tbl nm chip g1 g2 g3 g4 g5 sum up dn notes rules empty lab on rwrap rbtn rpop rcol rli".split()
def cls_attr(m):
    out=[]
    for t in m.group(1).split():
        base=re.sub(r"\$\{[^}]*\}","",t)
        if t in NAMES or t.startswith("g${"): out.append("dn-"+t)
        else:
            out.append(t)
    return 'class="'+" ".join(out)+'"'
# ---- split dan template
style=re.search(r"<style>(.*?)</style>",DAN,re.S).group(1)
body=DAN.split("</style>",1)[1]
html=re.search(r'<div class="wrap">\n(.*?)\n</div>\n\n<script>',body,re.S).group(1)
js=re.search(r"<script>\n(.*)</script>\s*$",body,re.S).group(1)
assert "__DATA__" in js
# ---- CSS
lines=style.split("\n")
start=[i for i,l in enumerate(lines) if l.startswith("h2{")][0]
keep=[l for l in lines[start:] if l.strip() and not l.startswith(".sub{") and not l.startswith("@media (max-width:640px)")]
sel_re=re.compile(r"\.("+"|".join(NAMES)+r")(?![\w-])")
out=[]
for l in keep:
    m=re.match(r"^(.*?)\{(.*)\}$",l)
    assert m,l
    sels=[ "#viewDan "+sel_re.sub(r".dn-\1",s.strip()) for s in m.group(1).split(",")]
    out.append(",".join(sels)+"{"+m.group(2)+"}")
css="\n".join(out)
css="/* ===== 단소지수 탭 ===== */\n#viewDan{--panel:var(--card);--ink:var(--fg);--muted:var(--mute);--soft:var(--accent-soft);--accent-ink:var(--on-accent);--good:var(--buy);--bad:var(--up);--warn:var(--sell);--warnbg:var(--accent-soft);--font:var(--f-body)}\n"+\
":root{--g1:#eceff4;--g2:#d3e1f5;--g3:#a9c6ee;--g4:#6c9fe0;--g5:#1f5fbf;--g1i:#5d6676;--g2i:#1b3a66;--g3i:#12315c;--g4i:#0b2447;--g5i:#ffffff}\n"+\
"@media (prefers-color-scheme:dark){:root:not([data-theme=\"light\"]){--g1:#252c3a;--g2:#2a3b5c;--g3:#34528a;--g4:#4a78c4;--g5:#78a8f2;--g1i:#9aa4b5;--g2i:#cfe0fa;--g3i:#e6efff;--g4i:#ffffff;--g5i:#0b1426}}\n"+\
":root[data-theme=\"dark\"]{--g1:#252c3a;--g2:#2a3b5c;--g3:#34528a;--g4:#4a78c4;--g5:#78a8f2;--g1i:#9aa4b5;--g2i:#cfe0fa;--g3i:#e6efff;--g4i:#ffffff;--g5i:#0b1426}\n"+\
"#viewDan{font-family:var(--f-body);font-size:14px;line-height:1.5}\n#viewDan [hidden]{display:none!important}\n"+css+"\n"
# ---- HTML
html=re.sub(r'(\sid=")([^"]*)"',lambda m:m.group(1)+"dn_"+m.group(2)+'"',html)
html=re.sub(r'aria-controls="([^"]*)"',lambda m:'aria-controls="dn_'+m.group(1)+'"',html)
html=re.sub(r'class="([^"]*)"',cls_attr,html)
view='  <div class="view" id="viewDan" hidden>\n'+html+'\n  </div>\n'
# ---- JS
js=js.replace("const $=id=>document.getElementById(id);",'const V=document.getElementById("viewDan");\nconst $=id=>document.getElementById("dn_"+id);')
js=js.replace("document.querySelectorAll(","V.querySelectorAll(").replace('document.addEventListener(','V.addEventListener(')
js=js.replace('V.querySelectorAll(".rg")','V.querySelectorAll(".dn-rg")').replace('".panel input[type=checkbox]"','".dn-panel input[type=checkbox]"').replace('".panel input[type=number]"','".dn-panel input[type=number]"')
js=js.replace('"#t th"','"#dn_t th"').replace('classList.toggle("on"','classList.toggle("dn-on"')
js=js.replace('className="msg err"','className="dn-msg dn-err"').replace('className="msg"','className="dn-msg"')
js=re.sub(r'(\sid=")([^"]*)"',lambda m:m.group(1)+"dn_"+m.group(2)+'"',js)
js=re.sub(r'class="([^"]*)"',cls_attr,js)
js=js.replace("const BASE=__DATA__;","const BASE=__DANDATA__;")
js="<script>\n(function(){\n"+js.rstrip()+"\n})();\n</script>\n"
# ---- site patches
def rep(s,a,b,n=1):
    assert s.count(a)==n,(s.count(a),a[:70]); return s.replace(a,b)
S=SITE
S=rep(S,"</style>",css+"</style>")
S=rep(S,'<a href="#compare" id="tabCmp">지역비교</a></nav>','<a href="#compare" id="tabCmp">지역비교</a><a href="#dan" id="tabDan">단소지수</a></nav>')
S=rep(S,"</main>",view+"</main>")
S=rep(S,'const flow=location.hash==="#flow",cmp=location.hash==="#compare";','const flow=location.hash==="#flow",cmp=location.hash==="#compare",dan=location.hash==="#dan";')
S=rep(S,'Q("#viewFlow").hidden=!flow;Q("#viewAna").hidden=flow||cmp;Q("#viewCmp").hidden=!cmp;','Q("#viewFlow").hidden=!flow;Q("#viewAna").hidden=flow||cmp||dan;Q("#viewCmp").hidden=!cmp;Q("#viewDan").hidden=!dan;')
S=rep(S,'Q("#tabAna").setAttribute("aria-current",flow||cmp?"false":"page");','Q("#tabAna").setAttribute("aria-current",flow||cmp||dan?"false":"page");Q("#tabDan").setAttribute("aria-current",dan?"page":"false");')
# ---- 경기분석 탭
BIZ=open(J("templates","biz_view.html"),encoding="utf-8").read()
_bs=re.search(r"<style>(.*?)</style>",BIZ,re.S).group(1)
_bh=BIZ.split("</style>",1)[1]
_bv,_bj=_bh.split("<script>",1)
_bj=_bj.rsplit("</script>",1)[0]
S=rep(S,"</style>","/* ===== 경기분석 탭 ===== */\n"+_bs+"</style>")
S=rep(S,'<a href="#dan" id="tabDan">단소지수</a></nav>','<a href="#dan" id="tabDan">단소지수</a><a href="#biz" id="tabBiz">경기분석</a></nav>')
S=rep(S,"</main>",_bv.strip()+"\n</main>")
S=rep(S,'dan=location.hash==="#dan";','dan=location.hash==="#dan",biz=location.hash==="#biz";')
S=rep(S,'Q("#viewAna").hidden=flow||cmp||dan;','Q("#viewAna").hidden=flow||cmp||dan||biz;')
S=rep(S,'Q("#viewDan").hidden=!dan;','Q("#viewDan").hidden=!dan;Q("#viewBiz").hidden=!biz;')
S=rep(S,'flow||cmp||dan?"false":"page");','flow||cmp||dan||biz?"false":"page");Q("#tabBiz").setAttribute("aria-current",biz?"page":"false");')
_bp=J("data","biz.json")
_bd=open(_bp,encoding="utf-8").read().strip() if os.path.exists(_bp) else "{}"
_pp=J("data","policies.json")
_pd=open(_pp,encoding="utf-8").read().strip() if os.path.exists(_pp) else '{"items":[]}'
S=S.rstrip()+"\n<script>\n"+_bj.replace("__BIZDATA__",_bd).replace("__POLDATA__",_pd)+"\n</script>\n"
# ---- 오늘의 뉴스 탭
NWS=open(J("templates","news_view.html"),encoding="utf-8").read()
_ns=re.search(r"<style>(.*?)</style>",NWS,re.S).group(1)
_nh=NWS.split("</style>",1)[1]; _nv,_nj=_nh.split("<script>",1); _nj=_nj.rsplit("</script>",1)[0]
_np=J("data","news.json"); _nd=open(_np,encoding="utf-8").read().strip() if os.path.exists(_np) else '{"days":[]}'
S=rep(S,"</style>","/* ===== 뉴스 탭 ===== */\n"+_ns+"</style>")
S=rep(S,'<a href="#biz" id="tabBiz">경기분석</a></nav>','<a href="#biz" id="tabBiz">경기분석</a><a href="#news" id="tabNews">뉴스</a></nav>')
S=rep(S,"</main>",_nv.strip()+"\n</main>")
S=rep(S,'biz=location.hash==="#biz";','biz=location.hash==="#biz",news=location.hash==="#news";')
S=rep(S,'Q("#viewAna").hidden=flow||cmp||dan||biz;','Q("#viewAna").hidden=flow||cmp||dan||biz||news;')
S=rep(S,'Q("#viewBiz").hidden=!biz;','Q("#viewBiz").hidden=!biz;Q("#viewNews").hidden=!news;')
S=rep(S,'flow||cmp||dan||biz?"false":"page");','flow||cmp||dan||biz||news?"false":"page");Q("#tabNews").setAttribute("aria-current",news?"page":"false");')
S=S.rstrip()+"\n<script>\n"+_nj.replace("__NEWSDATA__",_nd)+"\n</script>\n"
# ---- 모니터링 단지 탭 (내용은 단소지수 스크립트가 채움)
S=rep(S,'<a href="#news" id="tabNews">뉴스</a></nav>','<a href="#news" id="tabNews">뉴스</a><a href="#watch" id="tabWatch">단지비교</a></nav>')
S=rep(S,"</main>",'<section id="viewWatch" hidden><div style="display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px;margin-bottom:10px"><h1 style="font-size:20px;margin:0">단지비교 <span id="watchCnt" style="font-size:14px;color:var(--mute);font-weight:400"></span></h1><button type="button" id="watchClr" style="margin-left:auto">모두 비우기</button></div><div data-cloud="1" style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:0 0 10px"></div><div id="watchChart"></div><div id="watchBody"></div><p style="color:var(--mute);font-size:12px;margin:10px 0 0">· 단소지수 탭에서 단지 왼쪽 ☆를 누르면 담기고, 여기서 ★를 누르면 빠집니다. 로그인하지 않으면 이 브라우저에만 저장되고, 구글로 로그인하면 폰·PC가 같아집니다. 수치는 매번 최신 데이터로 다시 불러옵니다.</p></section>\n</main>')
S=rep(S,'news=location.hash==="#news";','news=location.hash==="#news",watch=location.hash==="#watch";')
S=rep(S,'Q("#viewAna").hidden=flow||cmp||dan||biz||news;','Q("#viewAna").hidden=flow||cmp||dan||biz||news||watch;')
S=rep(S,'Q("#viewNews").hidden=!news;','Q("#viewNews").hidden=!news;Q("#viewWatch").hidden=!watch;if(watch&&window.__watchShow)window.__watchShow();')
S=rep(S,'flow||cmp||dan||biz||news?"false":"page");','flow||cmp||dan||biz||news||watch?"false":"page");Q("#tabWatch").setAttribute("aria-current",watch?"page":"false");')
# ---- 설정 탭 (테마 색상·동기화 로그인)
SET=open(J("templates","settings_view.html"),encoding="utf-8").read()
_ss=re.search(r"<style>(.*?)</style>",SET,re.S).group(1)
_sh=SET.split("</style>",1)[1]; _sv,_sj=_sh.split("<script>",1); _sj=_sj.rsplit("</script>",1)[0]
S=rep(S,"</style>","/* ===== 설정 탭 ===== */\n"+_ss+"</style>")
S=rep(S,'<a href="#watch" id="tabWatch">단지비교</a></nav>','<a href="#watch" id="tabWatch">단지비교</a><a href="#settings" id="tabSet">설정</a></nav>')
S=rep(S,"</main>",_sv.strip()+"\n</main>")
S=rep(S,'watch=location.hash==="#watch";','watch=location.hash==="#watch",setv=location.hash==="#settings";')
S=rep(S,'Q("#viewAna").hidden=flow||cmp||dan||biz||news||watch;','Q("#viewAna").hidden=flow||cmp||dan||biz||news||watch||setv;')
S=rep(S,'Q("#viewWatch").hidden=!watch;','Q("#viewWatch").hidden=!watch;Q("#viewSet").hidden=!setv;')
S=rep(S,'flow||cmp||dan||biz||news||watch?"false":"page");','flow||cmp||dan||biz||news||watch||setv?"false":"page");Q("#tabSet").setAttribute("aria-current",setv?"page":"false");')
# ---- 투자 후보 탭 (맨 앞, 첫 화면)
PK=open(J("templates","pick_view.html"),encoding="utf-8").read()
_ps=re.search(r"<style>(.*?)</style>",PK,re.S).group(1)
_ph=PK.split("</style>",1)[1]; _pv,_pj=_ph.split("<script>",1); _pj=_pj.rsplit("</script>",1)[0]
S=rep(S,"</style>","/* ===== 투자 후보 탭 ===== */\n"+_ps+"</style>")
S=rep(S,'<nav class="mtabs" aria-label="화면 선택"><a href="#analysis" id="tabAna" aria-current="page">','<nav class="mtabs" aria-label="화면 선택"><a href="#asset" id="tabAsset">자산</a><a href="#pick" id="tabPick">물건검색</a><a href="#analysis" id="tabAna" aria-current="page">')
S=rep(S,"</main>",_pv.strip()+"\n</main>")
S=rep(S,'setv=location.hash==="#settings";','setv=location.hash==="#settings",pick=location.hash==="#pick",asset=location.hash===""||location.hash.indexOf("#asset")===0;')
S=rep(S,'Q("#viewAna").hidden=flow||cmp||dan||biz||news||watch||setv;','Q("#viewAna").hidden=flow||cmp||dan||biz||news||watch||setv||pick||asset;')
S=rep(S,'Q("#viewSet").hidden=!setv;','Q("#viewSet").hidden=!setv;Q("#viewPick").hidden=!pick;Q("#viewAsset").hidden=!asset;if(pick&&window.__pickShow)window.__pickShow();if(asset&&window.__assetShow)window.__assetShow();if(!pick&&!asset)setTimeout(()=>{try{dispatchEvent(new Event("resize"))}catch(e){}},0);')
S=rep(S,'flow||cmp||dan||biz||news||watch||setv?"false":"page");','flow||cmp||dan||biz||news||watch||setv||pick||asset?"false":"page");Q("#tabPick").setAttribute("aria-current",pick?"page":"false");Q("#tabAsset").setAttribute("aria-current",asset?"page":"false");')
# ---- 자산 탭 (맨 앞)
AS=open(J("templates","asset_view.html"),encoding="utf-8").read()
_as=re.search(r"<style>(.*?)</style>",AS,re.S).group(1)
_ah=AS.split("</style>",1)[1]; _av,_aj=_ah.split("<script>",1); _aj=_aj.rsplit("</script>",1)[0]
S=rep(S,"</style>","/* ===== 자산 탭 ===== */\n"+_as+"</style>")
S=rep(S,"</main>",_av.strip()+"\n</main>")
S=S.rstrip()+"\n<script>\n"+_aj.replace("__BIZDATA__",_bd)+"\n</script>\n"
S=S.rstrip()+"\n<script>\n"+_pj+"\n</script>\n"
S=S.replace('id="tabDan">단소지수</a>','id="tabDan">단소테이블</a>')
S=S.rstrip()+"\n<script>\n"+_sj+"\n</script>\n"
assert S.rstrip().endswith("</script>")
S=S.rstrip()+"\n"+js
os.makedirs(J("build"),exist_ok=True)
seed=open(J("data","seed.json"),encoding="utf-8").read().strip()
# 입주 예정 물량(data/ipju_plan.json)으로 엑셀에 비어 있는 2027~2029년 입주량을 채움 (엑셀에 값이 있으면 큰 쪽)
try:
    _pl=json.load(open(J("data","ipju_plan.json"),encoding="utf-8")); _sd=json.loads(seed)
    for _k,_v in _pl["r"].items():
        _x=_sd["r"].get(_k)
        for _yy in ("2027","2028","2029"):
            _i=int(_yy)-2006
            if _x and _x.get("yi") and len(_x["yi"])>_i and _yy in _v:
                _o=_x["yi"][_i]; _x["yi"][_i]=max(_o or 0,_v[_yy])
    seed=json.dumps(_sd,ensure_ascii=False,separators=(",",":"))
except Exception as _e:
    print("입주 예정 물량 반영 건너뜀:",_e)
dan=open(J("build","dan_all.json"),encoding="utf-8").read().strip()
assert S.count("__DATA__")==1 and S.count("__DANDATA__")==1
try:
    _ip=open(J("data","ipju_monthly.json"),encoding="utf-8").read().strip()
except Exception as _e:
    print("월별 입주 자료 없음:",_e); _ip='{"asof":"","r":{}}'
F=S.replace("__DATA__",seed).replace("__DANDATA__",dan).replace("__IPJUDATA__",_ip)
# ---- 단독 사이트(GitHub Pages)용 문서 뼈대: 아티팩트에서는 자동으로 붙던 doctype·문자셋·모바일 viewport·기본 리셋
SKEL=('<!doctype html>\n<html lang="ko"><head><meta charset="utf-8">'
      '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
      '<meta name="theme-color" content="#1f4fd8"><link rel="manifest" href="manifest.json">'
      '<link rel="apple-touch-icon" href="apple-touch-icon.png"><meta name="mobile-web-app-capable" content="yes">'
      '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-title" content="투자테이블">'
      '<script>if("serviceWorker"in navigator)addEventListener("load",function(){navigator.serviceWorker.register("sw.js").catch(function(){})})</script>'
      '<style>:root{color-scheme:light}body{margin:0}[hidden]{display:none!important}img{max-width:100%}</style>\n')
if not F.lstrip().lower().startswith("<!doctype"): F=SKEL+F+"\n</html>\n"
os.makedirs(J("docs"),exist_ok=True)
open(J("docs","index.html"),"w",encoding="utf-8").write(F)
_hs=J("build","hist")
if os.path.isdir(_hs):
    import shutil as _sh; _sh.rmtree(J("docs","hist"),ignore_errors=True); _sh.copytree(_hs,J("docs","hist"))
print("tpl16",len(S)//1024,"KB site16",len(F)//1024,"KB")
# audit leftovers
print("class tokens still unprefixed in view:",set(re.findall(r'class="([^"]*)"',view))-set())
print(sorted(set(re.findall(r'class="([^"]*)"',html)))[:40])
