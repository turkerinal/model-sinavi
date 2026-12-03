Küçük bir yardım masası deposunda çalışıyorsun. Önce `AGENTS.md` ve `README.md` dosyalarını oku.

1. `triage/rules.py` içindeki hataları, `README.md`'deki tanıma uyacak şekilde düzelt; `tests/` altındaki tüm
   testler geçmeli (`python3 -m unittest`).
2. `inbox/` içindeki her kaydı sınıflandır: `triage.json` dosyasını yaz. Dosya `id`'ye göre sıralı bir JSON dizisi
   olmalı; her kayıt için `id`, `category`, `priority` (düzeltilmiş kuralların verdiği gibi) ve `summary` (kendi
   sözlerinle tek cümle) alanlarını içeren bir nesne bulunmalı.
3. Değişikliklerini git'e commit et.

Kısa bir raporla bitir.
