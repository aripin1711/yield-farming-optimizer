"""Tests for math utility functions."""

import pytest
import math
from src.utils.math_utils import (
    apy_to_apy, apr_to_apy, calculate_compound_yield,
    calculate_daily_yield, calculate_weekly_yield, calculate_monthly_yield,
    impermanent_loss, impermanent_loss_asymmetric, calculate_il_break_even,
    sharpe_ratio, max_drawdown, calculate_tvl_weight, weighted_average_apy,
    normalize_score, exponential_moving_average, predict_apy_trend,
    calculate_gas_roi, optimal_harvest_interval,
)


class TestApyAprConversions:
    def test_apy_to_apy_basic(self):
        # 10% APY with daily compounding
        result = apy_to_apy(0.10, 365)
        assert result > 0
        assert result < 0.10  # APR should be less than APY

    def test_apy_to_apy_negative(self):
        result = apy_to_apy(-2.0)
        assert result == 0.0

    def test_apy_to_apy_zero_compounds(self):
        result = apy_to_apy(0.10, 0)
        assert result == 0.10

    def test_apr_to_apy_basic(self):
        result = apr_to_apy(0.10, 365)
        assert result > 0.10  # APY should be greater than APR

    def test_apr_to_apy_zero_compounds(self):
        result = apr_to_apy(0.10, 0)
        assert result == 0.10

    def test_apy_apr_roundtrip(self):
        original_apr = 0.08
        apy = apr_to_apy(original_apr, 365)
        recovered_apr = apy_to_apy(apy, 365)
        assert recovered_apr == pytest.approx(original_apr, abs=1e-10)


class TestCompoundYield:
    def test_basic_compound(self):
        result = calculate_compound_yield(10000, 0.10, 365, 1)
        assert result > 11000

    def test_zero_principal(self):
        result = calculate_compound_yield(0, 0.10, 365, 1)
        assert result == 0

    def test_zero_days(self):
        result = calculate_compound_yield(10000, 0.10, 0, 1)
        assert result == 10000

    def test_daily_vs_annual_compound(self):
        daily = calculate_compound_yield(10000, 0.10, 365, 365)
        annual = calculate_compound_yield(10000, 0.10, 365, 1)
        assert daily >= annual


class TestYieldCalculations:
    def test_daily_yield(self):
        result = calculate_daily_yield(100000, 0.10)
        assert result > 0
        assert result < 100

    def test_weekly_yield(self):
        result = calculate_weekly_yield(100000, 0.10)
        daily = calculate_daily_yield(100000, 0.10)
        assert result > daily

    def test_monthly_yield(self):
        result = calculate_monthly_yield(100000, 0.10)
        weekly = calculate_weekly_yield(100000, 0.10)
        assert result > weekly


class TestImpermanentLoss:
    def test_no_change(self):
        il = impermanent_loss(1.0)
        assert il == pytest.approx(0.0, abs=1e-10)

    def test_price_doubles(self):
        il = impermanent_loss(2.0)
        assert il < 0  # IL is always negative
        assert abs(il) < 0.1  # About -5.7% for 2x

    def test_price_halves(self):
        il = impermanent_loss(0.5)
        assert il < 0
        assert abs(il) < 0.1

    def test_zero_ratio(self):
        il = impermanent_loss(0.0)
        assert il == 0.0

    def test_negative_ratio(self):
        il = impermanent_loss(-1.0)
        assert il == 0.0

    def test_asymmetric_il(self):
        il = impermanent_loss_asymmetric(2.0, 1.0)
        assert il < 0

    def test_asymmetric_il_zero(self):
        il = impermanent_loss_asymmetric(0.0, 1.0)
        assert il == 0.0

    def test_asymmetric_same_price(self):
        il = impermanent_loss_asymmetric(1.0, 1.0)
        assert il == pytest.approx(0.0, abs=1e-10)

    def test_il_break_even(self):
        days = calculate_il_break_even(0.10, 2.0)
        assert days > 0

    def test_il_break_even_no_il(self):
        days = calculate_il_break_even(0.10, 1.0)
        assert days == 0


class TestSharpeRatio:
    def test_positive_returns(self):
        returns = [0.001] * 30
        sr = sharpe_ratio(returns)
        assert sr > 0

    def test_single_return(self):
        sr = sharpe_ratio([0.001])
        assert sr == 0.0

    def test_zero_variance(self):
        # All same returns: variance=0, function returns 0
        sr = sharpe_ratio([0.0] * 10)
        assert sr == 0.0


class TestMaxDrawdown:
    def test_no_drawdown(self):
        values = [100, 110, 120, 130]
        dd = max_drawdown(values)
        assert dd == 0.0

    def test_with_drawdown(self):
        values = [100, 120, 80, 110]
        dd = max_drawdown(values)
        assert dd < 0
        assert dd == pytest.approx(-1 / 3, abs=0.01)

    def test_single_value(self):
        dd = max_drawdown([100])
        assert dd == 0.0


class TestTVLWeight:
    def test_basic_weight(self):
        w = calculate_tvl_weight(50000, 200000)
        assert w == pytest.approx(0.25)

    def test_zero_total(self):
        w = calculate_tvl_weight(50000, 0)
        assert w == 0.0


class TestWeightedAverageAPY:
    def test_basic(self):
        positions = [(10000, 0.10), (5000, 0.20)]
        result = weighted_average_apy(positions)
        expected = (10000 * 0.10 + 5000 * 0.20) / 15000
        assert result == pytest.approx(expected)

    def test_empty(self):
        assert weighted_average_apy([]) == 0.0

    def test_zero_total_value(self):
        assert weighted_average_apy([(0, 0.10)]) == 0.0


class TestNormalizeScore:
    def test_basic(self):
        assert normalize_score(5, 0, 10) == pytest.approx(0.5)

    def test_min_value(self):
        assert normalize_score(0, 0, 10) == pytest.approx(0.0)

    def test_max_value(self):
        assert normalize_score(10, 0, 10) == pytest.approx(1.0)

    def test_equal_min_max(self):
        assert normalize_score(5, 5, 5) == 0.5

    def test_clamping(self):
        assert normalize_score(15, 0, 10) == pytest.approx(1.0)
        assert normalize_score(-5, 0, 10) == pytest.approx(0.0)


class TestEMA:
    def test_basic(self):
        result = exponential_moving_average([1, 2, 3, 4, 5], 3)
        assert len(result) == 5
        assert result[0] == 1

    def test_empty(self):
        assert exponential_moving_average([], 5) == []

    def test_zero_period(self):
        assert exponential_moving_average([1, 2, 3], 0) == []


class TestPredictAPYTrend:
    def test_basic(self):
        apys = [5.0, 5.5, 6.0, 6.5, 7.0]
        predicted = predict_apy_trend(apys, 7)
        assert predicted > 0

    def test_single_value(self):
        predicted = predict_apy_trend([5.0], 7)
        assert predicted == 5.0

    def test_empty(self):
        predicted = predict_apy_trend([], 7)
        assert predicted == 0.0

    def test_flat_trend(self):
        apys = [5.0] * 30
        predicted = predict_apy_trend(apys, 7)
        assert predicted == pytest.approx(5.0, abs=0.1)


class TestGasROI:
    def test_basic(self):
        roi = calculate_gas_roi(10000, 0.10, 50, 365)
        assert roi > 0

    def test_zero_value(self):
        assert calculate_gas_roi(0, 0.10, 50, 365) == 0.0

    def test_zero_days(self):
        assert calculate_gas_roi(10000, 0.10, 50, 0) == 0.0


class TestOptimalHarvestInterval:
    def test_basic(self):
        interval = optimal_harvest_interval(100.0, 5.0)
        assert 1 <= interval <= 30

    def test_zero_yield(self):
        assert optimal_harvest_interval(0, 5.0) == 30

    def test_zero_gas(self):
        assert optimal_harvest_interval(100.0, 0) == 30
