"""Gas cost analysis and optimization for farming operations."""

import logging
import math
from typing import Any, Dict, List, Optional, Tuple

from src.core.models import FarmOpportunity, FarmPosition, GasEstimate
from src.connectors.chain_connector import ChainConnector

logger = logging.getLogger(__name__)


class GasAnalysisResult:
    """Result of gas cost analysis."""

    def __init__(
        self,
        total_entry_gas_usd: float = 0.0,
        total_exit_gas_usd: float = 0.0,
        total_harvest_gas_usd: float = 0.0,
        gas_as_pct_of_position: float = 0.0,
        break_even_days: int = 0,
        optimal_harvest_interval_days: int = 0,
        recommended_chain: str = "",
        chain_gas_comparison: Dict[str, float] = None,
        gas_efficiency_score: float = 0.0,
        is_profitable: bool = True,
    ):
        self.total_entry_gas_usd = total_entry_gas_usd
        self.total_exit_gas_usd = total_exit_gas_usd
        self.total_harvest_gas_usd = total_harvest_gas_usd
        self.gas_as_pct_of_position = gas_as_pct_of_position
        self.break_even_days = break_even_days
        self.optimal_harvest_interval_days = optimal_harvest_interval_days
        self.recommended_chain = recommended_chain
        self.chain_gas_comparison = chain_gas_comparison or {}
        self.gas_efficiency_score = gas_efficiency_score
        self.is_profitable = is_profitable

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_entry_gas_usd": self.total_entry_gas_usd,
            "total_exit_gas_usd": self.total_exit_gas_usd,
            "total_harvest_gas_usd": self.total_harvest_gas_usd,
            "gas_as_pct_of_position": self.gas_as_pct_of_position,
            "break_even_days": self.break_even_days,
            "optimal_harvest_interval_days": self.optimal_harvest_interval_days,
            "recommended_chain": self.recommended_chain,
            "chain_gas_comparison": self.chain_gas_comparison,
            "gas_efficiency_score": self.gas_efficiency_score,
            "is_profitable": self.is_profitable,
        }


class GasAnalyzer:
    """Analyzes and optimizes gas costs for farming operations.

    Features:
    - Multi-chain gas comparison
    - Entry/exit/harvest gas estimation
    - Break-even analysis
    - Optimal harvest timing
    - Chain recommendation
    """

    BASE_GAS_UNITS = {
        "approve": 46000,
        "deposit": 180000,
        "withdraw": 150000,
        "swap": 150000,
        "add_liquidity": 250000,
        "remove_liquidity": 200000,
        "harvest": 300000,
        "stake": 100000,
        "unstake": 100000,
        "claim_rewards": 120000,
        "zap_in": 350000,
        "zap_out": 300000,
        "compound": 250000,
        "bridge": 200000,
    }

    ETH_PRICES_USD = {
        "ETH": 2000.0, "BNB": 300.0, "MATIC": 0.8,
        "AVAX": 25.0, "FTM": 0.4,
    }

    def __init__(self, chain_connector: Optional[ChainConnector] = None, config: Any = None):
        self._chain_connector = chain_connector or ChainConnector()
        self._config = config
        self._cache: Dict[str, GasAnalysisResult] = {}
        logger.info("GasAnalyzer initialized")

    def analyze_opportunity(
        self,
        opportunity: FarmOpportunity,
        position_size_usd: float = 10000.0,
    ) -> GasAnalysisResult:
        """Analyze gas costs for a farming opportunity.

        Args:
            opportunity: Farm opportunity
            position_size_usd: Position size in USD

        Returns:
            GasAnalysisResult with gas analysis
        """
        cache_key = f"{opportunity.id}_{position_size_usd}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        entry_gas = self._estimate_entry_gas(opportunity, position_size_usd)
        exit_gas = self._estimate_exit_gas(opportunity, position_size_usd)
        harvest_gas = self._estimate_harvest_gas(opportunity, position_size_usd)
        total_gas = entry_gas + exit_gas
        gas_pct = (total_gas / position_size_usd * 100) if position_size_usd > 0 else 100
        daily_yield = position_size_usd * (opportunity.apy / 100) / 365
        break_even = math.ceil(total_gas / daily_yield) if daily_yield > 0 else 999
        optimal_harvest = self._calculate_optimal_harvest(daily_yield, harvest_gas)
        chain_comparison = self._compare_chains(opportunity, position_size_usd)
        recommended = min(chain_comparison, key=chain_comparison.get) if chain_comparison else opportunity.chain
        efficiency = self._calculate_efficiency_score(gas_pct, break_even, opportunity.apy)
        result = GasAnalysisResult(
            total_entry_gas_usd=round(entry_gas, 2),
            total_exit_gas_usd=round(exit_gas, 2),
            total_harvest_gas_usd=round(harvest_gas, 2),
            gas_as_pct_of_position=round(gas_pct, 4),
            break_even_days=break_even,
            optimal_harvest_interval_days=optimal_harvest,
            recommended_chain=recommended,
            chain_gas_comparison={k: round(v, 2) for k, v in chain_comparison.items()},
            gas_efficiency_score=round(efficiency, 4),
            is_profitable=gas_pct < 10,
        )
        self._cache[cache_key] = result
        logger.info(
            f"Gas analysis for {opportunity.pool_name}: "
            f"entry=${entry_gas:.2f}, break_even={break_even}d, efficiency={efficiency:.1f}"
        )
        return result

    def _estimate_entry_gas(
        self, opportunity: FarmOpportunity, position_size: float
    ) -> float:
        """Estimate gas cost for entering a position."""
        operations = []
        if opportunity.farm_type in ("lp_farming",):
            operations.extend(["approve", "approve", "add_liquidity", "stake"])
        elif opportunity.farm_type in ("lending",):
            operations.extend(["approve", "deposit"])
        elif opportunity.farm_type in ("staking", "liquid_staking"):
            operations.extend(["approve", "stake"])
        elif opportunity.farm_type == "leveraged_farming":
            operations.extend(["approve", "deposit", "approve", "borrow", "approve", "deposit"])
        else:
            operations.extend(["approve", "deposit", "stake"])
        return self._calculate_gas_cost(opportunity.chain, operations)

    def _estimate_exit_gas(
        self, opportunity: FarmOpportunity, position_size: float
    ) -> float:
        """Estimate gas cost for exiting a position."""
        operations = []
        if opportunity.farm_type in ("lp_farming",):
            operations.extend(["unstake", "remove_liquidity"])
        elif opportunity.farm_type in ("lending",):
            operations.extend(["withdraw"])
        elif opportunity.farm_type in ("staking", "liquid_staking"):
            operations.extend(["unstake"])
        elif opportunity.farm_type == "leveraged_farming":
            operations.extend(["unstake", "swap", "repay", "withdraw"])
        else:
            operations.extend(["unstake", "withdraw"])
        return self._calculate_gas_cost(opportunity.chain, operations)

    def _estimate_harvest_gas(
        self, opportunity: FarmOpportunity, position_size: float
    ) -> float:
        """Estimate gas cost for harvesting rewards."""
        operations = ["claim_rewards"]
        if opportunity.auto_compound:
            operations.extend(["swap", "deposit"])
        return self._calculate_gas_cost(opportunity.chain, operations)

    def _calculate_gas_cost(self, chain: str, operations: List[str]) -> float:
        """Calculate total gas cost in USD for a list of operations."""
        try:
            gas_info = self._chain_connector.get_gas_price(chain)
        except Exception:
            gas_info = {"medium": 20.0}
        gas_price_gwei = gas_info.get("medium", 20.0)
        native_token = self._chain_connector.get_native_token(chain)
        native_price = self.ETH_PRICES_USD.get(native_token, 2000.0)
        total_gas_units = sum(self.BASE_GAS_UNITS.get(op, 150000) for op in operations)
        gas_cost_eth = total_gas_units * gas_price_gwei * 1e-9
        return gas_cost_eth * native_price

    def _calculate_optimal_harvest(
        self, daily_yield: float, harvest_gas: float
    ) -> int:
        """Calculate optimal harvest interval."""
        if daily_yield <= 0 or harvest_gas <= 0:
            return 30
        days = max(1, int(math.sqrt(harvest_gas / (daily_yield * 0.001))))
        return min(days, 30)

    def _compare_chains(
        self, opportunity: FarmOpportunity, position_size: float
    ) -> Dict[str, float]:
        """Compare gas costs across chains."""
        comparison = {}
        for chain in self._chain_connector.get_supported_chains():
            try:
                total_ops = ["approve", "deposit", "stake", "unstake", "withdraw"]
                cost = self._calculate_gas_cost(chain, total_ops)
                comparison[chain] = cost
            except Exception:
                comparison[chain] = 999999
        return comparison

    def _calculate_efficiency_score(
        self, gas_pct: float, break_even: float, apy: float
    ) -> float:
        """Calculate gas efficiency score (0-100)."""
        score = 100.0
        if gas_pct > 5:
            score -= 40
        elif gas_pct > 2:
            score -= 20
        elif gas_pct > 1:
            score -= 10
        if break_even > 90:
            score -= 30
        elif break_even > 30:
            score -= 15
        elif break_even > 7:
            score -= 5
        if apy > 50:
            score += 10
        return min(max(score, 0), 100)

    def estimate_transaction_gas(
        self, chain: str, operation: str
    ) -> GasEstimate:
        """Estimate gas for a specific transaction.

        Args:
            chain: Target chain
            operation: Operation type

        Returns:
            GasEstimate with transaction cost details
        """
        gas_units = self.BASE_GAS_UNITS.get(operation, 150000)
        try:
            gas_info = self._chain_connector.get_gas_price(chain)
        except Exception:
            gas_info = {"medium": 20.0}
        gas_price = gas_info.get("medium", 20.0)
        native_token = self._chain_connector.get_native_token(chain)
        native_price = self.ETH_PRICES_USD.get(native_token, 2000.0)
        gas_cost_eth = gas_units * gas_price * 1e-9
        return GasEstimate(
            chain=chain,
            operation=operation,
            gas_units=gas_units,
            gas_price_gwei=gas_price,
            gas_cost_eth=round(gas_cost_eth, 8),
            gas_cost_usd=round(gas_cost_eth * native_price, 4),
            priority_fee_gwei=round(gas_price * 0.1, 4),
            estimated_time_seconds=int(self._chain_connector.get_block_time(chain) * 2),
        )

    def should_rebalance(
        self,
        current_gas_cost: float,
        projected_gain_usd: float,
        threshold: float = 2.0,
    ) -> Tuple[bool, str]:
        """Determine if rebalancing is worth the gas cost.

        Args:
            current_gas_cost: Gas cost for rebalancing in USD
            projected_gain_usd: Expected gain from rebalancing
            threshold: Minimum gain/gas ratio

        Returns:
            Tuple of (should_rebalance, reason)
        """
        if current_gas_cost <= 0:
            return True, "No gas cost"
        ratio = projected_gain_usd / current_gas_cost
        if ratio >= threshold:
            return True, f"Gain/gas ratio {ratio:.1f}x exceeds threshold {threshold}x"
        return False, f"Gain/gas ratio {ratio:.1f}x below threshold {threshold}x"

    def clear_cache(self):
        """Clear analysis cache."""
        self._cache.clear()
