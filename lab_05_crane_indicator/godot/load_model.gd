extends RefCounted

const BOOM_M := 15.7
const MIN_RADIUS := 4.0
const MAX_RADIUS := 14.0
const CAUTION_PERCENT := 85.0
const CAPACITY_PERCENT := 100.0
const CHART := "res://data/load_chart.csv"

var points: Array[Vector2] = []


func _init() -> void:
	var csv := FileAccess.open(CHART, FileAccess.READ)
	if csv == null:
		push_error("Не удалось открыть таблицу грузоподъёмности: " + CHART)
		return
	csv.get_csv_line()
	while not csv.eof_reached():
		var columns := csv.get_csv_line()
		if columns.size() == 2:
			points.append(Vector2(float(columns[0]), float(columns[1])))


func angle_deg(radius_m: float) -> float:
	return rad_to_deg(acos(clampf(radius_m / BOOM_M, 0.0, 1.0)))


func capacity_at(radius_m: float) -> float:
	for index in range(1, points.size()):
		var left := points[index - 1]
		var right := points[index]
		if radius_m >= left.x and radius_m <= right.x:
			return snappedf(lerpf(left.y, right.y, inverse_lerp(left.x, right.x, radius_m)), 0.000001)
	return NAN


func utilization_at(radius_m: float, mass_t: float) -> float:
	return 100.0 * mass_t / capacity_at(radius_m)
