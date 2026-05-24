"""Input validation utilities."""

import re
from typing import Any, Dict, List, Optional, Tuple

from src.core.exceptions import ValidationError


def validate_address(address: str, chain: str = "ethereum") -> bool:
    """Validate a blockchain address.

    Args:
        address: Blockchain address to validate
        chain: Chain name (ethereum, bsc, polygon, etc.)

    Returns:
        True if address is valid

    Raises:
        ValidationError: If address format is invalid
    """
    if not address or not isinstance(address, str):
        raise ValidationError("address", "Address must be a non-empty string")
    address = address.strip()
    evm_chains = {"ethereum", "bsc", "polygon", "arbitrum", "base", "optimism", "avalanche", "fantom"}
    if chain.lower() in evm_chains:
        if not re.match(r"^0x[0-9a-fA-F]{40}$", address):
            raise ValidationError("address", f"Invalid EVM address format: {address}")
        return True
    raise ValidationError("chain", f"Unsupported chain for address validation: {chain}")


def validate_amount(amount: float, min_val: float = 0.0, max_val: float = float("inf")) -> bool:
    """Validate a numeric amount.

    Args:
        amount: Amount to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value

    Returns:
        True if amount is valid

    Raises:
        ValidationError: If amount is out of range
    """
    if not isinstance(amount, (int, float)):
        raise ValidationError("amount", "Amount must be a number")
    if amount < min_val:
        raise ValidationError("amount", f"Amount {amount} is below minimum {min_val}")
    if amount > max_val:
        raise ValidationError("amount", f"Amount {amount} exceeds maximum {max_val}")
    return True


def validate_apy(apy: float) -> bool:
    """Validate an APY value.

    Args:
        apy: APY value as percentage (e.g., 10.5 for 10.5%)

    Returns:
        True if APY is valid

    Raises:
        ValidationError: If APY is invalid
    """
    if not isinstance(apy, (int, float)):
        raise ValidationError("apy", "APY must be a number")
    if apy < -100:
        raise ValidationError("apy", f"APY cannot be below -100%: {apy}")
    if apy > 100000:
        raise ValidationError("apy", f"APY seems unrealistically high: {apy}%")
    return True


def validate_chain(chain: str, supported_chains: Optional[List[str]] = None) -> bool:
    """Validate a chain name.

    Args:
        chain: Chain name
        supported_chains: List of supported chain names

    Returns:
        True if chain is valid

    Raises:
        ValidationError: If chain is unsupported
    """
    default_chains = ["ethereum", "bsc", "polygon", "arbitrum", "base", "optimism", "avalanche", "fantom"]
    valid = supported_chains or default_chains
    if not chain or not isinstance(chain, str):
        raise ValidationError("chain", "Chain must be a non-empty string")
    if chain.lower() not in valid:
        raise ValidationError("chain", f"Unsupported chain: {chain}. Valid: {', '.join(valid)}")
    return True


def validate_protocol(protocol: str, supported: Optional[List[str]] = None) -> bool:
    """Validate a DeFi protocol name.

    Args:
        protocol: Protocol name
        supported: List of supported protocols

    Returns:
        True if protocol is valid

    Raises:
        ValidationError: If protocol is unsupported
    """
    default_protocols = [
        "uniswap", "aave", "compound", "curve", "convex",
        "lido", "makerdao", "balancer", "sushiswap", "pancakeswap",
    ]
    valid = supported or default_protocols
    if not protocol or not isinstance(protocol, str):
        raise ValidationError("protocol", "Protocol must be a non-empty string")
    if protocol.lower() not in valid:
        raise ValidationError("protocol", f"Unsupported protocol: {protocol}")
    return True


def validate_token_pair(token_pair: List[str]) -> bool:
    """Validate a token pair for LP farming.

    Args:
        token_pair: List of two token symbols

    Returns:
        True if token pair is valid

    Raises:
        ValidationError: If token pair is invalid
    """
    if not isinstance(token_pair, (list, tuple)):
        raise ValidationError("token_pair", "Token pair must be a list or tuple")
    if len(token_pair) < 2:
        raise ValidationError("token_pair", "Token pair must have at least 2 tokens")
    for token in token_pair:
        if not token or not isinstance(token, str):
            raise ValidationError("token_pair", f"Invalid token in pair: {token}")
    return True


def validate_percentage(value: float, name: str = "percentage") -> bool:
    """Validate a percentage value (0-100).

    Args:
        value: Percentage value
        name: Name of the field for error messages

    Returns:
        True if percentage is valid

    Raises:
        ValidationError: If percentage is out of range
    """
    if not isinstance(value, (int, float)):
        raise ValidationError(name, f"{name} must be a number")
    if value < 0 or value > 100:
        raise ValidationError(name, f"{name} must be between 0 and 100, got {value}")
    return True


def validate_risk_score(score: float) -> bool:
    """Validate a risk score (0.0-1.0).

    Args:
        score: Risk score value

    Returns:
        True if risk score is valid

    Raises:
        ValidationError: If risk score is invalid
    """
    if not isinstance(score, (int, float)):
        raise ValidationError("risk_score", "Risk score must be a number")
    if score < 0.0 or score > 1.0:
        raise ValidationError("risk_score", f"Risk score must be between 0 and 1, got {score}")
    return True


def validate_strategy_config(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Validate a strategy configuration.

    Args:
        config: Strategy configuration dictionary

    Returns:
        Tuple of (is_valid, list_of_warnings)
    """
    warnings = []
    required_fields = ["name", "target_apy", "max_risk_score"]
    for field in required_fields:
        if field not in config:
            warnings.append(f"Missing required field: {field}")
    if "target_apy" in config:
        try:
            validate_apy(config["target_apy"])
        except ValidationError as e:
            warnings.append(str(e))
    if "max_risk_score" in config:
        try:
            validate_risk_score(config["max_risk_score"])
        except ValidationError as e:
            warnings.append(str(e))
    if "token_pair" in config:
        try:
            validate_token_pair(config["token_pair"])
        except ValidationError as e:
            warnings.append(str(e))
    return len(warnings) == 0, warnings


def sanitize_string(value: str, max_length: int = 256) -> str:
    """Sanitize a string input.

    Args:
        value: String to sanitize
        max_length: Maximum allowed length

    Returns:
        Sanitized string
    """
    if not isinstance(value, str):
        return ""
    sanitized = re.sub(r"[^\w\s\-.]", "", value)
    return sanitized[:max_length].strip()
