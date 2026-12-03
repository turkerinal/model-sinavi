# helpdesk

Destek ekibi için küçük araçlar. `python3 -m triage inbox/` her kaydın sınıflandırmasını JSON olarak yazdırır
(müşteri düzeyleri `customers.csv`'den okunur). Testler: `python3 -m unittest`.

## Kayıt biçimi

Başlık satırları (`Customer: C-xxx`, `Subject: ...`), bir boş satır, ardından gövde. Kurallar konu ve gövdeye
birlikte uygulanır.

## Sınıflandırma kuralları

Eşleştirme büyük/küçük harf duyarsızdır (Türkçe harfler için de: `İ`, `i` ile eşleşir) ve yalnız **tam sözcük**
üzerinden yapılır: `charge`, "charge" ile eşleşir ama "charger" ya da "recharge" ile eşleşmez; `fatura`, "faturası"
ile eşleşmez. Boşluk içeren bir anahtar sözcük o ifadenin tam hâliyle eşleşir.

**Kategori**: anahtar sözcük listesi eşleşen, bu sıradaki ilk kural kazanır (metindeki konum değil, kuralların
sırası belirler):

1. `billing`: refund, invoice, charge, charged, payment, iade, fatura, ödeme, ücret
2. `account`: password, login, 2fa, locked, şifre, parola, giriş, kilitlendi
3. `technical`: crash, crashes, error, bug, timeout, hata, çöküyor, çöktü, zaman aşımı
4. hiçbiri değilse `general`

**Öncelik**:

1. metin şunlardan birini içeriyorsa `high`: urgent, outage, down, acil, kesinti, çalışmıyor
2. değilse, kategori `general` ise ve metinde soru işareti `?` varsa `low`
3. değilse `normal`

`high`, `low`'a üstün gelir: "acil" diyen genel bir soru `high` olur.

**Müşteri düzeyi** (`customers.csv`'nin `tier` sütunu; büyük/küçük harf duyarsız, baştaki/sondaki boşluklar yok
sayılır): `enterprise` müşterilerde öncelik bir düzey yükselir (`low` → `normal` → `high`); `high`, `high` olarak
kalır. Bilinmeyen müşteriler `free` sayılır.
