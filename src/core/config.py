"""Configuration management for YieldFarmingOptimizer."""

import json
import os
from typing import Any, Dict, List, Optional

from src.core.models import ChainConfig


class Config:
    """Central configuration for the yield farming optimizer."""

    DEFAULT_CONFIG = {
        "general": {
            "log_level": "INFO",
            "data_dir": "./data",
            "db_path": "./data/yield_optimizer.db",
            "max_concurrent_positions": 20,
            "auto_compound": True,
            "rebalance_interval_hours": 24,
        },
        "risk": {
            "max_portfolio_risk_score": 0.6,
            "max_single_position_pct": 20.0,
            "max_protocol_concentration_pct": 40.0,
            "max_chain_concentration_pct": 50.0,
            "min_tvl_usd": 1000000,
            "min_audit_count": 1,
            "max_impermanent_loss_pct": 15.0,
        },
        "farming": {
            "min_apy": 3.0,
            "max_apy": 500.0,
            "min_position_usd": 100.0,
            "max_gas_percent": 2.0,
            "harvest_threshold_usd": 10.0,
            "prefer_stablecoins": False,
            "auto_migrate": True,
            "migration_apy_gain_threshold": 2.0,
        },
        "chains": {
            "enabled": ["ethereum", "arbitrum", "polygon", "base"],
            "priority": ["arbitrum", "base", "polygon", "ethereum"],
        },
        "protocols": {
            "enabled": ["aave", "compound", "curve", "uniswap", "convex", "lido"],
            "blacklisted": [],
        },
        "notifications": {
            "enabled": True,
            "alert_on_rebalance": True,
            "alert_on_risk_change": True,
            "alert_apy_drop_threshold": 5.0,
        },
        "api_keys": {
            "coingecko": "",
            "defillama": "",
            "etherscan": "",
            "arbiscan": "",
            "polygonscan": "",
            "basescan": "",
        },
        "web": {
            "host": "0.0.0.0",
            "port": 5000,
            "debug": False,
        },
    }

    CHAIN_CONFIGS = {
        "ethereum": ChainConfig(
            chain="ethereum",
            chain_id=1,
            rpc_url="https://eth.llamarpc.com",
            explorer_url="https://etherscan.io",
            native_token="ETH",
            block_time=12.0,
            avg_gas_price_gwei=20.0,
        ),
        "bsc": ChainConfig(
            chain="bsc",
            chain_id=56,
            rpc_url="https://bsc-dataseed.binance.org",
            explorer_url="https://bscscan.com",
            native_token="BNB",
            block_time=3.0,
            avg_gas_price_gwei=5.0,
        ),
        "polygon": ChainConfig(
            chain="polygon",
            chain_id=137,
            rpc_url="https://polygon-rpc.com",
            explorer_url="https://polygonscan.com",
            native_token="MATIC",
            block_time=2.0,
            avg_gas_price_gwei=30.0,
            is_l2=True,
        ),
        "arbitrum": ChainConfig(
            chain="arbitrum",
            chain_id=42161,
            rpc_url="https://arb1.arbitrum.io/rpc",
            explorer_url="https://arbiscan.io",
            native_token="ETH",
            block_time=0.25,
            avg_gas_price_gwei=0.1,
            is_l2=True,
        ),
        "base": ChainConfig(
            chain="base",
            chain_id=8453,
            rpc_url="https://mainnet.base.org",
            explorer_url="https://basescan.org",
            native_token="ETH",
            block_time=2.0,
            avg_gas_price_gwei=0.01,
            is_l2=True,
        ),
    }

    def __init__(self, config_path: Optional[str] = None):
        self._config: Dict[str, Any] = {}
        self._config_path = config_path
        self._load_defaults()
        if config_path and os.path.exists(config_path):
            self._load_from_file(config_path)
        self._load_env_overrides()

    def _load_defaults(self):
        """Load default configuration."""
        import copy
        self._config = copy.deepcopy(self.DEFAULT_CONFIG)

    def _load_from_file(self, path: str):
        """Load configuration from JSON file."""
        try:
            with open(path, "r") as f:
                file_config = json.load(f)
            self._deep_merge(self._config, file_config)
        except (json.JSONDecodeError, IOError) as e:
            raise ValueError(f"Failed to load config from {path}: {e}")

    def _load_env_overrides(self):
        """Load configuration overrides from environment variables."""
        env_prefix = "YFO_"
        for key, value in os.environ.items():
            if key.startswith(env_prefix):
                parts = key[len(env_prefix):].lower().split("_")
                self._set_nested(self._config, parts, self._parse_env_value(value))

    def _parse_env_value(self, value: str) -> Any:
        """Parse environment variable value to appropriate type."""
        if value.lower() in ("true", "yes", "1"):
            return True
        if value.lower() in ("false", "no", "0"):
            return False
        try:
            return int(value)
        except ValueError:
            pass
        try:
            return float(value)
        except ValueError:
            pass
        return value

    def _deep_merge(self, base: dict, override: dict) -> dict:
        """Deep merge two dictionaries."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
        return base

    def _set_nested(self, d: dict, keys: List[str], value: Any):
        """Set a nested dictionary value by key path."""
        for key in keys[:-1]:
            if key not in d:
                d[key] = {}
            d = d[key]
        d[keys[-1]] = value

    def get(self, key_path: str, default: Any = None) -> Any:
        """Get a config value by dot-separated key path."""
        keys = key_path.split(".")
        value = self._config
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
        return value

    def set(self, key_path: str, value: Any):
        """Set a config value by dot-separated key path."""
        keys = key_path.split(".")
        d = self._config
        for key in keys[:-1]:
            if key not in d:
                d[key] = {}
            d = d[key]
        d[keys[-1]] = value

    def get_chain_config(self, chain: str) -> ChainConfig:
        """Get chain configuration."""
        if chain in self.CHAIN_CONFIGS:
            return self.CHAIN_CONFIGS[chain]
        return ChainConfig(chain=chain)

    def get_enabled_chains(self) -> List[str]:
        """Get list of enabled chains."""
        return self.get("chains.enabled", ["ethereum", "arbitrum", "polygon", "base"])

    def get_enabled_protocols(self) -> List[str]:
        """Get list of enabled protocols."""
        return self.get("protocols.enabled", ["aave", "compound", "curve", "uniswap"])

    def is_protocol_blacklisted(self, protocol: str) -> bool:
        """Check if a protocol is blacklisted."""
        blacklisted = self.get("protocols.blacklisted", [])
        return protocol.lower() in [p.lower() for p in blacklisted]

    def get_risk_params(self) -> Dict[str, float]:
        """Get all risk parameters."""
        return self.get("risk", {})

    def get_farming_params(self) -> Dict[str, Any]:
        """Get all farming parameters."""
        return self.get("farming", {})

    def save(self, path: Optional[str] = None):
        """Save current configuration to file."""
        save_path = path or self._config_path
        if not save_path:
            raise ValueError("No path specified for saving config")
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        with open(save_path, "w") as f:
            json.dump(self._config, f, indent=2)

    def to_dict(self) -> Dict[str, Any]:
        """Return configuration as dictionary."""
        import copy
        return copy.deepcopy(self._config)

    def validate(self) -> List[str]:
        """Validate configuration and return list of warnings."""
        warnings = []
        risk = self.get_risk_params()
        if risk.get("max_portfolio_risk_score", 0) > 0.8:
            warnings.append("Max portfolio risk score is very high (>0.8)")
        if risk.get("max_single_position_pct", 0) > 50:
            warnings.append("Max single position percentage exceeds 50%")
        farming = self.get_farming_params()
        if farming.get("min_apy", 0) > 100:
            warnings.append("Min APY threshold is very high (>100%)")
        if farming.get("max_apy", 0) > 10000:
            warnings.append("Max APY threshold seems unrealistic (>10000%)")
        api_keys = self.get("api_keys", {})
        empty_keys = [k for k, v in api_keys.items() if not v]
        if empty_keys:
            warnings.append(f"Missing API keys: {', '.join(empty_keys)}")
        return warnings

    def __repr__(self) -> str:
        return f"Config(path={self._config_path}, keys={list(self._config.keys())})"
