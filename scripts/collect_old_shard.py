# -*- coding: utf-8 -*-
"""전 지역 과거 거래(25~72개월 전)를 SHARD/NSHARD 로 나눠 수집 (백테스트용)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collect_old as co
ca = co.ca
S, N = int(os.environ["SHARD"]), int(os.environ["NSHARD"])
names = sorted(ca.REGIONS)
mine = [n for i, n in enumerate(names) if i % N == S]
print("담당", len(mine), "지역", flush=True)
for n in mine:
    try: co.run(n)
    except Exception as e: print("실패", n, e, flush=True)
