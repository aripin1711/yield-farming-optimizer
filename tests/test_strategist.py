"""Tests for StrategistAgent."""

import pytest
from src.agents.strategist import StrategistAgent
from src.agents.base_agent import BaseAgent
from src.agents.analyzer import AnalysisResult
from src.core.models import FarmOpportunity, FarmPosition, YieldStrategy
from src.core.exceptions import AgentError, StrategyError


class TestStrategistAgent:
    def test_init(self, config):
        agent = StrategistAgent(config=config)
        assert agent.NAME == "strategist"

    def test_inherits_base_agent(self, config):
        agent = StrategistAgent(config=config)
        assert isinstance(agent, BaseAgent)

    def test_status(self, config):
        agent = StrategistAgent(config=config)
        status = agent.status()
        assert status["agent"] == "strategist"
        assert "total_strategies" in status

    def test_run_raises_without_opportunities(self, config):
        agent = StrategistAgent(config=config)
        with pytest.raises(AgentError):
            agent.run(analyzed_opportunities=[], total_capital=10000)

    def test_run_with_analysis_results(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        analysis = AnalysisResult(
            opportunity=sample_opportunity,
            composite_score=80.0,
            recommendation="strong_buy",
        )
        # Need at least 3 for diversification
        opps = []
        for i in range(3):
            opp = FarmOpportunity(
                id=f"opp_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=10.0 + i, tvl=50000000,
                token_pair=["WETH", "USDC"],
            )
            a = AnalysisResult(
                opportunity=opp, composite_score=70 + i,
                recommendation="strong_buy",
            )
            opps.append(a)
        strategy = agent.run(analyzed_opportunities=opps, total_capital=100000)
        assert isinstance(strategy, YieldStrategy)
        assert len(strategy.positions) > 0
        assert strategy.total_allocated_usd == 100000

    def test_select_opportunities(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        analysis = AnalysisResult(
            opportunity=sample_opportunity,
            composite_score=80.0,
            recommendation="strong_buy",
        )
        selected = agent._select_opportunities([analysis], 100000)
        assert len(selected) >= 1

    def test_allocate_capital(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        analysis = AnalysisResult(
            opportunity=sample_opportunity,
            composite_score=80.0,
            recommendation="strong_buy",
        )
        allocations = agent._allocate_capital([analysis], 100000)
        assert len(allocations) == 1
        total = sum(allocations.values())
        assert total == pytest.approx(100000, rel=0.01)

    def test_allocate_capital_empty(self, config):
        agent = StrategistAgent(config=config)
        assert agent._allocate_capital([], 100000) == {}

    def test_create_positions(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        analysis = AnalysisResult(
            opportunity=sample_opportunity,
            composite_score=80.0,
            recommendation="strong_buy",
        )
        allocations = {sample_opportunity.id: 10000}
        positions = agent._create_positions([analysis], allocations)
        assert len(positions) == 1
        assert positions[0].principal_value_usd == 10000

    def test_calculate_target_apy(self, config):
        agent = StrategistAgent(config=config)
        positions = [
            FarmPosition(entry_apy=10.0, principal_value_usd=6000),
            FarmPosition(entry_apy=5.0, principal_value_usd=4000),
        ]
        target = agent._calculate_target_apy(positions)
        assert target == pytest.approx(8.0)

    def test_calculate_target_apy_empty(self, config):
        agent = StrategistAgent(config=config)
        assert agent._calculate_target_apy([]) == 0.0

    def test_generate_description(self, config):
        agent = StrategistAgent(config=config)
        positions = [
            FarmPosition(chain="ethereum", protocol="uniswap"),
            FarmPosition(chain="polygon", protocol="aave"),
        ]
        desc = agent._generate_description(positions, 50000)
        assert "2 positions" in desc
        assert "$50,000" in desc

    def test_process_with_dict(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        opps = []
        for i in range(3):
            opp = FarmOpportunity(
                id=f"p_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=10.0, tvl=50000000,
                token_pair=["WETH", "USDC"],
            )
            a = AnalysisResult(opportunity=opp, composite_score=70, recommendation="buy")
            opps.append(a)
        strategy = agent.process(data={"analyzed_opportunities": opps, "total_capital": 50000})
        assert isinstance(strategy, YieldStrategy)

    def test_process_no_data(self, config):
        agent = StrategistAgent(config=config)
        result = agent.process()
        assert isinstance(result, list)

    def test_get_strategy(self, config, sample_opportunity):
        agent = StrategistAgent(config=config)
        opps = []
        for i in range(3):
            opp = FarmOpportunity(
                id=f"s_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=10.0, tvl=50000000,
                token_pair=["WETH", "USDC"],
            )
            a = AnalysisResult(opportunity=opp, composite_score=70, recommendation="buy")
            opps.append(a)
        strategy = agent.run(analyzed_opportunities=opps, total_capital=50000)
        result = agent.get_strategy(strategy.id)
        assert result is strategy

    def test_get_strategy_missing(self, config):
        agent = StrategistAgent(config=config)
        assert agent.get_strategy("nonexistent") is None

    def test_get_all_strategies(self, config):
        agent = StrategistAgent(config=config)
        assert agent.get_all_strategies() == []
