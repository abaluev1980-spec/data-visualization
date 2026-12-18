extends Control

const LoadModel = preload("res://load_model.gd")
const CraneView = preload("res://crane_view.gd")
const Gauge = preload("res://gauge.gd")

const INK := Color("#172e32")
const QUIET := Color("#4c6863")
const BORDER := Color("#d7e1d7")
const CARD := Color("#fbfdf8")
const PAPER := Color("#ebf0e8")
const NORMAL := Color("#137761")
const CAUTION := Color("#89540a")
const OVERLOAD := Color("#a53833")
const SCENARIOS := [6.0, 7.5, 10.0]
const SCENARIO_MASS := 5.0

var model := LoadModel.new()
var crane: CraneView
var gauge: Gauge
var radius_slider: HSlider
var mass_slider: HSlider
var radius_text: Label
var mass_text: Label
var scene_meta: Label
var percent_text: Label
var status: Label
var status_background: Panel
var actual_text: Label
var capacity_text: Label
var threshold_text: Label
var scenario_buttons: Array[Button] = []
var canvas: Control


func _ready() -> void:
	canvas = Control.new()
	_place(self, canvas, Rect2(0, 0, 1440, 900))
	_panel(canvas, Rect2(0, 0, 1440, 900), PAPER, PAPER, 0)
	_build_heading()
	_build_scene()
	_build_indicator()
	_build_controls()
	apply_scenario(0)


func _build_heading() -> void:
	_panel(canvas, Rect2(48, 37, 5, 78), Color("#16856c"), PAPER, 2)
	_label(canvas, "ЛАБОРАТОРНАЯ № 5  /  ВИЗУАЛИЗАЦИЯ ДАННЫХ", Rect2(68, 34, 840, 22), 13, NORMAL)
	_label(canvas, "Индикатор автокрана", Rect2(65, 58, 900, 62), 49, INK)
	_panel(canvas, Rect2(1002, 43, 390, 74), Color("#e0eae0"), Color("#d4e0d4"), 14)
	_label(canvas, "МОДЕЛЬ КРАНА", Rect2(1022, 53, 340, 20), 11, QUIET)
	_label(canvas, "Галичанин КС-55713-1", Rect2(1021, 73, 350, 34), 25, INK)


func _build_scene() -> void:
	var card := _panel(canvas, Rect2(48, 143, 834, 570), CARD, BORDER, 19)
	_label(card, "Рабочая зона", Rect2(20, 12, 340, 36), 25, INK)
	scene_meta = _label(card, "", Rect2(374, 17, 440, 26), 15, QUIET, HORIZONTAL_ALIGNMENT_RIGHT)
	crane = CraneView.new()
	_place(card, crane, Rect2(20, 48, 794, 508))


func _build_indicator() -> void:
	var card := _panel(canvas, Rect2(904, 143, 488, 570), CARD, BORDER, 19)
	_label(card, "Загрузка крана", Rect2(24, 12, 440, 36), 25, INK)
	_label(card, "Предел меняется вместе с вылетом", Rect2(25, 50, 438, 22), 14, QUIET)
	gauge = Gauge.new()
	_place(card, gauge, Rect2(30, 78, 428, 265))
	percent_text = _label(card, "", Rect2(83, 198, 322, 74), 58, NORMAL, HORIZONTAL_ALIGNMENT_CENTER)
	_label(card, "ОТ ДОПУСТИМОЙ МАССЫ", Rect2(112, 272, 264, 21), 12, QUIET, HORIZONTAL_ALIGNMENT_CENTER)
	status_background = _panel(card, Rect2(87, 332, 314, 38), Color("#dcefe4"), BORDER, 18)
	status = _label(status_background, "", Rect2(0, 0, 314, 38), 16, NORMAL, HORIZONTAL_ALIGNMENT_CENTER)
	threshold_text = _label(card, "", Rect2(25, 382, 438, 24), 15, QUIET, HORIZONTAL_ALIGNMENT_CENTER)

	actual_text = _build_metric(card, Rect2(24, 425, 213, 82), "МАССА ГРУЗА")
	capacity_text = _build_metric(card, Rect2(251, 425, 213, 82), "ДОПУСТИМАЯ МАССА")
	_label(card, "Предупреждение с 85 %  ·  Перегрузка свыше 100 %", Rect2(24, 524, 440, 25),
		13, QUIET, HORIZONTAL_ALIGNMENT_CENTER)


func _build_metric(parent: Control, rect: Rect2, heading: String) -> Label:
	var box := _panel(parent, rect, Color("#eff4ed"), Color("#e2ebe0"), 12)
	_label(box, heading, Rect2(14, 11, rect.size.x - 26, 19), 11, QUIET)
	return _label(box, "", Rect2(13, 30, rect.size.x - 25, 43), 31, INK)


func _build_controls() -> void:
	var card := _panel(canvas, Rect2(48, 731, 1344, 109), CARD, BORDER, 19)
	radius_text = _label(card, "", Rect2(22, 10, 388, 24), 16, INK)
	radius_slider = _slider(card, Rect2(22, 44, 384, 22), LoadModel.MIN_RADIUS, LoadModel.MAX_RADIUS, 0.1)
	_range_labels(card, 22, 384, "4 м", "14 м")
	mass_text = _label(card, "", Rect2(444, 10, 365, 24), 16, INK)
	mass_slider = _slider(card, Rect2(444, 44, 370, 22), 0.0, 12.0, 0.1)
	_range_labels(card, 444, 370, "0 т", "12 т")

	_label(card, "СЦЕНАРИИ С ГРУЗОМ 5 Т", Rect2(852, 10, 438, 24), 13, QUIET)
	for index in range(SCENARIOS.size()):
		var button := Button.new()
		button.text = ["Норма", "У предела", "Перегрузка"][index]
		button.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
		button.add_theme_font_size_override("font_size", 15)
		button.add_theme_color_override("font_color", INK)
		button.add_theme_color_override("font_hover_color", INK)
		button.add_theme_color_override("font_pressed_color", INK)
		button.add_theme_stylebox_override("hover", _style(Color("#e1eee4"), NORMAL, 9))
		button.add_theme_stylebox_override("pressed", _style(Color("#d1e7d8"), NORMAL, 9))
		button.pressed.connect(apply_scenario.bind(index))
		scenario_buttons.append(button)
		_place(card, button, Rect2(852 + 154 * index, 41, 143, 39))

	radius_slider.value_changed.connect(_refresh_from_input)
	mass_slider.value_changed.connect(_refresh_from_input)
	_label(canvas, "Учебная модель  ·  Грузовая характеристика Галичского автокранового завода, стр. 2",
		Rect2(48, 855, 900, 24), 13, QUIET)
	_label(canvas, "Основная стрела 15,7 м", Rect2(1020, 855, 372, 24), 13, QUIET, HORIZONTAL_ALIGNMENT_RIGHT)


func apply_scenario(index: int) -> void:
	radius_slider.set_value_no_signal(SCENARIOS[index])
	mass_slider.set_value_no_signal(SCENARIO_MASS)
	_refresh()


func _refresh_from_input(_value: float) -> void:
	_refresh()


func _refresh() -> void:
	var radius := radius_slider.value
	var mass := mass_slider.value
	var limit := model.capacity_at(radius)
	var percent := model.utilization_at(radius, mass)
	var angle := model.angle_deg(radius)
	var color := NORMAL
	var state := "Норма"
	if percent > LoadModel.CAPACITY_PERCENT and not is_equal_approx(percent, LoadModel.CAPACITY_PERCENT):
		color = OVERLOAD
		state = "Перегрузка"
	elif percent >= LoadModel.CAUTION_PERCENT:
		color = CAUTION
		state = "Близко к пределу"

	radius_text.text = "Вылет стрелы   " + _number(radius, 1) + " м"
	mass_text.text = "Масса груза   " + _number(mass, 1) + " т"
	scene_meta.text = "Стрела 15,7 м  /  Угол " + _number(angle, 1) + "°"
	percent_text.text = _number(percent, 1) + " %"
	percent_text.add_theme_color_override("font_color", color)
	status.text = state
	status.add_theme_color_override("font_color", color)
	status_background.add_theme_stylebox_override("panel", _style(Color.WHITE.lerp(color, 0.13), Color.WHITE.lerp(color, 0.24), 18))
	actual_text.text = _number(mass, 1) + " т"
	capacity_text.text = _number(limit, 2) + " т"

	var difference := limit - mass
	if absf(difference) < 0.000001:
		threshold_text.text = "Груз на пределе допустимой массы"
	elif difference < 0.0:
		threshold_text.text = "Превышение на " + _number(absf(difference), 2) + " т"
	else:
		threshold_text.text = "Запас до предела " + _number(difference, 2) + " т"
	for index in range(scenario_buttons.size()):
		var active := is_equal_approx(radius, SCENARIOS[index]) and is_equal_approx(mass, SCENARIO_MASS)
		var box := _style(Color("#d7eadd"), NORMAL, 9) if active else _style(Color("#eff4ed"), BORDER, 9)
		scenario_buttons[index].add_theme_stylebox_override("normal", box)
	crane.update_view(radius, color)
	gauge.update_view(percent, color)


func _slider(parent: Control, rect: Rect2, minimum: float, maximum: float, increment: float) -> HSlider:
	var slider := HSlider.new()
	slider.min_value = minimum
	slider.max_value = maximum
	slider.step = increment
	slider.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var track := _style(Color("#dbe6dd"), Color("#dbe6dd"), 5)
	var filled := _style(Color("#16856c"), Color("#16856c"), 5)
	for style: StyleBoxFlat in [track, filled]:
		style.content_margin_top = 4
		style.content_margin_bottom = 4
	slider.add_theme_stylebox_override("slider", track)
	slider.add_theme_stylebox_override("grabber_area", filled)
	slider.add_theme_stylebox_override("grabber_area_highlight", filled)
	var knob := GradientTexture2D.new()
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.67, 0.72, 0.92, 0.97, 1.0])
	gradient.colors = PackedColorArray([Color("#ffffff"), Color("#ffffff"), NORMAL, NORMAL, Color(0, 0, 0, 0), Color(0, 0, 0, 0)])
	knob.gradient = gradient
	knob.width = 22
	knob.height = 22
	knob.fill = GradientTexture2D.FILL_RADIAL
	knob.fill_from = Vector2(0.5, 0.5)
	knob.fill_to = Vector2(0.99, 0.5)
	slider.add_theme_icon_override("grabber", knob)
	slider.add_theme_icon_override("grabber_highlight", knob)
	_place(parent, slider, rect)
	return slider


func _range_labels(parent: Control, x: float, width: float, minimum: String, maximum: String) -> void:
	_label(parent, minimum, Rect2(x, 70, 84, 20), 13, QUIET)
	_label(parent, maximum, Rect2(x + width - 84, 70, 84, 20), 13, QUIET, HORIZONTAL_ALIGNMENT_RIGHT)


func _panel(parent: Control, rect: Rect2, fill: Color, border: Color, radius: int) -> Panel:
	var panel := Panel.new()
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", _style(fill, border, radius))
	_place(parent, panel, rect)
	return panel


func _label(parent: Control, value: String, rect: Rect2, points: int, color: Color,
		alignment := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var label := Label.new()
	label.text = value
	label.horizontal_alignment = alignment
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", points)
	label.add_theme_color_override("font_color", color)
	_place(parent, label, rect)
	return label


func _place(parent: Control, child: Control, rect: Rect2) -> void:
	parent.add_child(child)
	child.position = rect.position
	child.size = rect.size


func _style(fill: Color, border: Color, radius: int) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = border
	style.set_border_width_all(1)
	style.set_corner_radius_all(radius)
	return style


func _number(value: float, decimals: int) -> String:
	var pattern := "%." + str(decimals) + "f"
	return (pattern % value).replace(".", ",")
