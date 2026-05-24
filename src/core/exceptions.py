"""Custom exceptions for YieldFarmingOptimizer."""


class YieldOptimizerError(Exception):
    """Base exception for all YieldFarmingOptimizer errors."""

    def __init__(self, message: str, code: str = "UNKNOWN_ERROR", details: dict = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict:
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details,
        }


class AgentError(YieldOptimizerError):
    """Raised when an agent encounters an error during processing."""

    def __init__(self, agent_name: str, message: str, details: dict = None):
        self.agent_name = agent_name
        super().__init__(
            message=f"Agent '{agent_name}' error: {message}",
            code="AGENT_ERROR",
            details=details or {"agent": agent_name},
        )


class ConnectorError(YieldOptimizerError):
    """Raised when a DeFi or chain connector fails."""

    def __init__(self, connector_name: str, message: str, details: dict = None):
        self.connector_name = connector_name
        super().__init__(
            message=f"Connector '{connector_name}' error: {message}",
            code="CONNECTOR_ERROR",
            details=details or {"connector": connector_name},
        )


class StrategyError(YieldOptimizerError):
    """Raised when strategy creation or validation fails."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=f"Strategy error: {message}",
            code="STRATEGY_ERROR",
            details=details or {},
        )


class ExecutionError(YieldOptimizerError):
    """Raised when position execution fails."""

    def __init__(self, position_id: str, message: str, details: dict = None):
        self.position_id = position_id
        super().__init__(
            message=f"Execution error for position '{position_id}': {message}",
            code="EXECUTION_ERROR",
            details=details or {"position_id": position_id},
        )


class MonitoringError(YieldOptimizerError):
    """Raised when position monitoring encounters issues."""

    def __init__(self, position_id: str, message: str, details: dict = None):
        self.position_id = position_id
        super().__init__(
            message=f"Monitoring error for position '{position_id}': {message}",
            code="MONITORING_ERROR",
            details=details or {"position_id": position_id},
        )


class ValidationError(YieldOptimizerError):
    """Raised when input validation fails."""

    def __init__(self, field: str, message: str, details: dict = None):
        self.field = field
        super().__init__(
            message=f"Validation error for '{field}': {message}",
            code="VALIDATION_ERROR",
            details=details or {"field": field},
        )


class DatabaseError(YieldOptimizerError):
    """Raised when database operations fail."""

    def __init__(self, operation: str, message: str, details: dict = None):
        self.operation = operation
        super().__init__(
            message=f"Database error during '{operation}': {message}",
            code="DATABASE_ERROR",
            details=details or {"operation": operation},
        )


class PriceFeedError(YieldOptimizerError):
    """Raised when price feed retrieval fails."""

    def __init__(self, source: str, message: str, details: dict = None):
        self.source = source
        super().__init__(
            message=f"Price feed error from '{source}': {message}",
            code="PRICE_FEED_ERROR",
            details=details or {"source": source},
        )


class GasEstimationError(YieldOptimizerError):
    """Raised when gas estimation fails."""

    def __init__(self, chain: str, message: str, details: dict = None):
        self.chain = chain
        super().__init__(
            message=f"Gas estimation error on '{chain}': {message}",
            code="GAS_ESTIMATION_ERROR",
            details=details or {"chain": chain},
        )


class RebalanceError(YieldOptimizerError):
    """Raised when portfolio rebalancing fails."""

    def __init__(self, message: str, details: dict = None):
        super().__init__(
            message=f"Rebalance error: {message}",
            code="REBALANCE_ERROR",
            details=details or {},
        )


class RiskThresholdExceeded(YieldOptimizerError):
    """Raised when risk metrics exceed configured thresholds."""

    def __init__(self, metric: str, value: float, threshold: float):
        self.metric = metric
        self.value = value
        self.threshold = threshold
        super().__init__(
            message=f"Risk threshold exceeded: {metric}={value} > {threshold}",
            code="RISK_THRESHOLD_EXCEEDED",
            details={"metric": metric, "value": value, "threshold": threshold},
        )
