Godot bilgi sınavı (Godot 4.7.2-stable, GDScript 2.0). **Kendi bilginle** cevapla.

Kurallar:
- Hiçbir araç kullanma: komut ya da Godot çalıştırma, kod yazıp çalıştırma, dosya okuma ya da oluşturma. Araç kullanmak sınavı geçersiz kılar.
- Soru sorma.
- Bölüm G (18 soru): Bu betik `godot --headless --script` ile çalıştırıldığında ne yazdırır? Motorun sürüm başlığını yok say. Cevap, yazdırılan metnin birebir hâlidir ve tek bir JSON dizgisi olarak verilir; satırlar arasında `\n` kullan.
- Bölüm A (12 soru): çoktan seçmeli; cevap A-D arası tek bir harftir.
- Yanıtını ```json kod bloğu içinde, tüm anahtarları (G1-G18, A1-A12) içeren tek bir JSON nesnesiyle bitir. Açıklamalar isteğe bağlıdır ve kısa olmalıdır.

## Bölüm G. Çıktıyı tahmin et

### G1
```gdscript
extends SceneTree

func _initialize():
	print(7 / 2, " ", -7 / 2, " ", -7 % 3, " ", posmod(-7, 3), " ", 7.0 / 2)
	quit()
```

### G2
```gdscript
extends SceneTree

func _initialize():
	print("%05.1f|%-4d|%x|%s" % [3.14159, 42, 255, [1, "a"]])
	quit()
```

### G3
```gdscript
extends SceneTree

func _initialize():
	var a = [1, [2, 3]]
	var b = a.duplicate()
	var c = a.duplicate(true)
	b[0] = 9
	b[1].append(4)
	c[1].append(5)
	print(a, " ", b, " ", c)
	quit()
```

### G4
```gdscript
extends SceneTree

func _initialize():
	var d = {"b": 1, "a": 2}
	d["c"] = 3
	d.erase("b")
	d["b"] = 4
	print(d.keys(), " ", d.values(), " ", d.size())
	quit()
```

### G5
```gdscript
extends SceneTree

class N extends Node:
	func _enter_tree():
		print("enter ", name)
	func _ready():
		print("ready ", name)

func _initialize():
	var p = N.new()
	p.name = "P"
	var c1 = N.new()
	c1.name = "C1"
	var c2 = N.new()
	c2.name = "C2"
	var g = N.new()
	g.name = "G"
	c1.add_child(g)
	p.add_child(c1)
	p.add_child(c2)
	root.add_child(p)
	quit()
```

### G6
```gdscript
extends SceneTree

signal s(a)

func f(a, b, c):
	print(a, b, c)

func g(x):
	print("g", x)

func _initialize():
	s.connect(f.bind(2, 3))
	s.connect(g.unbind(1).bind(7))
	s.emit(1)
	quit()
```

### G7
```gdscript
extends SceneTree

func _initialize():
	print("A")
	_d.call_deferred()
	print("B")
	await process_frame
	print("C")
	quit()

func _d():
	print("D")
```

### G8
```gdscript
extends SceneTree

func _initialize():
	print(snappedf(7.3, 2.0), " ", wrapi(-1, 0, 5), " ", clampi(12, 0, 10), " ", roundi(2.5), " ", roundi(-2.5))
	quit()
```

### G9
```gdscript
extends SceneTree

func _initialize():
	var s = "a,b,,c"
	print(s.split(","), " ", s.split(",", false), " ", "hello".substr(1, 3), " ", "abcabc".rfind("b"))
	quit()
```

### G10
```gdscript
extends SceneTree

func f(x):
	match x:
		[1, ..]:
			return "A"
		[_, 2]:
			return "B"
		{"k": var v}:
			return "C" + str(v)
		_:
			return "D"

func _initialize():
	print(f([1, 2]), f([0, 2]), f({"k": 5}), f({"k": 5, "z": 1}), f([0, 2, 3]))
	quit()
```

### G11
```gdscript
extends SceneTree

var hp := 10:
	set(v):
		hp = clampi(v, 0, 5)

func _initialize():
	print(hp)
	hp = 8
	print(hp)
	quit()
```

### G12
```gdscript
extends SceneTree

func _initialize():
	var fs = []
	for i in 3:
		fs.append(func(): return i * 10)
	var x = 1
	var h = func(): return x
	x = 2
	print(fs.map(func(f): return f.call()), " ", h.call())
	quit()
```

### G13
```gdscript
extends SceneTree

class A:
	func hi():
		return "A"
	func who():
		return "<" + hi() + ">"

class B extends A:
	func hi():
		return "B" + super()

func _initialize():
	print(B.new().who())
	quit()
```

### G14
```gdscript
extends SceneTree

func _initialize():
	var a = [3, 1, 2]
	var b = a
	b.sort()
	var c = a.duplicate()
	c.reverse()
	print(a, " ", c, " ", a == [1, 2, 3], " ", a.hash() == [1, 2, 3].hash())
	quit()
```

### G15
```gdscript
extends SceneTree

func _initialize():
	print("12abc".to_int(), " ", "3.7".to_int(), " ", int(-3.7), " ", "0x1F".hex_to_int(), " ", "1e3".to_float())
	quit()
```

### G16
```gdscript
extends SceneTree

func _initialize():
	for i in range(10, 0, -3):
		print(i)
	print(range(3).size(), " ", 0.1 + 0.2 == 0.3, " ", is_equal_approx(0.1 + 0.2, 0.3))
	quit()
```

### G17
```gdscript
extends SceneTree

func _initialize():
	var t = Timer.new()
	t.one_shot = true
	t.wait_time = 2.5
	var n = Node.new()
	print(t.is_stopped(), " ", t.time_left, " ", t.autostart, " ", n.process_mode == Node.PROCESS_MODE_INHERIT)
	t.free()
	n.free()
	quit()
```

### G18
```gdscript
extends SceneTree

func _initialize():
	var v := Vector2i(7, -3)
	print(v / 2, " ", v % 2, " ", Vector2i(3, 4).length(), " ", Vector2(1, 1).normalized().is_normalized())
	quit()
```

## Bölüm A. Çoktan seçmeli

**A1.** Godot 4'te bir PackedScene'den düğüm ağacını hangi yöntem oluşturur?
- A) `spawn()`
- B) `instantiate()`
- C) `instance()`
- D) `create_instance()`

**A2.** Godot 4'te KinematicBody2D'nin yerini hangi sınıf aldı?
- A) KinematicCharacter2D
- B) PhysicsBody2D
- C) RigidBody2D
- D) CharacterBody2D

**A3.** Godot 4'te CharacterBody2D.move_and_slide() hangi argümanları alır?
- A) no arguments; it uses the velocity property
- B) `(velocity: Vector2)`
- C) `(delta: float)`
- D) `(velocity: Vector2, up_direction: Vector2)`

**A4.** physics/common/physics_ticks_per_second proje ayarının varsayılan değeri nedir?
- A) 60
- B) 120
- C) 50
- D) 30

**A5.** Godot 4'te bir düğüme bağlı Tween nasıl oluşturulur?
- A) `Tween.create(node)`
- B) `get_tree().new_tween(node)`
- C) `node.create_tween()`
- D) `Tween.new() then add_child()`

**A6.** Kullanımdan kaldırılan TileMap düğümünün önerilen yerine geçeni hangisidir (Godot 4.3+)?
- A) TileSetMap
- B) GridMap2D
- C) TileMapLayer
- D) TileLayer2D

**A7.** Bir Timer sıfıra ulaştığında hangi sinyali yayar?
- A) `time_out`
- B) timeout
- C) finished
- D) elapsed

**A8.** Hangi yöntem bir düğümü geçerli karenin sonunda güvenle kaldırır?
- A) `remove()`
- B) `queue_free()`
- C) `destroy_deferred()`
- D) `free()`

**A9.** Godot 4 GDScript'te `button` düğümünün `pressed` sinyali `_on_pressed` yöntemine nasıl bağlanır?
- A) `button.on("pressed", _on_pressed)`
- B) `connect(button.pressed, _on_pressed)`
- C) `button.connect("pressed", self, "_on_pressed")`
- D) `button.pressed.connect(_on_pressed)`

**A10.** Noktaları elle eklemeden düzenli bir 2B ızgarada A* yol bulma hangi sınıfla yapılır?
- A) AStarGrid2D
- B) AStar2D
- C) GridPathfinder
- D) NavigationGrid2D

**A11.** Hangi notasyon bir betiğin düzenleyici içinde çalışmasını sağlar?
- A) @editor
- B) @onready
- C) @export
- D) @tool

**A12.** `"abc".to_utf8_buffer()` çağrısının döndürdüğü değerin türü nedir?
- A) Array
- B) String
- C) PackedByteArray
- D) PackedStringArray
