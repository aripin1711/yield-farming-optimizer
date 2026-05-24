"""Tests for CLI-adjacent functionality (Config, Validators, Exceptions)."""

import pytest
from src.core.config import Config
from src.core.exceptions import (
    YieldOptimizerError, AgentError, ConnectorError, StrategyError,
    ExecutionError, MonitoringError, ValidationError, DatabaseError,
    PriceFeedError, GasEstimationError, RebalanceError,
    RiskThresholdExceeded,
)
from src.utils.validators import (
    validate_address, validate_amount, validate_apy, validate_chain,
    validate_protocol, validate_token_pair, validate_percentage,
    validate_risk_score, validate_strategy_config, sanitize_string,
)


class TestConfig:
    def test_get_default(self, config):
        assert config.get("general.log_level") == "INFO"

    def test_get_nested(self, config):
        assert config.get("risk.max_portfolio_risk_score") == 0.6

    def test_get_missing(self, config):
        assert config.get("nonexistent.key", "default") == "default"

    def test_set_value(self, config):
        config.set("custom.value", 42)
        assert config.get("custom.value") == 42

    def test_set_nested_create(self, config):
        config.set("a.b.c.d", "deep")
        assert config.get("a.b.c.d") == "deep"

    def test_get_chain_config(self, config):
        cc = config.get_chain_config("ethereum")
        assert cc.chain_id == 1

    def test_get_chain_config_unknown(self, config):
        cc = config.get_chain_config("unknown_chain")
        assert cc.chain == "unknown_chain"

    def test_get_enabled_chains(self, config):
        chains = config.get_enabled_chains()
        assert "ethereum" in chains

    def test_get_enabled_protocols(self, config):
        protos = config.get_enabled_protocols()
        assert "aave" in protos

    def test_is_protocol_blacklisted(self, config):
        assert config.is_protocol_blacklisted("uniswap") is False

    def test_is_protocol_blacklisted_actual(self, monkeypatch):
        config = Config()
        config.set("protocols.blacklisted", ["ponzi_protocol"])
        assert config.is_protocol_blacklisted("ponzi_protocol") is True

    def test_get_risk_params(self, config):
        rp = config.get_risk_params()
        assert "max_portfolio_risk_score" in rp

    def test_get_farming_params(self, config):
        fp = config.get_farming_params()
        assert "min_apy" in fp

    def test_validate(self, config):
        warnings = config.validate()
        assert isinstance(warnings, list)

    def test_validate_high_risk(self):
        config = Config()
        config.set("risk.max_portfolio_risk_score", 0.9)
        config.set("risk.max_single_position_pct", 60.0)
        warnings = config.validate()
        assert any("risk" in w.lower() for w in warnings)

    def test_validate_high_apy(self):
        config = Config()
        config.set("farming.min_apy", 200.0)
        config.set("farming.max_apy", 20000.0)
        warnings = config.validate()
        assert len(warnings) > 0


class TestExceptions:
    def test_base_exception(self):
        e = YieldOptimizerError("test error", code="TEST")
        assert str(e) == "test error"
        assert e.code == "TEST"
        d = e.to_dict()
        assert d["error"] == "TEST"

    def test_agent_error(self):
        e = AgentError("scout", "scan failed")
        assert e.agent_name == "scout"
        assert "scout" in str(e)
        assert e.code == "AGENT_ERROR"

    def test_connector_error(self):
        e = ConnectorError("chain", "connection failed")
        assert e.connector_name == "chain"
        assert e.code == "CONNECTOR_ERROR"

    def test_strategy_error(self):
        e = StrategyError("invalid allocation")
        assert e.code == "STRATEGY_ERROR"

    def test_execution_error(self):
        e = ExecutionError("pos1", "tx reverted")
        assert e.position_id == "pos1"
        assert e.code == "EXECUTION_ERROR"

    def test_monitoring_error(self):
        e = MonitoringError("pos1", "stale data")
        assert e.position_id == "pos1"
        assert e.code == "MONITORING_ERROR"

    def test_validation_error(self):
        e = ValidationError("apy", "out of range")
        assert e.field == "apy"
        assert e.code == "VALIDATION_ERROR"

    def test_database_error(self):
        e = DatabaseError("insert", "constraint violated")
        assert e.operation == "insert"
        assert e.code == "DATABASE_ERROR"

    def test_price_feed_error(self):
        e = PriceFeedError("coingecko", "timeout")
        assert e.source == "coingecko"
        assert e.code == "PRICE_FEED_ERROR"

    def test_gas_estimation_error(self):
        e = GasEstimationError("ethereum", "node unavailable")
        assert e.chain == "ethereum"
        assert e.code == "GAS_ESTIMATION_ERROR"

    def test_rebalance_error(self):
        e = RebalanceError("insufficient liquidity")
        assert e.code == "REBALANCE_ERROR"

    def test_risk_threshold_exceeded(self):
        e = RiskThresholdExceeded("il_risk", 0.8, 0.5)
        assert e.metric == "il_risk"
        assert e.value == 0.8
        assert e.threshold == 0.5

    def test_exception_details(self):
        e = AgentError("test", "msg", details={"key": "val"})
        assert e.details["key"] == "val"


class TestValidators:
    def test_validate_address_valid(self):
        assert validate_address("0x" + "a" * 40) is True

    def test_validate_address_invalid(self):
        with pytest.raises(ValidationError):
            validate_address("not_an_address")

    def test_validate_address_empty(self):
        with pytest.raises(ValidationError):
            validate_address("")

    def test_validate_amount_valid(self):
        assert validate_amount(100.0, 0, 10000) is True

    def test_validate_amount_below_min(self):
        with pytest.raises(ValidationError):
            validate_amount(-1.0, 0, 10000)

    def test_validate_amount_above_max(self):
        with pytest.raises(ValidationError):
            validate_amount(20000.0, 0, 10000)

    def test_validate_apy_valid(self):
        assert validate_apy(10.5) is True

    def test_validate_apy_too_low(self):
        with pytest.raises(ValidationError):
            validate_apy(-200)

    def test_validate_apy_too_high(self):
        with pytest.raises(ValidationError):
            validate_apy(200000)

    def test_validate_chain_valid(self):
        assert validate_chain("ethereum") is True

    def test_validate_chain_invalid(self):
        with pytest.raises(ValidationError):
            validate_chain("solana")

    def test_validate_protocol_valid(self):
        assert validate_protocol("uniswap") is True

    def test_validate_protocol_invalid(self):
        with pytest.raises(ValidationError):
            validate_protocol("unknown_protocol")

    def test_validate_token_pair_valid(self):
        assert validate_token_pair(["WETH", "USDC"]) is True

    def test_validate_token_pair_too_short(self):
        with pytest.raises(ValidationError):
            validate_token_pair(["WETH"])

    def test_validate_percentage_valid(self):
        assert validate_percentage(50.0) is True

    def test_validate_percentage_out_of_range(self):
        with pytest.raises(ValidationError):
            validate_percentage(150.0)

    def test_validate_risk_score_valid(self):
        assert validate_risk_score(0.5) is True

    def test_validate_risk_score_invalid(self):
        with pytest.raises(ValidationError):
            validate_risk_score(1.5)

    def test_validate_strategy_config_valid(self):
        config = {"name": "test", "target_apy": 10.0, "max_risk_score": 0.5}
        is_valid, warnings = validate_strategy_config(config)
        assert is_valid is True

    def test_validate_strategy_config_missing(self):
        config = {}
        is_valid, warnings = validate_strategy_config(config)
        assert is_valid is False
        assert len(warnings) > 0

    def test_sanitize_string(self):
        assert sanitize_string("hello world") == "hello world"
        assert sanitize_string("test<script>alert(1)</script>") == "testscriptalert1script"
        assert sanitize_string("a" * 300, max_length=10) == "a" * 10
        assert sanitize_string(123) == ""
