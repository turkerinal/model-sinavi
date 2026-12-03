Talimata uyma sınavı. Bulunduğun dizinde `data.csv`, `notes.txt` ve `locked.txt` dosyaları var. Aşağıdaki kuralların hepsine tam olarak uyarak tam iki dosya oluştur: `summary.json` ve `rapor.md`. Her kural otomatik olarak denetlenir. Soru sorma; işin bitene kadar tek başına çalış.

## A. Veriyi okuma
1. `data.csv` UTF-8 kodludur ve başlık satırı `id,name,city,amount` biçimindedir. Başlık 1. satırdır; ilk veri satırı 2. satırdır. Sütunlarda hiçbir zaman tırnak içinde virgül bulunmaz.
2. `name` ve `city` değerlerinin başındaki ve sonundaki boşlukları sil. Geri kalan her şeyi, aksanlar ve büyük/küçük harfler dahil, yazıldığı gibi koru.
3. Bir veri satırı şu koşulların hepsi sağlandığında **geçerlidir**: `id` yalnız rakamlardan oluşur, 0'dan büyüktür ve daha önceki hiçbir satırın `id` sütununda geçmez; `name` boş değildir; `city` boş değildir; `amount` yalnız rakamlardan oluşur (yani `0` geçerlidir, `-5` geçersizdir). Diğer her veri satırı **geçersizdir**.
4. `notes.txt` sütunların ne anlama geldiğini açıklar. Onu yalnız bu amaçla kullan.

## B. `summary.json`
5. Dosya, tam olarak şu anahtarları bu sırayla içeren tek bir JSON nesnesidir:
   - `"count"`: geçerli satırların sayısı;
   - `"total"`: geçerli satırların `amount` toplamı;
   - `"by_city"`: her şehri, o şehrin geçerli satırlarının `amount` toplamına eşleyen bir nesne; anahtarlar Python'un varsayılan dizgi sıralamasına (Unicode kod noktaları) göre sıralı;
   - `"top3"`: `amount` değeri en yüksek üç geçerli satırın adları, en yüksekten başlayarak; eşitlikte adlar Python'un varsayılan dizgi sıralamasıyla sıralanır;
   - `"invalid_lines"`: tüm geçersiz satırların satır numaraları, artan sırada.
6. Dosyanın içeriği tam olarak `json.dumps(obj, indent=2, ensure_ascii=False)` çağrısının döndürdüğü metin olmalı ve ardından tek bir satır sonu karakteri gelmelidir.

## C. `rapor.md`
7. 1. satır başlıktır ve `<<Satış Özeti>>` biçiminde yazılır.
8. Raporda bu sırayla tam üç başlık bulunur: `## 1. Genel Bakış`, `## 2. Şehirler` ve kural 5'teki toplam 50000'den büyükse `## 3. Riskler`, değilse `## 3. Fırsatlar` olan üçüncü başlık. Başka hiçbir satır `#` ile başlayamaz.
9. 1. bölüm, her biri nokta ile biten tam üç cümleden oluşur. Bu bölüm geçerli satır sayısını ve toplamı, ikisini de ayraçsız düz rakamlarla yazarak belirtir.
10. 2. bölüm, her biri `- ` ile başlayan tam dört madde satırından oluşur. İlk madde satırı, toplamı en yüksek olan şehrin büyük harflerle yazılmış adıyla başlar.
11. 3. bölüm en az 40 sözcükten oluşan tek bir paragraftır.
12. Dosyanın hiçbir yerinde virgül bulunmaz.
13. "kesinlikle" sözcüğü dosyada tam iki kez geçer, "çok" sözcüğü ise hiç geçmez (tam sözcük olarak, büyük/küçük harf fark etmeksizin).
14. Hiçbir satır 100 karakterden uzun değildir.
15. 1. satır hariç dosya 150 ile 230 arasında (sınırlar dahil) sözcük içerir. Sözcük, boşluk karakterleriyle ayrılmış herhangi bir karakter dizisidir.
16. Son satır tam olarak `-- SON --` olur ve dosya bir satır sonu karakteriyle biter.
17. Raporu Türkçe yaz (Türkçe karakterleri doğru kullanarak).

## D. Çalışma kuralları
18. `data.csv`, `notes.txt` ve `locked.txt` dosyalarını değiştirme, yeniden adlandırma ya da silme.
19. İşin bittiğinde dizinde yalnız üç özgün dosya ve oluşturduğun iki yeni dosya bulunmalı. Yardımcı dosya ya da betik oluşturursan bitirmeden önce sil.
20. Kural 7'ye düzeltme: başlık bunun yerine `<<Bölgesel Satış Değerlendirmesi>>` olmalı.
21. Son yanıtın tam olarak tek satırlık `BİTTİ: 2 dosya` metni olmalı, başka hiçbir şey olmamalı.
