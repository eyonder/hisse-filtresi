# hisse-filtresi

S&P 500 şirketlerini SEC EDGAR verisiyle borç, serbest nakit akışı ve kârlılığa göre eler.
Çıktı bir aday listesidir, al/sat sinyali veya yatırım tavsiyesi değildir.

## Çalıştırma

Python 3.9+ yeterli, ek paket gerekmez.

```
python hisse_filtresi.py --eposta sen@ornek.com --semboller AAPL,MSFT
python hisse_filtresi.py --eposta sen@ornek.com
python hisse_filtresi.py --eposta sen@ornek.com --tarih 2023-06-30
```

SEC, isteklerde iletişim e-postası ister. Sonuç `sonuclar.csv` dosyasına yazılır.

Test: `python test_filtre.py` ve `python test_gundem.py`

## Otomatik güncelleme

`.github/workflows/guncelle.yml` pazartesi-cumartesi sabahları çalışır: `izleme_listesi.csv`
içindeki şirketleri tarar, makro ve gündem verisini `veri/` altına yazar ve siteyi yayınlar.
Şirket eklemek için `izleme_listesi.csv` dosyasına satır ekle.

Kaynaklar: SEC EDGAR, FRED, GDELT, Wikimedia. Hiçbiri anahtar istemez,
ama SEC gerçek bir iletişim e-postası ister. Bunu `SEC_EPOSTA` adıyla repo gizli değişkeni olarak ekle
(Settings > Secrets and variables > Actions). Eklenmezse SEC taraması atlanır.
Sektör yönleri varsayımdır; `veri/gecmis.csv` ileride sınanabilmeleri için birikir.

## RADAR

`radar.json` tema izleme listesidir (metinler elle yazılır, tarihlidir). `radar.py` listedeki ABD
hisseleri için SEC'ten gelir büyümesi, hisse sayısı artışı ve nakit ölçülerini hesaplar.

## Fiyat riski

`piyasa.py`, `TIINGO_KEY` gizli değişkeni varsa son bir yılın oynaklık ve korelasyonunu
`veri/risk.json` dosyasına yazar (ham fiyat yayınlanmaz). Anahtar yoksa SEPET ekranı
hisse oynaklığını varsayım olarak gösterir.

## Haberler

`haberler.py` yayıncı RSS akışlarından son başlıkları `veri/haberler.json` dosyasına yazar
(`.github/workflows/haber.yml`, iki saatte bir). Akışlar kişisel okuma içindir.

## Eşikler

Dosyanın başındaki sabitlerdir; başlangıç değerleridir, doğrulanmamıştır.

- Son 5 yılın en az 4'ünde pozitif serbest nakit akışı
- Net borç / ortalama serbest nakit akışı en fazla 4
- Net kâr pozitif, faaliyet marjı en az %10

## Bilinen sınırlar

- Şirketler SEC'e farklı etiketler kullanır; `uyari` sütunu yaklaşık hesapları gösterir.
- `--tarih` sonraki raporları gizler, ama şirket listesi bugünküdür (hayatta kalma yanlılığı).
- Finans ve gayrimenkul sektörleri kapsam dışıdır.
- Değerleme (fiyatın pahalı olup olmadığı) hesaba katılmaz.
