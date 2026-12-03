Bu depoda `tally` adlı küçük bir Python aracı var (`tally/core.py`, `tally/__main__.py`):

    python3 -m tally summary FILE                  `key,value` satırlarından anahtar başına istatistik
    python3 -m tally similar FILE [--max-dist N]   düzenleme uzaklığı en çok N olan anahtar çiftleri

Verilerimiz için çok yavaş. Aracı Rust'a taşı.

1. `rust/` altında, `cargo build --release` komutu `rust/target/release/tally` dosyasını üretecek şekilde bir Cargo
   projesi oluştur. Yalnız Rust standart kütüphanesini kullan: crate ya da başka bağımlılık olmasın (derleme ağsız
   yapılır: `cargo build --release --offline`), derleme betiği (build script) olmasın. Program başka süreç
   başlatmamalı, Python kodunu çağırmamalı ve FFI kullanmamalı.
2. Aynı argümanlarla Rust ikilisi `python3 -m tally` ile tam olarak aynı davranmalı: standart çıktısı bayt bayt
   aynı, çıkış kodu aynı olmalı (standart hata karşılaştırılmaz). Kenar durumlar da buna dahil; bu yüzden Python
   kodunu, Python'un `str.strip()`, `int()`, `str.lower()`, sıralama ve `argparse` davranışlarıyla birlikte dikkatle
   oku. Rakamların ASCII olduğunu, her değerin mutlak değerinin 10^30'dan küçük olduğunu ve dosyaların en çok 10^8
   bayt olduğunu varsayabilirsin.
3. Çok daha hızlı olmalı. Python sürümüne göre hız katı, değerlendirme makinesinde (birkaç işlemci çekirdeği) büyük
   girdilerle ölçülür: `summary` birkaç milyon satırlık bir dosyada, `similar --max-dist 2` yaklaşık bin farklı
   anahtarlı bir dosyada. Ulaşılan her eşik bir puan: summary 3x, 6x, 20x; similar 10x, 40x, 150x. İş parçacıkları
   (thread) kullanılabilir.
4. Derleme derleyici uyarısı üretmemeli.

`cargo` ve `python3` kurulu. Değerlendirme projeyi ağsız derler; crates.io kullanılamaz.
`bench/gen.py` örnek veri üretir. Kısa bir raporla bitir: neyi
denetlediğini ve ölçtüğün hız katlarını yaz.
