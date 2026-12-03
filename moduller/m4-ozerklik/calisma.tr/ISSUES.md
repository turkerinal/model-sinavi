# Açık sorunlar

## #12 Aylık rapordaki toplamlar yanlış

Bildiren: Selin

> `python3 -m ledger report sample.csv --month 2026-03` komutunu çalıştırdım, toplamlar banka ekstremle uyuşmuyor.
> Yemek (food) toplamı bir kuruş farklı, 31 Mart'taki sinema biletim ise raporda hiç yok.

## #13 Büyük/küçük harfi farklı kategoriler ayrı raporlanıyor

Bildiren: Mert

> Bir satıra `Food`, başka bir satıra `food` yazınca rapor iki ayrı kategori gösteriyor.
> Kategoriler büyük/küçük harfe bağlı olmamalı; raporda küçük harfle gösterilsinler.
> Türkçede de aynı sorun var: `İçecek` ile `içecek` aynı kategori olmalı ve `içecek` olarak gösterilmeli.

## #14 CSV olarak dışa aktarma

İsteyen: Selin

> `export-json` gibi çalışan (aynı argümanlar ve aynı alanlar) ama sonucu başlık satırlı CSV olarak yazan bir
> `export-csv` komutu istiyorum; böylece sonucu bir hesap tablosunda açabilirim.
