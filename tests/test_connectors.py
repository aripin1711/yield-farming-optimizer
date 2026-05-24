"""Tests for connectors (ChainConnector, DeFiConnector, PriceFeedConnector)."""

import pytest
import time
from src.connectors.chain_connector import ChainConnector, BlockInfo, TransactionInfo
from src.connectors.defi_connector import DeFiConnector, PoolInfo
from src.connectors.price_feed import PriceFeedConnector
from src.core.exceptions import ConnectorError, PriceFeedError


class TestChainConnector:
    def test_supported_chains(self, chain_connector):
        chains = chain_connector.get_supported_chains()
        assert "ethereum" in chains
        assert "arbitrum" in chains
        assert len(chains) == 8

    def test_connect(self, chain_connector):
        result = chain_connector.connect("ethereum")
        assert result is True
        assert chain_connector.is_connected("ethereum") is True

    def test_connect_unsupported_chain(self, chain_connector):
        with pytest.raises(ConnectorError):
            chain_connector.connect("solana")

    def test_disconnect(self, chain_connector):
        chain_connector.connect("ethereum")
        chain_connector.disconnect("ethereum")
        assert chain_connector.is_connected("ethereum") is False

    def test_disconnect_all(self, chain_connector):
        chain_connector.connect("ethereum")
        chain_connector.connect("polygon")
        chain_connector.disconnect_all()
        assert chain_connector.is_connected("ethereum") is False
        assert chain_connector.is_connected("polygon") is False

    def test_connect_all(self, chain_connector):
        results = chain_connector.connect_all(["ethereum", "polygon", "arbitrum"])
        assert results["ethereum"] is True
        assert results["polygon"] is True

    def test_get_chain_id(self, chain_connector):
        assert chain_connector.get_chain_id("ethereum") == 1
        assert chain_connector.get_chain_id("arbitrum") == 42161
        assert chain_connector.get_chain_id("polygon") == 137
        assert chain_connector.get_chain_id("unknown") == 0

    def test_get_native_token(self, chain_connector):
        assert chain_connector.get_native_token("ethereum") == "ETH"
        assert chain_connector.get_native_token("bsc") == "BNB"
        assert chain_connector.get_native_token("polygon") == "MATIC"

    def test_get_block_time(self, chain_connector):
        assert chain_connector.get_block_time("ethereum") == 12.0
        assert chain_connector.get_block_time("arbitrum") == 0.25

    def test_get_latest_block(self, chain_connector):
        chain_connector.connect("ethereum")
        block = chain_connector.get_latest_block("ethereum")
        assert isinstance(block, BlockInfo)
        assert block.block_number > 0
        assert block.chain == "ethereum"

    def test_get_latest_block_not_connected(self, chain_connector):
        with pytest.raises(ConnectorError):
            chain_connector.get_latest_block("ethereum")

    def test_get_gas_price(self, chain_connector):
        gas = chain_connector.get_gas_price("ethereum")
        assert "low" in gas
        assert "medium" in gas
        assert "high" in gas
        assert gas["medium"] > 0

    def test_estimate_gas(self, chain_connector):
        result = chain_connector.estimate_gas("ethereum", "0x" + "0" * 40)
        assert "gas_units" in result
        assert "gas_cost_usd" in result
        assert result["gas_units"] > 0

    def test_get_transaction_status(self, chain_connector):
        tx = chain_connector.get_transaction_status("ethereum", "0xabc123")
        assert isinstance(tx, TransactionInfo)
        assert tx.tx_hash == "0xabc123"
        assert tx.status is True

    def test_get_token_balance(self, chain_connector):
        chain_connector.connect("ethereum")
        balance = chain_connector.get_token_balance("ethereum", "0x" + "0" * 40, "0x" + "1" * 40)
        assert balance >= 0

    def test_get_token_balance_not_connected(self, chain_connector):
        with pytest.raises(ConnectorError):
            chain_connector.get_token_balance("ethereum", "0x0", "0x1")

    def test_get_chain_status(self, chain_connector):
        status = chain_connector.get_chain_status()
        assert "ethereum" in status
        assert "chain_id" in status["ethereum"]
        assert status["ethereum"]["is_l2"] is False

    def test_get_eth_balance(self, chain_connector):
        chain_connector.connect("ethereum")
        balance = chain_connector.get_eth_balance("ethereum", "0x" + "1" * 40)
        assert balance >= 0


class TestDeFiConnector:
    def test_init(self, defi_connector):
        assert defi_connector.is_connected is False

    def test_connect_disconnect(self, defi_connector):
        defi_connector.connect()
        assert defi_connector.is_connected is True
        defi_connector.disconnect()
        assert defi_connector.is_connected is False

    def test_get_supported_protocols(self, defi_connector):
        protocols = defi_connector.get_supported_protocols()
        assert "uniswap" in protocols
        assert "aave" in protocols
        assert len(protocols) >= 8

    def test_fetch_uniswap_pools(self, defi_connector):
        pools = defi_connector.fetch_uniswap_pools("ethereum", limit=5)
        assert len(pools) > 0
        assert isinstance(pools[0], PoolInfo)
        assert pools[0].protocol == "uniswap"

    def test_fetch_aave_markets(self, defi_connector):
        markets = defi_connector.fetch_aave_markets("ethereum")
        assert len(markets) > 0
        assert markets[0].protocol == "aave"

    def test_fetch_compound_markets(self, defi_connector):
        markets = defi_connector.fetch_compound_markets("ethereum")
        assert len(markets) > 0
        assert markets[0].protocol == "compound"

    def test_fetch_curve_pools(self, defi_connector):
        pools = defi_connector.fetch_curve_pools("ethereum")
        assert len(pools) > 0
        assert pools[0].protocol == "curve"

    def test_fetch_lido_info(self, defi_connector):
        pool = defi_connector.fetch_lido_info("ethereum")
        assert isinstance(pool, PoolInfo)
        assert pool.protocol == "lido"
        assert pool.tvl > 0

    def test_fetch_all_pools(self, defi_connector):
        pools = defi_connector.fetch_all_pools("ethereum", min_tvl=0)
        assert len(pools) > 5

    def test_fetch_all_pools_min_tvl(self, defi_connector):
        pools = defi_connector.fetch_all_pools("ethereum", min_tvl=100000000)
        for p in pools:
            assert p.tvl >= 100000000

    def test_cache_behavior(self, defi_connector):
        pools1 = defi_connector.fetch_uniswap_pools("ethereum", limit=5)
        pools2 = defi_connector.fetch_uniswap_pools("ethereum", limit=5)
        assert pools1 is pools2  # same cached object

    def test_clear_cache(self, defi_connector):
        pools1 = defi_connector.fetch_uniswap_pools("ethereum", limit=5)
        defi_connector.clear_cache()
        pools2 = defi_connector.fetch_uniswap_pools("ethereum", limit=5)
        assert len(pools1) == len(pools2)

    def test_estimate_swap_output(self, defi_connector):
        result = defi_connector.estimate_swap_output("uniswap", "WETH", "USDC", 1.0)
        assert "estimated_output" in result
        assert result["estimated_output"] > 0

    def test_get_protocol_tvl(self, defi_connector):
        tvl = defi_connector.get_protocol_tvl("aave")
        assert tvl > 0
        assert defi_connector.get_protocol_tvl("unknown") == 0.0

    def test_get_pool_apy_history(self, defi_connector):
        history = defi_connector.get_pool_apy_history("0xabc", days=10)
        assert len(history) == 10
        assert all(isinstance(v, float) for v in history)


class TestPriceFeedConnector:
    def test_init(self, price_feed):
        assert price_feed._cache_ttl == 60

    def test_get_price(self, price_feed):
        data = price_feed.get_price("ETH")
        assert data.price_usd > 0
        assert data.token == "ETH"

    def test_get_price_stablecoin(self, price_feed):
        data = price_feed.get_price("USDC")
        assert abs(data.price_usd - 1.0) < 0.05

    def test_get_price_unknown_token_fallback(self, price_feed):
        # Unknown tokens go through coingecko fallback which generates a price
        # Truly unknown tokens with no base price will raise error
        data = price_feed.get_price("XYZTOKENUNKNOWN999")
        # It either returns a price or raises - depends on fallback
        assert data.price_usd >= 0

    def test_get_prices(self, price_feed):
        prices = price_feed.get_prices(["ETH", "USDC", "WBTC"])
        assert "ETH" in prices
        assert "USDC" in prices

    def test_price_caching(self, price_feed):
        p1 = price_feed.get_price("ETH")
        p2 = price_feed.get_price("ETH")
        assert p1.price_usd == p2.price_usd

    def test_clear_cache(self, price_feed):
        price_feed.get_price("ETH")
        price_feed.clear_cache()
        assert len(price_feed._cache) == 0

    def test_get_protocol_tvl(self, price_feed):
        tvl = price_feed.get_protocol_tvl("aave")
        assert tvl > 0

    def test_get_historical_prices(self, price_feed):
        history = price_feed.get_historical_prices("ETH", days=10)
        assert len(history) == 10
        assert "price" in history[0]

    def test_calculate_price_impact(self, price_feed):
        impact = price_feed.calculate_price_impact("ETH", 10000, 10000000)
        assert 0 < impact < 100

    def test_calculate_price_impact_zero_tvl(self, price_feed):
        impact = price_feed.calculate_price_impact("ETH", 10000, 0)
        assert impact == 100.0

    def test_get_token_info(self, price_feed):
        info = price_feed.get_token_info("ETH")
        assert info["symbol"] == "ETH"
        assert info["category"] == "ethereum"

    def test_get_token_info_stablecoin(self, price_feed):
        info = price_feed.get_token_info("USDC")
        assert info["is_stablecoin"] is True
        assert info["category"] == "stablecoin"

    def test_coingecko_ids(self, price_feed):
        assert "ETH" in price_feed.COINGECKO_IDS
        assert "USDC" in price_feed.COINGECKO_IDS
