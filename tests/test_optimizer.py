"""Tests for OptimizerAgent."""

import pytest
from src.agents.optimizer import OptimizerAgent, RebalanceAction
from src.agents.base_agent import BaseAgent
from src.core.models import FarmPosition, FarmOpportunity
from src.core.exceptions import AgentError


class TestRebalanceAction:
    def test_defaults(self):
        r = RebalanceAction()
        assert r.action_type == ""
        assert r.amount_usd == 0.0

    def test_to_dict(self):
        r = RebalanceAction(
            action_type="migrate", position_id="pos1",
            amount_usd=10000, projected_gain_usd=500,
        )
        d = r.to_dict()
        assert d["action_type"] == "migrate"
        assert d["amount_usd"] == 10000


class TestOptimizerAgent:
    def test_init(self, config):
        agent = OptimizerAgent(config=config)
        assert agent.NAME == "optimizer"

    def test_inherits_base_agent(self, config):
        agent = OptimizerAgent(config=config)
        assert isinstance(agent, BaseAgent)

    def test_status(self, config):
        agent = OptimizerAgent(config=config)
        status = agent.status()
        assert status["agent"] == "optimizer"
        assert "migration_apy_threshold" in status

    def test_run_empty(self, config):
        agent = OptimizerAgent(config=config)
        actions = agent.run(positions=[])
        assert actions == []

    def test_run_with_positions(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(
            id="pos_opt",
            current_apy=5.0,
            current_value_usd=10000,
            principal_value_usd=10000,
            entry_apy=5.0,
            pool_name="test_pool",
            chain="ethereum",
            status="active",
        )
        actions = agent.run(positions=[pos])
        assert isinstance(actions, list)

    def test_check_migration_no_opps(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(current_apy=5.0, current_value_usd=10000, chain="ethereum")
        result = agent._check_migration(pos, [])
        assert result is None

    def test_check_migration_insufficient_gain(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(current_apy=5.0, current_value_usd=10000, chain="ethereum")
        opp = FarmOpportunity(apy=6.0, chain="ethereum")  # only 1% gain, below 2% threshold
        result = agent._check_migration(pos, [opp])
        assert result is None

    def test_check_migration_sufficient_gain(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(
            id="pos_m", current_apy=5.0, current_value_usd=10000,
            pool_name="old_pool", chain="ethereum",
        )
        opp = FarmOpportunity(
            id="opp_better", apy=15.0, chain="ethereum", pool_name="new_pool",
        )
        result = agent._check_migration(pos, [opp])
        assert result is not None
        assert result.action_type == "migrate"

    def test_check_harvest(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(
            id="pos_h", current_apy=20.0, current_value_usd=100000,
            pool_name="test", chain="arbitrum",
        )
        result = agent._check_harvest(pos)
        assert result is not None
        assert result.action_type == "harvest"

    def test_check_harvest_too_small(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(
            id="pos_hs", current_apy=1.0, current_value_usd=100,
            pool_name="test", chain="ethereum",
        )
        result = agent._check_harvest(pos)
        assert result is None

    def test_filter_profitable_actions(self, config):
        agent = OptimizerAgent(config=config)
        profitable = RebalanceAction(projected_gain_usd=100, estimated_gas_usd=10)
        unprofitable = RebalanceAction(projected_gain_usd=5, estimated_gas_usd=50)
        filtered = agent._filter_profitable_actions([profitable, unprofitable])
        assert len(filtered) == 1

    def test_calculate_optimal_allocation(self, config):
        agent = OptimizerAgent(config=config)
        positions = [
            FarmPosition(id="a", current_apy=10.0, principal_value_usd=5000,
                         current_value_usd=5000),
            FarmPosition(id="b", current_apy=5.0, principal_value_usd=5000,
                         current_value_usd=5000),
        ]
        allocs = agent.calculate_optimal_allocation(positions, 10000)
        assert len(allocs) == 2
        # Each position gets max 25% cap, remainder added to first
        total = sum(allocs.values())
        assert total <= 100.0

    def test_calculate_optimal_allocation_empty(self, config):
        agent = OptimizerAgent(config=config)
        assert agent.calculate_optimal_allocation([], 10000) == {}

    def test_process_list(self, config):
        agent = OptimizerAgent(config=config)
        pos = FarmPosition(
            id="pos_pl", current_apy=5.0, current_value_usd=10000,
            principal_value_usd=10000, chain="ethereum", status="active",
        )
        results = agent.process(data=[pos])
        assert isinstance(results, list)

    def test_process_no_data(self, config):
        agent = OptimizerAgent(config=config)
        result = agent.process()
        assert isinstance(result, dict)

    def test_get_rebalance_history(self, config):
        agent = OptimizerAgent(config=config)
        history = agent.get_rebalance_history()
        assert isinstance(history, list)
