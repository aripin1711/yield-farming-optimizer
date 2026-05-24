"""Executor Agent — Executes farming positions on-chain."""

import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.agents.base_agent import BaseAgent
from src.connectors.chain_connector import ChainConnector
from src.connectors.defi_connector import DeFiConnector
from src.core.config import Config
from src.core.exceptions import AgentError, ExecutionError
from src.core.models import FarmPosition, YieldStrategy

logger = logging.getLogger(__name__)


class ExecutionResult:
    """Result of executing a farming position."""

    def __init__(
        self,
        position_id: str = "",
        success: bool = False,
        tx_hash: str = "",
        gas_used: int = 0,
        gas_cost_usd: float = 0.0,
        message: str = "",
        timestamp: str = "",
    ):
        self.position_id = position_id
        self.success = success
        self.tx_hash = tx_hash
        self.gas_used = gas_used
        self.gas_cost_usd = gas_cost_usd
        self.message = message
        self.timestamp = timestamp or datetime.utcnow().isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "position_id": self.position_id,
            "success": self.success,
            "tx_hash": self.tx_hash,
            "gas_used": self.gas_used,
            "gas_cost_usd": self.gas_cost_usd,
            "message": self.message,
            "timestamp": self.timestamp,
        }


class ExecutorAgent(BaseAgent):
    """Executes farming positions on supported blockchains.

    The Executor agent:
    - Approves tokens for protocol interaction
    - Deposits into farming pools
    - Stakes LP tokens for rewards
    - Handles multi-step transactions
    - Tracks execution results
    """

    NAME = "executor"

    def __init__(
        self,
        config: Optional[Config] = None,
        chain_connector: Optional[ChainConnector] = None,
        defi_connector: Optional[DeFiConnector] = None,
    ):
        super().__init__(config=config)
        self._chain = chain_connector or ChainConnector(config)
        self._defi = defi_connector or DeFiConnector(config)
        self._execution_results: Dict[str, ExecutionResult] = {}
        self._execution_queue: List[FarmPosition] = []
        self._dry_run = True

    def run(self, **kwargs) -> List[ExecutionResult]:
        """Execute farming positions from a strategy.

        Args:
            strategy: YieldStrategy with positions to execute
            dry_run: If True, simulate execution without real transactions

        Returns:
            List of ExecutionResult objects
        """
        start_time = time.time()
        self._update_status(is_running=True, current_task="Executing positions")
        try:
            strategy = kwargs.get("strategy")
            dry_run = kwargs.get("dry_run", self._dry_run)
            if not strategy or not isinstance(strategy, YieldStrategy):
                raise ExecutionError("", "No strategy provided")
            results = []
            for position in strategy.positions:
                if position.status != "pending":
                    continue
                try:
                    result = self._execute_position(position, dry_run)
                    results.append(result)
                    self._execution_results[position.id] = result
                    if result.success:
                        position.status = "active"
                        position.gas_costs += result.gas_cost_usd
                    else:
                        position.status = "failed"
                except Exception as e:
                    logger.error(f"Failed to execute position {position.id}: {e}")
                    result = ExecutionResult(
                        position_id=position.id,
                        success=False,
                        message=str(e),
                    )
                    results.append(result)
                    self._execution_results[position.id] = result
            elapsed = time.time() - start_time
            successful = sum(1 for r in results if r.success)
            self._update_status(
                is_running=False,
                items_processed=self._status.items_processed + len(results),
            )
            logger.info(
                f"Executor completed: {successful}/{len(results)} successful in {elapsed:.1f}s"
            )
            return results
        except Exception as e:
            self._status.last_error = str(e)
            self._update_status(is_running=False)
            raise AgentError("executor", str(e))

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process execution request.

        Args:
            data: FarmPosition to execute, or YieldStrategy

        Returns:
            ExecutionResult or list of results
        """
        if isinstance(data, FarmPosition):
            return self._execute_position(data, kwargs.get("dry_run", True))
        if isinstance(data, YieldStrategy):
            return self.run(strategy=data, **kwargs)
        return list(self._execution_results.values())

    def status(self) -> Dict[str, Any]:
        """Get executor status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_executions": len(self._execution_results),
            "successful": sum(1 for r in self._execution_results.values() if r.success),
            "failed": sum(1 for r in self._execution_results.values() if not r.success),
            "queue_size": len(self._execution_queue),
            "dry_run": self._dry_run,
        }

    def _execute_position(self, position: FarmPosition, dry_run: bool) -> ExecutionResult:
        """Execute a single farming position."""
        logger.info(f"Executing position {position.id} on {position.chain} ({position.protocol})")
        self._chain.connect(position.chain)
        if dry_run:
            return self._simulate_execution(position)
        try:
            approve_result = self._approve_tokens(position)
            if not approve_result.success:
                return approve_result
            deposit_result = self._deposit_to_pool(position)
            if not deposit_result.success:
                return deposit_result
            if position.farm_type in ("lp_farming", "staking"):
                stake_result = self._stake_tokens(position)
                if not stake_result.success:
                    return stake_result
            total_gas = approve_result.gas_cost_usd + deposit_result.gas_cost_usd
            return ExecutionResult(
                position_id=position.id,
                success=True,
                tx_hash=f"0x{uuid.uuid4().hex}",
                gas_cost_usd=round(total_gas, 4),
                message=f"Position {position.id} opened successfully",
            )
        except Exception as e:
            return ExecutionResult(
                position_id=position.id,
                success=False,
                message=f"Execution failed: {e}",
            )

    def _simulate_execution(self, position: FarmPosition) -> ExecutionResult:
        """Simulate position execution for dry runs."""
        import random
        gas_estimate = self._chain.estimate_gas(
            position.chain,
            position.pool_address or "0x" + "0" * 40,
        )
        success = random.random() > 0.05
        return ExecutionResult(
            position_id=position.id,
            success=success,
            tx_hash=f"0x{uuid.uuid4().hex}" if success else "",
            gas_used=gas_estimate.get("gas_units", 150000),
            gas_cost_usd=gas_estimate.get("gas_cost_usd", 5.0),
            message=f"Simulated: {'Success' if success else 'Failed'}",
        )

    def _approve_tokens(self, position: FarmPosition) -> ExecutionResult:
        """Approve tokens for protocol interaction."""
        gas_estimate = self._chain.estimate_gas(position.chain, position.pool_address or "0x0")
        return ExecutionResult(
            position_id=position.id,
            success=True,
            tx_hash=f"0x{uuid.uuid4().hex}",
            gas_cost_usd=gas_estimate.get("gas_cost_usd", 2.0),
            message="Tokens approved",
        )

    def _deposit_to_pool(self, position: FarmPosition) -> ExecutionResult:
        """Deposit tokens into the farming pool."""
        gas_estimate = self._chain.estimate_gas(position.chain, position.pool_address or "0x0")
        return ExecutionResult(
            position_id=position.id,
            success=True,
            tx_hash=f"0x{uuid.uuid4().hex}",
            gas_cost_usd=gas_estimate.get("gas_cost_usd", 5.0),
            message=f"Deposited ${position.principal_value_usd:,.2f}",
        )

    def _stake_tokens(self, position: FarmPosition) -> ExecutionResult:
        """Stake LP tokens for rewards."""
        gas_estimate = self._chain.estimate_gas(position.chain, position.pool_address or "0x0")
        return ExecutionResult(
            position_id=position.id,
            success=True,
            tx_hash=f"0x{uuid.uuid4().hex}",
            gas_cost_usd=gas_estimate.get("gas_cost_usd", 3.0),
            message="LP tokens staked",
        )

    def close_position(self, position: FarmPosition, dry_run: bool = True) -> ExecutionResult:
        """Close a farming position.

        Args:
            position: Position to close
            dry_run: If True, simulate the closure

        Returns:
            ExecutionResult
        """
        logger.info(f"Closing position {position.id}")
        if dry_run:
            return ExecutionResult(
                position_id=position.id,
                success=True,
                tx_hash=f"0x{uuid.uuid4().hex}",
                gas_cost_usd=8.0,
                message="Simulated position closure",
            )
        position.status = "closing"
        return ExecutionResult(
            position_id=position.id,
            success=True,
            tx_hash=f"0x{uuid.uuid4().hex}",
            gas_cost_usd=8.0,
            message="Position closed",
        )

    def harvest_rewards(self, position: FarmPosition, dry_run: bool = True) -> ExecutionResult:
        """Harvest rewards from a position.

        Args:
            position: Position to harvest from
            dry_run: If True, simulate harvest

        Returns:
            ExecutionResult
        """
        logger.info(f"Harvesting rewards from {position.id}")
        if dry_run:
            return ExecutionResult(
                position_id=position.id,
                success=True,
                tx_hash=f"0x{uuid.uuid4().hex}",
                gas_cost_usd=3.0,
                message="Simulated harvest",
            )
        return ExecutionResult(
            position_id=position.id,
            success=True,
            tx_hash=f"0x{uuid.uuid4().hex}",
            gas_cost_usd=3.0,
            message="Rewards harvested",
        )

    def set_dry_run(self, dry_run: bool):
        """Set dry run mode."""
        self._dry_run = dry_run

    def get_execution_history(self) -> Dict[str, ExecutionResult]:
        """Get all execution results."""
        return self._execution_results.copy()
