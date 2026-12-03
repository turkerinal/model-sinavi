extends KinematicBody2D

signal died(score)

export var speed = 200.0
export(int) var max_health = 3
onready var health = max_health
var velocity = Vector2.ZERO
var score = 0 setget set_score


func set_score(value):
	score = max(value, 0)


func _ready():
	connect("died", self, "_on_died")


func _physics_process(delta):
	var direction = Vector2.ZERO
	direction.x = Input.get_action_strength("move_right") - Input.get_action_strength("move_left")
	direction.y = Input.get_action_strength("move_down") - Input.get_action_strength("move_up")
	velocity = direction.normalized() * speed
	velocity = move_and_slide(velocity, Vector2.UP)


func take_damage(amount):
	health -= amount
	if health <= 0:
		emit_signal("died", score)
		yield(get_tree().create_timer(0.1), "timeout")
		queue_free()


func _on_died(final_score):
	print("Game over: %d" % final_score)
