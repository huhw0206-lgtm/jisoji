"""입주예정물량 엑셀 → data/ipju_plan.json (지역별 2027년 입주 예정 세대수). 실행: python scripts/build_ipju.py"""
import pandas as pd,json,glob,os,numpy as np,re
f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','입주예정물량_2026-08-31.xlsx')
d=pd.read_excel(f);S=json.load(open('data/seed.json'));R=S['r']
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
    t=a.split();s=sd.get(t[0],t[0])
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
out={rg:{'2027':int(d[(d.rg==rg)&(d.y==2027)].세대수.sum())} for rg in R}
json.dump({'asof':'2026-08-31','note':'입주예정물량 공개용 목록을 시군구에 연결한 2027년 입주 예정 세대수(전 지역, 목록에 없으면 0). 2028년은 상반기만 있어 제외','r':out},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data','ipju_plan.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
