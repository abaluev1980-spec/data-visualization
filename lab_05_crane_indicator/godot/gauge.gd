extends Control

const LoadModel = preload("res://load_model.gd")
const CENTER := Vector2(214, 162)
const RADIUS := 119.0
const START := 150.0
const SWEEP := 240.0
const MAX_PERCENT := 160.0
const COLORS: Array[Color] = [Color("#16856c"), Color("#c17c13"), Color("#c34a41")]

var percent := 0.0
var accent := COLORS[0]


func update_view(value: float, color: Color) -> void:
	percent = clampf(value, 0.0, MAX_PERCENT)
	accent = color
	queue_redraw()


func _draw() -> void:
	var limits := [0.0, LoadModel.CAUTION_PERCENT, LoadModel.CAPACITY_PERCENT, MAX_PERCENT]
	for segment in range(COLORS.size()):
		var from := _angle(limits[segment]) + deg_to_rad(1.3)
		var to := _angle(limits[segment + 1]) - deg_to_rad(1.3)
		draw_arc(CENTER, RADIUS, from, to, 96, COLORS[segment].lerp(Color.WHITE, 0.73), 14, true)
		if _angle(percent) > from:
			draw_arc(CENTER, RADIUS, from, minf(to, _angle(percent)), 96, COLORS[segment], 14, true)

	for value: float in limits:
		var direction := Vector2.from_angle(_angle(value))
		var tick := CENTER + direction * 133.0
		draw_line(CENTER + direction * 126.0, tick, Color("#637d73"), 1.4, true)
		var caption := str(int(value)) if value < MAX_PERCENT else "160+"
		var anchor := CENTER + direction * 148.0
		draw_string(ThemeDB.fallback_font, anchor + Vector2(-20, 4), caption,
			HORIZONTAL_ALIGNMENT_CENTER, 40, 12, Color("#4b675e"))

	var marker := CENTER + Vector2.from_angle(_angle(percent)) * RADIUS
	draw_circle(marker, 10.5, Color("#ffffff"), true, -1.0, true)
	draw_circle(marker, 7.3, accent, true, -1.0, true)


func _angle(value: float) -> float:
	return deg_to_rad(START + SWEEP * value / MAX_PERCENT)
