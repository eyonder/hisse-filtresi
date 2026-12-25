#!/usr/bin/env python3
"""S&P 500 temel analiz filtresi (borc, serbest nakit akisi, karlilik).

Veri: SEC EDGAR companyfacts (ucretsiz, anahtar gerekmez).
Kurulum gerekmez, Python 3.9+ yeterli.

  python hisse_filtresi.py --eposta sen@ornek.com
  python hisse_filtresi.py --eposta sen@ornek.com --semboller AAPL,MSFT
  python hisse_filtresi.py --eposta sen@ornek.com --tarih 2023-06-30

--tarih: yalnizca o gune kadar SEC'e verilmis raporlari kullanir.
Cikti bir aday listesidir, al/sat sinyali degildir.
"""
import argparse
import csv
import datetime as dt
import gzip
import io
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

# ---- Esikler: arkadasinla birlikte, sonuclara bakmadan ONCE belirle ----
YIL = 5                    # incelenen mali yil sayisi
MIN_POZITIF_FCF_YILI = 4   # YIL icinde kac yil serbest nakit akisi pozitif olmali
MAX_NET_BORC_FCF = 4.0     # net borc / ortalama serbest nakit akisi (yil)
MIN_FAALIYET_MARJI = 0.10  # son yil faaliyet kari / gelir
# Bu sektorlerde borc ve nakit akisi oranlari ayni anlama gelmez
HARIC_SEKTORLER = {"Financials", "Real Estate"}

LISTE_URL = ("https://raw.githubusercontent.com/datasets/"
             "s-and-p-500-companies/main/data/constituents.csv")
SEC_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{:010d}.json"

GELIR = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
         "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"]
FAALIYET_KARI = ["OperatingIncomeLoss"]
NET_KAR = ["NetIncomeLoss", "ProfitLoss"]
OCF = ["NetCashProvidedByUsedInOperatingActivities",
       "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"]
CAPEX = ["PaymentsToAcquirePropertyPlantAndEquipment",
         "PaymentsToAcquireProductiveAssets"]
NAKIT = ["CashAndCashEquivalentsAtCarryingValue",
         "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]
UZUN_BORC = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"]
TOPLAM_UZUN_BORC = ["LongTermDebt",
                    "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities"]
KISA_TOPLAM = ["DebtCurrent"]
UZUN_BORC_CARI = ["LongTermDebtCurrent",
                  "LongTermDebtAndCapitalLeaseObligationsCurrent"]
KISA_BORC = ["ShortTermBorrowings", "CommercialPaper"]


def indir(url, eposta):
    istek = urllib.request.Request(url, headers={
        "User-Agent": f"hisse-filtresi {eposta}", "Accept-Encoding": "gzip"})
    for deneme in range(3):
        try:
            with urllib.request.urlopen(istek, timeout=30) as y:
                veri = y.read()
                if y.headers.get("Content-Encoding") == "gzip":
                    veri = gzip.decompress(veri)
                return veri
        except urllib.error.HTTPError as h:
            if h.code not in (429, 500, 502, 503) or deneme == 2:
                raise
        except (urllib.error.URLError, TimeoutError):
            if deneme == 2:
                raise
        time.sleep(2 ** (deneme + 1))


def yillik(facts, etiketler, tarih, donemsel=True):
    """{mali yil sonu: deger}; tarih'ten sonra verilen raporlar yok sayilir."""
    sonuc = {}
    for etiket in etiketler:  # ilk etiket onceliklidir
        aday = {}
        for k in facts.get(etiket, {}).get("units", {}).get("USD", []):
            if not k.get("form", "").startswith("10-K") or k["filed"] > tarih:
                continue
            if donemsel:
                if "start" not in k:
                    continue
                gun = (dt.date.fromisoformat(k["end"])
                       - dt.date.fromisoformat(k["start"])).days
                if not 350 <= gun <= 380:
                    continue
            onceki = aday.get(k["end"])
            if onceki is None or k["filed"] > onceki[0]:
                aday[k["end"]] = (k["filed"], k["val"])
        for son, (_, deger) in aday.items():
            sonuc.setdefault(son, deger)
    return sonuc


def toplam_borc(facts, tarih, son):
    """Borc bulunamazsa None: eksik veri asla sifir sayilmaz."""
    def al(etiketler):
        return yillik(facts, etiketler, tarih, donemsel=False).get(son)

    kisa = al(KISA_BORC)
    uzun = al(UZUN_BORC)
    if uzun is not None:
        kisa_toplam = al(KISA_TOPLAM)
        if kisa_toplam is not None:
            return uzun + kisa_toplam
        return uzun + (al(UZUN_BORC_CARI) or 0) + (kisa or 0)
    toplam = al(TOPLAM_UZUN_BORC)
    if toplam is not None:
        return toplam + (kisa or 0)
    return None


def degerlendir(facts, tarih):
    ocf = yillik(facts, OCF, tarih)
    capex = yillik(facts, CAPEX, tarih)
    fcf = {s: ocf[s] - capex[s] for s in ocf if s in capex}
    if not ocf:
        return {"durum": "VERI_EKSIK", "neden": "nakit akisi yok"}
    son = max(ocf)
    yas = (dt.date.fromisoformat(tarih) - dt.date.fromisoformat(son)).days
    if yas > 550:
        return {"durum": "VERI_EKSIK", "neden": f"son yillik rapor eski ({son})"}

    yillar = sorted(ocf)[-YIL:]
    gelir = yillik(facts, GELIR, tarih).get(son)
    faaliyet = yillik(facts, FAALIYET_KARI, tarih).get(son)
    net_kar = yillik(facts, NET_KAR, tarih).get(son)
    nakit = yillik(facts, NAKIT, tarih, donemsel=False).get(son)
    borc = toplam_borc(facts, tarih, son)

    eksik = [ad for ad, d in [("gelir", gelir), ("faaliyet kari", faaliyet),
                              ("net kar", net_kar), ("nakit", nakit),
                              ("borc", borc)] if d is None]
    if len(yillar) < YIL or any(y not in fcf for y in yillar):
        eksik.append(f"{YIL} yillik serbest nakit akisi")
    s = {"mali_yil_sonu": son}
    if eksik or not gelir:
        return {**s, "durum": "VERI_EKSIK", "neden": ", ".join(eksik) or "gelir sifir"}

    seri = [fcf[y] for y in yillar]
    ort = sum(seri) / len(seri)
    net_borc = borc - nakit
    pozitif = sum(f > 0 for f in seri)
    marj = faaliyet / gelir
    oran = net_borc / ort if ort > 0 else None
    s.update(pozitif_fcf_yili=pozitif, ort_fcf_mn=round(ort / 1e6),
             net_borc_mn=round(net_borc / 1e6),
             net_borc_fcf="" if oran is None else round(oran, 2),
             faaliyet_marji=round(marj, 3), fcf_marji=round(seri[-1] / gelir, 3))

    neden = []
    if pozitif < MIN_POZITIF_FCF_YILI:
        neden.append("nakit akisi istikrarsiz")
    if oran is None or oran > MAX_NET_BORC_FCF:
        neden.append("borc yuksek")
    if net_kar <= 0:
        neden.append("zarar")
    if marj < MIN_FAALIYET_MARJI:
        neden.append("marj dusuk")
    return {**s, "durum": "ELENDI" if neden else "GECTI", "neden": ", ".join(neden)}


def sirketler(eposta, secim):
    metin = indir(LISTE_URL, eposta).decode("utf-8")
    gorulen = set()
    for r in csv.DictReader(io.StringIO(metin)):
        if secim and r["Symbol"] not in secim:
            continue
        cik = int(r["CIK"])
        if cik not in gorulen:  # GOOG/GOOGL gibi ciftleri tekille
            gorulen.add(cik)
            yield r["Symbol"], r["Security"], r["GICS Sector"], cik


def main():
    p = argparse.ArgumentParser(description="S&P 500 temel analiz filtresi")
    p.add_argument("--eposta", required=True, help="SEC erisim icin iletisim ister")
    p.add_argument("--semboller", default="", help="or. AAPL,MSFT (bos: hepsi)")
    p.add_argument("--tarih", default=dt.date.today().isoformat())
    p.add_argument("--cikti", default="sonuclar.csv")
    a = p.parse_args()
    dt.date.fromisoformat(a.tarih)
    secim = {x.strip().upper() for x in a.semboller.split(",") if x.strip()}
    onbellek = Path("sec_onbellek")
    onbellek.mkdir(exist_ok=True)

    satirlar = []
    for sembol, ad, sektor, cik in sirketler(a.eposta, secim):
        satir = {"sembol": sembol, "sirket": ad, "sektor": sektor}
        if sektor in HARIC_SEKTORLER:
            satir.update(durum="KAPSAM_DISI", neden="sektor")
        else:
            try:
                dosya = onbellek / f"{cik}.json"
                if not dosya.exists() or time.time() - dosya.stat().st_mtime > 7 * 86400:
                    dosya.write_bytes(indir(SEC_URL.format(cik), a.eposta))
                    time.sleep(0.15)  # SEC siniri: saniyede 10 istek
                facts = json.loads(dosya.read_bytes())["facts"].get("us-gaap", {})
                satir.update(degerlendir(facts, a.tarih))
            except (OSError, ValueError, KeyError) as h:
                satir.update(durum="HATA", neden=str(h))
        satirlar.append(satir)
        print(f"{sembol:6} {satir['durum']:12} {satir['neden']}")

    sira = ["GECTI", "ELENDI", "VERI_EKSIK", "HATA", "KAPSAM_DISI"]
    satirlar.sort(key=lambda r: (sira.index(r["durum"]), -r.get("fcf_marji", 0)))
    alanlar = ["sembol", "sirket", "sektor", "durum", "neden", "mali_yil_sonu",
               "pozitif_fcf_yili", "ort_fcf_mn", "net_borc_mn", "net_borc_fcf",
               "faaliyet_marji", "fcf_marji"]
    with open(a.cikti, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, alanlar)
        w.writeheader()
        w.writerows(satirlar)
    print("\n" + ", ".join(f"{d}: {sum(r['durum'] == d for r in satirlar)}" for d in sira))
    print(f"Kaydedildi: {a.cikti}")


if __name__ == "__main__":
    main()
