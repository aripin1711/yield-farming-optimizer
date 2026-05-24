"""Analyzer Agent — Analyzes APY, TVL, and impermanent loss risk."""

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.agents.base_agent import BaseAgent
from src.analyzers.apy_analyzer import APYAnalyzer, APYAnalysisResult
from src.analyzers.risk_analyzer import RiskAnalyzer, RiskAnalysisResult
from src.analyzers.gas_analyzer import GasAnalyzer
from src.connectors.chain_connector import ChainConnector
from src.core.config import Config
from src.core.exceptions import AgentError
from src.core.models import AgentStatus, FarmOpportunity, RiskMetrics

logger = logging.getLogger(__name__)


class AnalysisResult:
    """Combined analysis result for a farming opportunity."""

    def __init__(
        self,
        opportunity: FarmOpportunity = None,
        apy_analysis: APYAnalysisResult = None,
        risk_analysis: RiskAnalysisResult = None,
        gas_analysis: Any = None,
        composite_score: float = 0.0,
        recommendation: str = "hold",
    ):
        self.opportunity = opportunity
        self.apy_analysis = apy_analysis
        self.risk_analysis = risk_analysis
        self.gas_analysis = gas_analysis
        self.composite_score = composite_score
        self.recommendation = recommendation

    def to_dict(self) -> Dict[str, Any]:
        return {
            "opportunity_id": self.opportunity.id if self.opportunity else "",
            "composite_score": self.composite_score,
            "recommendation": self.recommendation,
            "apy_score": self.apy_analysis.apy_score if self.apy_analysis else 0,
            "risk_score": self.risk_analysis.overall_risk_score if self.risk_analysis else 0,
            "gas_efficiency": self.gas_analysis.gas_efficiency_score if self.gas_analysis else 0,
        }


class AnalyzerAgent(BaseAgent):
    """Analyzes farming opportunities across multiple dimensions.

    The Analyzer agent:
    - Evaluates APY sustainability and trends
    - Assesses risk (IL, smart contract, liquidity, protocol)
    - Calculates gas efficiency
    - Produces composite scores and recommendations
    """

    NAME = "analyzer"

    def __init__(
        self,
        config: Optional[Config] = None,
        apy_analyzer: Optional[APYAnalyzer] = None,
        risk_analyzer: Optional[RiskAnalyzer] = None,
        gas_analyzer: Optional[GasAnalyzer] = None,
    ):
        super().__init__(config=config)
        self._apy_analyzer = apy_analyzer or APYAnalyzer(config)
        self._risk_analyzer = risk_analyzer or RiskAnalyzer(config)
        self._gas_analyzer = gas_analyzer or GasAnalyzer(config=config)
        self._results: Dict[str, AnalysisResult] = {}
        self._max_risk = self._config.get("risk.max_portfolio_risk_score", 0.6) if self._config else 0.6

    def run(self, **kwargs) -> List[AnalysisResult]:
        """Analyze a list of farming opportunities.

        Args:
            opportunities: List of FarmOpportunity objects to analyze

        Returns:
            List of AnalysisResult objects
        """
        start_time = time.time()
        self._update_status(is_running=True, current_task="Analyzing opportunities")
        try:
            opportunities = kwargs.get("opportunities", [])
            if not opportunities:
                self._update_status(is_running=False)
                return []
            results = []
            for opp in opportunities:
                try:
                    result = self._analyze_single(opp)
                    results.append(result)
                    self._results[opp.id] = result
                except Exception as e:
                    logger.warning(f"Failed to analyze {opp.id}: {e}")
            results.sort(key=lambda r: r.composite_score, reverse=True)
            elapsed = time.time() - start_time
            self._update_status(
                is_running=False,
                items_processed=self._status.items_processed + len(results),
            )
            logger.info(f"Analyzer completed: {len(results)} analyzed in {elapsed:.1f}s")
            return results
        except Exception as e:
            self._status.last_error = str(e)
            self._update_status(is_running=False)
            raise AgentError("analyzer", str(e))

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process analysis request.

        Args:
            data: FarmOpportunity or list of opportunities

        Returns:
            AnalysisResult or list of results
        """
        if isinstance(data, FarmOpportunity):
            return self._analyze_single(data)
        if isinstance(data, list):
            return self.run(opportunities=data)
        return list(self._results.values())

    def status(self) -> Dict[str, Any]:
        """Get analyzer agent status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_analyzed": len(self._results),
            "total_runs": self._status.total_runs,
            "success_rate": self._status.success_rate,
            "last_run": self._status.last_run,
        }

    def _analyze_single(self, opp: FarmOpportunity) -> AnalysisResult:
        """Analyze a single opportunity."""
        apy_result = self._apy_analyzer.analyze(opp)
        risk_result = self._risk_analyzer.analyze_opportunity(opp)
        gas_result = self._gas_analyzer.analyze_opportunity(opp)
        composite = self._calculate_composite_score(apy_result, risk_result, gas_result)
        recommendation = self._get_recommendation(composite, risk_result)
        return AnalysisResult(
            opportunity=opp,
            apy_analysis=apy_result,
            risk_analysis=risk_result,
            gas_analysis=gas_result,
            composite_score=round(composite, 4),
            recommendation=recommendation,
        )

    def _calculate_composite_score(
        self,
        apy: APYAnalysisResult,
        risk: RiskAnalysisResult,
        gas: Any,
    ) -> float:
        """Calculate composite opportunity score (0-100)."""
        apy_weight = 0.40
        risk_weight = 0.35
        gas_weight = 0.25
        risk_score = (1 - risk.overall_risk_score) * 100
        gas_score = gas.gas_efficiency_score if gas else 50
        composite = (
            apy.apy_score * apy_weight
            + risk_score * risk_weight
            + gas_score * gas_weight
        )
        if not apy.is_sustainable:
            composite *= 0.7
        return min(max(composite, 0), 100)

    def _get_recommendation(self, score: float, risk: RiskAnalysisResult) -> str:
        """Get recommendation based on score and risk."""
        if risk.overall_risk_score > self._max_risk:
            return "avoid"
        if score >= 70:
            return "strong_buy"
        if score >= 50:
            return "buy"
        if score >= 30:
            return "hold"
        return "avoid"

    def get_result(self, opp_id: str) -> Optional[AnalysisResult]:
        """Get analysis result for a specific opportunity."""
        return self._results.get(opp_id)

    def get_all_results(self) -> Dict[str, AnalysisResult]:
        """Get all analysis results."""
        return self._results.copy()

    def get_top_opportunities(self, limit: int = 10) -> List[AnalysisResult]:
        """Get top opportunities by composite score."""
        sorted_results = sorted(
            self._results.values(),
            key=lambda r: r.composite_score,
            reverse=True,
        )
        return sorted_results[:limit]
