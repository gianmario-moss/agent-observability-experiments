"""Base metric calculator protocol."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from ..models.session import Session


class MetricCalculator(ABC):
    """Base class for metric calculators."""

    @abstractmethod
    def calculate(self, sessions: List[Session]) -> Dict[str, Any]:
        """Calculate metrics from sessions.

        Args:
            sessions: List of sessions to analyze

        Returns:
            Dictionary with metric results (JSON-serializable)
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """Get metric calculator name.

        Returns:
            Name of this metric calculator
        """
        pass
