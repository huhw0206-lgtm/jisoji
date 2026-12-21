# -*- coding: utf-8 -*-
"""2011-01 ~ 2020-12 단지별 전세 실거래(월세 제외)를 지역별로 받아 data/ancient_rent/<지역>.csv 에 이어쓰기 (백테스트 전용, 사이트 계산에는 쓰지 않음).
SHARD/NSHARD 로 지역을 나눠 실행. 달 단위로 저장하므로 중간에 멈춰도 이어서 받음(<지역>.months 에 끝낸 달 기록).
최근 달부터 과거로 받아, 중단돼도 2021년 데이터와 이어지는 구간이 먼저 채워짐.
환경변수: SHARD, NSHARD(기본 6), MAX_MINUTES(기본 320, 넘으면 깔끔히 종료), START(기본 201101), END(기본 202012)"""
import os, sys, time, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import collect_yeonsu as cy
import collect_all as ca
ca.REGIONS["인천 연수구"] = "28185"
OUT = os.path.join(ROOT, "data", "ancient_rent"); os.makedirs(OUT, exist_ok=True)
COLS = ["aptSeq","aptNm","umdNm","jibun","excluUseAr","deposit","monthlyRent","floor","dealYear","dealMonth","dealDay","contractType","_조회월"]
START, END = os.environ.get("START", "201101"), os.environ.get("END", "202012")
S, N = int(os.environ.get("SHARD", "0")), int(os.environ.get("NSHARD", "6"))
LIM = float(os.environ.get("MAX_MINUTES", "320")) * 60
T0 = time.time(); cy.SLEEP = 0.1
def months():
    y, m, res = int(END[:4]), int(END[4:]), []
    while f"{y}{m:02d}" >= START:
        res.append(f"{y}{m:02d}"); m -= 1
        if m == 0: y, m = y - 1, 12
    return res
class Stop(Exception): pass
def run(name):
    code = ca.REGIONS[name]; path = os.path.join(OUT, name + ".csv"); mpath = os.path.join(OUT, name + ".months")
    have = set(open(mpath).read().split()) if os.path.exists(mpath) else set()
    todo = [m for m in months() if m not in have]
    if not todo: return
    new = not os.path.exists(path); fails = 0
    for ym in todo:
        if time.time() - T0 > LIM: raise Stop("시간 한도")
        got = None
        for tr in range(3):        # 일시적인 응답 지연(timed out)·서버 오류는 쉬었다가 다시 시도 (한도 초과는 바로 중단)
            try: got = cy.paged(cy.URL_RENT, {"LAWD_CD": code, "DEAL_YMD": ym}); break
            except SystemExit as e:
                msg = str(e)
                if ("한도" in msg or "LIMITED" in msg.upper() or "resultCode=22" in msg): raise Stop(f"API 중단: {msg[:200]}")
                print(f"  재시도 {tr+1}: {msg[:80]}", flush=True); time.sleep(30 * (tr + 1))
        if got is None:            # 이 달은 건너뛰고 다음 달로 (끝낸 달 목록에 안 넣으므로 다시 실행하면 이어서 받음)
            fails += 1; print(f"  건너뜀 {name} {ym} (연속 {fails})", flush=True)
            if fails >= 4: print(f"  {name}: 연속 실패 4회 → 이 지역은 다음 실행으로 미룸", flush=True); return
            continue
        fails = 0
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLS)
            if new: w.writeheader(); new = False
            for r in got:
                try:
                    if float(str(r.get("monthlyRent") or 0).replace(",", "") or 0) != 0: continue   # 월세 제외(전세만)
                except Exception: continue
                r["_조회월"] = ym; w.writerow({k: r.get(k, "") for k in COLS})
        with open(mpath, "a") as f: f.write(ym + "\n")
        if ym in (todo[0], "201501", "201101"):
            ok = sum(1 for r in got if r.get("aptSeq"))
            print(f"  [점검] {name} {ym}: {len(got)}건 중 aptSeq 있음 {ok}건", flush=True)
names = sorted(ca.REGIONS); mine = [n for i, n in enumerate(names) if i % N == S]
print("담당", len(mine), "지역", flush=True)
try:
    for n in mine:
        run(n); print("완료", n, round(time.time() - T0), "초", flush=True)
except Stop as e:
    print("중단:", e, "→ 다시 실행하면 이어서 받습니다", flush=True)
