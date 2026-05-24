"""Tests for MonitorAgent."""

import pytest
from src.agents.monitor import MonitorAgent, PositionAlert
from src.agents.base_agent import BaseAgent
from src.core.models import FarmPosition, PortfolioSnapshot, RiskMetrics


class TestPositionAlert:
    def test_defaults(self):
        a = PositionAlert()
        assert a.alert_type == "info"
        assert a.severity == "low"
        assert a.timestamp != ""

    def test_to_dict(self):
        a = PositionAlert(
            position_id="pos1", alert_type="apy_drop",
            message="APY dropped", severity="medium",
        )
        d = a.to_dict()
        assert d["position_id"] == "pos1"
        assert d["alert_type"] == "apy_drop"


class TestMonitorAgent:
    def test_init(self, config):
        agent = MonitorAgent(config=config)
        assert agent.NAME == "monitor"

    def test_inherits_base_agent(self, config):
        agent = MonitorAgent(config=config)
        assert isinstance(agent, BaseAgent)

    def test_status(self, config):
        agent = MonitorAgent(config=config)
        status = agent.status()
        assert status["agent"] == "monitor"
        assert "active_positions" in status

    def test_run_empty(self, config):
        agent = MonitorAgent(config=config)
        snapshot = agent.run()
        assert isinstance(snapshot, PortfolioSnapshot)
        assert snapshot.position_count == 0

    def test_run_with_positions(self, config, sample_position):
        agent = MonitorAgent(config=config)
        snapshot = agent.run(positions=[sample_position])
        assert snapshot.position_count == 1
        assert snapshot.total_value_usd > 0

    def test_apy_drop_alert(self, config):
        agent = MonitorAgent(config=config)
        pos = FarmPosition(
            id="pos_drop",
            entry_apy=20.0,
            current_apy=10.0,
            principal_value_usd=10000,
            current_value_usd=10000,
            status="active",
        )
        alerts = agent._check_position(pos)
        assert any(a.alert_type == "apy_drop" for a in alerts)

    def test_impermanent_loss_alert(self, config):
        agent = MonitorAgent(config=config)
        pos = FarmPosition(
            id="pos_il",
            impermanent_loss=-0.10,
            principal_value_usd=10000,
            current_value_usd=10000,
            entry_apy=10.0,
            current_apy=10.0,
            status="active",
        )
        alerts = agent._check_position(pos)
        assert any(a.alert_type == "impermanent_loss" for a in alerts)

    def test_value_drop_alert(self, config):
        agent = MonitorAgent(config=config)
        pos = FarmPosition(
            id="pos_val",
            principal_value_usd=10000,
            current_value_usd=8000,
            entry_apy=10.0,
            current_apy=10.0,
            status="active",
        )
        alerts = agent._check_position(pos)
        assert any(a.alert_type == "value_drop" for a in alerts)

    def test_risk_threshold_alert(self, config):
        agent = MonitorAgent(config=config)
        rm = RiskMetrics(overall_risk_score=0.9)
        pos = FarmPosition(
            id="pos_risk",
            principal_value_usd=10000,
            current_value_usd=10000,
            entry_apy=10.0,
            current_apy=10.0,
            risk_metrics=rm,
            status="active",
        )
        alerts = agent._check_position(pos)
        assert any(a.alert_type == "risk_threshold" for a in alerts)

    def test_add_remove_position(self, config):
        agent = MonitorAgent(config=config)
        pos = FarmPosition(id="pos_add")
        agent.add_position(pos)
        assert "pos_add" in agent._positions
        agent.remove_position("pos_add")
        assert "pos_add" not in agent._positions

    def test_get_alerts(self, config):
        agent = MonitorAgent(config=config)
        agent._alerts.append(PositionAlert(severity="high"))
        agent._alerts.append(PositionAlert(severity="low"))
        assert len(agent.get_alerts()) == 2
        assert len(agent.get_alerts(severity="high")) == 1

    def test_get_latest_snapshot(self, config, sample_position):
        agent = MonitorAgent(config=config)
        assert agent.get_latest_snapshot() is None
        agent.run(positions=[sample_position])
        snap = agent.get_latest_snapshot()
        assert snap is not None

    def test_get_snapshots(self, config, sample_position):
        agent = MonitorAgent(config=config)
        agent.run(positions=[sample_position])
        snaps = agent.get_snapshots(limit=5)
        assert len(snaps) == 1

    def test_process_single_position(self, config):
        agent = MonitorAgent(config=config)
        pos = FarmPosition(
            id="pos_proc", entry_apy=10.0, current_apy=5.0,
            principal_value_usd=10000, current_value_usd=10000, status="active",
        )
        alerts = agent.process(data=pos)
        assert isinstance(alerts, list)

    def test_process_list(self, config, sample_position):
        agent = MonitorAgent(config=config)
        result = agent.process(data=[sample_position])
        assert isinstance(result, PortfolioSnapshot)

    def test_create_snapshot_weighted_apy(self, config):
        agent = MonitorAgent(config=config)
        p1 = FarmPosition(
            id="s1", current_apy=10.0, current_value_usd=6000,
            principal_value_usd=6000, status="active",
        )
        p2 = FarmPosition(
            id="s2", current_apy=20.0, current_value_usd=4000,
            principal_value_usd=4000, status="active",
        )
        snap = agent._create_snapshot([p1, p2])
        expected_apy = (10 * 6000 + 20 * 4000) / 10000
        assert snap.overall_apy == pytest.approx(expected_apy, abs=0.1)
