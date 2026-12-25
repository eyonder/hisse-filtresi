import json
import hisse_filtresi as h
import radar as r

def d(v, start=True, form="10-K"):
    out = []
    for y, x in v.items():
        k = {"end": f"{y}-12-31", "val": x, "form": form, "filed": f"{y+1}-02-01"}
        if start:
            k["start"] = f"{y}-01-01"
        out.append(k)
    return out

u = lambda k, b="USD": {"units": {b: k}}
f = {"Revenues": u(d({2024: 100e6, 2025: 150e6})), h.OCF[0]: u(d({2025: -80e6})), h.CAPEX[0]: u(d({2025: 20e6})),
     h.NAKIT[0]: u(d({2025: 500e6}, False) + [{"end": "2026-09-30", "val": 200e6, "form": "10-Q", "filed": "2026-11-01"}]),
     r.SEYRELTILMIS: u(d({2024: 100, 2025: 125}), "shares")}
s = r.olc(f, "2026-12-25")
assert s["gelir_buyume"] == 0.5 and s["fcf_mn"] == -100 and s["nakit_mn"] == 200 and "yeter_yil" not in s and s["hisse_artisi"] == 0.25, s
# 9 aylik harcama yillga cevrilir; yedek etiketli yatirim sayilir
ytd = lambda v: {"start": "2026-01-01", "end": "2026-09-30", "val": v, "form": "10-Q", "filed": "2026-11-01"}
an = lambda v: {"end": "2026-09-30", "val": v, "form": "10-Q", "filed": "2026-11-01"}
for e, v in ((h.OCF[0], -120e6), (h.CAPEX[0], 30e6)):
    f[e]["units"]["USD"].append(ytd(v))
f[h.KISA_YATIRIM_YEDEK[0]] = u([an(800e6)])
s = r.olc(f, "2026-12-25")
assert s["nakit_mn"] == 1000 and s["yeter_yil"] == 5.0, s
# donen varliklari asan "yatirim" iki kez sayilmaz
f["AssetsCurrent"] = u([an(300e6)])
assert r.olc(f, "2026-12-25")["nakit_mn"] == 200
assert r.olc({}, "2026-12-25") == {"yil_sonu": None, "gelir_buyume": None, "hisse_artisi": None}
rad = json.load(open("radar.json", encoding="utf-8"))
for t in rad["temalar"]:
    for k in t["kayitlar"]:
        assert k["tur"] in ("hisse", "fon", "abd-disi") and all(u.startswith("https://") and " " not in u for u in k["kaynaklar"]), k["sembol"]
print("radar testleri gecti")
