#!/usr/bin/env python3
"""채팅에서 형에게 줄 레이더 알람 링크를 만듦. 누르면 레이더가 그 종목으로 열리고 🔔 수평선이 들어감. 주문과는 상관없음
  python3 tools/alarm_link.py SOXL 33.88 S "되돌림 도착 · 음봉 마감 기다리기" 33.77 S "추격 금지 · 5분봉 2개 마감 보기"
  값마다 세 개씩: 가격, L(롱 쪽 초록)|S(숏 쪽 빨강), 선에 적을 글(없으면 -). 여섯 개까지"""
import json, sys, urllib.request, urllib.parse
def get(p):
    r = urllib.request.Request("https://www.okx.com" + p, headers={"User-Agent": "alarm-link"})
    d = json.load(urllib.request.urlopen(r, timeout=10))["data"]
    return d[0] if d else sys.exit("OKX에 없는 종목")
c, a = sys.argv[1].upper(), sys.argv[2:]
if not a or len(a) % 3 or len(a) > 18: sys.exit("값마다 가격 · L|S · 글, 세 개씩 (여섯 개까지)")
i = c + "-USDT-SWAP"; t = float(get(f"/api/v5/public/instruments?instType=SWAP&instId={i}")["tickSz"]); px = float(get(f"/api/v5/market/ticker?instId={i}")["last"])
out = []
for p, s, tx in zip(a[::3], a[1::3], a[2::3]):
    v, s, tx = float(p), s.upper(), "" if tx == "-" else tx.replace("|", "/")
    if s not in ("L", "S"): sys.exit(f"{s}: L이나 S로")
    if abs(v / px - 1) > .3: sys.exit(f"{p}: 지금 {px}과 30% 넘게 다름 — 종목이나 숫자 확인")
    if abs(v / t - round(v / t)) > 1e-6: sys.exit(f"{p}: 호가 단위 {t:g}에 안 맞음")
    if len(tx) > 40: sys.exit("글은 40자까지")
    out.append(f"{p},{s},{tx}"); print(f"{c} {p} · {'위' if v > px else '아래'}로 {abs(v - px):.6g} · {tx or '글 없음'}")
print(f"지금 {px}")
print(f"https://galvanis2026.github.io/qty-calc/?inst={i}&al=" + urllib.parse.quote("|".join(out), safe=",."))
