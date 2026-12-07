"""Проверки по независимым контрольным значениям из таблиц курсовой.

Запуск из папки лабораторной: python -m unittest discover -s tests -v
Для проверок не нужны ни исходный Word-файл, ни дополнительные библиотеки.
"""

import unittest

import numpy as np
import pandas as pd

from src.model import (
    CRITERIA, DATA_DIR, checked_weights, compute_metrics, leader_regions,
    load_study, normalize_cost, polygon_area, price_threshold,
    scenario_results, scores_at_price,
)


class CourseworkCalculations(unittest.TestCase):
    """Сверяет воспроизведение исследования и значимые граничные случаи."""

    @classmethod
    def setUpClass(cls):
        """Один раз загрузить исходные данные и отдельную контрольную таблицу."""
        cls.study = load_study()
        cls.reference = pd.read_csv(DATA_DIR / "reference_results.csv").set_index("id")

    def test_inventory(self):
        """Таблица 1.1: всего 71 устройство, из них 63 в двух основных группах."""
        self.assertEqual(self.study.inventory["count"].tolist(), [37, 26, 8])
        self.assertEqual(int(self.study.inventory["count"].sum()), 71)

    def test_costs_and_criteria_match_coursework(self):
        """TCO совпадает до копеек, а критерии - в пределах округления до 4 знаков."""
        calculated = self.study.ranking.loc[self.reference.index]
        for column in ["energy_rub", "tco_rub"]:
            np.testing.assert_allclose(calculated[column], self.reference[column], atol=1e-8, rtol=0)
        for column in ["E", "F", "R", "score"]:
            np.testing.assert_allclose(calculated[column], self.reference[column], atol=0.000050001, rtol=0)
        np.testing.assert_array_equal(calculated["rank"], self.reference["rank"])

    def test_all_weight_scenarios_match_coursework(self):
        """Сверяет все 36 альтернативных оценок из таблицы 2.9 и лидера каждого сценария."""
        results = scenario_results(self.study)
        for scenario in ["S1", "S2", "S3", "S4"]:
            with self.subTest(scenario=scenario):
                values = results[results["scenario"] == scenario].set_index("id")["score"]
                np.testing.assert_allclose(values.loc[self.reference.index], self.reference[scenario],
                                           atol=0.000050001, rtol=0)
                self.assertEqual(values.idxmax(), "snr")

    def test_eighteen_price_scenarios_match_coursework(self):
        """Таблица 2.10: поочередно изменить каждую цену на -10 % и +10 %."""
        original_prices = self.study.switches["price_rub"].copy()
        for model_id, price in original_prices.items():
            for factor, reference_column in [(0.9, "leader_score_minus10"), (1.1, "leader_score_plus10")]:
                with self.subTest(model=model_id, factor=factor):
                    result = scores_at_price(self.study, model_id, price * factor)
                    self.assertEqual(result["score"].idxmax(), "snr")
                    self.assertAlmostEqual(result.loc["snr", "score"],
                                           self.reference.loc[model_id, reference_column], delta=0.000050001)
        pd.testing.assert_series_equal(original_prices, self.study.switches["price_rub"])

    def test_price_change_renormalizes_other_models(self):
        """Изменение самой дешевой модели меняет E и у моделей с прежними ценами."""
        changed = scores_at_price(self.study, "nts", self.study.switches.loc["nts", "price_rub"] * 0.9)
        self.assertLess(changed.loc["snr", "E"], self.study.metrics.loc["snr", "E"])
        self.assertEqual(changed.loc["snr", "tco_rub"], self.study.metrics.loc["snr", "tco_rub"])

    def test_price_threshold_and_leader_change(self):
        """Проверяет порог из раздела 2.4.2 и смену лидера по обе стороны от него."""
        price, competitor = price_threshold(self.study)
        self.assertAlmostEqual(price, 314161.33, delta=0.01)
        self.assertEqual(competitor, "mes2448")
        equality = scores_at_price(self.study, "snr", price)
        self.assertAlmostEqual(equality.loc["snr", "score"], equality.loc[competitor, "score"], places=12)
        self.assertEqual(scores_at_price(self.study, "snr", price - 1)["score"].idxmax(), "snr")
        self.assertEqual(scores_at_price(self.study, "snr", price + 1)["score"].idxmax(), "mes2448")

    def test_caps_prevent_excessive_functional_scores(self):
        """Избыточные uplink и MAC не должны повышать F выше единицы."""
        changed = self.study.switches.copy()
        changed.loc["aquarius", ["uplink_max_gbps", "uplink_total_gbps", "mac_addresses"]] *= 100
        result = compute_metrics(changed, self.study.parameters)
        self.assertEqual(result.loc["aquarius", "F"], 1)
        self.assertTrue(((result[CRITERIA] >= 0) & (result[CRITERIA] <= 1)).all().all())

    def test_equal_costs_and_invalid_weights(self):
        """При равных затратах нет деления на ноль; неверные веса отклоняются."""
        np.testing.assert_array_equal(normalize_cost([100, 100, 100]), [1, 1, 1])
        for weights in [[-0.1, 0.6, 0.5], [0.5, 0.5, 0.5], [0.5, np.nan, 0.5]]:
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                checked_weights(weights)

    def test_regions_cover_triangle_and_satisfy_saw(self):
        """Проверяет покрытие треугольника, вершины областей и лидеров внутри них."""
        regions = leader_regions(self.study)
        self.assertEqual(set(regions), {"aquarius", "nts", "snr", "mes2348"})
        self.assertAlmostEqual(sum(polygon_area(p) for p in regions.values()), 0.5, places=10)
        criteria = self.study.metrics[CRITERIA]
        for model_id, polygon in regions.items():
            for point in polygon:
                weights = np.array([1 - point.sum(), point[0], point[1]])
                self.assertGreaterEqual(float(weights.min()), -1e-10)
                scores = criteria @ weights
                self.assertGreaterEqual(scores.loc[model_id] + 1e-10, scores.max())
            centre = polygon.mean(axis=0)
            scores = criteria @ np.array([1 - centre.sum(), centre[0], centre[1]])
            self.assertEqual(scores.idxmax(), model_id)


if __name__ == "__main__":
    unittest.main()
