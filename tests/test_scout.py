"""Tests for ScoutAgent."""

import pytest
from src.agents.scout import ScoutAgent
from src.agents.base_agent import BaseAgent
from src.core.models import FarmOpportunity
from src.core.exceptions import AgentError


class TestScoutAgent:
    def test_init(self, config):
        scout = ScoutAgent(config=config)
        assert scout.NAME == "scout"

    def test_inherits_base_agent(self, config):
        scout = ScoutAgent(config=config)
        assert isinstance(scout, BaseAgent)

    def test_status(self, config):
        scout = ScoutAgent(config=config)
        status = scout.status()
        assert status["agent"] == "scout"
        assert "chains" in status

    def test_get_enabled_chains(self, config):
        scout = ScoutAgent(config=config)
        chains = scout._get_enabled_chains()
        assert "ethereum" in chains

    def test_get_enabled_chains_no_config(self):
        scout = ScoutAgent(config=None)
        chains = scout._get_enabled_chains()
        assert "ethereum" in chains

    def test_determine_farm_type_lending(self, config):
        scout = ScoutAgent(config=config)

        class MockPool:
            protocol = "aave"
            tokens = ["USDC"]
        assert scout._determine_farm_type(MockPool()) == "lending"

    def test_determine_farm_type_liquid_staking(self, config):
        scout = ScoutAgent(config=config)

        class MockPool:
            protocol = "lido"
            tokens = ["ETH"]
        assert scout._determine_farm_type(MockPool()) == "liquid_staking"

    def test_determine_farm_type_stablecoin(self, config):
        scout = ScoutAgent(config=config)

        class MockPool:
            protocol = "curve"
            tokens = ["USDC", "USDT", "DAI"]
        assert scout._determine_farm_type(MockPool()) == "stablecoin_pool"

    def test_determine_farm_type_lp(self, config):
        scout = ScoutAgent(config=config)

        class MockPool:
            protocol = "uniswap"
            tokens = ["WETH", "USDC"]
        assert scout._determine_farm_type(MockPool()) == "lp_farming"

    def test_rank_opportunities(self, config, sample_opportunity):
        scout = ScoutAgent(config=config)
        opp2 = FarmOpportunity(
            id="opp2", apy=20.0, tvl=100000000.0, volume_24h=10000000.0,
            auto_compound=True,
        )
        ranked = scout._rank_opportunities([sample_opportunity, opp2])
        assert len(ranked) == 2

    def test_filter_opportunities(self, config, sample_opportunity):
        scout = ScoutAgent(config=config)
        sample_opportunity.tvl = 50000000
        filtered = scout._filter_opportunities([sample_opportunity])
        assert len(filtered) == 1

    def test_filter_opportunities_low_tvl(self, config):
        scout = ScoutAgent(config=config)
        opp = FarmOpportunity(
            id="low", tvl=100.0, apy=5.0, protocol="uniswap", chain="ethereum",
        )
        filtered = scout._filter_opportunities([opp])
        assert len(filtered) == 0

    def test_get_opportunity(self, config, sample_opportunity):
        scout = ScoutAgent(config=config)
        scout._opportunities[sample_opportunity.id] = sample_opportunity
        result = scout.get_opportunity(sample_opportunity.id)
        assert result is sample_opportunity

    def test_get_opportunity_missing(self, config):
        scout = ScoutAgent(config=config)
        assert scout.get_opportunity("nonexistent") is None

    def test_get_all_opportunities(self, config, sample_opportunity):
        scout = ScoutAgent(config=config)
        scout._opportunities[sample_opportunity.id] = sample_opportunity
        all_opps = scout.get_all_opportunities()
        assert len(all_opps) == 1

    def test_get_scan_history(self, config):
        scout = ScoutAgent(config=config)
        history = scout.get_scan_history()
        assert isinstance(history, list)

    def test_process_returns_cached(self, config, sample_opportunity):
        scout = ScoutAgent(config=config)
        scout._opportunities[sample_opportunity.id] = sample_opportunity
        result = scout.process()
        assert len(result) == 1

    def test_run_integration(self, config):
        scout = ScoutAgent(config=config)
        results = scout.run(chains=["ethereum"], min_tvl=0)
        assert isinstance(results, list)
        assert len(results) > 0
