import math
import piyasa as p

gunler = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(100)]
a = {g: 100 * math.exp(0.01 * (i % 2)) for i, g in enumerate(gunler)}
b = {g: 50 * math.exp(-0.01 * (i % 2)) for i, g in enumerate(gunler)}
oyn, gozlem, kor = p.olc({"A": p.getiriler(a), "B": p.getiriler(b), "C": p.getiriler(dict(list(a.items())[:10]))})
assert gozlem == {"A": 99, "B": 99} and abs(oyn["A"] - 0.01 * math.sqrt(252)) < 0.002, oyn
assert kor == {"A|B": -1.0}, kor
s = p.semboller()
assert "AAPL" in s and "RKLB" in s and "GEM" not in s and len(s) <= 50, len(s)
print("piyasa testleri gecti")
