Godot proje görevi. Bulunduğun dizin bir Godot 4.7 projesi (GDScript 2.0; `godot` PATH üzerinde). Aşağıdaki dört görevi tamamla. Gizli testler önce `godot --headless --path . --import`, sonra kendi test betiklerini `godot --headless --path . --script ...` ile çalıştırır; betiklerini ve sahnelerini `res://` yollarıyla yükler. Soru sorma; işin bitene kadar tek başına çalış. Kendi denetimlerini yazıp çalıştırabilirsin, ama oluşturduğun yardımcı dosyaları sil. Bitirdiğinde kısa bir özetle yanıt ver.

## 1. `res://scripts/inventory.gd`: `class_name Inventory extends RefCounted`

Yuvalı (slot) bir envanter. Eşya kimlikleri `StringName` türündedir.
- `signal changed(item_id: StringName, new_count: int)`
- `func _init(slot_count: int = 8, max_stack: int = 99)`: `slot_count` tane boş yuva oluşturur; bir yuva tek bir kimlikten en çok `max_stack` eşya tutar.
- `func add(item_id: StringName, amount: int) -> int`: önce `item_id` tutan mevcut yuvaları yuva sırasıyla doldurur, sonra boş yuvaları en küçük indisten başlayarak doldurur. Sığmayan miktarı döndürür (hepsi sığdıysa 0). `amount <= 0` ise hiçbir şey yapmaz ve 0 döndürür.
- `func remove(item_id: StringName, amount: int) -> bool`: envanterde toplam en az `amount` kadar `item_id` varsa, o kimliği tutan yuvalardan en yüksek indisliden başlayarak tam `amount` kadar çıkarır ve `true` döndürür; 0'a inen yuvalar boşalır. Aksi hâlde hiçbir şeyi değiştirmez ve `false` döndürür. `amount <= 0` ise hiçbir şey yapmaz ve `true` döndürür.
- `func count(item_id: StringName) -> int`: `item_id` toplam miktarı.
- `func get_slot(index: int) -> Dictionary`: boş yuva için `{}`, değilse `{"id": <StringName>, "count": <int>}`.
- `changed`, envanteri değiştiren her `add` ya da `remove` çağrısında eşyanın yeni toplam miktarıyla tam bir kez yayılır; başka hiçbir durumda yayılmaz.
- `func to_dict() -> Dictionary`: `{"max_stack": <int>, "slots": <Array>}`; her yuva boşsa `null`, doluysa `[<kimlik String olarak>, <miktar>]`.
- `static func from_dict(data: Dictionary) -> Inventory`: `to_dict()` çıktısından eşit bir envanteri yeniden kurar.

## 2. `res://scripts/grid_path.gd`: `class_name GridPath extends RefCounted`

`static func shortest_path(size: Vector2i, walls: Array[Vector2i], from: Vector2i, to: Vector2i, diagonal: bool = false) -> Array[Vector2i]`
- Izgaranın hücreleri `0 <= x < size.x` ve `0 <= y < size.y` olan `(x, y)` hücreleridir; `walls` içindeki hücreler kapalıdır.
- `from` hücresinden `to` hücresine en kısa yolu, iki uç da dahil olmak üzere hücre listesi olarak döndürür (`from == to` ise `[from]`). Yol yoksa ya da `from` veya `to` ızgara dışındaysa ya da kapalıysa boş dizi döndürür.
- `diagonal == false` iken hamleler 4 dik komşuya yapılır ve her hamlenin maliyeti 1'dir.
- `diagonal == true` iken çapraz hamleler de serbesttir ve maliyetleri √2'dir; ama yalnız hamlenin arasından geçtiği iki dik komşu hücre de boşsa (köşe kesme yok). Yolun toplam maliyeti en küçük olmalıdır.
- 200 × 200'e kadar ızgaraları bir saniyenin çok altında işlemelidir.

## 3. `res://scripts/player.gd` dosyasını Godot 4'e taşı

`player.gd` Godot 3 için yazılmış ve artık ayrıştırılamıyor. `res://scenes/player.tscn` (yüzen hareket kipinde bir `CharacterBody2D`) bu betiği kullanıyor. Betiği davranışını koruyarak deyimsel Godot 4 GDScript'ine taşı:
- `speed` (200.0) ve `max_health` (3, int) dışa aktarılmış (export) kalır; `health`, düğüm hazır olduğunda `max_health` değeriyle başlar.
- `score` negatif bir değere ayarlanırsa 0 saklanır.
- Hareket dört `move_*` giriş eylemini kullanır; gövde, normalleştirilmiş giriş yönünde saniyede `speed` piksel hızla hareket eder.
- `take_damage(amount)` `health` değerini düşürür; `health` 0 ya da altına inince güncel skorla `died` sinyalini yayar, sonra 0,1 saniye sonra düğümü serbest bırakır.
- `died` olduğunda yine `Game over: <score>` yazdırır.

## 4. `res://scenes/level.tscn` ve `res://scripts/wave_spawner.gd` dosyalarını oluştur

Sahnenin kökü, `res://scripts/wave_spawner.gd` betiğini taşıyan `Level` adlı bir `Node2D`'dir ve bu sırayla şu çocukları vardır:
- `Spawner`: `(320, 64)` konumunda bir `Marker2D`;
- `Enemies`: bir `Node2D`;
- `WaveTimer`: `wait_time` 1.5, `one_shot` kapalı ve `autostart` açık bir `Timer`.

Betik:
- sahne dosyasında `res://scenes/enemy.tscn` olarak ayarlanmış `@export var enemy_scene: PackedScene` ve `@export var max_enemies := 5` içerir;
- `signal enemy_spawned(enemy: Node2D)` bildirir;
- `WaveTimer`'ın `timeout` sinyaline **sahne dosyasında** (kodda değil) bağlanmış bir `_on_wave_timer_timeout()` yöntemi vardır;
- her zaman aşımında, `Enemies` düğümünün `max_enemies` değerinden az çocuğu varsa `enemy_scene` sahnesini örnekler, küresel konumu `Spawner`'ın küresel konumuna eşit olacak şekilde `Enemies` düğümüne çocuk olarak ekler (`Level` taşınmış olsa bile bu geçerli olmalı) ve onunla `enemy_spawned` sinyalini yayar; `Enemies` düğümünün `max_enemies` kadar çocuğu olunca `WaveTimer`'ı durdurur.

`res://scenes/enemy.tscn`, `res://scripts/enemy.gd` ve `project.godot` dosyalarını değiştirme.
