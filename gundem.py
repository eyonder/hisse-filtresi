#!/usr/bin/env python3
"""Makro, haber yogunlugu ve ilgi verisini toplar; veri/ altina JSON yazar.

Kaynaklar (anahtarsiz): FRED, GDELT DOC 2.0, Wikimedia sayfa goruntulemeleri.
Bir kaynak hata verirse digerleri calisir ve hata ekranda gorunur.
Sektor yonleri OLCULMUS ETKI DEGIL, varsayimdir. gecmis.csv her gun birikir;
varsayimlar yeterli kayit olusunca bununla sinanabilir.
"""
import csv
import datetime as dt
import io
import json
import math
import statistics as st
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

VERI = Path("veri")
# kod, ad, birim, donusum
SERILER = [
    ("FEDFUNDS", "Fed politika faizi", "%", None),
    ("DGS10", "ABD 10 yıllık tahvil faizi", "%", None),
    ("T10Y2Y", "10 yıl - 2 yıl faiz farkı", "puan", None),
    ("CPIAUCSL", "Tüketici enflasyonu (yıllık)", "%", "yillik"),
    ("UNRATE", "İşsizlik oranı", "%", None),
    ("STLFSI4", "Finansal stres endeksi", "", None),
    ("DCOILWTICO", "Ham petrol (WTI)", "$", None),
    ("DTWEXBGS", "Dolar endeksi (geniş)", "", None),
    ("DGS3MO", "ABD 3 aylık hazine faizi", "%", None),
    ("DJIA", "Dow Jones Sanayi Endeksi", "", None),
    ("SP500", "S&P 500", "", None),
    ("NASDAQCOM", "Nasdaq Bileşik", "", None),
    ("CBBTCUSD", "Bitcoin", "$", None),
    ("CBETHUSD", "Ethereum", "$", None),
]
# fiyat serileri: yillik islem gunu sayisi (kripto her gun islem gorur)
FIYAT = {"DJIA": 252, "SP500": 252, "NASDAQCOM": 252, "CBBTCUSD": 365, "CBETHUSD": 365}
# ad, GDELT sorgusu, {sektor: varsayilan yon}
TEMALAR = [
    ("Petrol arzı / Hürmüz", '("oil supply" OR "strait of hormuz" OR OPEC)',
     {"Energy": "+", "Industrials": "-", "Consumer Staples": "-"}),
    ("Gümrük vergisi", '(tariffs OR "trade war")',
     {"Information Technology": "-", "Industrials": "-", "Consumer Staples": "-"}),
    ("Çip ihracat kısıtı", '"export controls" semiconductor',
     {"Information Technology": "-"}),
    ("Askeri gerilim", '("military strike" OR "missile attack" OR invasion)',
     {"Energy": "+", "Information Technology": "-", "Industrials": "?"}),
    ("Fed ve faiz", '"federal reserve" "interest rates"',
     {"Information Technology": "?", "Communication Services": "?", "Industrials": "?"}),
    ("Aşırı hava", '(hurricane OR drought OR heatwave)',
     {"Consumer Staples": "-", "Energy": "?"}),
]


def indir(url, iletisim, deneme=3, bekle=6):
    istek = urllib.request.Request(url, headers={"User-Agent": f"hisse-filtresi ({iletisim})"})
    for i in range(deneme):
        try:
            with urllib.request.urlopen(istek, timeout=45) as y:
                return y.read().decode("utf-8")
        except OSError:
            if i == deneme - 1:
                raise
            time.sleep(bekle * (i + 1))


def fred_oku(metin):
    seri = []
    for r in list(csv.reader(io.StringIO(metin)))[1:]:
        if len(r) == 2 and r[1] not in ("", "."):
            seri.append((r[0], float(r[1])))
    if not seri:
        raise ValueError("bos seri")
    return seri


def yillik_degisim(seri):
    onceki = dict(seri)
    sonuc = []
    for gun, deger in seri:
        eski = f"{int(gun[:4]) - 1}{gun[4:]}"
        if eski in onceki:
            sonuc.append((gun, round((deger / onceki[eski] - 1) * 100, 2)))
    return sonuc


def makro_ozet(kod, ad, birim, seri):
    son_gun, son = seri[-1]
    hedef = (dt.date.fromisoformat(son_gun) - dt.timedelta(days=90)).isoformat()
    once = [d for g, d in seri if g <= hedef]
    ek = {}
    if kod in FIYAT:
        d = [v for _, v in seri[-(FIYAT[kod] + 1):]]
        if len(d) > 60:
            ek["oynaklik"] = round(st.stdev([math.log(y / x) for x, y in zip(d, d[1:])]) * math.sqrt(FIYAT[kod]), 3)
        if once:
            ek["degisim_3ay_oran"] = round(son / once[-1] - 1, 4)
    return {**ek, "kod": kod, "ad": ad, "birim": birim, "tarih": son_gun, "deger": round(son, 2),
            "degisim_3ay": round(son - once[-1], 2) if once else None,
            "seri": [d for _, d in seri[-60:]]}


def yogunluk(degerler):
    """Son 3 gunun, onceki donem ortalamasindan kac standart sapma uzakta oldugu."""
    if len(degerler) < 30:
        raise ValueError("yetersiz gun")
    son, once = degerler[-3:], degerler[:-3]
    sapma = st.pstdev(once)
    return round((st.mean(son) - st.mean(once)) / sapma, 2) if sapma else 0.0


def seviye(z):
    return "YUKSEK" if z >= 2 else "ARTIYOR" if z >= 1 else "NORMAL"


def gdelt(sorgu, mod, iletisim, **ek):
    p = {"query": sorgu, "mode": mod, "format": "json", **ek}
    metin = indir("https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(p),
                  iletisim, deneme=4, bekle=20)
    time.sleep(12)  # GDELT istek sinirina uymak icin
    try:
        return json.loads(metin, strict=False)
    except ValueError:
        raise ValueError("GDELT: " + metin.strip()[:80]) from None


def etkiler(sirketler, temalar):
    sonuc = []
    for s in sirketler:
        aktif = [{"tema": t["ad"], "yon": t["sektorler"][s["sektor"]], "seviye": t["seviye"]}
                 for t in temalar if t.get("seviye") in ("ARTIYOR", "YUKSEK")
                 and s["sektor"] in t["sektorler"]]
        sonuc.append({"sembol": s["sembol"], "temalar": aktif})
    return sonuc


def oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def yaz(ad, veri):
    (VERI / ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1), encoding="utf-8")


def main(iletisim):
    VERI.mkdir(exist_ok=True)
    simdi = dt.datetime.now(dt.timezone.utc)
    damga = simdi.strftime("%Y-%m-%dT%H:%MZ")

    makro = []
    basla = (simdi.date() - dt.timedelta(days=1100)).isoformat()
    for kod, ad, birim, donusum in SERILER:
        try:
            seri = fred_oku(indir("https://fred.stlouisfed.org/graph/fredgraph.csv?"
                                  + urllib.parse.urlencode({"id": kod, "cosd": basla}), iletisim))
            makro.append(makro_ozet(kod, ad, birim, yillik_degisim(seri) if donusum else seri))
        except (OSError, ValueError, IndexError) as h:
            makro.append({"kod": kod, "ad": ad, "hata": str(h)[:120]})
        print("makro", kod, makro[-1].get("deger", makro[-1].get("hata")))
    yaz("makro.json", {"guncelleme": damga, "seriler": makro})

    try:
        eski_g = json.loads((VERI / "gundem.json").read_text(encoding="utf-8"))
        onceki = {t["ad"]: {"olcum": eski_g["guncelleme"], **t} for t in eski_g["temalar"] if "z" in t}
    except (OSError, ValueError, KeyError):
        onceki = {}
    temalar = []
    for ad, sorgu, sektorler in TEMALAR:
        t = {"ad": ad, "sektorler": sektorler}
        try:
            zaman = gdelt(sorgu, "timelinevol", iletisim, timespan="3m").get("timeline")
            if not zaman:
                raise ValueError("GDELT bos yanit")
            z = yogunluk([n["value"] for n in zaman[0]["data"]])
            t.update(z=z, seviye=seviye(z), basliklar=[])
            try:
                for m in gdelt(sorgu + " sourcelang:english", "artlist", iletisim, timespan="2d",
                               maxrecords=15, sort="hybridrel").get("articles", []):
                    baslik = " ".join(m["title"].split()).replace(" ,", ",").replace(" - ", "-")
                    if len(t["basliklar"]) < 4 and all(b["baslik"][:45] != baslik[:45] for b in t["basliklar"]):
                        t["basliklar"].append({"baslik": baslik, "url": m["url"], "kaynak": m["domain"]})
            except (OSError, ValueError, KeyError) as h:
                print("baslik alinamadi", ad, h)
        except (OSError, ValueError, KeyError, IndexError) as h:
            eski = onceki.get(ad)
            if eski and simdi - dt.datetime.fromisoformat(eski["olcum"].replace("Z", "+00:00")) < dt.timedelta(days=3):
                t = {**eski, "sektorler": sektorler}
            else:
                t["hata"] = str(h)[:120]
        temalar.append(t)
        print("tema", ad, t.get("z", t.get("hata")))

    ilgi = []
    bitis = simdi.date() - dt.timedelta(days=1)
    for r in oku("izleme_listesi.csv"):
        i = {"sembol": r["sembol"]}
        try:
            url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/"
                   f"all-access/user/{urllib.parse.quote(r['wikipedia'], safe='')}/daily/"
                   f"{bitis - dt.timedelta(days=63):%Y%m%d}/{bitis:%Y%m%d}")
            g = [n["views"] for n in json.loads(indir(url, iletisim))["items"]]
            i.update(gunluk=round(st.mean(g[-3:])), kat=round(st.mean(g[-3:]) / st.median(g[:-3]), 2))
        except (OSError, ValueError, KeyError, ZeroDivisionError) as h:
            i["hata"] = str(h)[:120]
        ilgi.append(i)
        print("ilgi", i)
    yaz("gundem.json", {"guncelleme": damga, "temalar": temalar, "ilgi": ilgi,
                        "etkiler": etkiler(oku("sonuclar.csv"), temalar)})

    gecmis = VERI / "gecmis.csv"
    bugun = simdi.date().isoformat()
    eski = [r for r in oku(gecmis) if r["tarih"] != bugun] if gecmis.exists() else []
    yeni = [{"tarih": bugun, "tur": "tema", "ad": t["ad"], "deger": t["z"]} for t in temalar if "z" in t and "olcum" not in t]
    yeni += [{"tarih": bugun, "tur": "ilgi", "ad": i["sembol"], "deger": i["kat"]} for i in ilgi if "kat" in i]
    with open(gecmis, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["tarih", "tur", "ad", "deger"], lineterminator="\n")
        w.writeheader()
        w.writerows(eski + yeni)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "iletisim yok")
