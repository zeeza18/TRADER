"""Base agent class and common types."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

from src.core.logging import get_logger


@dataclass
class AgentResponse:
    """Standardized response from any agent."""

    agent_name: str
    success: bool
    score: int = 0  # 0-100 normalized score
    signal: str = "hold"  # buy, sell, hold, watch
    confidence: int = 50  # 0-100
    reasoning: str = ""
    data: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "success": self.success,
            "score": self.score,
            "signal": self.signal,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "data": self.data,
            "timestamp": self.timestamp.isoformat(),
            "error": self.error,
        }


class BaseAgent(ABC):
    """Base class for all AI agents."""

    name: str = "base_agent"
    description: str = "Base agent"
    weight: float = 1.0  # Weight in final score calculation

    def __init__(self):
        self.logger = get_logger(self.name)

    @abstractmethod
    async def analyze(self, context: dict[str, Any]) -> AgentResponse:
        """
        Analyze the given context and return a response.

        Args:
            context: Dictionary containing relevant data for analysis
                    (stock info, news, prices, etc.)

        Returns:
            AgentResponse with analysis results
        """
        pass

    def _create_response(
        self,
        success: bool,
        score: int = 0,
        signal: str = "hold",
        confidence: int = 50,
        reasoning: str = "",
        data: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> AgentResponse:
        """Helper to create standardized response."""
        return AgentResponse(
            agent_name=self.name,
            success=success,
            score=score,
            signal=signal,
            confidence=confidence,
            reasoning=reasoning,
            data=data or {},
            error=error,
        )

    def _error_response(self, error: str) -> AgentResponse:
        """Create an error response."""
        self.logger.error(f"Agent error: {error}")
        return self._create_response(success=False, error=error)
