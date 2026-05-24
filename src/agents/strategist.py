"""Strategist Agent — Creates optimal farming strategies."""

import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.agents.base_agent import BaseAgent
from src.core.config import Config
from src.core.exceptions import AgentError, StrategyError
from src.core.models import FarmOpportunity, FarmPosition, YieldStrategy

logger = logging.getLogger(__name__)


class StrategistAgent(BaseAgent):
    """Creates optimal yield farming strategies based on analyzed opportunities.

    The Strategist agent:
    - Selects best opportunities from analysis
    - Allocates capital across positions
    - Ensures diversification constraints
    - Creates rebalancing rules
    - Validates strategy against risk limits
    """

    NAME = "strategist"

    def __init__(self, config: Optional[Config] = None):
        super().__init__(config=config)
        self._strategies: Dict[str, YieldStrategy] = {}
        self._max_positions = self._config.get("general.max_concurrent_positions", 20) if self._config else 20
        self._max_single_pct = self._config.get("risk.max_single_position_pct", 20.0) if self._config else 20.0
        self._max_protocol_pct = self._config.get("risk.max_protocol_concentration_pct", 40.0) if self._config else 40.0
        self._max_chain_pct = self._config.get("risk.max_chain_concentration_pct", 50.0) if self._config else 50.0
        self._min_diversification = 3
        self._max_gas_pct = self._config.get("farming.max_gas_percent", 2.0) if self._config else 2.0

    def run(self, **kwargs) -> YieldStrategy:
        """Create a yield farming strategy.

        Args:
            analyzed_opportunities: List of (opportunity, analysis_result) tuples
            total_capital: Total capital to allocate in USD
            strategy_name: Name for the strategy

        Returns:
            YieldStrategy object
        """
        start_time = time.time()
        self._update_status(is_running=True, current_task="Creating strategy")
        try:
            analyzed = kwargs.get("analyzed_opportunities", [])
            total_capital = kwargs.get("total_capital", 100000.0)
            name = kwargs.get("strategy_name", f"Strategy_{uuid.uuid4().hex[:6]}")
            if not analyzed:
                raise StrategyError("No analyzed opportunities provided")
            selected = self._select_opportunities(analyzed, total_capital)
            allocations = self._allocate_capital(selected, total_capital)
            positions = self._create_positions(selected, allocations)
            strategy = YieldStrategy(
                id=f"strat_{uuid.uuid4().hex[:8]}",
                name=name,
                description=self._generate_description(positions, total_capital),
                positions=positions,
                target_apy=self._calculate_target_apy(positions),
                max_risk_score=self._get_max_risk(),
                total_allocated_usd=total_capital,
                chains=list(set(p.chain for p in positions)),
                protocols=list(set(p.protocol for p in positions)),
                farm_types=list(set(p.farm_type for p in positions)),
                rebalance_threshold=0.05,
                auto_compound=self._config.get("farming.auto_compound", True) if self._config else True,
                max_gas_percent=self._max_gas_pct,
                diversification_min=self._min_diversification,
                diversification_max=self._max_positions,
            )
            self._validate_strategy(strategy)
            self._strategies[strategy.id] = strategy
            elapsed = time.time() - start_time
            self._update_status(
                is_running=False,
                items_processed=self._status.items_processed + 1,
            )
            logger.info(f"Strategy '{name}' created with {len(positions)} positions in {elapsed:.1f}s")
            return strategy
        except Exception as e:
            self._status.last_error = str(e)
            self._update_status(is_running=False)
            raise AgentError("strategist", str(e))

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process strategy creation request."""
        if isinstance(data, dict):
            return self.run(**data)
        return list(self._strategies.values())

    def status(self) -> Dict[str, Any]:
        """Get strategist status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_strategies": len(self._strategies),
            "total_runs": self._status.total_runs,
            "success_rate": self._status.success_rate,
        }

    def _select_opportunities(
        self, analyzed: List[Any], total_capital: float
    ) -> List[Any]:
        """Select best opportunities for the strategy."""
        eligible = []
        for item in analyzed:
            if hasattr(item, "recommendation"):
                if item.recommendation in ("strong_buy", "buy"):
                    eligible.append(item)
            elif isinstance(item, (list, tuple)) and len(item) == 2:
                opp, analysis = item
                if hasattr(analysis, "recommendation") and analysis.recommendation in ("strong_buy", "buy"):
                    eligible.append(item)
                elif isinstance(analysis, dict) and analysis.get("recommendation", "") in ("strong_buy", "buy"):
                    eligible.append(item)
        if len(eligible) < self._min_diversification:
            for item in analyzed:
                if item not in eligible:
                    eligible.append(item)
                if len(eligible) >= self._min_diversification:
                    break
        return eligible[:self._max_positions]

    def _allocate_capital(
        self, selected: List[Any], total_capital: float
    ) -> Dict[str, float]:
        """Allocate capital across selected opportunities."""
        allocations = {}
        n = len(selected)
        if n == 0:
            return allocations
        scores = []
        for item in selected:
            if hasattr(item, "composite_score"):
                scores.append(max(item.composite_score, 1.0))
            elif isinstance(item, (list, tuple)):
                _, analysis = item
                if hasattr(analysis, "composite_score"):
                    scores.append(max(analysis.composite_score, 1.0))
                else:
                    scores.append(1.0)
            else:
                scores.append(1.0)
        total_score = sum(scores)
        max_single = total_capital * (self._max_single_pct / 100)
        for i, item in enumerate(selected):
            opp_id = ""
            if hasattr(item, "opportunity") and item.opportunity:
                opp_id = item.opportunity.id
            elif isinstance(item, (list, tuple)):
                opp = item[0]
                opp_id = opp.id if hasattr(opp, "id") else str(i)
            else:
                opp_id = str(i)
            raw_alloc = (scores[i] / total_score) * total_capital
            allocations[opp_id] = min(raw_alloc, max_single)
        allocated = sum(allocations.values())
        if allocated < total_capital:
            remaining = total_capital - allocated
            for key in allocations:
                allocations[key] += remaining / n
        return allocations

    def _create_positions(
        self, selected: List[Any], allocations: Dict[str, float]
    ) -> List[FarmPosition]:
        """Create initial positions from selections."""
        positions = []
        for item in selected:
            opp = None
            analysis = None
            if hasattr(item, "opportunity"):
                opp = item.opportunity
                analysis = item
            elif isinstance(item, (list, tuple)):
                opp, analysis = item[0], item[1]
            if not opp:
                continue
            opp_id = opp.id if hasattr(opp, "id") else ""
            alloc = allocations.get(opp_id, 0)
            apy = opp.apy if hasattr(opp, "apy") else 5.0
            position = FarmPosition(
                id=f"pos_{uuid.uuid4().hex[:8]}",
                opportunity_id=opp_id,
                protocol=opp.protocol if hasattr(opp, "protocol") else "unknown",
                chain=opp.chain if hasattr(opp, "chain") else "ethereum",
                pool_address=opp.pool_address if hasattr(opp, "pool_address") else "",
                pool_name=opp.pool_name if hasattr(opp, "pool_name") else "",
                farm_type=opp.farm_type if hasattr(opp, "farm_type") else "lp_farming",
                token_pair=opp.token_pair if hasattr(opp, "token_pair") else [],
                principal_amount=alloc,
                principal_value_usd=alloc,
                current_value_usd=alloc,
                entry_apy=apy,
                current_apy=apy,
                status="pending",
                auto_compound=True,
            )
            positions.append(position)
        return positions

    def _calculate_target_apy(self, positions: List[FarmPosition]) -> float:
        """Calculate weighted target APY for strategy."""
        if not positions:
            return 0.0
        total = sum(p.principal_value_usd for p in positions)
        if total <= 0:
            return 0.0
        return sum(p.entry_apy * p.principal_value_usd for p in positions) / total

    def _get_max_risk(self) -> float:
        """Get max risk score from config."""
        if self._config:
            return self._config.get("risk.max_portfolio_risk_score", 0.6)
        return 0.6

    def _generate_description(self, positions: List[FarmPosition], capital: float) -> str:
        """Generate strategy description."""
        chains = set(p.chain for p in positions)
        protocols = set(p.protocol for p in positions)
        return (
            f"Yield strategy with {len(positions)} positions across "
            f"{len(chains)} chains ({', '.join(chains)}) using "
            f"{len(protocols)} protocols. Total capital: ${capital:,.0f}"
        )

    def _validate_strategy(self, strategy: YieldStrategy):
        """Validate strategy against risk constraints."""
        if len(strategy.positions) < self._min_diversification:
            logger.warning(f"Strategy has fewer than {self._min_diversification} positions")
        protocol_concentration = {}
        chain_concentration = {}
        for pos in strategy.positions:
            pct = (pos.principal_value_usd / strategy.total_allocated_usd * 100) if strategy.total_allocated_usd > 0 else 0
            protocol_concentration[pos.protocol] = protocol_concentration.get(pos.protocol, 0) + pct
            chain_concentration[pos.chain] = chain_concentration.get(pos.chain, 0) + pct
        for proto, pct in protocol_concentration.items():
            if pct > self._max_protocol_pct:
                logger.warning(f"Protocol {proto} concentration {pct:.1f}% exceeds max {self._max_protocol_pct}%")
        for chain, pct in chain_concentration.items():
            if pct > self._max_chain_pct:
                logger.warning(f"Chain {chain} concentration {pct:.1f}% exceeds max {self._max_chain_pct}%")

    def get_strategy(self, strategy_id: str) -> Optional[YieldStrategy]:
        """Get strategy by ID."""
        return self._strategies.get(strategy_id)

    def get_all_strategies(self) -> List[YieldStrategy]:
        """Get all created strategies."""
        return list(self._strategies.values())
