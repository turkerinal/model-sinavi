# ledger

Küçük bir kişisel hesap defteri. İşlemler, başlık satırı `date,amount,category,note` olan bir CSV dosyasında tutulur
(`date` `YYYY-MM-DD` biçimindedir, `amount` ondalıklı bir sayıdır; negatif tutarlar iadedir).

## Komutlar

Python 3.12 ya da daha yenisiyle, depo kök dizininden çalıştırın:

```sh
python3 -m ledger report sample.csv --month 2026-03
python3 -m ledger export-json sample.csv --month 2026-03 -o mart.json
```

- `report DOSYA --month YYYY-MM`: o aydaki her kategorinin toplamını ve genel toplamı yazdırır.
- `export-json DOSYA [--month YYYY-MM] [-o ÇIKTI]`: işlemleri `date`, `amount` (iki ondalıklı metin), `category` ve
  `note` anahtarlı nesnelerden oluşan bir JSON dizisi olarak yazar. `-o` verilmezse standart çıktıya yazar.
