#!/usr/bin/env python3
"""채팅에서 형에게 줄 주문창 채우기 링크를 만듦. 주문은 넣지 않음 (fill.html에서 OKX·프랍 1만불·프랍 5만불 중 골라 누르면 그 주문창에 값만 채움)
  python3 tools/fill_link.py BTC L 49210.1 49120 [익절|-] [손절금액=50]      링크는 15분 뒤 만료. 진입·손절은 형과 상의해 정한 값 그대로
  손절금액은 OKX용. 프랍 금액은 링크 화면에서 계좌마다 따로 (기본 1만불 20, 5만불 100)"""
import json, math, sys, time, urllib.request
def get(p):
    r = urllib.request.Request("https://www.okx.com" + p, headers={"User-Agent": "fill-link"})
    return json.load(urllib.request.urlopen(r, timeout=10))["data"][0]
c, sd = sys.argv[1].upper(), sys.argv[2].upper()
e, s = float(sys.argv[3]), float(sys.argv[4]); tp = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "-" else ""; risk = float(sys.argv[6]) if len(sys.argv) > 6 else 50
d = 1 if sd == "L" else -1; i = c + "-USDT-SWAP"
sp, px = get(f"/api/v5/public/instruments?instType=SWAP&instId={i}"), float(get(f"/api/v5/market/ticker?instId={i}")["last"])
if sd not in "LS" or (e - s) * d <= 0 or (tp and (float(tp) - e) * d <= 0): sys.exit("방향과 손절·익절 위치가 안 맞음")
if (px - e) * d >= 0: sys.exit(f"지금 {px} — 이미 진입가를 지남 (스톱 진입이 안 됨)")
dp = len(sp["tickSz"].split(".")[1]) if "." in sp["tickSz"] else 0; lot, cv = float(sp["lotSz"]), float(sp["ctVal"]) * float(sp["ctMult"] or 1)
ct = math.floor(risk / ((abs(e - s) + (e + s) * .00035) * cv) / lot + 1e-9) * lot
print(f"{c} {'LONG' if d > 0 else 'SHORT'} · 지금 {px} · 진입 {e:.{dp}f} · 손절 {s:.{dp}f} · 익절 {tp or '없음'} · 수량 {ct * cv:.6g} {c} (약 {ct * cv * e:,.0f}불어치)")
pq = 1 / (abs(e - s) + .0004 * (e + s)); print(f"프랍 기본값이면: 1만불(손절 20) 약 {20 * pq:.4g} {c} · 5만불(손절 100) 약 {100 * pq:.4g} {c}")
print(f"https://galvanis2026.github.io/qty-calc/fill.html#{c},{sd},{e:.{dp}f},{s:.{dp}f},{tp},{risk:g},{int(time.time())}")
