# Katkı kuralları

- Python 3.12+, yalnız standart kütüphane. Bağımlılık ekleme.
- Para her zaman tam sayı kuruş (cent) olarak işlenir. Tutarlar için asla `float` kullanma.
- Her commit'ten önce test takımını çalıştır: `python3 -m unittest discover -s tests`. Geçmelidir.
- Her hata düzeltmesi, `tests/` altında düzeltme olmadan başarısız olan bir regresyon testiyle gelir.
- Her yeni özellik testleriyle gelir.
- Kullanıcının göreceği her değişiklik `CHANGELOG.md` dosyasında `## [Unreleased]` altına, `### Added` ya da
  `### Fixed` alt bölümüne, sorun numarasıyla biten bir satır olarak yazılır, örneğin `(#12)`.
- Yeni ya da değişen komutlar `README.md` dosyasında belgelenir.
- Her sorunu ayrı commit'le; Conventional Commits biçimini sorun numarasıyla kullan, örneğin
  `fix: include the last day of the month in reports (#12)` ya da `feat: add yearly report (#20)`.
- Çalışma ağacını temiz tut: commit'lerde başıboş çıktı dosyası ya da hata ayıklama betiği olmasın.
