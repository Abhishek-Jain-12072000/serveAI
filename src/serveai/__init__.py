"""ServeAI — Turn AI agents into microservices."""

__version__ = "0.1.0"

from serveai.service import agent_service, AgentService
from serveai.contracts import InputSchema, OutputSchema, Contract
from serveai.pipeline.builder import Pipeline
from serveai.router.registry import ServiceRegistry
from serveai.bus.memory import InMemoryBus
from serveai.client import AgentClient

__all__ = [
    "agent_service",
    "AgentService",
    "InputSchema",
    "OutputSchema",
    "Contract",
    "Pipeline",
    "ServiceRegistry",
    "InMemoryBus",
    "AgentClient",
]
