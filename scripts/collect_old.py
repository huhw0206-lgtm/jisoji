# -*- coding: utf-8 -*-
"""오래된 매매 거래(25~72개월 전)를 지역별 old.csv 에 필요한 열만 저장.
'6개월 전 실거래가 평균'을 찾을 때, 표는 6개월 전 달에 거래가 없으면 훨씬 이전의 가장 가까운 거래까지 거슬러 올라가기 때문입니다.
사용: python scripts/collect_old.py "경기 성남시 분당구" ["지역2" ...]   (환경변수 OLD_MONTHS 기본 72)"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import collect_yeonsu as cy
import collect_all as ca
ca.OUT = os.path.join(ROOT, "data", "수집결과"); ca.REGIONS["인천 연수구"] = "28185"
COLS = ["aptSeq","aptNm","umdNm","jibun","excluUseAr","dealAmount","dealYear","dealMonth","dealDay","dealingGbn","cdealType","_조회월"]
N = int(os.environ.get("OLD_MONTHS", "72"))
cy.SLEEP = 0.1
def run(name):
    code = ca.REGIONS[name]; d = ca.region_dir(name); cy.HERE = d; cy.SIGUNGU = code
    path = os.path.join(d, "old.csv")
    recent = cy.months_back(24)[-1]
    months = [m for m in cy.months_back(N) if m < recent]
    have = set()
    rows = []
    if os.path.exists(path):
        import csv
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig"))); have = {r["_조회월"] for r in rows}
    for ym in sorted(months, reverse=True):
        if ym in have: continue
        got = cy.paged(cy.URL_TRADE, {"LAWD_CD": code, "DEAL_YMD": ym})
        for r in got: r["_조회월"] = ym; rows.append({k: r.get(k, "") for k in COLS})
        time.sleep(cy.SLEEP)
        print(name, ym, len(got), flush=True)
        import csv
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
for n in sys.argv[1:]: run(n)
