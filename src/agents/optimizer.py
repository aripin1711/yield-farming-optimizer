"""Optimizer Agent — Rebalances positions for maximum yield."""

import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from src.agents.base_agent import BaseAgent
from src.analyzers.gas_analyzer import GasAnalyzer
from src.connectors.price_feed import PriceFeedConnector
from src.core.config import Config
from src.core.exceptions import AgentError, RebalanceError
from src.core.models import FarmOpportunity, FarmPosition, YieldStrategy

logger = logging.getLogger(__name__)


class RebalanceAction:
    """A proposed rebalancing action."""

    def __init__(
        self,
        action_type: str = "",
        position_id: str = "",
        from_pool: str = "",
        to_pool: str = "",
        amount_usd: float = 0.0,
        estimated_gas_usd: float = 0.0,
        projected_gain_usd: float = 0.0,
        reason: str = "",
    ):
        self.action_type = action_type
        self.position_id = position_id
        self.from_pool = from_pool
        self.to_pool = to_pool
        self.amount_usd = amount_usd
        self.estimated_gas_usd = estimated_gas_usd
        self.projected_gain_usd = projected_gain_usd
        self.reason = reason

    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_type": self.action_type,
            "position_id": self.position_id,
            "from_pool": self.from_pool,
            "to_pool": self.to_pool,
            "amount_usd": self.amount_usd,
            "estimated_gas_usd": self.estimated_gas_usd,
            "projected_gain_usd": self.projected_gain_usd,
            "reason": self.reason,
        }


class OptimizerAgent(BaseAgent):
    """Optimizes farming positions by rebalancing for maximum yield.

    The Optimizer agent:
    - Identifies underperforming positions
    - Finds better opportunities
    - Calculates rebalancing ROI
    - Executes position migrations
    - Handles auto-compounding
    """

    NAME = "optimizer"

    def __init__(
        self,
        config: Optional[Config] = None,
        gas_analyzer: Optional[GasAnalyzer] = None,
        price_feed: Optional[PriceFeedConnector] = None,
    ):
        super().__init__(config=config)
        self._gas_analyzer = gas_analyzer or GasAnalyzer(config=config)
        self._price_feed = price_feed or PriceFeedConnector()
        self._rebalance_history: List[Dict[str, Any]] = []
        self._rebalance_threshold = 0.05
        self._migration_apy_threshold = self._config.get("farming.migration_apy_gain_threshold", 2.0) if self._config else 2.0
        self._harvest_threshold = self._config.get("farming.harvest_threshold_usd", 10.0) if self._config else 10.0

    def run(self, **kwargs) -> List[RebalanceAction]:
        """Analyze and propose rebalancing actions.

        Args:
            strategy: Current YieldStrategy
            positions: List of active FarmPositions
            better_opportunities: List of better FarmOpportunities found

        Returns:
            List of proposed RebalanceAction objects
        """
        start_time = time.time()
        self._update_status(is_running=True, current_task="Optimizing positions")
        try:
            strategy = kwargs.get("strategy")
            positions = kwargs.get("positions", [])
            better_opps = kwargs.get("better_opportunities", [])
            actions = []
            for pos in positions:
                if pos.status != "active":
                    continue
                migrate = self._check_migration(pos, better_opps)
                if migrate:
                    actions.append(migrate)
                harvest = self._check_harvest(pos)
                if harvest:
                    actions.append(harvest)
            actions = self._filter_profitable_actions(actions)
            actions.sort(key=lambda a: a.projected_gain_usd, reverse=True)
            elapsed = time.time() - start_time
            self._rebalance_history.append({
                "timestamp": datetime.utcnow().isoformat(),
                "positions_analyzed": len(positions),
                "actions_proposed": len(actions),
            })
            self._update_status(
                is_running=False,
                items_processed=self._status.items_processed + len(positions),
            )
            logger.info(f"Optimizer: {len(actions)} rebalance actions proposed in {elapsed:.1f}s")
            return actions
        except Exception as e:
            self._status.last_error = str(e)
            self._update_status(is_running=False)
            raise AgentError("optimizer", str(e))

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process optimization request."""
        if isinstance(data, list):
            return self.run(positions=data, **kwargs)
        return self.status()

    def status(self) -> Dict[str, Any]:
        """Get optimizer status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_rebalances": len(self._rebalance_history),
            "total_runs": self._status.total_runs,
            "success_rate": self._status.success_rate,
            "migration_apy_threshold": self._migration_apy_threshold,
        }

    def _check_migration(
        self, position: FarmPosition, better_opps: List[FarmOpportunity]
    ) -> Optional[RebalanceAction]:
        """Check if a position should be migrated to a better opportunity."""
        if not better_opps:
            return None
        best = None
        best_gain = 0
        for opp in better_opps:
            apy_gain = opp.apy - position.current_apy
            if apy_gain < self._migration_apy_threshold:
                continue
            annual_gain = position.current_value_usd * (apy_gain / 100)
            monthly_gain = annual_gain / 12
            if monthly_gain > best_gain:
                best_gain = monthly_gain
                best = opp
        if not best:
            return None
        gas_cost = self._gas_analyzer.estimate_transaction_gas(position.chain, "withdraw")
        entry_gas = self._gas_analyzer.estimate_transaction_gas(best.chain, "deposit")
        total_gas = gas_cost.gas_cost_usd + entry_gas.gas_cost_usd
        return RebalanceAction(
            action_type="migrate",
            position_id=position.id,
            from_pool=position.pool_name,
            to_pool=best.pool_name,
            amount_usd=position.current_value_usd,
            estimated_gas_usd=total_gas,
            projected_gain_usd=round(best_gain, 2),
            reason=f"APY gain: {position.current_apy:.1f}% → {best.apy:.1f}%",
        )

    def _check_harvest(self, position: FarmPosition) -> Optional[RebalanceAction]:
        """Check if rewards should be harvested."""
        estimated_rewards = position.current_value_usd * (position.current_apy / 100) / 365 * 7
        if estimated_rewards < self._harvest_threshold:
            return None
        gas = self._gas_analyzer.estimate_transaction_gas(position.chain, "claim_rewards")
        if gas.gas_cost_usd > estimated_rewards * 0.5:
            return None
        return RebalanceAction(
            action_type="harvest",
            position_id=position.id,
            from_pool=position.pool_name,
            amount_usd=round(estimated_rewards, 2),
            estimated_gas_usd=gas.gas_cost_usd,
            projected_gain_usd=round(estimated_rewards - gas.gas_cost_usd, 2),
            reason=f"Estimated rewards: ${estimated_rewards:.2f}",
        )

    def _filter_profitable_actions(self, actions: List[RebalanceAction]) -> List[RebalanceAction]:
        """Filter out actions that aren't profitable after gas."""
        profitable = []
        for action in actions:
            if action.projected_gain_usd > action.estimated_gas_usd:
                profitable.append(action)
            else:
                logger.debug(
                    f"Skipping {action.action_type} for {action.position_id}: "
                    f"gain ${action.projected_gain_usd:.2f} < gas ${action.estimated_gas_usd:.2f}"
                )
        return profitable

    def calculate_optimal_allocation(
        self,
        positions: List[FarmPosition],
        total_value: float,
    ) -> Dict[str, float]:
        """Calculate optimal capital allocation across positions.

        Args:
            positions: Current positions
            total_value: Total portfolio value

        Returns:
            Dictionary of position_id -> recommended allocation percentage
        """
        if not positions or total_value <= 0:
            return {}
        scores = {}
        for pos in positions:
            apy_score = min(pos.current_apy / 50, 1.0) * 40
            roi_score = min(max(pos.roi, 0) / 20, 1.0) * 30
            age_days = 30
            stability = 30
            scores[pos.id] = apy_score + roi_score + stability
        total_score = sum(scores.values())
        if total_score <= 0:
            equal_pct = 100 / len(positions)
            return {p.id: equal_pct for p in positions}
        allocations = {}
        for pos_id, score in scores.items():
            raw_pct = (score / total_score) * 100
            allocations[pos_id] = round(min(raw_pct, 25.0), 2)
        total_alloc = sum(allocations.values())
        if total_alloc < 100:
            remainder = 100 - total_alloc
            for key in allocations:
                allocations[key] += remainder / len(allocations)
                break
        return allocations

    def get_rebalance_history(self) -> List[Dict[str, Any]]:
        """Get rebalance history."""
        return self._rebalance_history.copy()
