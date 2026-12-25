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

Test: `python test_filtre.py`

## Eşikler

Dosyanın başındaki sabitlerdir; başlangıç değerleridir, doğrulanmamıştır.

- Son 5 yılın en az 4'ünde pozitif serbest nakit akışı
- Net borç / ortalama serbest nakit akışı en fazla 4
- Net kâr pozitif, faaliyet marjı en az %10

## Bilinen sınırlar

- Mantık yapay veriyle test edildi; gerçek SEC verisiyle henüz doğrulanmadı.
- `--tarih` sonraki raporları gizler, ama şirket listesi bugünküdür (hayatta kalma yanlılığı).
- Finans ve gayrimenkul sektörleri kapsam dışıdır.
- Değerleme (fiyatın pahalı olup olmadığı) hesaba katılmaz.
