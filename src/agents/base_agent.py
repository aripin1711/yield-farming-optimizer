"""Base agent class with common functionality."""

import logging
import time
from datetime import datetime
from typing import Any, Dict, Optional

from src.core.config import Config
from src.core.models import AgentStatus

logger = logging.getLogger(__name__)


class BaseAgent:
    """Base class for all yield farming agents."""

    NAME = "base"

    def __init__(self, config: Optional[Config] = None):
        self._config = config or Config()
        self._status = AgentStatus(agent_name=self.NAME)
        self._start_time = time.time()
        self._run_times: list = []

    def run(self, **kwargs) -> Any:
        """Execute the agent's main task."""
        raise NotImplementedError

    def process(self, data: Any = None, **kwargs) -> Any:
        """Process input data and return results."""
        raise NotImplementedError

    def status(self) -> Dict[str, Any]:
        """Get current agent status."""
        return {
            "agent": self.NAME,
            "is_running": self._status.is_running,
            "total_runs": self._status.total_runs,
            "success_rate": self._status.success_rate,
            "last_run": self._status.last_run,
        }

    def _update_status(self, **kwargs):
        """Update agent status."""
        for key, value in kwargs.items():
            if hasattr(self._status, key):
                setattr(self._status, key, value)
        self._status.last_run = datetime.utcnow().isoformat()
        if "is_running" in kwargs and not kwargs["is_running"]:
            self._status.total_runs += 1
            if not self._status.last_error:
                self._status.successful_runs += 1
            else:
                self._status.failed_runs += 1

    def get_uptime(self) -> float:
        """Get agent uptime in seconds."""
        return time.time() - self._start_time
