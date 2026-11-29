"""Тесты индивидуального варианта 7 (discrete_series, quartiles_iqr, wma, CLI)."""
import subprocess
import sys
from pathlib import Path
import pytest

from num_series.generator import discrete_series
from num_series.stats import median, quartiles_iqr
from num_series.moving_average import simple_moving_average, centered_moving_average, wma

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "main.py"

def run_cli(*args: str) -> subprocess.CompletedProcess:
    """Запустить main.py с аргументами и вернуть результат."""
    return subprocess.run(
        [sys.executable, str(MAIN), *args],
        capture_output=True,
        text=True,
        cwd=ROOT,
        timeout=30,
    )

class TestDiscreteSeries:
    def test_length_and_seed_reproducibility(self):
        a = discrete_series(1000, seed=42)
        b = discrete_series(1000, seed=42)
        assert len(a) == 1000
        assert a == b

    def test_allowed_values(self):
        data = discrete_series(200, seed=1)
        assert all(x in {1, 2, 3, 4, 5, 1.0, 2.0, 3.0, 4.0, 5.0} for x in data)


class TestQuartilesIQR:
    @pytest.mark.parametrize("data, expected_q1, expected_q3, expected_iqr", [
        ([1, 2, 3, 4, 5], 1.5, 4.5, 3.0),
        ([1, 2, 3, 4, 5, 6], 2.0, 5.0, 3.0),
        ([10, 20, 30, 40], 15.0, 35.0, 20.0),
    ])
    def test_quartiles_even_and_odd_lengths(self, data, expected_q1, expected_q3, expected_iqr):
        q1, q3, iqr = quartiles_iqr(data)
        assert q1 == pytest.approx(expected_q1)
        assert q3 == pytest.approx(expected_q3)
        assert iqr == pytest.approx(expected_iqr)

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            quartiles_iqr([])

class TestWeightedMovingAverage:
    @pytest.mark.parametrize("window", [3, 4])
    def test_wma_even_and_odd_window(self, window):
        data = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        weights = list(range(1, window + 1))
        w_sum = sum(weights)
        expected = [
            sum(x * w for x, w in zip(data[i - window + 1:i + 1], weights)) / w_sum
            for i in range(window - 1, len(data))
        ]
        assert wma(data, window) == pytest.approx(expected)

class TestVariant7EdgeCases:
    def test_even_and_odd_length_and_window(self):
        odd_data = [1.0, 2.0, 3.0, 4.0, 5.0]
        even_data = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]

        assert median(odd_data) == pytest.approx(3.0)
        assert median(even_data) == pytest.approx(3.5)

        assert quartiles_iqr(odd_data) == pytest.approx((1.5, 4.5, 3.0))
        assert quartiles_iqr(even_data) == pytest.approx((2.0, 5.0, 3.0))

        assert len(simple_moving_average(even_data, 3)) == 4
        assert len(wma(even_data, 3)) == 4
        assert len(centered_moving_average(even_data, 3)) == 4

        assert len(simple_moving_average(even_data, 4)) == 3
        assert len(wma(even_data, 4)) == 3
        with pytest.raises(ValueError):
            centered_moving_average(even_data, 4)

class TestVariant7CLI:
    def test_variant7_output_even_and_odd_window(self):
        for w in ("9", "10"):
            r = run_cli("--kind", "discrete", "--n", "100", "--window", w, "--seed", "42")
            assert r.returncode == 0, r.stderr
            assert "Q1" in r.stdout
            assert "Q3" in r.stdout
            assert "IQR" in r.stdout
            assert "WMA" in r.stdout