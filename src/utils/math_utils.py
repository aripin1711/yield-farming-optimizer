"""Mathematical utilities for APY calculations, IL formulas, and financial math."""

import math
from typing import List, Optional, Tuple


def apy_to_apy(apy: float, compounds_per_year: int = 365) -> float:
    """Convert APY to APR given compounding frequency.

    Args:
        apy: Annual Percentage Yield as decimal (e.g., 0.10 for 10%)
        compounds_per_year: Number of compounding periods per year

    Returns:
        Annual Percentage Rate as decimal
    """
    if apy <= -1:
        return 0.0
    if compounds_per_year <= 0:
        return apy
    return compounds_per_year * ((1 + apy) ** (1.0 / compounds_per_year) - 1)


def apr_to_apy(apr: float, compounds_per_year: int = 365) -> float:
    """Convert APR to APY given compounding frequency.

    Args:
        apr: Annual Percentage Rate as decimal (e.g., 0.10 for 10%)
        compounds_per_year: Number of compounding periods per year

    Returns:
        Annual Percentage Yield as decimal
    """
    if compounds_per_year <= 0:
        return apr
    return (1 + apr / compounds_per_year) ** compounds_per_year - 1


def calculate_compound_yield(
    principal: float,
    apr: float,
    days: int,
    compounds_per_day: int = 1,
) -> float:
    """Calculate compound yield over a period.

    Args:
        principal: Initial investment amount
        apr: Annual Percentage Rate as decimal
        days: Number of days
        compounds_per_day: Compounding frequency per day

    Returns:
        Final amount after compounding
    """
    if principal <= 0 or days <= 0:
        return principal
    n = compounds_per_day * 365
    t = days / 365.0
    return principal * (1 + apr / n) ** (n * t)


def calculate_daily_yield(principal: float, apy: float) -> float:
    """Calculate daily yield from APY.

    Args:
        principal: Investment amount in USD
        apy: Annual Percentage Yield as decimal

    Returns:
        Daily yield in USD
    """
    daily_rate = (1 + apy) ** (1 / 365) - 1
    return principal * daily_rate


def calculate_weekly_yield(principal: float, apy: float) -> float:
    """Calculate weekly yield from APY."""
    weekly_rate = (1 + apy) ** (1 / 52) - 1
    return principal * weekly_rate


def calculate_monthly_yield(principal: float, apy: float) -> float:
    """Calculate monthly yield from APY."""
    monthly_rate = (1 + apy) ** (1 / 12) - 1
    return principal * monthly_rate


def impermanent_loss(price_ratio: float) -> float:
    """Calculate impermanent loss for a 50/50 LP position.

    Args:
        price_ratio: New price / Initial price of one asset vs the other
                     (e.g., 2.0 means one asset doubled)

    Returns:
        Impermanent loss as a negative decimal (e.g., -0.006 = 0.6% loss)
    """
    if price_ratio <= 0:
        return 0.0
    il = 2 * math.sqrt(price_ratio) / (1 + price_ratio) - 1
    return il


def impermanent_loss_asymmetric(price_change_a: float, price_change_b: float) -> float:
    """Calculate IL for asymmetric price changes.

    Args:
        price_change_a: Price multiplier for token A (1.0 = no change)
        price_change_b: Price multiplier for token B (1.0 = no change)

    Returns:
        Impermanent loss as a negative decimal
    """
    if price_change_a <= 0 or price_change_b <= 0:
        return 0.0
    if price_change_b == 0:
        return 0.0
    price_ratio = price_change_a / price_change_b
    return impermanent_loss(price_ratio)


def calculate_il_break_even(apy: float, price_ratio: float) -> int:
    """Calculate days to break even on IL vs yield.

    Args:
        apy: Annual Percentage Yield as decimal
        price_ratio: Expected price ratio change

    Returns:
        Number of days to break even, or -1 if never
    """
    il = abs(impermanent_loss(price_ratio))
    if il == 0:
        return 0
    daily_yield_rate = (1 + apy) ** (1 / 365) - 1
    if daily_yield_rate <= 0:
        return -1
    days = il / daily_yield_rate
    return int(math.ceil(days))


def sharpe_ratio(returns: List[float], risk_free_rate: float = 0.04) -> float:
    """Calculate Sharpe ratio for a series of returns.

    Args:
        returns: List of periodic returns as decimals
        risk_free_rate: Annual risk-free rate as decimal

    Returns:
        Sharpe ratio
    """
    if len(returns) < 2:
        return 0.0
    n = len(returns)
    mean_return = sum(returns) / n
    annualized_return = mean_return * 365
    variance = sum((r - mean_return) ** 2 for r in returns) / (n - 1)
    daily_rf = risk_free_rate / 365
    if variance == 0:
        return 0.0
    std_dev = math.sqrt(variance) * math.sqrt(365)
    if std_dev == 0:
        return 0.0
    return (annualized_return - risk_free_rate) / std_dev


def max_drawdown(values: List[float]) -> float:
    """Calculate maximum drawdown from a series of values.

    Args:
        values: List of portfolio values over time

    Returns:
        Maximum drawdown as a negative decimal
    """
    if len(values) < 2:
        return 0.0
    peak = values[0]
    max_dd = 0.0
    for value in values:
        if value > peak:
            peak = value
        dd = (value - peak) / peak if peak > 0 else 0
        if dd < max_dd:
            max_dd = dd
    return max_dd


def calculate_tvl_weight(tvl: float, total_tvl: float) -> float:
    """Calculate TVL weight in a portfolio.

    Args:
        tvl: Pool TVL
        total_tvl: Total portfolio TVL

    Returns:
        Weight as decimal
    """
    if total_tvl <= 0:
        return 0.0
    return tvl / total_tvl


def weighted_average_apy(positions: List[Tuple[float, float]]) -> float:
    """Calculate weighted average APY across positions.

    Args:
        positions: List of (value_usd, apy) tuples

    Returns:
        Weighted average APY as decimal
    """
    total_value = sum(v for v, _ in positions)
    if total_value <= 0:
        return 0.0
    return sum(v * a for v, a in positions) / total_value


def normalize_score(value: float, min_val: float, max_val: float) -> float:
    """Normalize a value to 0-1 range.

    Args:
        value: Value to normalize
        min_val: Minimum value in range
        max_val: Maximum value in range

    Returns:
        Normalized value between 0 and 1
    """
    if max_val == min_val:
        return 0.5
    return max(0.0, min(1.0, (value - min_val) / (max_val - min_val)))


def exponential_moving_average(values: List[float], period: int) -> List[float]:
    """Calculate exponential moving average.

    Args:
        values: List of values
        period: EMA period

    Returns:
        List of EMA values
    """
    if not values or period <= 0:
        return []
    multiplier = 2 / (period + 1)
    ema = [values[0]]
    for i in range(1, len(values)):
        val = values[i] * multiplier + ema[-1] * (1 - multiplier)
        ema.append(val)
    return ema


def predict_apy_trend(historical_apys: List[float], days_ahead: int = 7) -> float:
    """Simple linear regression APY prediction.

    Args:
        historical_apys: List of historical APY values
        days_ahead: Number of days to predict ahead

    Returns:
        Predicted APY
    """
    if len(historical_apys) < 2:
        return historical_apys[-1] if historical_apys else 0.0
    n = len(historical_apys)
    x_mean = (n - 1) / 2
    y_mean = sum(historical_apys) / n
    numerator = sum((i - x_mean) * (y - y_mean) for i, y in enumerate(historical_apys))
    denominator = sum((i - x_mean) ** 2 for i in range(n))
    if denominator == 0:
        return y_mean
    slope = numerator / denominator
    intercept = y_mean - slope * x_mean
    predicted = slope * (n - 1 + days_ahead) + intercept
    return max(predicted, 0.0)


def calculate_gas_roi(
    position_value: float,
    apy: float,
    gas_cost: float,
    holding_days: int,
) -> float:
    """Calculate ROI after gas costs.

    Args:
        position_value: Position value in USD
        apy: APY as decimal
        gas_cost: Total gas cost in USD
        holding_days: Expected holding period in days

    Returns:
        Net ROI as decimal after gas costs
    """
    if position_value <= 0 or holding_days <= 0:
        return 0.0
    yield_earned = position_value * ((1 + apy) ** (holding_days / 365) - 1)
    net_profit = yield_earned - gas_cost
    return net_profit / position_value


def optimal_harvest_interval(
    daily_yield: float,
    harvest_gas_cost: float,
    auto_compound_benefit: float = 0.001,
) -> int:
    """Calculate optimal harvest interval in days.

    Args:
        daily_yield: Daily yield in USD
        harvest_gas_cost: Gas cost per harvest in USD
        auto_compound_benefit: Daily benefit from compounding

    Returns:
        Optimal number of days between harvests
    """
    if daily_yield <= 0 or harvest_gas_cost <= 0:
        return 30
    days = max(1, int(math.sqrt(harvest_gas_cost / (daily_yield * auto_compound_benefit))))
    return min(days, 30)
