"""Risk analysis engine — impermanent loss, smart contract, liquidity risk."""

import logging
import math
from typing import Any, Dict, List, Optional, Tuple

from src.core.models import FarmOpportunity, FarmPosition, RiskLevel, RiskMetrics
from src.utils.math_utils import impermanent_loss, impermanent_loss_asymmetric

logger = logging.getLogger(__name__)


class RiskAnalysisResult:
    """Comprehensive risk analysis result."""

    def __init__(
        self,
        overall_risk_score: float = 0.0,
        risk_level: str = "medium",
        il_risk: float = 0.0,
        sc_risk: float = 0.0,
        liquidity_risk: float = 0.0,
        protocol_risk: float = 0.0,
        oracle_risk: float = 0.0,
        regulatory_risk: float = 0.0,
        risk_factors: List[str] = None,
        mitigation_suggestions: List[str] = None,
        max_il_estimate: float = 0.0,
        confidence: float = 0.0,
    ):
        self.overall_risk_score = overall_risk_score
        self.risk_level = risk_level
        self.il_risk = il_risk
        self.sc_risk = sc_risk
        self.liquidity_risk = liquidity_risk
        self.protocol_risk = protocol_risk
        self.oracle_risk = oracle_risk
        self.regulatory_risk = regulatory_risk
        self.risk_factors = risk_factors or []
        self.mitigation_suggestions = mitigation_suggestions or []
        self.max_il_estimate = max_il_estimate
        self.confidence = confidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_risk_score": self.overall_risk_score,
            "risk_level": self.risk_level,
            "il_risk": self.il_risk,
            "sc_risk": self.sc_risk,
            "liquidity_risk": self.liquidity_risk,
            "protocol_risk": self.protocol_risk,
            "risk_factors": self.risk_factors,
            "mitigation_suggestions": self.mitigation_suggestions,
            "max_il_estimate": self.max_il_estimate,
            "confidence": self.confidence,
        }


class RiskAnalyzer:
    """Analyzes multiple risk dimensions for DeFi farming positions.

    Risk categories:
    - Impermanent Loss (IL) risk
    - Smart contract risk
    - Liquidity risk
    - Protocol risk
    - Oracle risk
    - Regulatory risk
    """

    PROTOCOL_RISK_SCORES = {
        "aave": 0.15, "compound": 0.15, "uniswap": 0.12,
        "curve": 0.18, "lido": 0.14, "convex": 0.22,
        "balancer": 0.20, "makerdao": 0.16, "sushiswap": 0.25,
        "pancakeswap": 0.28,
    }

    AUDIT_COUNTS = {
        "aave": 6, "compound": 5, "uniswap": 4,
        "curve": 3, "lido": 4, "convex": 2,
        "balancer": 3, "makerdao": 5, "sushiswap": 2,
        "pancakeswap": 2,
    }

    def __init__(self, config: Any = None):
        self._config = config
        self._analysis_cache: Dict[str, RiskAnalysisResult] = {}
        self._max_risk_threshold = 0.7
        self._il_price_scenarios = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
        logger.info("RiskAnalyzer initialized")

    def analyze_opportunity(self, opportunity: FarmOpportunity) -> RiskAnalysisResult:
        """Perform comprehensive risk analysis on a farming opportunity.

        Args:
            opportunity: Farm opportunity to analyze

        Returns:
            RiskAnalysisResult with risk scores
        """
        if opportunity.id in self._analysis_cache:
            return self._analysis_cache[opportunity.id]
        il_risk = self._calculate_il_risk(opportunity)
        sc_risk = self._calculate_smart_contract_risk(opportunity)
        liquidity_risk = self._calculate_liquidity_risk(opportunity)
        protocol_risk = self._calculate_protocol_risk(opportunity)
        oracle_risk = self._calculate_oracle_risk(opportunity)
        regulatory_risk = self._calculate_regulatory_risk(opportunity)
        overall = self._calculate_overall_risk(
            il_risk, sc_risk, liquidity_risk, protocol_risk, oracle_risk, regulatory_risk
        )
        risk_level = self._classify_risk(overall)
        risk_factors = self._identify_risk_factors(
            opportunity, il_risk, sc_risk, liquidity_risk, protocol_risk
        )
        mitigations = self._suggest_mitigations(risk_factors, overall)
        max_il = self._estimate_max_il(opportunity)
        result = RiskAnalysisResult(
            overall_risk_score=round(overall, 4),
            risk_level=risk_level,
            il_risk=round(il_risk, 4),
            sc_risk=round(sc_risk, 4),
            liquidity_risk=round(liquidity_risk, 4),
            protocol_risk=round(protocol_risk, 4),
            oracle_risk=round(oracle_risk, 4),
            regulatory_risk=round(regulatory_risk, 4),
            risk_factors=risk_factors,
            mitigation_suggestions=mitigations,
            max_il_estimate=round(max_il, 4),
            confidence=round(self._calculate_confidence(opportunity), 4),
        )
        self._analysis_cache[opportunity.id] = result
        logger.info(
            f"Risk analysis for {opportunity.pool_name}: "
            f"score={overall:.2f}, level={risk_level}"
        )
        return result

    def analyze_position(self, position: FarmPosition) -> RiskAnalysisResult:
        """Analyze risk for an active position.

        Args:
            position: Active farming position

        Returns:
            RiskAnalysisResult
        """
        temp_opp = FarmOpportunity(
            id=position.id,
            protocol=position.protocol,
            chain=position.chain,
            pool_name=position.pool_name,
            farm_type=position.farm_type,
            apy=position.current_apy,
            tvl=position.current_value_usd * 1000,
            token_pair=position.token_pair,
        )
        return self.analyze_opportunity(temp_opp)

    def _calculate_il_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate impermanent loss risk score (0-1)."""
        single_sided = {"lending", "staking", "liquid_staking"}
        if opportunity.farm_type in single_sided:
            return 0.0
        stablecoin_pairs = {"USDC", "USDT", "DAI", "FRAX", "LUSD", "GHO", "BUSD"}
        tokens = set(t.upper() for t in opportunity.token_pair)
        if tokens.issubset(stablecoin_pairs):
            return 0.05
        if len(opportunity.token_pair) >= 2:
            is_stable_pair = any(t.upper() in stablecoin_pairs for t in opportunity.token_pair)
            if is_stable_pair:
                return 0.15
        max_il_scenarios = []
        for price_ratio in self._il_price_scenarios:
            il = abs(impermanent_loss(price_ratio))
            max_il_scenarios.append(il)
        max_il = max(max_il_scenarios)
        risk = min(max_il / 0.25, 1.0)
        if opportunity.farm_type == "leveraged_farming":
            risk = min(risk * 2.0, 1.0)
        return risk

    def _calculate_smart_contract_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate smart contract risk score (0-1)."""
        base_risk = self.PROTOCOL_RISK_SCORES.get(opportunity.protocol.lower(), 0.5)
        tvl_factor = 1.0
        if opportunity.tvl > 1000000000:
            tvl_factor = 0.5
        elif opportunity.tvl > 100000000:
            tvl_factor = 0.7
        elif opportunity.tvl > 10000000:
            tvl_factor = 0.85
        elif opportunity.tvl < 1000000:
            tvl_factor = 1.5
        return min(base_risk * tvl_factor, 1.0)

    def _calculate_liquidity_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate liquidity risk score (0-1)."""
        if opportunity.tvl <= 0:
            return 1.0
        if opportunity.tvl > 100000000:
            return 0.05
        if opportunity.tvl > 10000000:
            return 0.15
        if opportunity.tvl > 1000000:
            return 0.35
        if opportunity.tvl > 100000:
            return 0.65
        return 0.9

    def _calculate_protocol_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate protocol-level risk score (0-1)."""
        base = self.PROTOCOL_RISK_SCORES.get(opportunity.protocol.lower(), 0.5)
        audit_count = self.AUDIT_COUNTS.get(opportunity.protocol.lower(), 0)
        audit_factor = max(0.5, 1.0 - audit_count * 0.05)
        if opportunity.lock_period_days > 30:
            lock_factor = 1.0 + (opportunity.lock_period_days - 30) / 365
        else:
            lock_factor = 1.0
        return min(base * audit_factor * lock_factor, 1.0)

    def _calculate_oracle_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate oracle risk score (0-1)."""
        stablecoins = {"USDC", "USDT", "DAI", "FRAX", "LUSD"}
        tokens = set(t.upper() for t in opportunity.token_pair)
        if tokens.issubset(stablecoins):
            return 0.05
        oracle_protocols = {"aave": 0.1, "compound": 0.1, "uniswap": 0.2, "curve": 0.25}
        return oracle_protocols.get(opportunity.protocol.lower(), 0.3)

    def _calculate_regulatory_risk(self, opportunity: FarmOpportunity) -> float:
        """Calculate regulatory risk score (0-1)."""
        risk_by_chain = {
            "ethereum": 0.2, "arbitrum": 0.25, "polygon": 0.25,
            "base": 0.2, "bsc": 0.35, "optimism": 0.2,
        }
        base = risk_by_chain.get(opportunity.chain, 0.3)
        if opportunity.protocol.lower() in ("aave", "compound", "makerdao"):
            base *= 0.8
        return min(base, 1.0)

    def _calculate_overall_risk(
        self, il: float, sc: float, liquidity: float,
        protocol: float, oracle: float, regulatory: float
    ) -> float:
        """Calculate weighted overall risk score."""
        weights = {
            "il": 0.25, "sc": 0.20, "liquidity": 0.15,
            "protocol": 0.20, "oracle": 0.10, "regulatory": 0.10,
        }
        total = (
            il * weights["il"]
            + sc * weights["sc"]
            + liquidity * weights["liquidity"]
            + protocol * weights["protocol"]
            + oracle * weights["oracle"]
            + regulatory * weights["regulatory"]
        )
        return min(max(total, 0.0), 1.0)

    def _classify_risk(self, score: float) -> str:
        """Classify risk score into a level."""
        if score < 0.15:
            return "very_low"
        elif score < 0.30:
            return "low"
        elif score < 0.50:
            return "medium"
        elif score < 0.70:
            return "high"
        elif score < 0.85:
            return "very_high"
        return "critical"

    def _identify_risk_factors(
        self, opp: FarmOpportunity, il: float, sc: float,
        liquidity: float, protocol: float
    ) -> List[str]:
        """Identify specific risk factors."""
        factors = []
        if il > 0.5:
            factors.append(f"High impermanent loss risk ({il:.1%})")
        if sc > 0.5:
            factors.append(f"Elevated smart contract risk for {opp.protocol}")
        if liquidity > 0.5:
            factors.append(f"Low liquidity (TVL: ${opp.tvl:,.0f})")
        if protocol > 0.5:
            factors.append(f"Protocol risk above threshold")
        if opp.apy > 100:
            factors.append(f"Unusually high APY ({opp.apy:.1f}%) may not be sustainable")
        if opp.lock_period_days > 30:
            factors.append(f"Lock period of {opp.lock_period_days} days")
        if opp.tvl_change_24h < -10:
            factors.append(f"TVL declining ({opp.tvl_change_24h:.1f}% in 24h)")
        if opp.apy_reward > opp.apy * 0.6:
            factors.append("Heavy reward token dependency")
        return factors

    def _suggest_mitigations(self, risk_factors: List[str], overall_risk: float) -> List[str]:
        """Suggest risk mitigation strategies."""
        mitigations = []
        if overall_risk > 0.5:
            mitigations.append("Consider reducing position size")
        if any("impermanent loss" in f.lower() for f in risk_factors):
            mitigations.append("Use stablecoin pairs or single-sided staking to reduce IL")
            mitigations.append("Set IL monitoring alerts at 5% threshold")
        if any("liquidity" in f.lower() for f in risk_factors):
            mitigations.append("Enter positions gradually to reduce price impact")
        if any("smart contract" in f.lower() for f in risk_factors):
            mitigations.append("Diversify across multiple protocols")
            mitigations.append("Consider DeFi insurance (Nexus Mutual, InsurAce)")
        if any("lock period" in f.lower() for f in risk_factors):
            mitigations.append("Maintain liquid reserves for emergencies")
        if any("reward token" in f.lower() for f in risk_factors):
            mitigations.append("Harvest and convert reward tokens regularly")
        if not mitigations:
            mitigations.append("Risk levels are acceptable — maintain current strategy")
        return mitigations

    def _estimate_max_il(self, opportunity: FarmOpportunity) -> float:
        """Estimate maximum impermanent loss under stress scenarios."""
        single_sided = {"lending", "staking", "liquid_staking"}
        if opportunity.farm_type in single_sided:
            return 0.0
        stress_ratios = [0.1, 0.25, 0.5, 2.0, 4.0, 10.0]
        max_il = 0.0
        for ratio in stress_ratios:
            il = abs(impermanent_loss(ratio))
            max_il = max(max_il, il)
        return max_il

    def _calculate_confidence(self, opportunity: FarmOpportunity) -> float:
        """Calculate confidence level of risk assessment."""
        confidence = 0.5
        if opportunity.tvl > 10000000:
            confidence += 0.15
        protocol_known = opportunity.protocol.lower() in self.PROTOCOL_RISK_SCORES
        if protocol_known:
            confidence += 0.15
        if opportunity.risk_metrics:
            confidence += 0.1
        audit_count = self.AUDIT_COUNTS.get(opportunity.protocol.lower(), 0)
        if audit_count > 0:
            confidence += min(audit_count * 0.02, 0.1)
        return min(confidence, 1.0)

    def analyze_batch(
        self, opportunities: List[FarmOpportunity]
    ) -> Dict[str, RiskAnalysisResult]:
        """Analyze risk for multiple opportunities."""
        results = {}
        for opp in opportunities:
            results[opp.id] = self.analyze_opportunity(opp)
        return results

    def filter_by_risk(
        self,
        opportunities: List[FarmOpportunity],
        max_risk: float = 0.5,
    ) -> List[Tuple[FarmOpportunity, RiskAnalysisResult]]:
        """Filter opportunities by risk threshold.

        Args:
            opportunities: List of opportunities
            max_risk: Maximum acceptable risk score

        Returns:
            List of (opportunity, analysis) tuples within risk threshold
        """
        results = []
        for opp in opportunities:
            analysis = self.analyze_opportunity(opp)
            if analysis.overall_risk_score <= max_risk:
                results.append((opp, analysis))
        results.sort(key=lambda x: x[1].overall_risk_score)
        return results

    def clear_cache(self):
        """Clear analysis cache."""
        self._analysis_cache.clear()
