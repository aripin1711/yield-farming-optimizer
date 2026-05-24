"""Tests for AnalyzerAgent."""

import pytest
from src.agents.analyzer import AnalyzerAgent, AnalysisResult
from src.agents.base_agent import BaseAgent
from src.core.models import FarmOpportunity
from src.core.exceptions import AgentError


class TestAnalysisResult:
    def test_defaults(self):
        r = AnalysisResult()
        assert r.composite_score == 0.0
        assert r.recommendation == "hold"

    def test_to_dict(self, sample_opportunity):
        r = AnalysisResult(
            opportunity=sample_opportunity,
            composite_score=75.0,
            recommendation="strong_buy",
        )
        d = r.to_dict()
        assert d["composite_score"] == 75.0
        assert d["recommendation"] == "strong_buy"
        assert d["opportunity_id"] == sample_opportunity.id

    def test_to_dict_no_opportunity(self):
        r = AnalysisResult()
        d = r.to_dict()
        assert d["opportunity_id"] == ""


class TestAnalyzerAgent:
    def test_init(self, config):
        agent = AnalyzerAgent(config=config)
        assert agent.NAME == "analyzer"

    def test_inherits_base_agent(self, config):
        agent = AnalyzerAgent(config=config)
        assert isinstance(agent, BaseAgent)

    def test_status(self, config):
        agent = AnalyzerAgent(config=config)
        status = agent.status()
        assert status["agent"] == "analyzer"
        assert "total_analyzed" in status

    def test_run_empty(self, config):
        agent = AnalyzerAgent(config=config)
        results = agent.run(opportunities=[])
        assert results == []

    def test_run_single(self, config, sample_opportunity):
        agent = AnalyzerAgent(config=config)
        results = agent.run(opportunities=[sample_opportunity])
        assert len(results) == 1
        assert isinstance(results[0], AnalysisResult)

    def test_run_multiple(self, config, sample_opportunity, sample_lending_opportunity):
        agent = AnalyzerAgent(config=config)
        results = agent.run(opportunities=[sample_opportunity, sample_lending_opportunity])
        assert len(results) == 2
        assert results[0].composite_score >= results[1].composite_score

    def test_process_single(self, config, sample_opportunity):
        agent = AnalyzerAgent(config=config)
        result = agent.process(data=sample_opportunity)
        assert isinstance(result, AnalysisResult)

    def test_process_list(self, config, sample_opportunity):
        agent = AnalyzerAgent(config=config)
        results = agent.process(data=[sample_opportunity])
        assert len(results) == 1

    def test_process_no_data(self, config):
        agent = AnalyzerAgent(config=config)
        results = agent.process()
        assert isinstance(results, list)

    def test_get_result(self, config, sample_opportunity):
        agent = AnalyzerAgent(config=config)
        agent.run(opportunities=[sample_opportunity])
        result = agent.get_result(sample_opportunity.id)
        assert result is not None

    def test_get_result_missing(self, config):
        agent = AnalyzerAgent(config=config)
        assert agent.get_result("nonexistent") is None

    def test_get_top_opportunities(self, config, sample_opportunity, sample_lending_opportunity):
        agent = AnalyzerAgent(config=config)
        agent.run(opportunities=[sample_opportunity, sample_lending_opportunity])
        top = agent.get_top_opportunities(limit=1)
        assert len(top) == 1

    def test_recommendation_logic(self, config):
        agent = AnalyzerAgent(config=config)
        assert agent._get_recommendation(75, type("R", (), {"overall_risk_score": 0.3})()) == "strong_buy"
        assert agent._get_recommendation(55, type("R", (), {"overall_risk_score": 0.3})()) == "buy"
        assert agent._get_recommendation(35, type("R", (), {"overall_risk_score": 0.3})()) == "hold"
        assert agent._get_recommendation(15, type("R", (), {"overall_risk_score": 0.3})()) == "avoid"

    def test_high_risk_avoid(self, config):
        agent = AnalyzerAgent(config=config)
        assert agent._get_recommendation(90, type("R", (), {"overall_risk_score": 0.9})()) == "avoid"
