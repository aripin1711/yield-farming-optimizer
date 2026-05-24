"""Tests for ExecutorAgent."""

import pytest
from src.agents.executor import ExecutorAgent, ExecutionResult
from src.agents.base_agent import BaseAgent
from src.core.models import FarmPosition, YieldStrategy
from src.core.exceptions import AgentError, ExecutionError


class TestExecutionResult:
    def test_defaults(self):
        r = ExecutionResult()
        assert r.success is False
        assert r.position_id == ""
        assert r.timestamp != ""

    def test_to_dict(self):
        r = ExecutionResult(position_id="pos1", success=True, gas_cost_usd=5.0)
        d = r.to_dict()
        assert d["position_id"] == "pos1"
        assert d["success"] is True


class TestExecutorAgent:
    def test_init(self, config):
        agent = ExecutorAgent(config=config)
        assert agent.NAME == "executor"
        assert agent._dry_run is True

    def test_inherits_base_agent(self, config):
        agent = ExecutorAgent(config=config)
        assert isinstance(agent, BaseAgent)

    def test_status(self, config):
        agent = ExecutorAgent(config=config)
        status = agent.status()
        assert status["agent"] == "executor"
        assert "total_executions" in status
        assert status["dry_run"] is True

    def test_set_dry_run(self, config):
        agent = ExecutorAgent(config=config)
        agent.set_dry_run(False)
        assert agent._dry_run is False

    def test_run_no_strategy(self, config):
        agent = ExecutorAgent(config=config)
        with pytest.raises(AgentError):
            agent.run()

    def test_run_empty_strategy(self, config):
        agent = ExecutorAgent(config=config)
        strategy = YieldStrategy(positions=[])
        results = agent.run(strategy=strategy, dry_run=True)
        assert results == []

    def test_run_with_pending_positions(self, config, sample_opportunity):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(
            id="pos_exec_test",
            protocol="uniswap",
            chain="ethereum",
            pool_address="0x" + "a" * 40,
            pool_name="WETH/USDC",
            farm_type="lp_farming",
            principal_value_usd=10000,
            status="pending",
        )
        strategy = YieldStrategy(positions=[pos])
        results = agent.run(strategy=strategy, dry_run=True)
        assert len(results) == 1
        assert isinstance(results[0], ExecutionResult)

    def test_run_non_pending_skipped(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_active", status="active")
        strategy = YieldStrategy(positions=[pos])
        results = agent.run(strategy=strategy, dry_run=True)
        assert len(results) == 0

    def test_process_farm_position(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(
            id="pos_process",
            protocol="uniswap",
            chain="ethereum",
            pool_address="0x" + "a" * 40,
            status="active",
        )
        result = agent.process(data=pos, dry_run=True)
        assert isinstance(result, ExecutionResult)

    def test_process_strategy(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_strat", status="pending", chain="ethereum")
        strategy = YieldStrategy(positions=[pos])
        results = agent.process(data=strategy, dry_run=True)
        assert isinstance(results, list)

    def test_process_no_data(self, config):
        agent = ExecutorAgent(config=config)
        results = agent.process()
        assert isinstance(results, list)

    def test_close_position_dry_run(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_close", chain="ethereum")
        result = agent.close_position(pos, dry_run=True)
        assert result.success is True
        assert "Simulated" in result.message

    def test_close_position_real(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_close_real", chain="ethereum")
        result = agent.close_position(pos, dry_run=False)
        assert result.success is True
        assert pos.status == "closing"

    def test_harvest_rewards_dry_run(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_harvest", chain="ethereum")
        result = agent.harvest_rewards(pos, dry_run=True)
        assert result.success is True
        assert "Simulated" in result.message

    def test_harvest_rewards_real(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(id="pos_harvest_real", chain="ethereum")
        result = agent.harvest_rewards(pos, dry_run=False)
        assert result.success is True

    def test_get_execution_history(self, config):
        agent = ExecutorAgent(config=config)
        history = agent.get_execution_history()
        assert isinstance(history, dict)

    def test_simulate_execution(self, config):
        agent = ExecutorAgent(config=config)
        pos = FarmPosition(
            id="pos_sim", chain="ethereum",
            pool_address="0x" + "a" * 40,
        )
        result = agent._simulate_execution(pos)
        assert isinstance(result, ExecutionResult)
