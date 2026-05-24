"""Tests for RiskAnalyzer."""

import pytest
from src.analyzers.risk_analyzer import RiskAnalyzer, RiskAnalysisResult
from src.core.models import FarmOpportunity, FarmPosition


class TestRiskAnalysisResult:
    def test_defaults(self):
        r = RiskAnalysisResult()
        assert r.overall_risk_score == 0.0
        assert r.risk_level == "medium"
        assert r.risk_factors == []

    def test_to_dict(self):
        r = RiskAnalysisResult(overall_risk_score=0.35, risk_level="low")
        d = r.to_dict()
        assert d["overall_risk_score"] == 0.35
        assert d["risk_level"] == "low"

    def test_mitigation_suggestions_default(self):
        r = RiskAnalysisResult()
        assert r.mitigation_suggestions == []


class TestRiskAnalyzer:
    def test_init(self, risk_analyzer):
        assert risk_analyzer._max_risk_threshold == 0.7

    def test_analyze_opportunity(self, risk_analyzer, sample_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_opportunity)
        assert isinstance(result, RiskAnalysisResult)
        assert 0 <= result.overall_risk_score <= 1.0
        assert result.risk_level in ("very_low", "low", "medium", "high", "very_high", "critical")

    def test_analyze_caches(self, risk_analyzer, sample_opportunity):
        r1 = risk_analyzer.analyze_opportunity(sample_opportunity)
        r2 = risk_analyzer.analyze_opportunity(sample_opportunity)
        assert r1 is r2

    def test_lending_risk(self, risk_analyzer, sample_lending_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_lending_opportunity)
        assert result.il_risk == 0.0  # lending has no IL

    def test_stablecoin_risk(self, risk_analyzer, sample_stablecoin_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_stablecoin_opportunity)
        assert result.il_risk <= 0.1  # stablecoins have low IL

    def test_risk_factors_present(self, risk_analyzer):
        opp = FarmOpportunity(
            id="risky",
            protocol="sushiswap",
            chain="bsc",
            apy=150.0,
            tvl=50000.0,
            token_pair=["WETH", "USDC"],
            lock_period_days=90,
            tvl_change_24h=-15.0,
        )
        result = risk_analyzer.analyze_opportunity(opp)
        assert len(result.risk_factors) > 0

    def test_mitigations_present(self, risk_analyzer, sample_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_opportunity)
        assert len(result.mitigation_suggestions) > 0

    def test_analyze_position(self, risk_analyzer, sample_position):
        result = risk_analyzer.analyze_position(sample_position)
        assert isinstance(result, RiskAnalysisResult)

    def test_classify_risk(self, risk_analyzer):
        assert risk_analyzer._classify_risk(0.05) == "very_low"
        assert risk_analyzer._classify_risk(0.20) == "low"
        assert risk_analyzer._classify_risk(0.40) == "medium"
        assert risk_analyzer._classify_risk(0.60) == "high"
        assert risk_analyzer._classify_risk(0.90) == "critical"

    def test_batch_analyze(self, risk_analyzer, sample_opportunity, sample_lending_opportunity):
        results = risk_analyzer.analyze_batch([sample_opportunity, sample_lending_opportunity])
        assert len(results) == 2

    def test_filter_by_risk(self, risk_analyzer, sample_opportunity, sample_lending_opportunity):
        filtered = risk_analyzer.filter_by_risk(
            [sample_opportunity, sample_lending_opportunity], max_risk=0.5
        )
        for _, analysis in filtered:
            assert analysis.overall_risk_score <= 0.5

    def test_clear_cache(self, risk_analyzer, sample_opportunity):
        risk_analyzer.analyze_opportunity(sample_opportunity)
        risk_analyzer.clear_cache()
        assert len(risk_analyzer._analysis_cache) == 0

    def test_protocol_risk_scores(self, risk_analyzer):
        assert "aave" in risk_analyzer.PROTOCOL_RISK_SCORES
        assert "uniswap" in risk_analyzer.PROTOCOL_RISK_SCORES
        assert risk_analyzer.PROTOCOL_RISK_SCORES["aave"] < risk_analyzer.PROTOCOL_RISK_SCORES["pancakeswap"]

    def test_confidence(self, risk_analyzer, sample_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_opportunity)
        assert 0 <= result.confidence <= 1.0

    def test_max_il_estimate(self, risk_analyzer, sample_opportunity):
        result = risk_analyzer.analyze_opportunity(sample_opportunity)
        assert result.max_il_estimate >= 0

    def test_zero_tvl_liquidity_risk(self, risk_analyzer):
        opp = FarmOpportunity(id="z", tvl=0.0, protocol="uniswap", token_pair=["WETH", "USDC"])
        il = risk_analyzer._calculate_liquidity_risk(opp)
        assert il == 1.0
