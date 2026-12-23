"""입주예정물량 엑셀 → data/ipju_plan.json (지역별 2027~2029년 입주 예정 세대수), data/ipju_monthly.json (월별). 임대 아파트 제외.
입력: ① 입주예정물량_2026-08-31.xlsx (2026-08~2026-12만 사용, 사업유형 '임대' 제외) ② 입주예정물량_2029까지.xlsx (2027-01~2029-12, 주택유형 '아파트(임대)' 제외). 실행: python scripts/build_ipju.py"""
import pandas as pd,json,glob,os,numpy as np,re
f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','입주예정물량_2026-08-31.xlsx')
d0=pd.read_excel(f);S=json.load(open('data/seed.json'));R=S['r']
d0=d0[(d0.사업유형!='임대')&(d0.입주예정월<202701)][['입주예정월','주소','아파트명','세대수']].assign(시공사='')
f2=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','입주예정물량_2029까지.xlsx')
_x=pd.concat([pd.read_excel(f2,sheet_name=sh) for sh in pd.ExcelFile(f2).sheet_names],ignore_index=True)
_x=_x[_x.주택유형.notna()&~_x.주택유형.astype(str).str.contains('임대')]
_x=pd.DataFrame({'입주예정월':_x.입주시기.dt.year*100+_x.입주시기.dt.month,'주소':_x.소재지,'아파트명':_x.단지명.astype(str).str.strip(),'세대수':_x.총세대수,'시공사':_x.시공사.fillna('').astype(str).str.strip()})
d=pd.concat([d0,_x],ignore_index=True);d=d[d.세대수>0]
umd={}
for D in glob.glob('data/수집결과/*/'):
    rg=os.path.basename(D.rstrip('/'))
    for fn in('trades.csv','apt_list.csv'):
        p=D+fn
        if os.path.exists(p) and os.path.getsize(p)>100:
            try:
                u=pd.read_csv(p,dtype=str,usecols=['umdNm']).umdNm.dropna().unique()
                for x in u:umd.setdefault(x,set()).add(rg)
            except Exception:pass
sd={'강원특별자치도':'강원','경기도':'경기','서울특별시':'서울','인천광역시':'인천','부산광역시':'부산','대구광역시':'대구','대전광역시':'대전','광주광역시':'광주','울산광역시':'울산','세종특별자치시':'세종','충청북도':'충북','충청남도':'충남','전북특별자치도':'전북','전라남도':'전남','경상북도':'경북','경상남도':'경남','제주특별자치도':'제주'}
def reg(a):
    t=a.split()
    if t[0].startswith('세종'):return '세종 세종특별자치시'
    if t[0] in('전남광주통합특별시','광주','광주광역시','전남','전라남도'):t[0]='전남광주'   # seed 지역명은 '전남광주 ○○'
    s=sd.get(t[0],t[0])
    k3=' '.join([s,t[1],t[2]]);k2=' '.join([s,t[1]])
    if k3 in R:return k3
    cands=[k for k in R if k.startswith(k2+' ') or k==k2]
    if k2 in R:return k2
    if cands:
        dong=[x for x in t[2:5] if x in umd]
        for dg in dong:
            hit=[c for c in umd[dg] if c in cands]
            if len(hit)==1:return hit[0]
        return None
    # 인천/광주 등 구 변경: 동으로 시도 단위 매칭
    pre=s+' '
    for dg in t[2:5]:
        if dg in umd:
            hit=[c for c in umd[dg] if c.startswith(pre) and (k2.split()[-1][:1] in c or True)]
            if len(hit)==1:return hit[0]
    return None
d['rg']=d.주소.map(reg);d['y']=d.입주예정월//100
print('매핑 세대',d[d.rg.notna()].세대수.sum(),'/',d.세대수.sum());print(d[d.rg.isna()].groupby(d.주소.str.split().str[:3].str.join(' ')).세대수.sum().sort_values(ascending=False).head(10).to_string())
out={rg:{str(yy):int(d[(d.rg==rg)&(d.y==yy)].세대수.sum()) for yy in (2027,2028,2029)} for rg in R}
json.dump({'asof':'2026-08-31','note':'입주예정물량 목록(2026-08-31)과 2029년까지 입주물량 목록을 시군구에 연결한 2027~2029년 입주 예정 세대수(임대 아파트 제외, 목록에 없으면 0)','r':out},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','ipju_plan.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

# ---- 월별 입주 세대수(지역분석 '입주 물량' 그래프용) -> data/ipju_monthly.json
# k: 과거 = K-apt 단지 사용승인일(YYYYMM)별 세대수(K-apt 등록 단지만), p: 예정 = 입주예정물량 목록의 입주예정월별 세대수
mon={}
for rg in R:
    D=os.path.join('data','수집결과',rg,'apt_bass.csv');k={}
    if os.path.exists(D) and os.path.getsize(D)>100:
        try:
            a=pd.read_csv(D,dtype=str,usecols=['kaptUsedate','hoCnt']).dropna()
            a['ym']=a.kaptUsedate.str[:6];a['h']=pd.to_numeric(a.hoCnt,errors='coerce')
            a=a[a.ym.str.fullmatch(r'\d{6}')&a.h.notna()]
            k={m:int(h) for m,h in a.groupby('ym').h.sum().items() if h>0 and '201301'<=m<='202608'}
        except Exception as e:print('apt_bass 실패',rg,e)
    pp=d[(d.rg==rg)&(d.입주예정월>=202608)].groupby('입주예정월').세대수.sum()
    ll=d[(d.rg==rg)&(d.입주예정월>=202608)].sort_values(['입주예정월','아파트명'])
    l=[[int(r.입주예정월),str(r.아파트명).strip(),int(r.세대수),str(r.주소).strip(),r.시공사] for r in ll.itertuples()]   # 단지 목록(지역분석 표)
    mon[rg]={'k':k,'p':{str(int(m)):int(h) for m,h in pp.items() if h>0},'l':l}
json.dump({'asof':'2026-08-31','r':mon},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','ipju_monthly.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print('월별 입주 저장',sum(len(v['k']) for v in mon.values()),'(과거 월 수)',sum(len(v['p']) for v in mon.values()),'(예정 월 수)')
