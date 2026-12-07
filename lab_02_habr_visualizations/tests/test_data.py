"""Проверки сохранности исходных значений и расчетов, влияющих на графики."""

import unittest

import numpy as np
import pandas as pd

from lab02.data import (
    PRODUCTS, endpoint_prices, fit_productivity, load_data, price_pairs, standardize,
)


class DataChecks(unittest.TestCase):
    """Проверяет данные от потери строк и неверного пересчета частот."""

    @classmethod
    def setUpClass(cls):
        """Загружает один и тот же комплект CSV для всех проверок."""
        cls.data = load_data()

    def test_price_control_totals(self):
        """Сверяет суммы по товарам с независимо прочитанным исходным Excel."""
        np.testing.assert_array_equal(
            self.data.prices[list(PRODUCTS)].sum().to_numpy(), [158, 273, 125, 290])

    def test_productivity_control_totals(self):
        """Проверяет все пять выбранных показателей, а не только размер таблицы."""
        columns = ["y1", "y2", "x6", "x17", "x19"]
        np.testing.assert_allclose(self.data.productivity[columns].sum().to_numpy(),
                                   [1080.71, 1359.18, 308, 1932.72, 370], rtol=0, atol=1e-9)

    def test_repeated_source_number_is_not_removed(self):
        """Обе записи с исходным номером 3 должны попасть в анализ отдельно."""
        repeated = self.data.productivity.query("source_number == 3")
        self.assertEqual(repeated["record_id"].tolist(), ["R03", "R04"])
        self.assertEqual(repeated["source_row"].tolist(), [4, 5])
        np.testing.assert_allclose(repeated["y2"], [77.24, 64.38])

    def test_count_plot_preserves_all_months(self):
        """Проверяет тройное совпадение и сумму частот вместо удаления повторов."""
        pairs = price_pairs(self.data.prices)
        self.assertEqual(pairs["count"].sum(), 12)
        self.assertEqual(len(pairs), 10)
        self.assertEqual(pairs.query("product_1 == 14 and product_2 == 25")["count"].item(), 3)

    def test_dumbbell_uses_calendar_endpoints(self):
        """Перестановка строк CSV не должна подменить январь и декабрь."""
        prices = self.data.prices.iloc[::-1]
        endpoints = endpoint_prices(prices)
        np.testing.assert_array_equal(endpoints["january"], [10, 20, 15, 25])
        np.testing.assert_array_equal(endpoints["december"], [13, 23, 10, 24])
        np.testing.assert_array_equal(endpoints["december"] - endpoints["january"], [3, 3, -5, -1])

    def test_diverging_values_use_sample_deviation(self):
        """У стандартизированных данных среднее равно нулю, выборочное s равно 1."""
        z = standardize(self.data.productivity["y2"])
        self.assertAlmostEqual(z.mean(), 0)
        self.assertAlmostEqual(z.std(ddof=1), 1)
        self.assertEqual(z.idxmin(), 15)
        self.assertEqual(z.idxmax(), 10)

    def test_constant_values_cannot_be_standardized(self):
        """Проверяет ошибку при нулевом стандартном отклонении."""
        with self.assertRaises(ValueError):
            standardize(pd.Series([5.0, 5.0, 5.0]))

    def test_regression_passes_through_means(self):
        """МНК с константой проходит через средние и дает нулевую сумму остатков."""
        table = self.data.productivity
        fit = fit_productivity(table)
        fitted = fit.intercept + fit.slope * table["x17"]
        self.assertAlmostEqual(fitted.mean(), table["y2"].mean())
        self.assertAlmostEqual((table["y2"] - fitted).sum(), 0)


if __name__ == "__main__":
    unittest.main()
