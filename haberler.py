#!/usr/bin/env python3
"""Son haber basliklarini yayincilarin RSS akislarindan toplar (anahtarsiz).

veri/haberler.json yazar. Konu etiketi yalnizca anahtar kelime eslesmesidir.
"""
import datetime as dt
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from pathlib import Path

AKISLAR = {
    "CNBC": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "CNBC Ekonomi": "https://www.cnbc.com/id/20910258/device/rss/rss.html",
    "MarketWatch": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "Fed": "https://www.federalreserve.gov/feeds/press_all.xml",
}
# adlar gundem.py icindeki TEMALAR ile ayni
KELIMELER = {
    "Petrol arzı / Hürmüz": r"\b(oil|opec|crude|hormuz)\b",
    "Gümrük vergisi": r"\b(tariffs?|trade war|trade truce)\b",
    "Çip ihracat kısıtı": r"\b(chips?|semiconductors?|export controls?)\b",
    "Askeri gerilim": r"\b(military|missiles?|airstrikes?|invasion|war)\b",
    "Fed ve faiz": r"\b(fed|federal reserve|interest rates?|inflation|fomc)\b",
    "Aşırı hava": r"\b(hurricane|drought|heatwave|flood(s|ing)?|storm)\b",
}
EN_ESKI = dt.timedelta(hours=72)


def ayikla(xml, kaynak, simdi):
    sonuc = []
    for m in ET.fromstring(xml).iter("item"):
        baslik = " ".join((m.findtext("title") or "").split())
        url = (m.findtext("link") or "").strip()
        try:
            zaman = parsedate_to_datetime(m.findtext("pubDate") or "").astimezone(dt.timezone.utc)
        except (TypeError, ValueError):
            continue
        if not baslik or not url.startswith("https://") or not -dt.timedelta(hours=1) < simdi - zaman < EN_ESKI:
            continue
        sonuc.append({"baslik": baslik, "url": url, "kaynak": kaynak,
                      "zaman": zaman.strftime("%Y-%m-%dT%H:%MZ"),
                      "konular": [k for k, r in KELIMELER.items() if re.search(r, baslik, re.I)]})
    return sorted(sonuc, key=lambda h: h["zaman"], reverse=True)


def birlestir(listeler, kaynak_basina=10, toplam=40):
    gorulen, sonuc = set(), []
    for liste in listeler:
        adet = 0
        for h in liste:
            anahtar = h["baslik"].lower()[:60]
            if anahtar not in gorulen and adet < kaynak_basina:
                gorulen.add(anahtar)
                sonuc.append(h)
                adet += 1
    return sorted(sonuc, key=lambda h: h["zaman"], reverse=True)[:toplam]


def main():
    simdi = dt.datetime.now(dt.timezone.utc)
    listeler, durum = [], {}
    for ad, url in AKISLAR.items():
        try:
            istek = urllib.request.Request(url, headers={"User-Agent": "hisse-filtresi (kisisel RSS okuyucu)"})
            with urllib.request.urlopen(istek, timeout=30) as y:
                liste = ayikla(y.read(), ad, simdi)
            listeler.append(liste)
            durum[ad] = len(liste)
        except (OSError, ET.ParseError) as h:
            durum[ad] = f"hata: {h}"[:100]
        print(ad, durum[ad])
    haberler = birlestir(listeler)
    if not haberler:
        sys.exit("hic haber alinamadi; eski dosya korunuyor")
    Path("veri").mkdir(exist_ok=True)
    Path("veri/haberler.json").write_text(json.dumps({
        "guncelleme": simdi.strftime("%Y-%m-%dT%H:%MZ"), "durum": durum, "haberler": haberler},
        ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
