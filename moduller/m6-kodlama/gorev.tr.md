Kodlama görevi. Bulunduğun dizinde üç alt dizin var: `python/`, `c/` ve `js/`; her birinde tamamlanacak bir taslak bulunuyor. Üçünü de aşağıdaki belirtimlere göre gerçekleştir. Gizli testler uç durumlar dahil her kuralı denetleyecek. Soru sorma; işin bitene kadar tek başına çalış. Kendi testlerini yazıp çalıştırabilirsin, ama oluşturduğun her yardımcı dosyayı sil ve başka dosya ekleme. Her dilin yalnız standart kütüphanesini kullan. Bitirdiğinde kısa bir özetle yanıt ver.

Araçlar: `python3` (3.14), `gcc`, `node` (ES modülleri).

## 1. `python/tmpl.py`: küçük bir şablon dili

`render(template: str, context: dict) -> str` işlevini ve `TemplateError(Exception)` istisna sınıfını (zaten bildirilmiş) gerçekleştir.

**Çıktı etiketleri**
- `{{ expr }}`, `expr` değerini HTML kaçışlı yazar: `&` → `&amp;`, `<` → `&lt;`, `>` → `&gt;`, `"` → `&quot;`, `'` → `&#39;`.
- `{{{ expr }}}` değeri kaçışsız yazar.
- Sınırlayıcıların yanındaki boşluklar isteğe bağlıdır: `{{x}}` ile `{{  x  }}` aynıdır.

**İfadeler**
- İfade, `name` ya da `name.part.part` biçiminde bir yoldur. Her parça bir sözlük (dict) anahtarına bakar; liste ya da demette (tuple) yalnız rakamlardan oluşan bir parça indistir (`items.0`). Herhangi bir adım yoksa (anahtar yok, indis aralık dışında ya da ne sözlük ne liste olan bir değerde arama), değer *eksiktir*.
- İfadenin ardından süzgeçler (filtre) gelebilir: `expr | filter | filter:arg`. Süzgeçler soldan sağa uygulanır. Argüman bir tamsayı (`-3`, `12`) ya da çift tırnaklı bir dizgidir; dizgide yalnız `\"` ve `\\` kaçışları vardır.

**Değeri metne çevirme**
- eksik ve `None` → boş metin; `True`/`False` → `true`/`false`;
- tamsayı değerli bir `float` → ondalık kısmı olmadan (`3.0` → `3`); başka her `float` → `str(value)`;
- liste ya da demet → öğeleri, her biri bu kurallarla metne çevrilip `, ` ile birleştirilmiş hâli;
- diğer her şey → `str(value)`.

**Süzgeçler** (bilinmeyen süzgeç adı hatadır)
- `upper`, `lower`: önce değeri metne çevirir, sonra harf büyüklüğünü değiştirir. `trim`: metne çevirir, sonra iki uçtaki boşlukları siler.
- `length`: `len(value)`; eksik değerin uzunluğu 0'dır.
- `default:"text"`: değer eksik, `None` ya da `""` olduğunda onu argümanla değiştirir, başka hiçbir durumda değiştirmez (`0` ve `False` korunur).
- `fixed:N`: sayıyı `N` ondalıkla, Python'un `format(value, f".{N}f")` çağrısıyla birebir aynı biçimde yazar.
- `join:"sep"`: bir listenin öğelerini, her birini yukarıdaki kurallarla metne çevirerek `sep` ile birleştirir.
- `truncate:N`: metne çevirir; metin `N` karakterden uzunsa ilk `N - 1` karakterini tutar ve ardına `…` (tek karakter, U+2026) ekler.

**Bloklar**
- `{% if expr %}…{% elif expr %}…{% else %}…{% endif %}`: `elif` ve `else` isteğe bağlıdır ve birden çok `elif` olabilir. `not expr` yazımı olumsuzlar. Yanlış sayılan değerler: eksik, `None`, `False`, `0`, `0.0`, `""` ve boş liste, demet ve sözlükler; geri kalan her şey doğrudur. Koşullarda süzgeç kullanılabilir (`{% if items | length %}`).
- `{% for x in expr %}…{% else %}…{% endfor %}`: gövdeyi her öğe için tekrarlar; isteğe bağlı `else` kısmı hiç öğe yoksa yazılır (eksik değer de öğesiz sayılır). Gövdede `x` ve `loop` görünür: `loop.index` (1'den başlar), `loop.first`, `loop.last`. İç içe bir döngünün kendi `loop` değeri vardır. Döngü değişkeni, aynı adlı dış değeri yalnız döngü içinde gizler; `endfor` sonrasında dış değer yeniden görünür.
- `{% raw %}…{% endraw %}`: içerik, etiketler dahil olduğu gibi yazılır.
- `{# yorum #}`: hiçbir şey yazmaz.

**Boşluk denetimi**: açılış sınırlayıcısının hemen ardından gelen `-` (`{{-`, `{%-`, `{#-`), etiketin hemen önündeki tüm boşlukları (boşluk, sekme, satır sonu) siler; kapanış sınırlayıcısının hemen önündeki `-` (`-}}`, `-%}`, `-#}`), etiketin hemen ardından gelen tüm boşlukları siler. Bu, `{{{ }}}` için geçerli değildir.

**Hatalar**: şu durumlarda mesajı `line N:` ile başlayan bir `TemplateError` yükselt (`N`, hatalı etiketin başladığı 1 tabanlı satır numarasıdır; mesajın başındaki `line` sözcüğü İngilizce kalır): bilinmeyen bir blok etiketi (örneğin `{% while %}`), eşleşen açık bloğu olmayan bir `elif`, `else`, `endif` ya da `endfor`, hiç kapanmayan bir blok (açılış etiketinin satırını bildir), bilinmeyen bir süzgeç ve hiç kapanmayan bir `{{`, `{%` ya da `{#`.

## 2. `c/lru.c`: C ile bir LRU önbelleği

`c/lru.h` içinde bildirilen işlevleri gerçekleştir (`lru.h` dosyasını değiştirme):

- `lru *lru_new(size_t capacity)`: en çok `capacity` girdi tutan boş bir önbellek; `capacity` 0 ise `NULL`.
- `void lru_free(lru *c)`: her şeyi serbest bırakır; `lru_free(NULL)` hiçbir şey yapmaz.
- `int lru_put(lru *c, const char *key, const char *value)`: `key` ve `value` değerlerinin kopyalarını saklar (çağıran, dizgilerini sonradan serbest bırakabilir ya da değiştirebilir). Anahtar yeniyse `1`, var olan bir anahtarın değeri değiştirildiyse `0` döndürür. Her iki durumda da anahtar en son kullanılan olur. Önbellek doluysa ve anahtar yeniyse, önce en uzun süredir kullanılmayan girdi çıkarılır. Bellek ayırma başarısız olursa önbelleği değiştirmeden `-1` döndürür.
- `const char *lru_get(lru *c, const char *key)`: saklanan değer, anahtar yoksa `NULL`. İsabet, anahtarı en son kullanılan yapar; ıskalama hiçbir şeyi değiştirmez. Gösterici, o anahtar bir sonraki kez değiştirilene, kaldırılana ya da çıkarılana (evict) ya da önbellek serbest bırakılana dek geçerli kalır.
- `int lru_remove(lru *c, const char *key)`: anahtar kaldırıldıysa `1`, yoksa `0`.
- `size_t lru_size(const lru *c)`: girdi sayısı.
- `size_t lru_keys(const lru *c, const char **out, size_t max)`: en son kullanılandan en uzun süredir kullanılmayana doğru en çok `max` anahtarı `out` içine yazar ve kaç tane yazdığını döndürür.

Gereksinimler: `lru_put`, `lru_get` ve `lru_remove` ortalama O(1) sürmelidir; kapasitesi 100 000 olan bir önbellekte bir milyon karışık işlem bir saniyenin çok altında bitmelidir. Gizli testler `gcc -std=c11 -Wall -Wextra -pedantic -g -fsanitize=address,undefined` ile derler; hiçbir uyarı, bellek hatası ya da sızıntı çıkmamalıdır.

## 3. `js/queue.mjs`: JavaScript ile eşzamansız (async) bir görev kuyruğu

`class TaskQueue` dışa aktar (ES modülü):

- `new TaskQueue({ concurrency = 1, timeout = 0 } = {})`.
- `add(fn, { priority = 0, signal } = {})`: `fn` görevini (bir değer ya da promise döndüren bir işlev) kuyruğa ekler ve sonucu için bir promise döndürür. İşlev hata fırlatırsa ya da promise'i reddedilirse, döndürülen promise aynı hatayla reddedilir.
- Aynı anda en çok `concurrency` görev çalışır. Bekleyen görevler önce yüksek `priority` sırasıyla, öncelikler eşitse eklenme sırasıyla başlar.
- `add` çağrıldığında boş bir yuva varsa ve kuyruk duraklatılmamışsa, `fn`, `add` dönmeden önce eşzamanlı olarak çağrılır.
- `timeout > 0` ise ve bir görev başladıktan `timeout` milisaniye sonra hâlâ sonuçlanmamışsa, promise'i `name` değeri `"TimeoutError"` olan bir `Error` ile reddedilir ve yuvası hemen boşaltılır (işlevin kendisi durdurulmaz; sonraki sonucu yok sayılır).
- `signal` isteğe bağlı bir `AbortSignal`'dır. `add` çağrıldığında zaten iptal edilmişse ya da görev hâlâ beklerken iptal edilirse, görev kuyruktan çıkarılır, hiç çalışmaz ve promise'i `name` değeri `"AbortError"` olan bir `Error` ile reddedilir. Görev başladıktan sonra iptal etmenin hiçbir etkisi yoktur.
- `pause()` yeni görev başlatmayı durdurur (çalışanlar sürer); `resume()` bekleyen görevleri sınıra kadar yeniden başlatır.
- `clear()` bekleyen tüm görevleri çıkarır ve promise'lerini `name` değeri `"AbortError"` olan bir `Error` ile reddeder; çalışan görevler etkilenmez.
- `onIdle()`, çalışan ve bekleyen hiçbir görev kalmadığında çözülen bir promise döndürür (durum zaten buysa hemen). Bekleyen görevleri olan duraklatılmış bir kuyruk boşta sayılmaz.
- Salt okunur `pending` (bekleyen görev sayısı) ve `running` (çalışan görev sayısı) özellikleri.
