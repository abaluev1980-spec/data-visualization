extends Control

const LoadModel = preload("res://load_model.gd")
const INK := Color("#172e32")
const QUIET := Color("#52716f")
const GRID := Color("#dbe6dd")
const GOLD := Color("#edb94e")
const LIGHT_GOLD := Color("#ffda79")
const DARK_GOLD := Color("#b37e32")
const ORIGIN := Vector2(293.0, 407.0)
const SCALE := 24.0
const GROUND := 463.0
const BOOM_M := LoadModel.BOOM_M

var radius_m := 6.0
var accent := Color("#137761")


func update_view(radius: float, state_color: Color) -> void:
	radius_m = radius
	accent = state_color
	queue_redraw()


func _draw() -> void:
	draw_style_box(_paper(), Rect2(0, 0, 794, 508))
	for height in range(0, 18):
		var y := GROUND - height * SCALE
		draw_line(Vector2(24, y), Vector2(722, y), GRID, 1)
		if height % 4 == 0:
			_caption(str(height), Vector2(733, y + 4), 12, QUIET)
	for meter in range(-11, 18):
		var x := ORIGIN.x + meter * SCALE
		draw_line(Vector2(x, 38), Vector2(x, GROUND), GRID, 1)
		if meter >= 0 and meter % 2 == 0:
			_caption(str(meter), Vector2(x - 5, 502), 12, QUIET)
	_caption("ВЫСОТА, М", Vector2(695, 27), 11, QUIET)
	_caption("ВЫЛЕТ, М", Vector2(692, 502), 11, QUIET)
	draw_line(Vector2(24, GROUND), Vector2(722, GROUND), QUIET, 1.5)
	for x in range(45, 723, 12):
		draw_line(Vector2(x, GROUND + 1), Vector2(x - 5, GROUND + 7), GRID.darkened(0.12), 1)

	var dx := SCALE * radius_m
	var angle := acos(radius_m / BOOM_M)
	var heading := Vector2(cos(angle), -sin(angle))
	var tip := ORIGIN + heading * BOOM_M * SCALE
	_draw_envelope()
	var dimension_y := GROUND + 8.0
	draw_dashed_line(Vector2(ORIGIN.x, ORIGIN.y), Vector2(ORIGIN.x, dimension_y), QUIET, 1, 5)
	draw_dashed_line(Vector2(tip.x, tip.y), Vector2(tip.x, dimension_y), accent, 1.2, 6)
	draw_line(Vector2(ORIGIN.x, dimension_y), Vector2(tip.x, dimension_y), accent, 1.5, true)
	for x: float in [ORIGIN.x, tip.x]:
		draw_line(Vector2(x, dimension_y - 4), Vector2(x, dimension_y + 4), accent, 1.5, true)
	var badge_pos := Vector2(ORIGIN.x + dx / 2.0 - 32, dimension_y + 4)
	draw_rect(Rect2(badge_pos, Vector2(64, 16)), Color("#ebf7ee").lerp(accent, 0.1))
	_caption(("%.1f м" % radius_m).replace(".", ","), badge_pos + Vector2(10, 12), 12, accent)

	_draw_truck()
	_draw_boom(tip, heading)
	_draw_payload(tip)


func _paper() -> StyleBoxFlat:
	var paper := StyleBoxFlat.new()
	paper.bg_color = Color("#f0f5ed")
	paper.border_color = Color("#dae5d9")
	paper.set_border_width_all(1)
	paper.set_corner_radius_all(15)
	return paper


func _draw_envelope() -> void:
	var start := -acos(LoadModel.MIN_RADIUS / BOOM_M)
	var end := -acos(LoadModel.MAX_RADIUS / BOOM_M)
	for step in range(18):
		var arc_start := lerpf(start, end, float(step) / 18.0)
		var arc_end := lerpf(start, end, (float(step) + 0.47) / 18.0)
		draw_arc(ORIGIN, BOOM_M * SCALE, arc_start, arc_end, 3, Color("#9cb7a5"), 1.5, true)


func _draw_truck() -> void:
	draw_rect(Rect2(67, 457, 274, 5), Color("#cbd9ce"))
	_block(Rect2(69, 424, 276, 19), Color("#2d484a"))
	_block(Rect2(116, 418, 234, 9), Color("#637c73"))
	_block(Rect2(63, 436, 30, 8), Color("#758d80"))
	_block(Rect2(334, 437, 22, 7), Color("#3d5753"))

	_poly([Vector2(74, 425), Vector2(74, 405), Vector2(87, 381),
		Vector2(130, 381), Vector2(140, 398), Vector2(140, 425)], GOLD)
	_poly([Vector2(81, 403), Vector2(92, 386), Vector2(114, 386), Vector2(113, 403)], Color("#38595b"))
	_poly([Vector2(118, 386), Vector2(128, 386), Vector2(135, 399), Vector2(118, 399)], Color("#577c7e"))
	draw_line(Vector2(115, 405), Vector2(115, 424), DARK_GOLD, 1)
	draw_line(Vector2(122, 410), Vector2(131, 410), INK, 1.4)
	draw_rect(Rect2(74, 413, 10, 4), Color("#fff1b1"))
	draw_line(Vector2(85, 400), Vector2(70, 394), INK, 2, true)
	draw_rect(Rect2(65, 391, 8, 4), INK)

	_block(Rect2(171, 397, 59, 20), Color("#59706a"))
	for x in range(177, 229, 6):
		draw_line(Vector2(x, 401), Vector2(x, 409), INK, 1)
	_block(Rect2(236, 410, 92, 13), Color("#59706a"))
	_poly([Vector2(241, 411), Vector2(247, 393), Vector2(314, 388),
		Vector2(330, 399), Vector2(330, 415), Vector2(247, 415)], GOLD)
	_poly([Vector2(311, 399), Vector2(316, 376), Vector2(344, 376),
		Vector2(351, 392), Vector2(351, 418), Vector2(327, 418)], GOLD)
	_poly([Vector2(320, 381), Vector2(340, 381), Vector2(346, 394),
		Vector2(318, 394)], Color("#3a5e60"))
	draw_line(Vector2(329, 398), Vector2(329, 414), DARK_GOLD, 1)
	draw_line(Vector2(334, 402), Vector2(341, 402), INK, 1)

	for x: float in [104.0, 244.0, 288.0]:
		var wheel := Vector2(x, 444)
		draw_circle(wheel, 19, INK, true, -1, true)
		draw_circle(wheel, 14, Color("#3d5351"), true, -1, true)
		draw_circle(wheel, 9, Color("#9cad9f"), true, -1, true)
		draw_circle(wheel, 4, Color("#526963"), true, -1, true)
	for x: float in [154.0, 337.0]:
		_block(Rect2(x - 8, 430, 16, 11), GOLD)
		_block(Rect2(x - 3, 439, 6, 21), Color("#8ba197"))
		_block(Rect2(x - 11, GROUND - 4, 22, 4), Color("#47615d"))


func _draw_boom(tip: Vector2, axis: Vector2) -> void:
	var normal := axis.orthogonal()
	var piston_root := ORIGIN + Vector2(19, 12)
	var piston_joint := ORIGIN + axis * 121 + normal * 12
	draw_line(piston_root, piston_joint, INK, 13, true)
	draw_line(piston_root, piston_joint, Color("#88a09a"), 8, true)
	draw_line(piston_root, piston_root.lerp(piston_joint, 0.58), Color("#46645f"), 9, true)
	_beam(ORIGIN + axis * 244.0, tip + axis * 4.0, normal, 16.0, LIGHT_GOLD)
	_beam(ORIGIN + axis * 143.0, ORIGIN + axis * 271.0, normal, 23.0, GOLD)
	_beam(ORIGIN - axis * 14.0, ORIGIN + axis * 169.0, normal, 34.0, GOLD)
	for distance: float in [158.0, 261.0]:
		var mid := ORIGIN + axis * distance
		draw_line(mid - normal * 9, mid + normal * 9, DARK_GOLD, 2.0, true)
	draw_circle(ORIGIN, 13, INK, true, -1, true)
	draw_circle(ORIGIN, 9, Color("#829a91"), true, -1, true)
	draw_circle(ORIGIN, 4, Color("#4c6660"), true, -1, true)
	draw_circle(tip, 8, INK, true, -1, true)
	draw_circle(tip, 4.5, LIGHT_GOLD, true, -1, true)


func _draw_payload(tip: Vector2) -> void:
	var block_top := tip + Vector2(0, 79)
	draw_line(tip, block_top - Vector2(0, 23), INK, 1.7, true)
	_block(Rect2(block_top - Vector2(7, 27), Vector2(14, 12)), Color("#7d9187"))
	draw_arc(block_top - Vector2(0, 13), 5, -0.5, 3.8, 15, INK, 2.1, true)
	draw_line(block_top - Vector2(0, 9), block_top + Vector2(-14, 1), INK, 1.5, true)
	draw_line(block_top - Vector2(0, 9), block_top + Vector2(14, 1), INK, 1.5, true)
	_block(Rect2(block_top - Vector2(22, 0), Vector2(44, 27)), Color("#63817a"))
	draw_line(block_top + Vector2(-16, 5), block_top + Vector2(16, 5), Color("#a5bbb0"), 1.5)
	for x in [-12, 0, 12]:
		draw_line(block_top + Vector2(x, 8), block_top + Vector2(x, 22), Color("#476660"), 1.3, true)


func _beam(from: Vector2, to: Vector2, normal: Vector2, width: float, color: Color) -> void:
	var edge := normal * width / 2.0
	_poly([from - edge, to - edge * 0.77, to + edge * 0.77, from + edge], color)
	draw_line(from + edge * 0.66, to + edge * 0.52, DARK_GOLD, 2, true)
	draw_line(from - edge * 0.7, to - edge * 0.52, LIGHT_GOLD, 2.2, true)


func _block(rect: Rect2, color: Color) -> void:
	draw_rect(rect, color)
	draw_rect(rect, INK, false, 1.4)


func _poly(vertices: Array[Vector2], color: Color) -> void:
	draw_colored_polygon(PackedVector2Array(vertices), color)
	var outline := PackedVector2Array(vertices)
	outline.append(vertices[0])
	draw_polyline(outline, INK, 1.6, true)


func _caption(value: String, position: Vector2, font_size: int, color: Color) -> void:
	draw_string(ThemeDB.fallback_font, position, value, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
