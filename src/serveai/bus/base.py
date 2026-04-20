"""Base message bus interface."""

from __future__ import annotations

import uuid
import time
from abc import ABC, abstractmethod
from typing import Any, Callable, Awaitable

from pydantic import BaseModel, Field


class Message(BaseModel):
    """A message passed between agent services."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str = ""
    target: str = ""
    topic: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: float = Field(default_factory=time.time)
    reply_to: str | None = None

    @classmethod
    def create(
        cls,
        source: str,
        target: str,
        payload: dict[str, Any],
        topic: str = "",
    ) -> Message:
        return cls(source=source, target=target, payload=payload, topic=topic)


# Type alias for message handlers
MessageHandler = Callable[[Message], Awaitable[None]]


class MessageBus(ABC):
    """Abstract message bus for agent communication.

    Supports three patterns:
    - Request/Reply: Send a message and wait for a response
    - Pub/Sub: Publish to a topic, all subscribers receive it
    - Broadcast: Send to all registered agents
    """

    @abstractmethod
    async def send(self, message: Message) -> None:
        """Send a message to a specific target agent."""
        ...

    @abstractmethod
    async def request(self, message: Message, timeout: float = 30.0) -> Message:
        """Send a request and wait for a reply."""
        ...

    @abstractmethod
    async def publish(self, topic: str, message: Message) -> None:
        """Publish a message to a topic (all subscribers receive it)."""
        ...

    @abstractmethod
    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to a topic with a handler function."""
        ...

    @abstractmethod
    async def unsubscribe(self, topic: str, handler: MessageHandler) -> None:
        """Unsubscribe from a topic."""
        ...

    @abstractmethod
    async def broadcast(self, message: Message) -> None:
        """Send a message to all registered handlers."""
        ...
