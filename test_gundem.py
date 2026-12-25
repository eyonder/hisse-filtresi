import gundem as g
assert g.fred_oku("observation_date,X\n2026-01-01,.\n2026-01-02,4.5\n") == [("2026-01-02", 4.5)]
assert g.yillik_degisim([("2025-01-01", 100.0), ("2026-01-01", 103.0)]) == [("2026-01-01", 3.0)]
o = g.makro_ozet("X", "x", "%", [("2026-01-01", 4.0), ("2026-06-01", 4.5)])
assert o["degisim_3ay"] == 0.5
assert g.yogunluk([1, 2] * 20 + [1.5] * 3) == 0 and g.yogunluk([1, 2] * 20 + [4] * 3) == 5
assert [g.seviye(x) for x in (0, 1.2, 3)] == ["NORMAL", "ARTIYOR", "YUKSEK"]
e = g.etkiler([{"sembol": "XOM", "sektor": "Energy"}], [{"ad": "P", "seviye": "YUKSEK", "sektorler": {"Energy": "+"}},
    {"ad": "Q", "hata": "x", "sektorler": {"Energy": "-"}}])
assert e == [{"sembol": "XOM", "temalar": [{"tema": "P", "yon": "+", "seviye": "YUKSEK"}]}]
print("gundem testleri gecti")
