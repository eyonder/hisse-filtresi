import copy
import hisse_filtresi as h

def d(vals, instant=False):
    out = []
    for y, v in vals.items():
        k = {"end": f"{y}-12-31", "val": v, "form": "10-K", "filed": f"{y+1}-02-15"}
        if not instant:
            k["start"] = f"{y}-01-01"
        out.append(k)
    return {"units": {"USD": out}}

Y = range(2019, 2026)
def sirket():
    return {"Revenues": d({y: 1000e6 for y in Y}), "OperatingIncomeLoss": d({y: 200e6 for y in Y}),
     "NetIncomeLoss": d({y: 150e6 for y in Y}), h.OCF[0]: d({y: 180e6 for y in Y}),
     h.CAPEX[0]: d({y: 80e6 for y in Y}), h.NAKIT[0]: d({y: 50e6 for y in Y}, True),
     "LongTermDebtNoncurrent": d({y: 200e6 for y in Y}, True),
     "LongTermDebtCurrent": d({y: 50e6 for y in Y}, True)}
T = "2026-12-25"
r = h.degerlendir(sirket(), T)
assert r["durum"] == "GECTI" and r["net_borc_fcf"] == 2.0 and r["ort_fcf_mn"] == 100, r
s = sirket(); s["LongTermDebtNoncurrent"] = d({y: 900e6 for y in Y}, True)
assert h.degerlendir(s, T)["neden"] == "borc yuksek"
s = sirket(); del s["LongTermDebtNoncurrent"]
assert h.degerlendir(s, T)["durum"] == "VERI_EKSIK"
s = sirket(); s["NetIncomeLoss"] = d({y: -1 for y in Y})
assert h.degerlendir(s, T)["neden"] == "zarar"
s = sirket(); s[h.OCF[0]] = d({y: 10e6 for y in Y})
r = h.degerlendir(s, T); assert "istikrarsiz" in r["neden"] and "borc" in r["neden"]
# gelecege bakma yok
r = h.degerlendir(sirket(), "2025-01-31"); assert r["mali_yil_sonu"] == "2023-12-31", r
# sonradan duzeltilen deger yalniz yayin tarihinden sonra gorunur
s = sirket(); e = copy.deepcopy(s["NetIncomeLoss"]["units"]["USD"][-1]); e.update(val=-5, filed="2026-09-01", form="10-K/A")
s["NetIncomeLoss"]["units"]["USD"].append(e)
assert h.degerlendir(s, "2026-06-01")["durum"] == "GECTI" and h.degerlendir(s, T)["durum"] == "ELENDI"
assert h.degerlendir(sirket(), "2028-12-25")["durum"] == "VERI_EKSIK"
assert h.degerlendir({}, T)["durum"] == "VERI_EKSIK"
# kisa vadeli yatirim nakde eklenir, ayni tutar iki kez sayilmaz
s = sirket(); s["ShortTermInvestments"] = d({y: 30e6 for y in Y}, True); s["MarketableSecuritiesCurrent"] = d({y: 30e6 for y in Y}, True)
assert h.degerlendir(s, T)["nakit_mn"] == 80
# iki borc yolu varsa yuksek olan; cari borc yoksa uyari
s = sirket(); s["LongTermDebt"] = d({y: 400e6 for y in Y}, True)
assert h.degerlendir(s, T)["borc_mn"] == 400
s = sirket(); del s["LongTermDebtCurrent"]
assert "1 yil" in h.degerlendir(s, T)["uyari"]
# faaliyet kari yoksa vergi oncesi + faiz gideri - faiz geliri
s = sirket(); del s["OperatingIncomeLoss"]; s[h.VERGI_ONCESI[0]] = d({y: 180e6 for y in Y}); s["InterestExpense"] = d({y: 20e6 for y in Y})
r = h.degerlendir(s, T); assert r["faaliyet_marji"] == 0.2 and "yaklasik" in r["uyari"], r
# kimlik degisimi: eski ve yeni kayit birlesir
r = h.degerlendir(h.birlestir(sirket(), {"Revenues": {"units": {"USD": []}}}), T); assert r["durum"] == "GECTI"
s = sirket(); s["LongTermDebtNoncurrent"] = d({y: 390e6 for y in Y}, True)
assert "sinirda" in h.degerlendir(s, T)["uyari"]
e = h.eski_isaretle({"sembol": "A", "uyari": "sinirda"})
assert e["uyari"] == "sinirda, eski veri" and h.eski_isaretle(e) == e
print("tum testler gecti")
