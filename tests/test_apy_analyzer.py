"""Tests for APYAnalyzer."""

import pytest
from src.analyzers.apy_analyzer import APYAnalyzer, APYAnalysisResult
from src.core.models import FarmOpportunity


class TestAPYAnalysisResult:
    def test_defaults(self):
        r = APYAnalysisResult()
        assert r.current_apy == 0.0
        assert r.trend_direction == "stable"
        assert r.is_sustainable is True

    def test_to_dict(self):
        r = APYAnalysisResult(current_apy=10.0, apy_score=75.0)
        d = r.to_dict()
        assert d["current_apy"] == 10.0
        assert d["apy_score"] == 75.0

    def test_sustainability_reasons_default(self):
        r = APYAnalysisResult()
        assert r.sustainability_reasons == []


class TestAPYAnalyzer:
    def test_init(self, apy_analyzer):
        assert apy_analyzer._min_history_days == 7
        assert apy_analyzer._sustainability_max_apy == 200.0

    def test_analyze_basic(self, apy_analyzer, sample_opportunity):
        result = apy_analyzer.analyze(sample_opportunity)
        assert isinstance(result, APYAnalysisResult)
        assert result.current_apy > 0
        assert result.apy_score >= 0

    def test_analyze_caches(self, apy_analyzer, sample_opportunity):
        r1 = apy_analyzer.analyze(sample_opportunity)
        r2 = apy_analyzer.analyze(sample_opportunity)
        assert r1 is r2

    def test_analyze_lending(self, apy_analyzer, sample_lending_opportunity):
        result = apy_analyzer.analyze(sample_lending_opportunity)
        assert result.current_apy > 0

    def test_trend_direction_values(self, apy_analyzer, sample_opportunity):
        result = apy_analyzer.analyze(sample_opportunity)
        assert result.trend_direction in ("rising", "falling", "stable")

    def test_apy_score_range(self, apy_analyzer, sample_opportunity):
        result = apy_analyzer.analyze(sample_opportunity)
        assert 0 <= result.apy_score <= 100

    def test_volatility_non_negative(self, apy_analyzer, sample_opportunity):
        result = apy_analyzer.analyze(sample_opportunity)
        assert result.apy_volatility >= 0

    def test_batch_analyze(self, apy_analyzer, sample_opportunity, sample_lending_opportunity):
        results = apy_analyzer.analyze_batch([sample_opportunity, sample_lending_opportunity])
        assert len(results) == 2
        assert sample_opportunity.id in results

    def test_rank_opportunities(self, apy_analyzer, sample_opportunity, sample_lending_opportunity):
        ranked = apy_analyzer.rank_opportunities([sample_opportunity, sample_lending_opportunity])
        assert len(ranked) == 2
        assert ranked[0][1].apy_score >= ranked[1][1].apy_score

    def test_clear_cache(self, apy_analyzer, sample_opportunity):
        apy_analyzer.analyze(sample_opportunity)
        apy_analyzer.clear_cache()
        assert len(apy_analyzer._analysis_cache) == 0

    def test_calculate_volatility(self, apy_analyzer):
        vol = apy_analyzer._calculate_volatility([5.0, 5.5, 6.0, 5.2, 4.8])
        assert vol >= 0

    def test_calculate_volatility_single(self, apy_analyzer):
        vol = apy_analyzer._calculate_volatility([5.0])
        assert vol == 0.0

    def test_assess_sustainability_high_apy(self, apy_analyzer):
        opp = FarmOpportunity(
            id="high_apy", apy=500.0, apy_reward=300.0,
            tvl=50000.0, tvl_change_24h=-25.0,
        )
        is_sust, reasons = apy_analyzer._assess_sustainability(opp, [500.0] * 30)
        assert is_sust is False
        assert len(reasons) > 0
