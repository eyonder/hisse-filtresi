import datetime as dt
import gundem
import haberler as h

assert list(h.KELIMELER) == [t[0] for t in gundem.TEMALAR]
simdi = dt.datetime(2026, 12, 28, 9, 0, tzinfo=dt.timezone.utc)
oge = lambda b, z, u="https://a.example/1": f"<item><title>{b}</title><link>{u}</link><pubDate>{z}</pubDate></item>"
xml = "<rss><channel>" + oge("Oil jumps as Fed meets", "Mon, 28 Dec 2026 08:00:00 GMT") \
    + oge("Old story", "Mon, 21 Dec 2026 08:00:00 GMT") + oge("Bad link", "Mon, 28 Dec 2026 08:00:00 GMT", "javascript:x") \
    + oge("Toward a softer landing", "Mon, 28 Dec 2026 03:00:00 -0500") + oge("No date", "") + "</channel></rss>"
s = h.ayikla(xml, "X", simdi)
assert [x["baslik"] for x in s] == ["Oil jumps as Fed meets", "Toward a softer landing"], s
assert s[0]["konular"] == ["Petrol arzı / Hürmüz", "Fed ve faiz"] and s[1]["konular"] == [], s
assert len(h.birlestir([s, s])) == 2
ask = h.KELIMELER["Askeri gerilim"]
assert h.re.search(ask, "U.S. launched a ‘precision strike’ against Cuba", h.re.I)
assert not h.re.search(ask, "Rail workers vote to strike", h.re.I)
print("haber testleri gecti")
