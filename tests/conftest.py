"""Shared test fixtures for YieldFarmingOptimizer tests."""

import pytest
import sys
import os

# Ensure src is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.core.config import Config
from src.core.models import (
    ChainConfig, RiskMetrics, FarmOpportunity, FarmPosition,
    YieldStrategy, AgentStatus, PortfolioSnapshot, GasEstimate,
    PriceData, Protocol, Chain, FarmType, PositionStatus, RiskLevel,
)
from src.core.exceptions import (
    YieldOptimizerError, AgentError, ConnectorError, StrategyError,
    ExecutionError, MonitoringError, ValidationError, DatabaseError,
    PriceFeedError, GasEstimationError, RebalanceError,
    RiskThresholdExceeded,
)
from src.connectors.chain_connector import ChainConnector, BlockInfo, TransactionInfo
from src.connectors.defi_connector import DeFiConnector, PoolInfo
from src.connectors.price_feed import PriceFeedConnector
from src.analyzers.apy_analyzer import APYAnalyzer, APYAnalysisResult
from src.analyzers.risk_analyzer import RiskAnalyzer, RiskAnalysisResult
from src.analyzers.gas_analyzer import GasAnalyzer, GasAnalysisResult


@pytest.fixture
def config():
    """Create a default Config instance."""
    return Config()


@pytest.fixture
def chain_connector(config):
    """Create a ChainConnector instance."""
    return ChainConnector(config)


@pytest.fixture
def defi_connector():
    """Create a DeFiConnector instance."""
    return DeFiConnector()


@pytest.fixture
def price_feed():
    """Create a PriceFeedConnector instance."""
    return PriceFeedConnector()


@pytest.fixture
def apy_analyzer():
    """Create an APYAnalyzer instance."""
    return APYAnalyzer()


@pytest.fixture
def risk_analyzer():
    """Create a RiskAnalyzer instance."""
    return RiskAnalyzer()


@pytest.fixture
def gas_analyzer(chain_connector):
    """Create a GasAnalyzer instance."""
    return GasAnalyzer(chain_connector=chain_connector)


@pytest.fixture
def sample_risk_metrics():
    """Create sample RiskMetrics."""
    return RiskMetrics(
        impermanent_loss_risk=0.3,
        smart_contract_risk=0.2,
        liquidity_risk=0.15,
        protocol_risk=0.25,
        oracle_risk=0.1,
        regulatory_risk=0.1,
        overall_risk_score=0.0,
        risk_level="medium",
        confidence=0.8,
        audit_count=4,
        days_since_audit=90,
        tvl_trend_7d=5.0,
        exploit_history=0,
        insurance_available=True,
        coverage_ratio=0.5,
    )


@pytest.fixture
def sample_opportunity():
    """Create a sample FarmOpportunity."""
    return FarmOpportunity(
        id="test_uni_eth_usdc",
        protocol="uniswap",
        chain="ethereum",
        pool_address="0x" + "a" * 40,
        pool_name="WETH/USDC",
        farm_type="lp_farming",
        token_pair=["WETH", "USDC"],
        apy=12.5,
        apy_base=8.0,
        apy_reward=4.5,
        tvl=50000000.0,
        tvl_change_24h=2.5,
        volume_24h=5000000.0,
        fee_tier=0.3,
        reward_tokens=["UNI"],
        is_active=True,
        min_deposit=100.0,
        max_deposit=1000000.0,
        lock_period_days=0,
        auto_compound=False,
        boosted=False,
        boost_multiplier=1.0,
    )


@pytest.fixture
def sample_lending_opportunity():
    """Create a sample lending FarmOpportunity."""
    return FarmOpportunity(
        id="test_aave_usdc",
        protocol="aave",
        chain="ethereum",
        pool_address="0x" + "b" * 40,
        pool_name="aUSDC",
        farm_type="lending",
        token_pair=["USDC"],
        apy=4.5,
        apy_base=3.5,
        apy_reward=1.0,
        tvl=200000000.0,
        tvl_change_24h=0.5,
        volume_24h=0.0,
        fee_tier=0.0,
        reward_tokens=["AAVE"],
        is_active=True,
        min_deposit=10.0,
        lock_period_days=0,
        auto_compound=True,
    )


@pytest.fixture
def sample_stablecoin_opportunity():
    """Create a sample stablecoin pool opportunity."""
    return FarmOpportunity(
        id="test_curve_3pool",
        protocol="curve",
        chain="ethereum",
        pool_address="0x" + "c" * 40,
        pool_name="curve-3pool",
        farm_type="stablecoin_pool",
        token_pair=["DAI", "USDC", "USDT"],
        apy=3.0,
        apy_base=2.0,
        apy_reward=1.0,
        tvl=500000000.0,
        tvl_change_24h=0.1,
        volume_24h=20000000.0,
        fee_tier=0.04,
        reward_tokens=["CRV"],
        is_active=True,
    )


@pytest.fixture
def sample_position(sample_opportunity):
    """Create a sample FarmPosition."""
    return FarmPosition(
        id="pos_test_001",
        opportunity_id=sample_opportunity.id,
        protocol="uniswap",
        chain="ethereum",
        pool_address=sample_opportunity.pool_address,
        pool_name="WETH/USDC",
        farm_type="lp_farming",
        token_pair=["WETH", "USDC"],
        principal_amount=10000.0,
        principal_value_usd=10000.0,
        current_value_usd=10500.0,
        entry_apy=12.5,
        current_apy=11.0,
        realized_gains=200.0,
        unrealized_gains=300.0,
        impermanent_loss=-0.02,
        gas_costs=15.0,
        status="active",
        auto_compound=True,
        strategy_id="strat_test",
    )


@pytest.fixture
def sample_strategy(sample_position):
    """Create a sample YieldStrategy."""
    pos2 = FarmPosition(
        id="pos_test_002",
        protocol="aave",
        chain="ethereum",
        pool_name="aUSDC",
        farm_type="lending",
        token_pair=["USDC"],
        principal_value_usd=5000.0,
        current_value_usd=5100.0,
        entry_apy=4.5,
        current_apy=4.5,
        status="active",
    )
    pos3 = FarmPosition(
        id="pos_test_003",
        protocol="curve",
        chain="polygon",
        pool_name="curve-3pool",
        farm_type="stablecoin_pool",
        token_pair=["DAI", "USDC", "USDT"],
        principal_value_usd=5000.0,
        current_value_usd=5050.0,
        entry_apy=3.0,
        current_apy=3.0,
        status="active",
    )
    return YieldStrategy(
        id="strat_test_001",
        name="Test Strategy",
        description="A test strategy",
        positions=[sample_position, pos2, pos3],
        target_apy=8.0,
        max_risk_score=0.6,
        total_allocated_usd=20000.0,
        chains=["ethereum", "polygon"],
        protocols=["uniswap", "aave", "curve"],
        farm_types=["lp_farming", "lending", "stablecoin_pool"],
        rebalance_threshold=0.05,
        auto_compound=True,
        max_gas_percent=2.0,
        diversification_min=3,
        diversification_max=10,
    )


@pytest.fixture
def sample_pool_info():
    """Create a sample PoolInfo."""
    return PoolInfo(
        address="0x" + "d" * 40,
        protocol="uniswap",
        chain="ethereum",
        name="WETH/USDC",
        tokens=["WETH", "USDC"],
        tvl=50000000.0,
        apy=12.5,
        apy_base=8.0,
        apy_reward=4.5,
        fee_tier=0.3,
        volume_24h=5000000.0,
        reserve0=25000000.0,
        reserve1=25000000.0,
        reward_tokens=["UNI"],
        is_active=True,
    )
