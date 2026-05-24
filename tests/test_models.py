"""Tests for core data models (models.py)."""

import pytest
from datetime import datetime
from src.core.models import (
    Protocol, Chain, FarmType, PositionStatus, RiskLevel,
    ChainConfig, RiskMetrics, FarmOpportunity, FarmPosition,
    YieldStrategy, AgentStatus, PortfolioSnapshot, GasEstimate,
    PriceData,
)


class TestEnums:
    def test_protocol_values(self):
        assert Protocol.UNISWAP.value == "uniswap"
        assert Protocol.AAVE.value == "aave"
        assert Protocol.COMPOUND.value == "compound"
        assert Protocol.CURVE.value == "curve"
        assert Protocol.LIDO.value == "lido"

    def test_chain_values(self):
        assert Chain.ETHEREUM.value == "ethereum"
        assert Chain.BSC.value == "bsc"
        assert Chain.POLYGON.value == "polygon"
        assert Chain.ARBITRUM.value == "arbitrum"
        assert Chain.BASE.value == "base"

    def test_farm_type_values(self):
        assert FarmType.LP_FARMING.value == "lp_farming"
        assert FarmType.LENDING.value == "lending"
        assert FarmType.STAKING.value == "staking"
        assert FarmType.LIQUID_STAKING.value == "liquid_staking"

    def test_position_status_values(self):
        assert PositionStatus.PENDING.value == "pending"
        assert PositionStatus.ACTIVE.value == "active"
        assert PositionStatus.CLOSED.value == "closed"
        assert PositionStatus.FAILED.value == "failed"

    def test_risk_level_values(self):
        assert RiskLevel.VERY_LOW.value == "very_low"
        assert RiskLevel.LOW.value == "low"
        assert RiskLevel.MEDIUM.value == "medium"
        assert RiskLevel.HIGH.value == "high"
        assert RiskLevel.CRITICAL.value == "critical"

    def test_protocol_enum_count(self):
        assert len(Protocol) == 10

    def test_chain_enum_count(self):
        assert len(Chain) == 8

    def test_farm_type_enum_count(self):
        assert len(FarmType) == 8

    def test_protocol_str_inheritance(self):
        assert isinstance(Protocol.AAVE, str)

    def test_chain_str_inheritance(self):
        assert isinstance(Chain.ETHEREUM, str)


class TestChainConfig:
    def test_defaults(self):
        cc = ChainConfig()
        assert cc.chain == "ethereum"
        assert cc.chain_id == 1
        assert cc.native_token == "ETH"
        assert cc.is_l2 is False

    def test_ws_url_auto_generated(self):
        cc = ChainConfig(rpc_url="https://example.com/rpc")
        assert cc.ws_url == "wss://example.com/rpc"

    def test_custom_chain_config(self):
        cc = ChainConfig(chain="polygon", chain_id=137, native_token="MATIC", is_l2=True)
        assert cc.chain == "polygon"
        assert cc.chain_id == 137
        assert cc.is_l2 is True

    def test_explicit_ws_url_preserved(self):
        cc = ChainConfig(ws_url="wss://custom.example.com")
        assert cc.ws_url == "wss://custom.example.com"


class TestRiskMetrics:
    def test_defaults(self):
        rm = RiskMetrics()
        assert rm.impermanent_loss_risk == 0.0
        assert rm.risk_level == "medium"
        assert rm.insurance_available is False

    def test_calculate_overall_risk(self):
        rm = RiskMetrics(
            impermanent_loss_risk=0.3,
            smart_contract_risk=0.2,
            liquidity_risk=0.15,
            protocol_risk=0.25,
            oracle_risk=0.1,
            regulatory_risk=0.1,
        )
        score = rm.calculate_overall_risk()
        assert 0.0 <= score <= 1.0
        assert rm.risk_level in ("very_low", "low", "medium", "high", "very_high")

    def test_very_low_risk(self):
        rm = RiskMetrics(
            impermanent_loss_risk=0.0,
            smart_contract_risk=0.0,
            liquidity_risk=0.0,
            protocol_risk=0.0,
            oracle_risk=0.0,
            regulatory_risk=0.0,
        )
        score = rm.calculate_overall_risk()
        assert score == 0.0
        assert rm.risk_level == "very_low"

    def test_high_risk(self):
        rm = RiskMetrics(
            impermanent_loss_risk=1.0,
            smart_contract_risk=1.0,
            liquidity_risk=1.0,
            protocol_risk=1.0,
            oracle_risk=1.0,
            regulatory_risk=1.0,
        )
        score = rm.calculate_overall_risk()
        assert score == 1.0
        assert rm.risk_level == "very_high"


class TestFarmOpportunity:
    def test_defaults(self):
        fo = FarmOpportunity()
        assert fo.protocol == "uniswap"
        assert fo.chain == "ethereum"
        assert fo.farm_type == "lp_farming"
        assert fo.is_active is True
        assert fo.discovered_at != ""

    def test_auto_id_generation(self):
        fo = FarmOpportunity(protocol="aave", chain="ethereum", pool_name="aUSDC")
        assert "aave" in fo.id
        assert "aUSDC" in fo.id

    def test_custom_id_preserved(self):
        fo = FarmOpportunity(id="custom_id", pool_name="test")
        assert fo.id == "custom_id"

    def test_token_pair_default(self):
        fo = FarmOpportunity()
        assert fo.token_pair == []

    def test_reward_tokens_default(self):
        fo = FarmOpportunity()
        assert fo.reward_tokens == []

    def test_metadata_default(self):
        fo = FarmOpportunity()
        assert fo.metadata == {}


class TestFarmPosition:
    def test_defaults(self):
        fp = FarmPosition()
        assert fp.protocol == "uniswap"
        assert fp.chain == "ethereum"
        assert fp.status == "active"
        assert fp.opened_at != ""

    def test_net_apy(self):
        fp = FarmPosition(
            principal_value_usd=10000.0,
            current_apy=10.0,
            gas_costs=50.0,
        )
        assert fp.net_apy == pytest.approx(9.5, abs=0.1)

    def test_net_apy_zero_principal(self):
        fp = FarmPosition(principal_value_usd=0.0, current_apy=10.0)
        assert fp.net_apy == 0.0

    def test_roi(self):
        fp = FarmPosition(
            principal_value_usd=10000.0,
            current_value_usd=11000.0,
        )
        assert fp.roi == pytest.approx(10.0, abs=0.1)

    def test_roi_zero_principal(self):
        fp = FarmPosition(principal_value_usd=0.0, current_value_usd=100.0)
        assert fp.roi == 0.0

    def test_roi_negative(self):
        fp = FarmPosition(
            principal_value_usd=10000.0,
            current_value_usd=9000.0,
        )
        assert fp.roi < 0


class TestYieldStrategy:
    def test_defaults(self):
        ys = YieldStrategy()
        assert ys.name == ""
        assert ys.is_active is True
        assert ys.created_at != ""

    def test_position_count(self):
        ys = YieldStrategy(positions=[FarmPosition(), FarmPosition()])
        assert ys.position_count == 2

    def test_avg_apy_empty(self):
        ys = YieldStrategy()
        assert ys.avg_apy == 0.0

    def test_avg_apy_with_positions(self):
        p1 = FarmPosition(current_apy=10.0)
        p2 = FarmPosition(current_apy=20.0)
        ys = YieldStrategy(positions=[p1, p2])
        assert ys.avg_apy == pytest.approx(15.0)

    def test_total_value_usd(self):
        p1 = FarmPosition(current_value_usd=5000.0)
        p2 = FarmPosition(current_value_usd=3000.0)
        ys = YieldStrategy(positions=[p1, p2])
        assert ys.total_value_usd == 8000.0


class TestAgentStatus:
    def test_defaults(self):
        a = AgentStatus()
        assert a.agent_name == "unknown"
        assert a.is_running is False
        assert a.last_run != ""

    def test_success_rate(self):
        a = AgentStatus(total_runs=10, successful_runs=8)
        assert a.success_rate == 80.0

    def test_success_rate_zero_runs(self):
        a = AgentStatus(total_runs=0)
        assert a.success_rate == 0.0

    def test_failure_rate(self):
        a = AgentStatus(total_runs=10, successful_runs=7)
        assert a.failure_rate == pytest.approx(30.0)


class TestPortfolioSnapshot:
    def test_defaults(self):
        ps = PortfolioSnapshot()
        assert ps.total_value_usd == 0.0
        assert ps.timestamp != ""

    def test_roi(self):
        ps = PortfolioSnapshot(
            total_value_usd=11000.0,
            total_principal_usd=10000.0,
        )
        assert ps.roi == pytest.approx(10.0, abs=0.1)

    def test_roi_zero_principal(self):
        ps = PortfolioSnapshot(total_value_usd=100.0, total_principal_usd=0.0)
        assert ps.roi == 0.0


class TestGasEstimate:
    def test_defaults(self):
        ge = GasEstimate()
        assert ge.chain == "ethereum"
        assert ge.timestamp != ""

    def test_custom_values(self):
        ge = GasEstimate(chain="polygon", gas_units=200000, gas_cost_usd=0.5)
        assert ge.chain == "polygon"
        assert ge.gas_units == 200000


class TestPriceData:
    def test_defaults(self):
        pd = PriceData()
        assert pd.price_usd == 0.0
        assert pd.timestamp != ""

    def test_custom_values(self):
        pd = PriceData(token="ETH", symbol="ETH", price_usd=2000.0, source="coingecko")
        assert pd.token == "ETH"
        assert pd.price_usd == 2000.0
