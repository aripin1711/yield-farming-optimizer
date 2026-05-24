"""Core data models for YieldFarmingOptimizer."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class Protocol(str, Enum):
    """Supported DeFi protocols."""
    UNISWAP = "uniswap"
    AAVE = "aave"
    COMPOUND = "compound"
    CURVE = "curve"
    CONVEX = "convex"
    LIDO = "lido"
    MAKERDAO = "makerdao"
    BALANCER = "balancer"
    SUSHISWAP = "sushiswap"
    PANCAKESWAP = "pancakeswap"


class Chain(str, Enum):
    """Supported blockchain networks."""
    ETHEREUM = "ethereum"
    BSC = "bsc"
    POLYGON = "polygon"
    ARBITRUM = "arbitrum"
    BASE = "base"
    OPTIMISM = "optimism"
    AVALANCHE = "avalanche"
    FANTOM = "fantom"


class FarmType(str, Enum):
    """Types of yield farming strategies."""
    LP_FARMING = "lp_farming"
    LENDING = "lending"
    STAKING = "staking"
    LIQUID_STAKING = "liquid_staking"
    LEVERAGED_FARMING = "leveraged_farming"
    YIELD_AGGREGATOR = "yield_aggregator"
    SINGLE_SIDED = "sided"
    STABLECOIN_POOL = "stablecoin_pool"


class PositionStatus(str, Enum):
    """Status of a farming position."""
    PENDING = "pending"
    ACTIVE = "active"
    CLOSING = "closing"
    CLOSED = "closed"
    FAILED = "failed"
    MIGRATING = "migrating"


class RiskLevel(str, Enum):
    """Risk classification levels."""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"
    CRITICAL = "critical"


@dataclass
class ChainConfig:
    """Configuration for a blockchain network."""
    chain: str = "ethereum"
    chain_id: int = 1
    rpc_url: str = "https://eth.llamarpc.com"
    ws_url: str = ""
    explorer_url: str = "https://etherscan.io"
    native_token: str = "ETH"
    block_time: float = 12.0
    avg_gas_price_gwei: float = 20.0
    is_l2: bool = False
    bridge_address: str = ""
    multicall_address: str = ""
    defi_router_address: str = ""
    start_block: int = 0

    def __post_init__(self):
        if not self.ws_url and self.rpc_url:
            self.ws_url = self.rpc_url.replace("https://", "wss://")


@dataclass
class RiskMetrics:
    """Comprehensive risk assessment metrics."""
    impermanent_loss_risk: float = 0.0
    smart_contract_risk: float = 0.0
    liquidity_risk: float = 0.0
    protocol_risk: float = 0.0
    oracle_risk: float = 0.0
    regulatory_risk: float = 0.0
    overall_risk_score: float = 0.0
    risk_level: str = "medium"
    confidence: float = 0.0
    audit_count: int = 0
    days_since_audit: int = 0
    tvl_trend_7d: float = 0.0
    exploit_history: int = 0
    insurance_available: bool = False
    coverage_ratio: float = 0.0

    def calculate_overall_risk(self) -> float:
        weights = {
            "impermanent_loss_risk": 0.25,
            "smart_contract_risk": 0.20,
            "liquidity_risk": 0.15,
            "protocol_risk": 0.20,
            "oracle_risk": 0.10,
            "regulatory_risk": 0.10,
        }
        total = 0.0
        for attr, weight in weights.items():
            total += getattr(self, attr, 0.0) * weight
        self.overall_risk_score = round(min(max(total, 0.0), 1.0), 4)
        if self.overall_risk_score < 0.2:
            self.risk_level = "very_low"
        elif self.overall_risk_score < 0.4:
            self.risk_level = "low"
        elif self.overall_risk_score < 0.6:
            self.risk_level = "medium"
        elif self.overall_risk_score < 0.8:
            self.risk_level = "high"
        else:
            self.risk_level = "very_high"
        return self.overall_risk_score


@dataclass
class FarmOpportunity:
    """A discovered yield farming opportunity."""
    id: str = ""
    protocol: str = "uniswap"
    chain: str = "ethereum"
    pool_address: str = ""
    pool_name: str = ""
    farm_type: str = "lp_farming"
    token_pair: List[str] = field(default_factory=list)
    apy: float = 0.0
    apy_base: float = 0.0
    apy_reward: float = 0.0
    tvl: float = 0.0
    tvl_change_24h: float = 0.0
    volume_24h: float = 0.0
    fee_tier: float = 0.0
    reward_tokens: List[str] = field(default_factory=list)
    risk_metrics: Optional[RiskMetrics] = None
    discovered_at: str = ""
    last_updated: str = ""
    is_active: bool = True
    min_deposit: float = 0.0
    max_deposit: float = 0.0
    lock_period_days: int = 0
    auto_compound: bool = False
    boosted: bool = False
    boost_multiplier: float = 1.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.discovered_at:
            self.discovered_at = datetime.utcnow().isoformat()
        if not self.last_updated:
            self.last_updated = self.discovered_at
        if not self.id:
            self.id = f"{self.protocol}_{self.chain}_{self.pool_name}"


@dataclass
class FarmPosition:
    """An active or historical farming position."""
    id: str = ""
    opportunity_id: str = ""
    protocol: str = "uniswap"
    chain: str = "ethereum"
    pool_address: str = ""
    pool_name: str = ""
    farm_type: str = "lp_farming"
    token_pair: List[str] = field(default_factory=list)
    principal_amount: float = 0.0
    principal_value_usd: float = 0.0
    current_value_usd: float = 0.0
    entry_apy: float = 0.0
    current_apy: float = 0.0
    realized_gains: float = 0.0
    unrealized_gains: float = 0.0
    impermanent_loss: float = 0.0
    gas_costs: float = 0.0
    status: str = "active"
    opened_at: str = ""
    closed_at: str = ""
    last_harvest: str = ""
    harvest_count: int = 0
    auto_compound: bool = True
    strategy_id: str = ""
    risk_metrics: Optional[RiskMetrics] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.opened_at:
            self.opened_at = datetime.utcnow().isoformat()

    @property
    def net_apy(self) -> float:
        """Calculate net APY after gas costs."""
        if self.principal_value_usd <= 0:
            return 0.0
        gas_impact = (self.gas_costs / self.principal_value_usd) * 100
        return max(self.current_apy - gas_impact, 0.0)

    @property
    def roi(self) -> float:
        """Calculate return on investment."""
        if self.principal_value_usd <= 0:
            return 0.0
        return ((self.current_value_usd - self.principal_value_usd) / self.principal_value_usd) * 100


@dataclass
class YieldStrategy:
    """A complete yield farming strategy."""
    id: str = ""
    name: str = ""
    description: str = ""
    positions: List[FarmPosition] = field(default_factory=list)
    target_apy: float = 0.0
    max_risk_score: float = 0.5
    total_allocated_usd: float = 0.0
    chains: List[str] = field(default_factory=list)
    protocols: List[str] = field(default_factory=list)
    farm_types: List[str] = field(default_factory=list)
    rebalance_threshold: float = 0.05
    auto_compound: bool = True
    max_gas_percent: float = 2.0
    diversification_min: int = 3
    diversification_max: int = 10
    created_at: str = ""
    updated_at: str = ""
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at

    @property
    def position_count(self) -> int:
        return len(self.positions)

    @property
    def avg_apy(self) -> float:
        if not self.positions:
            return 0.0
        return sum(p.current_apy for p in self.positions) / len(self.positions)

    @property
    def total_value_usd(self) -> float:
        return sum(p.current_value_usd for p in self.positions)


@dataclass
class AgentStatus:
    """Status information for an agent."""
    agent_name: str = "unknown"
    is_running: bool = False
    last_run: str = ""
    last_error: str = ""
    total_runs: int = 0
    successful_runs: int = 0
    failed_runs: int = 0
    avg_run_time_seconds: float = 0.0
    items_processed: int = 0
    current_task: str = ""
    uptime_seconds: float = 0.0

    def __post_init__(self):
        if not self.last_run:
            self.last_run = datetime.utcnow().isoformat()

    @property
    def success_rate(self) -> float:
        if self.total_runs == 0:
            return 0.0
        return (self.successful_runs / self.total_runs) * 100

    @property
    def failure_rate(self) -> float:
        return 100.0 - self.success_rate


@dataclass
class PortfolioSnapshot:
    """Snapshot of the entire farming portfolio."""
    id: str = ""
    total_value_usd: float = 0.0
    total_principal_usd: float = 0.0
    total_gains_usd: float = 0.0
    total_gas_costs: float = 0.0
    overall_apy: float = 0.0
    position_count: int = 0
    chain_distribution: Dict[str, float] = field(default_factory=dict)
    protocol_distribution: Dict[str, float] = field(default_factory=dict)
    risk_distribution: Dict[str, float] = field(default_factory=dict)
    top_positions: List[str] = field(default_factory=list)
    timestamp: str = ""
    daily_yield_usd: float = 0.0
    weekly_yield_usd: float = 0.0
    monthly_yield_usd: float = 0.0

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()

    @property
    def roi(self) -> float:
        if self.total_principal_usd <= 0:
            return 0.0
        return ((self.total_value_usd - self.total_principal_usd) / self.total_principal_usd) * 100


@dataclass
class GasEstimate:
    """Gas cost estimate for a transaction."""
    chain: str = "ethereum"
    operation: str = ""
    gas_units: int = 0
    gas_price_gwei: float = 0.0
    gas_cost_eth: float = 0.0
    gas_cost_usd: float = 0.0
    priority_fee_gwei: float = 0.0
    estimated_time_seconds: int = 0
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()


@dataclass
class PriceData:
    """Price information for a token."""
    token: str = ""
    symbol: str = ""
    price_usd: float = 0.0
    price_change_24h: float = 0.0
    price_change_7d: float = 0.0
    market_cap: float = 0.0
    volume_24h: float = 0.0
    source: str = ""
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
