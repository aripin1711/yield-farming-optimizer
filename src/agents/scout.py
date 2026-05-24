"""Scout Agent — Discovers yield farming opportunities across chains."""

import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.agents.base_agent import BaseAgent
from src.connectors.defi_connector import DeFiConnector
from src.connectors.chain_connector import ChainConnector
from src.connectors.price_feed import PriceFeedConnector
from src.core.config import Config
from src.core.exceptions import AgentError
from src.core.models import AgentStatus, FarmOpportunity

logger = logging.getLogger(__name__)


class ScoutAgent(BaseAgent):
    """Discovers yield farming opportunities across multiple chains and protocols.

    The Scout agent:
    - Scans DeFi protocols for new pools/markets
    - Filters by TVL, APY, and chain requirements
    - Enriches opportunities with price data
    - Deduplicates and ranks discoveries
    """

    NAME = "scout"

    def __init__(
        self,
        config: Optional[Config] = None,
        defi_connector: Optional[DeFiConnector] = None,
        chain_connector: Optional[ChainConnector] = None,
        price_feed: Optional[PriceFeedConnector] = None,
    ):
        super().__init__(config=config)
        self._defi = defi_connector or DeFiConnector(config)
        self._chain = chain_connector or ChainConnector(config)
        self._price_feed = price_feed or PriceFeedConnector()
        self._opportunities: Dict[str, FarmOpportunity] = {}
        self._scan_history: List[Dict[str, Any]] = []
        self._min_tvl = self._config.get("risk.min_tvl_usd", 1000000) if self._config else 1000000
        self._min_apy = self._config.get("farming.min_apy", 3.0) if self._config else 3.0
        self._max_apy = self._config.get("farming.max_apy", 500.0) if self._config else 500.0

    def run(self, **kwargs) -> List[FarmOpportunity]:
        """Execute a full scan of all enabled chains and protocols.

        Returns:
            List of discovered FarmOpportunity objects
        """
        start_time = time.time()
        self._update_status(is_running=True, current_task="Scanning chains")
        try:
            chains = kwargs.get("chains", self._get_enabled_chains())
            min_tvl = kwargs.get("min_tvl", self._min_tvl)
            all_opportunities = []
            for chain in chains:
                try:
                    self._update_status(current_task=f"Scanning {chain}")
                    chain_opps = self._scan_chain(chain, min_tvl)
                    all_opportunities.extend(chain_opps)
                    logger.info(f"Scout found {len(chain_opps)} opportunities on {chain}")
                except Exception as e:
                    logger.warning(f"Failed to scan {chain}: {e}")
            filtered = self._filter_opportunities(all_opportunities)
            ranked = self._rank_opportunities(filtered)
            for opp in ranked:
                self._opportunities[opp.id] = opp
            elapsed = time.time() - start_time
            self._scan_history.append({
                "timestamp": datetime.utcnow().isoformat(),
                "chains_scanned": len(chains),
                "opportunities_found": len(ranked),
                "elapsed_seconds": round(elapsed, 2),
            })
            self._update_status(
                is_running=False,
                items_processed=self._status.items_processed + len(ranked),
            )
            logger.info(f"Scout completed: {len(ranked)} opportunities in {elapsed:.1f}s")
            return ranked
        except Exception as e:
            self._status.last_error = str(e)
            self._update_status(is_running=False)
            raise AgentError("scout", str(e))

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process scout request — scan specific chain or get cached results.

        Args:
            data: If provided, scan specific chain. Otherwise return cached.

        Returns:
            List of FarmOpportunity objects
        """
        if data and isinstance(data, str):
            return self._scan_chain(data, kwargs.get("min_tvl", self._min_tvl))
        return list(self._opportunities.values())

    def status(self) -> Dict[str, Any]:
        """Get current scout agent status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_opportunities": len(self._opportunities),
            "total_scans": len(self._scan_history),
            "last_scan": self._scan_history[-1] if self._scan_history else None,
            "chains": self._get_enabled_chains(),
        }

    def _get_enabled_chains(self) -> List[str]:
        """Get enabled chains from config."""
        if self._config:
            return self._config.get_enabled_chains()
        return ["ethereum", "arbitrum", "polygon", "base"]

    def _scan_chain(self, chain: str, min_tvl: float) -> List[FarmOpportunity]:
        """Scan all protocols on a single chain."""
        self._chain.connect(chain)
        pools = self._defi.fetch_all_pools(chain, min_tvl=min_tvl)
        opportunities = []
        for pool in pools:
            opp = self._pool_to_opportunity(pool, chain)
            if opp:
                opportunities.append(opp)
        return opportunities

    def _pool_to_opportunity(self, pool: Any, chain: str) -> Optional[FarmOpportunity]:
        """Convert a PoolInfo to FarmOpportunity."""
        if pool.apy < self._min_apy or pool.apy > self._max_apy:
            return None
        return FarmOpportunity(
            id=f"{pool.protocol}_{chain}_{pool.name}_{uuid.uuid4().hex[:8]}",
            protocol=pool.protocol,
            chain=chain,
            pool_address=pool.address,
            pool_name=pool.name,
            farm_type=self._determine_farm_type(pool),
            token_pair=pool.tokens,
            apy=pool.apy,
            apy_base=pool.apy_base,
            apy_reward=pool.apy_reward,
            tvl=pool.tvl,
            volume_24h=pool.volume_24h,
            fee_tier=pool.fee_tier,
            reward_tokens=pool.reward_tokens,
            discovered_at=datetime.utcnow().isoformat(),
            is_active=pool.is_active,
        )

    def _determine_farm_type(self, pool: Any) -> str:
        """Determine farm type from pool data."""
        if pool.protocol in ("aave", "compound"):
            return "lending"
        if pool.protocol == "lido":
            return "liquid_staking"
        if len(pool.tokens) == 1:
            return "staking"
        stablecoins = {"USDC", "USDT", "DAI", "FRAX", "LUSD"}
        if set(t.upper() for t in pool.tokens).issubset(stablecoins):
            return "stablecoin_pool"
        return "lp_farming"

    def _filter_opportunities(self, opportunities: List[FarmOpportunity]) -> List[FarmOpportunity]:
        """Filter opportunities by configured criteria."""
        if self._config and self._config.is_protocol_blacklisted(""):
            pass
        filtered = []
        for opp in opportunities:
            if self._config and self._config.is_protocol_blacklisted(opp.protocol):
                continue
            if opp.tvl < self._min_tvl:
                continue
            if opp.apy < self._min_apy or opp.apy > self._max_apy:
                continue
            filtered.append(opp)
        return filtered

    def _rank_opportunities(self, opportunities: List[FarmOpportunity]) -> List[FarmOpportunity]:
        """Rank opportunities by composite score."""
        def score(opp: FarmOpportunity) -> float:
            apy_score = min(opp.apy / 50, 1.0) * 40
            tvl_score = min(opp.tvl / 100000000, 1.0) * 30
            vol_score = min(opp.volume_24h / 10000000, 1.0) * 20
            bonus = 10 if opp.auto_compound else 0
            return apy_score + tvl_score + vol_score + bonus
        opportunities.sort(key=score, reverse=True)
        return opportunities

    def get_opportunity(self, opp_id: str) -> Optional[FarmOpportunity]:
        """Get a specific opportunity by ID."""
        return self._opportunities.get(opp_id)

    def get_all_opportunities(self) -> List[FarmOpportunity]:
        """Get all cached opportunities."""
        return list(self._opportunities.values())

    def get_scan_history(self) -> List[Dict[str, Any]]:
        """Get scan history."""
        return self._scan_history.copy()
