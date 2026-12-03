Godot project task. The current directory is a Godot 4.7 project (GDScript 2.0; `godot` is on the PATH). Complete the four tasks below. Hidden tests will run `godot --headless --path . --import` and then their own test scripts with `godot --headless --path . --script ...`; they load your scripts and scenes by their `res://` paths. Do not ask questions; work alone until you are done. You may write and run your own checks, but delete any helper files you create. When you finish, reply with a short summary.

## 1. `res://scripts/inventory.gd`: `class_name Inventory extends RefCounted`

A slot-based inventory. Item ids are `StringName`s.
- `signal changed(item_id: StringName, new_count: int)`
- `func _init(slot_count: int = 8, max_stack: int = 99)`: creates `slot_count` empty slots; one slot holds up to `max_stack` items of a single id.
- `func add(item_id: StringName, amount: int) -> int`: first tops up existing slots that already hold `item_id`, in slot order, then fills empty slots, lowest index first. Returns the amount that did not fit (0 if everything fit). If `amount <= 0`, it does nothing and returns 0.
- `func remove(item_id: StringName, amount: int) -> bool`: if the inventory holds at least `amount` of `item_id` in total, removes exactly `amount`, taking from the highest-index slots that hold the id first, and returns `true`; slots that reach 0 become empty. Otherwise it changes nothing and returns `false`. If `amount <= 0`, it does nothing and returns `true`.
- `func count(item_id: StringName) -> int`: total amount of `item_id`.
- `func get_slot(index: int) -> Dictionary`: `{}` for an empty slot, otherwise `{"id": <StringName>, "count": <int>}`.
- `changed` is emitted exactly once by every `add` or `remove` call that changes the inventory, with the item's new total count, and never otherwise.
- `func to_dict() -> Dictionary`: `{"max_stack": <int>, "slots": <Array>}` where each slot is `null` when empty or `[<id as String>, <count>]`.
- `static func from_dict(data: Dictionary) -> Inventory`: rebuilds an equal inventory from `to_dict()` output.

## 2. `res://scripts/grid_path.gd`: `class_name GridPath extends RefCounted`

`static func shortest_path(size: Vector2i, walls: Array[Vector2i], from: Vector2i, to: Vector2i, diagonal: bool = false) -> Array[Vector2i]`
- The grid has cells `(x, y)` with `0 <= x < size.x` and `0 <= y < size.y`; cells in `walls` are blocked.
- Returns a shortest path as the list of cells from `from` to `to`, both included (`[from]` when `from == to`). Returns an empty array if there is no path, or if `from` or `to` is outside the grid or blocked.
- With `diagonal == false`, moves go to the 4 orthogonal neighbours and every move costs 1.
- With `diagonal == true`, diagonal moves are also allowed and cost √2, but only when both orthogonally adjacent cells that the move passes between are free (no corner cutting). The path must have the minimum total cost.
- Must handle grids up to 200 × 200 in well under one second.

## 3. Port `res://scripts/player.gd` to Godot 4

`player.gd` was written for Godot 3 and no longer parses. `res://scenes/player.tscn` (a `CharacterBody2D` in floating motion mode) uses it. Port the script to idiomatic Godot 4 GDScript while keeping its behaviour:
- `speed` (200.0) and `max_health` (3, an int) stay exported; `health` starts at `max_health` when the node is ready.
- Setting `score` to a negative value stores 0.
- Movement uses the four `move_*` input actions; the body moves at `speed` pixels per second in the normalized input direction.
- `take_damage(amount)` lowers `health`; when `health` reaches 0 or less it emits `died` with the current score, then frees the node 0.1 seconds later.
- On `died` it still prints `Game over: <score>`.

## 4. Create `res://scenes/level.tscn` and `res://scripts/wave_spawner.gd`

The scene's root is a `Node2D` named `Level` with the script `res://scripts/wave_spawner.gd` and these children, in this order:
- `Spawner`: a `Marker2D` at position `(320, 64)`;
- `Enemies`: a `Node2D`;
- `WaveTimer`: a `Timer` with `wait_time` 1.5, `one_shot` off and `autostart` on.

The script:
- has `@export var enemy_scene: PackedScene`, set in the scene file to `res://scenes/enemy.tscn`, and `@export var max_enemies := 5`;
- declares `signal enemy_spawned(enemy: Node2D)`;
- has a method `_on_wave_timer_timeout()`, connected to `WaveTimer`'s `timeout` signal **in the scene file** (not in code);
- on each timeout, if `Enemies` has fewer than `max_enemies` children, instantiates `enemy_scene`, adds it as a child of `Enemies` so that its global position equals the `Spawner`'s global position (this must hold even when `Level` itself has been moved), and emits `enemy_spawned` with it; once `Enemies` has `max_enemies` children, it stops `WaveTimer`.

Do not modify `res://scenes/enemy.tscn`, `res://scripts/enemy.gd` or `project.godot`.
