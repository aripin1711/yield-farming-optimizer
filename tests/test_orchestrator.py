"""Tests for the full orchestration pipeline (combining agents)."""

import pytest
from src.core.config import Config
from src.core.models import FarmOpportunity, FarmPosition, YieldStrategy
from src.agents.scout import ScoutAgent
from src.agents.analyzer import AnalyzerAgent, AnalysisResult
from src.agents.strategist import StrategistAgent
from src.agents.executor import ExecutorAgent
from src.agents.monitor import MonitorAgent
from src.agents.optimizer import OptimizerAgent


class TestOrchestrationPipeline:
    """Integration tests that verify agents work together."""

    def test_scout_to_analyzer(self, config):
        scout = ScoutAgent(config=config)
        opps = scout.run(chains=["ethereum"], min_tvl=0)
        assert len(opps) > 0
        analyzer = AnalyzerAgent(config=config)
        results = analyzer.run(opportunities=opps[:3])
        assert len(results) > 0
        for r in results:
            assert r.composite_score >= 0

    def test_analyzer_to_strategist(self, config):
        analyzer = AnalyzerAgent(config=config)
        opps = []
        for i in range(5):
            opps.append(FarmOpportunity(
                id=f"pipe_opp_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=8.0 + i, tvl=50000000,
                token_pair=["WETH", "USDC"],
            ))
        results = analyzer.run(opportunities=opps)
        strategist = StrategistAgent(config=config)
        strategy = strategist.run(
            analyzed_opportunities=results,
            total_capital=50000,
            strategy_name="Pipeline Strategy",
        )
        assert isinstance(strategy, YieldStrategy)
        assert len(strategy.positions) > 0

    def test_strategist_to_executor(self, config):
        positions = []
        for i in range(3):
            positions.append(FarmPosition(
                id=f"exec_pos_{i}", protocol="uniswap", chain="ethereum",
                pool_address="0x" + "a" * 40, pool_name=f"pool_{i}",
                farm_type="lp_farming", principal_value_usd=5000,
                status="pending",
            ))
        strategy = YieldStrategy(
            id="exec_strat", name="Exec Strategy",
            positions=positions, total_allocated_usd=15000,
        )
        executor = ExecutorAgent(config=config)
        results = executor.run(strategy=strategy, dry_run=True)
        assert len(results) == 3

    def test_executor_to_monitor(self, config):
        positions = []
        for i in range(3):
            positions.append(FarmPosition(
                id=f"mon_pos_{i}", protocol="uniswap", chain="ethereum",
                principal_value_usd=5000, current_value_usd=5200,
                entry_apy=10.0, current_apy=10.0, status="active",
            ))
        monitor = MonitorAgent(config=config)
        snapshot = monitor.run(positions=positions)
        assert snapshot.position_count == 3
        assert snapshot.total_value_usd > 0

    def test_monitor_to_optimizer(self, config):
        positions = []
        for i in range(3):
            positions.append(FarmPosition(
                id=f"opt_pos_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", principal_value_usd=5000,
                current_value_usd=5200, entry_apy=10.0,
                current_apy=10.0, status="active",
            ))
        optimizer = OptimizerAgent(config=config)
        actions = optimizer.run(positions=positions)
        assert isinstance(actions, list)

    def test_full_pipeline(self, config):
        """Test a complete scout -> analyze -> strategize -> execute -> monitor pipeline."""
        # Scout
        scout = ScoutAgent(config=config)
        opps = scout.run(chains=["ethereum"], min_tvl=0)
        assert len(opps) > 0

        # Analyze
        analyzer = AnalyzerAgent(config=config)
        analyses = analyzer.run(opportunities=opps[:5])
        assert len(analyses) > 0

        # Strategize
        strategist = StrategistAgent(config=config)
        strategy = strategist.run(
            analyzed_opportunities=analyses,
            total_capital=100000,
            strategy_name="Full Pipeline",
        )
        assert isinstance(strategy, YieldStrategy)

        # Execute
        executor = ExecutorAgent(config=config)
        exec_results = executor.run(strategy=strategy, dry_run=True)
        assert len(exec_results) > 0

        # Monitor
        active_positions = [p for p in strategy.positions if p.status == "active"]
        if active_positions:
            monitor = MonitorAgent(config=config)
            snapshot = monitor.run(positions=active_positions)
            assert snapshot.position_count > 0

    def test_agent_statuses(self, config):
        agents = [
            ScoutAgent(config=config),
            AnalyzerAgent(config=config),
            StrategistAgent(config=config),
            ExecutorAgent(config=config),
            MonitorAgent(config=config),
            OptimizerAgent(config=config),
        ]
        for agent in agents:
            status = agent.status()
            assert "agent" in status
            assert "is_running" in status

    def test_multiple_strategy_creation(self, config):
        analyzer = AnalyzerAgent(config=config)
        opps = [
            FarmOpportunity(
                id=f"ms_{i}", protocol="uniswap", chain="ethereum",
                pool_name=f"pool_{i}", apy=8.0 + i, tvl=50000000,
                token_pair=["WETH", "USDC"],
            )
            for i in range(5)
        ]
        results = analyzer.run(opportunities=opps)
        strategist = StrategistAgent(config=config)
        s1 = strategist.run(analyzed_opportunities=results, total_capital=50000, strategy_name="S1")
        s2 = strategist.run(analyzed_opportunities=results, total_capital=30000, strategy_name="S2")
        assert len(strategist.get_all_strategies()) == 2

    def test_monitor_tracks_alerts(self, config):
        monitor = MonitorAgent(config=config)
        bad_pos = FarmPosition(
            id="bad_pos", principal_value_usd=10000,
            current_value_usd=7000, entry_apy=15.0,
            current_apy=5.0, impermanent_loss=-0.08,
            status="active",
        )
        snapshot = monitor.run(positions=[bad_pos])
        alerts = monitor.get_alerts()
        assert len(alerts) > 0
