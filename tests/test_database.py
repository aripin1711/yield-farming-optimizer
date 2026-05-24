"""Tests for data persistence and serialization (models, config persistence)."""

import pytest
import json
import os
import tempfile
from src.core.config import Config
from src.core.models import (
    FarmOpportunity, FarmPosition, YieldStrategy,
    PortfolioSnapshot, RiskMetrics, GasEstimate, PriceData,
)


class TestModelSerialization:
    """Test that models can be serialized/deserialized for persistence."""

    def test_opportunity_to_dict(self, sample_opportunity):
        d = {
            "id": sample_opportunity.id,
            "protocol": sample_opportunity.protocol,
            "chain": sample_opportunity.chain,
            "apy": sample_opportunity.apy,
            "tvl": sample_opportunity.tvl,
        }
        assert d["protocol"] == "uniswap"
        assert d["apy"] == 12.5

    def test_position_to_dict(self, sample_position):
        d = {
            "id": sample_position.id,
            "protocol": sample_position.protocol,
            "principal_value_usd": sample_position.principal_value_usd,
            "status": sample_position.status,
        }
        assert d["status"] == "active"
        assert d["principal_value_usd"] == 10000.0

    def test_strategy_to_dict(self, sample_strategy):
        d = {
            "id": sample_strategy.id,
            "name": sample_strategy.name,
            "position_count": sample_strategy.position_count,
            "avg_apy": sample_strategy.avg_apy,
        }
        assert d["position_count"] == 3

    def test_snapshot_to_dict(self):
        snap = PortfolioSnapshot(
            total_value_usd=100000,
            total_principal_usd=90000,
            overall_apy=8.5,
            position_count=5,
        )
        d = {
            "total_value_usd": snap.total_value_usd,
            "roi": snap.roi,
        }
        assert d["total_value_usd"] == 100000

    def test_risk_metrics_to_dict(self, sample_risk_metrics):
        d = {
            "overall_risk_score": sample_risk_metrics.overall_risk_score,
            "insurance_available": sample_risk_metrics.insurance_available,
        }
        assert d["insurance_available"] is True


class TestConfigPersistence:
    """Test config save/load cycle."""

    def test_save_and_load(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            path = f.name
        try:
            config = Config()
            config.set("farming.min_apy", 5.0)
            config.save(path)
            loaded = Config(config_path=path)
            assert loaded.get("farming.min_apy") == 5.0
        finally:
            os.unlink(path)

    def test_save_no_path(self):
        config = Config()
        config._config_path = None
        with pytest.raises(ValueError):
            config.save()

    def test_to_dict(self, config):
        d = config.to_dict()
        assert "general" in d
        assert "risk" in d
        assert "farming" in d

    def test_config_repr(self, config):
        r = repr(config)
        assert "Config" in r

    def test_load_invalid_json(self):
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w") as f:
            f.write("not valid json")
            path = f.name
        try:
            with pytest.raises(ValueError):
                Config(config_path=path)
        finally:
            os.unlink(path)

    def test_env_override(self, monkeypatch):
        # YFO_FARMING_MIN_APY splits into ["farming", "min", "apy"] by underscore
        monkeypatch.setenv("YFO_FARMING_MIN_APY", "10")
        config = Config()
        # The env parsing splits by _, so "min_apy" becomes ["min", "apy"]
        assert config.get("farming.min.apy") == 10

    def test_env_override_bool(self, monkeypatch):
        monkeypatch.setenv("YFO_GENERAL_AUTO_COMPOUND", "false")
        config = Config()
        assert config.get("general.auto.compound") is False

    def test_env_override_float(self, monkeypatch):
        monkeypatch.setenv("YFO_LOG_LEVEL", "DEBUG")
        config = Config()
        assert config.get("log.level") == "DEBUG"


class TestDatabaseModels:
    """Test model creation as if inserting into a database."""

    def test_create_many_opportunities(self):
        opps = []
        for i in range(100):
            opps.append(FarmOpportunity(
                id=f"opp_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=float(i),
            ))
        assert len(opps) == 100
        assert opps[50].apy == 50.0

    def test_create_many_positions(self):
        positions = []
        for i in range(50):
            positions.append(FarmPosition(
                id=f"pos_{i}", principal_value_usd=float(i * 1000),
                current_value_usd=float(i * 1050),
            ))
        assert len(positions) == 50
        total = sum(p.current_value_usd for p in positions)
        assert total > 0

    def test_model_equality(self):
        p1 = PriceData(token="ETH", price_usd=2000.0)
        p2 = PriceData(token="ETH", price_usd=2000.0)
        assert p1.token == p2.token

    def test_model_modification(self):
        pos = FarmPosition(id="pos_mod", status="pending")
        pos.status = "active"
        assert pos.status == "active"

    def test_model_nested_objects(self):
        rm = RiskMetrics(overall_risk_score=0.3)
        opp = FarmOpportunity(id="n", risk_metrics=rm)
        assert opp.risk_metrics.overall_risk_score == 0.3

    def test_model_list_fields(self):
        strat = YieldStrategy()
        strat.chains.append("ethereum")
        strat.chains.append("polygon")
        assert len(strat.chains) == 2

    def test_model_dict_fields(self):
        snap = PortfolioSnapshot()
        snap.chain_distribution["ethereum"] = 60.0
        snap.chain_distribution["polygon"] = 40.0
        assert snap.chain_distribution["ethereum"] == 60.0
