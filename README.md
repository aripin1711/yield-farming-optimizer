# 🌾 YieldFarmingOptimizer

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-150+-brightgreen.svg)](https://github.com/yield-farming-optimizer)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An intelligent multi-agent system for discovering, analyzing, and optimizing DeFi yield farming strategies across multiple blockchain networks and protocols.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Orchestrator / CLI                     │
├──────────┬──────────┬──────────┬──────────┬──────────────┤
│  Scout   │ Analyzer │Strategist│ Executor │   Monitor    │
│  Agent   │  Agent   │  Agent   │  Agent   │    Agent     │
├──────────┴──────────┴──────────┴──────────┴──────────────┤
│                   Optimizer Agent                        │
├─────────────┬───────────────┬────────────────────────────┤
│   Analyzers │   Connectors  │        Utilities           │
│ ─────────── │ ───────────── │ ────────────────────────── │
│ APYAnalyzer │ ChainConnector│ math_utils                 │
│ RiskAnalyzer│ DeFiConnector │ validators                 │
│ GasAnalyzer │ PriceFeed     │                            │
├─────────────┴───────────────┴────────────────────────────┤
│              Core (models, config, exceptions)            │
└─────────────────────────────────────────────────────────┘
```

## 🚀 Features

- **Multi-Chain Support**: Ethereum, Arbitrum, Polygon, Base, BSC, Optimism, Avalanche, Fantom
- **Multi-Protocol**: Uniswap, Aave, Compound, Curve, Convex, Lido, Balancer, SushiSwap, MakerDAO, PancakeSwap
- **Intelligent Agents**: 6 specialized AI agents working in concert
- **Risk Analysis**: IL risk, smart contract risk, liquidity risk, protocol risk, oracle risk
- **APY Prediction**: Historical analysis with linear regression forecasting
- **Gas Optimization**: Multi-chain gas comparison and optimal harvest timing
- **Auto-Rebalancing**: Continuous monitoring with migration recommendations
- **Portfolio Tracking**: Real-time snapshots with chain/protocol distribution

## 📁 Project Structure

```
yield-farming-optimizer/
├── src/
│   ├── agents/           # AI agent implementations
│   │   ├── base_agent.py     # Base agent with common functionality
│   │   ├── scout.py          # Opportunity discovery agent
│   │   ├── analyzer.py       # Multi-dimensional analysis agent
│   │   ├── strategist.py     # Strategy creation agent
│   │   ├── executor.py       # On-chain execution agent
│   │   ├── monitor.py        # 24/7 position monitoring agent
│   │   └── optimizer.py      # Rebalancing optimization agent
│   ├── analyzers/        # Analysis engines
│   │   ├── apy_analyzer.py   # APY trend analysis & prediction
│   │   ├── risk_analyzer.py  # Multi-factor risk assessment
│   │   └── gas_analyzer.py   # Gas cost optimization
│   ├── connectors/       # External integrations
│   │   ├── chain_connector.py # Multi-chain RPC connector
│   │   ├── defi_connector.py  # DeFi protocol connector
│   │   └── price_feed.py      # Price data aggregation
│   ├── core/             # Core data models & config
│   │   ├── models.py         # Dataclasses & enums
│   │   ├── config.py         # Configuration management
│   │   └── exceptions.py     # Custom exception hierarchy
│   └── utils/            # Utility functions
│       ├── math_utils.py     # Financial math (IL, APY, Sharpe)
│       └── validators.py     # Input validation
├── tests/                # Comprehensive test suite
├── README.md
├── setup.py
└── requirements.txt
```

## 🤖 Agents

| Agent | Purpose | Key Methods |
|-------|---------|-------------|
| **Scout** | Discovers farming opportunities across chains | `run()`, `process()`, `_scan_chain()` |
| **Analyzer** | Evaluates APY, risk, and gas efficiency | `run()`, `_analyze_single()`, `_calculate_composite_score()` |
| **Strategist** | Creates optimal allocation strategies | `run()`, `_select_opportunities()`, `_allocate_capital()` |
| **Executor** | Executes positions on-chain (with dry-run) | `run()`, `close_position()`, `harvest_rewards()` |
| **Monitor** | Tracks positions 24/7, generates alerts | `run()`, `_check_position()`, `_create_snapshot()` |
| **Optimizer** | Proposes rebalancing actions | `run()`, `_check_migration()`, `calculate_optimal_allocation()` |

## 📊 Risk Metrics

The system evaluates 6 dimensions of risk:

- **Impermanent Loss Risk** (25% weight) — Based on token pair volatility
- **Smart Contract Risk** (20% weight) — Protocol audit count, TVL, track record
- **Liquidity Risk** (15% weight) — TVL depth and withdrawal capacity
- **Protocol Risk** (20% weight) — Protocol maturity and governance
- **Oracle Risk** (10% weight) — Price feed reliability
- **Regulatory Risk** (10% weight) — Chain/jurisdiction risk

## ⚙️ Configuration

```python
from src.core.config import Config

config = Config()
config.set("farming.min_apy", 5.0)
config.set("risk.max_portfolio_risk_score", 0.6)
config.set("chains.enabled", ["ethereum", "arbitrum", "base"])
```

Environment variables with `YFO_` prefix override config:
```bash
export YFO_FARMING_MIN_APY=5
export YFO_RISK_MAX_PORTFOLIO_RISK_SCORE=0.6
```

## 🧪 Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=src

# Run specific test file
pytest tests/test_models.py -v
```

## 📦 Installation

```bash
pip install -e .
pip install -r requirements.txt
```

## 📄 License

MIT License
