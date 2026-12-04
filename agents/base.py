"""Base classes and data structures for the Multi-Agent System."""

from __future__ import annotations
import uuid
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from abc import ABC, abstractmethod


@dataclass
class AgentMessage:
    """Represents a message passed between agents or over message queues."""
    sender: str
    recipient: str
    content: str
    topic: str = "general"
    message_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0


@dataclass
class SpecialistResult:
    """Standardized output from a specialist agent's analysis."""
    agent_name: str
    role: str
    analysis: str
    confidence: float
    execution_time_ms: float
    success: bool = True
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseAgent(ABC):
    """Abstract base class for all autonomous agents in the system."""

    def __init__(self, name: str, role: str, system_prompt: str):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.memory: List[AgentMessage] = []

    @abstractmethod
    async def process(self, task: str, correlation_id: str = "") -> SpecialistResult:
        """Asynchronously process an assigned task and return a SpecialistResult."""
        pass

    def record_memory(self, message: AgentMessage) -> None:
        """Store interaction history in agent local memory."""
        self.memory.append(message)
