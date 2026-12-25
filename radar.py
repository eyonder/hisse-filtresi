#!/usr/bin/env python3
"""RADAR'daki ABD hisseleri icin SEC verisinden nakit ve sulandirma olculeri."""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import hisse_filtresi as h

SAYI_URL = "https://www.sec.gov/files/company_tickers.json"
SEYRELTILMIS = "WeightedAverageNumberOfDilutedSharesOutstanding"


RAPOR = ("10-K", "10-Q")


def son_bilanco(facts, tarih):
    """En yeni 10-K/10-Q bilancosu: (tarih, nakit + kisa vadeli yatirim) ya da None."""
    gunler = h.yillik(facts, h.NAKIT, tarih, False, RAPOR)
    if not gunler:
        return None
    son = max(gunler)
    return son, h.likit(facts, tarih, son, RAPOR)


def donem_basi_toplam(facts, etiketler, son):
    """son tarihinde biten en uzun donem: (gun sayisi, deger) ya da None."""
    for etiket in etiketler:
        aday = [((dt.date.fromisoformat(son) - dt.date.fromisoformat(k["start"])).days, k["filed"], k["val"])
                for k in facts.get(etiket, {}).get("units", {}).get("USD", [])
                if k["end"] == son and "start" in k and k.get("form", "").startswith(RAPOR)]
        if aday:
            gun, _, deger = max(aday)
            return gun, deger
    return None


def yillik_hisse(facts):
    """{yil sonu: seyreltilmis hisse sayisi}"""
    sonuc = {}
    for k in sorted(facts.get(SEYRELTILMIS, {}).get("units", {}).get("shares", []),
                    key=lambda k: k["filed"]):
        if k.get("form", "").startswith("10-K") and "start" in k:
            gun = (dt.date.fromisoformat(k["end"]) - dt.date.fromisoformat(k["start"])).days
            if 350 <= gun <= 380:
                sonuc[k["end"]] = k["val"]
    return sonuc


def buyume(seri):
    yillar = sorted(seri)
    if len(yillar) < 2 or not seri[yillar[-2]]:
        return None
    return round(seri[yillar[-1]] / seri[yillar[-2]] - 1, 3)


def olc(facts, tarih):
    ocf, capex = h.yillik(facts, h.OCF, tarih), h.yillik(facts, h.CAPEX, tarih)
    ortak = sorted(set(ocf) & set(capex))
    s = {"yil_sonu": ortak[-1] if ortak else None,
         "gelir_buyume": buyume(h.yillik(facts, h.GELIR, tarih)),
         "hisse_artisi": buyume(yillik_hisse(facts))}
    nakit = son_bilanco(facts, tarih)
    if nakit:
        s.update(bilanco_tarihi=nakit[0], nakit_mn=round(nakit[1] / 1e6))
    if ortak:
        s["fcf_mn"] = round((ocf[ortak[-1]] - capex[ortak[-1]]) / 1e6)
    if nakit:
        o = donem_basi_toplam(facts, h.OCF, nakit[0])
        c = donem_basi_toplam(facts, h.CAPEX, nakit[0])
        if o and c and o[0] == c[0] and o[0] >= 80:
            hiz = (o[1] - c[1]) * 365 / o[0]
            if hiz < 0:
                s["yeter_yil"] = round(nakit[1] / -hiz, 1)
    return s


def main(eposta):
    radar = json.loads(Path("radar.json").read_text(encoding="utf-8"))
    kimlik = {v["ticker"]: v["cik_str"] for v in json.loads(h.indir(SAYI_URL, eposta)).values()}
    bugun = dt.date.today().isoformat()
    sonuc = {}
    for k in (k for t in radar["temalar"] for k in t["kayitlar"] if k["tur"] == "hisse"):
        sembol = k["sembol"]
        try:
            facts = json.loads(h.indir(h.SEC_URL.format(kimlik[sembol]), eposta))["facts"]
            sonuc[sembol] = olc(facts.get("us-gaap", {}), bugun)
        except (OSError, ValueError, KeyError) as hata:
            print(sembol, hata)
        time.sleep(0.15)
    if not sonuc:
        sys.exit("hic sayi alinamadi; eski dosya korunuyor")
    Path("veri").mkdir(exist_ok=True)
    Path("veri/radar_sayilar.json").write_text(
        json.dumps({"guncelleme": bugun, "sirketler": sonuc}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
