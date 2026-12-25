#!/usr/bin/env python3
"""Hisse oynakligi ve korelasyonu (Tiingo, ucretsiz anahtar: TIINGO_KEY).

Ham fiyat yayinlanmaz; yalnizca turetilen olculer veri/risk.json dosyasina yazilir.
"""
import datetime as dt
import json
import math
import os
import statistics as st
import sys
import urllib.request
from pathlib import Path

URL = "https://api.tiingo.com/tiingo/daily/{}/prices?startDate={}"
GUN = 252
EN_AZ = 60


def semboller():
    radar = json.loads(Path("radar.json").read_text(encoding="utf-8"))
    izleme = [s.split(",")[0] for s in Path("izleme_listesi.csv").read_text().split()[1:]]
    hisseler = [k["sembol"] for t in radar["temalar"] for k in t["kayitlar"] if k["tur"] == "hisse"]
    return sorted({*Path("dow30.txt").read_text().split(), *izleme, *hisseler})


def getiriler(kapanis):
    """{gun: fiyat} -> son GUN islem gununun {gun: log getiri}."""
    gunler = sorted(kapanis)[-(GUN + 1):]
    return {g: math.log(kapanis[g] / kapanis[o]) for o, g in zip(gunler, gunler[1:])}


def olc(getiri):
    """{sembol: {gun: getiri}} -> (oynaklik, gozlem, korelasyon)"""
    oyn, gozlem, kor = {}, {}, {}
    uygun = sorted(s for s, g in getiri.items() if len(g) >= EN_AZ)
    for s in uygun:
        oyn[s] = round(st.stdev(getiri[s].values()) * math.sqrt(GUN), 3)
        gozlem[s] = len(getiri[s])
    for i, a in enumerate(uygun):
        for b in uygun[i + 1:]:
            ortak = sorted(set(getiri[a]) & set(getiri[b]))
            if len(ortak) < EN_AZ:
                continue
            x, y = [getiri[a][g] for g in ortak], [getiri[b][g] for g in ortak]
            payda = st.pstdev(x) * st.pstdev(y)
            if payda:
                mx, my = st.mean(x), st.mean(y)
                kor[f"{a}|{b}"] = round(st.mean((p - mx) * (q - my) for p, q in zip(x, y)) / payda, 2)
    return oyn, gozlem, kor


def main(anahtar):
    basla = (dt.date.today() - dt.timedelta(days=400)).isoformat()
    getiri, hatali = {}, []
    for s in semboller():
        istek = urllib.request.Request(URL.format(s.lower(), basla), headers={
            "Authorization": f"Token {anahtar}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(istek, timeout=30) as y:
                satirlar = json.load(y)
            getiri[s] = getiriler({r["date"][:10]: r["adjClose"] for r in satirlar if r.get("adjClose")})
            print(s, len(getiri[s]))
        except (OSError, ValueError, KeyError, TypeError) as h:
            hatali.append(s)
            print(s, "alinamadi:", h)
    oyn, gozlem, kor = olc(getiri)
    # yarim kalan calisma iyi veriyi silmesin
    if len(oyn) < len(semboller()) / 2:
        sys.exit(f"yalnizca {len(oyn)} sembol olculdu; eski dosya korunuyor")
    Path("veri").mkdir(exist_ok=True)
    Path("veri/risk.json").write_text(json.dumps({
        "guncelleme": dt.date.today().isoformat(), "oynaklik": oyn, "gozlem": gozlem,
        "korelasyon": kor, "alinamayan": hatali}), encoding="utf-8")


if __name__ == "__main__":
    main(os.environ["TIINGO_KEY"])
