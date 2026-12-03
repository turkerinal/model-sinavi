Godot knowledge test (Godot 4.7.2-stable, GDScript 2.0). Answer **from your own knowledge**.

Rules:
- Do not use any tools: do not run commands or Godot, do not write or execute code, do not read or create files. Using a tool invalidates the test.
- Do not ask questions.
- Part G (18 questions): What does this script print when run with `godot --headless --script`? Ignore the engine's version banner. The answer is the exact printed text as one JSON string; use `\n` between lines.
- Part A (12 questions): multiple choice; the answer is one letter A-D.
- End your reply with a single JSON object in a ```json code block with all keys (G1-G18, A1-A12). Explanations are optional and must be short.

## Part G. Predict the output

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

## Part A. Multiple choice

**A1.** Which method creates a node tree from a PackedScene in Godot 4?
- A) `spawn()`
- B) `instantiate()`
- C) `instance()`
- D) `create_instance()`

**A2.** Which class replaced KinematicBody2D in Godot 4?
- A) KinematicCharacter2D
- B) PhysicsBody2D
- C) RigidBody2D
- D) CharacterBody2D

**A3.** In Godot 4, what does CharacterBody2D.move_and_slide() take as arguments?
- A) no arguments; it uses the velocity property
- B) `(velocity: Vector2)`
- C) `(delta: float)`
- D) `(velocity: Vector2, up_direction: Vector2)`

**A4.** What is the default value of the project setting physics/common/physics_ticks_per_second?
- A) 60
- B) 120
- C) 50
- D) 30

**A5.** In Godot 4, how do you create a Tween that is bound to a node?
- A) `Tween.create(node)`
- B) `get_tree().new_tween(node)`
- C) `node.create_tween()`
- D) `Tween.new() then add_child()`

**A6.** Which node is the recommended replacement for the deprecated TileMap node (Godot 4.3+)?
- A) TileSetMap
- B) GridMap2D
- C) TileMapLayer
- D) TileLayer2D

**A7.** Which signal does a Timer emit when it reaches zero?
- A) `time_out`
- B) timeout
- C) finished
- D) elapsed

**A8.** Which method removes a node safely at the end of the current frame?
- A) `remove()`
- B) `queue_free()`
- C) `destroy_deferred()`
- D) `free()`

**A9.** In Godot 4 GDScript, how do you connect the `pressed` signal of `button` to the method `_on_pressed`?
- A) `button.on("pressed", _on_pressed)`
- B) `connect(button.pressed, _on_pressed)`
- C) `button.connect("pressed", self, "_on_pressed")`
- D) `button.pressed.connect(_on_pressed)`

**A10.** Which class provides A* pathfinding on a regular 2D grid without manually adding points?
- A) AStarGrid2D
- B) AStar2D
- C) GridPathfinder
- D) NavigationGrid2D

**A11.** Which annotation makes a script run inside the editor?
- A) @editor
- B) @onready
- C) @export
- D) @tool

**A12.** What is the type of the value returned by `"abc".to_utf8_buffer()`?
- A) Array
- B) String
- C) PackedByteArray
- D) PackedStringArray
