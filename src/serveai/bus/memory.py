"""In-memory message bus — great for development and testing."""

from __future__ import annotations

import asyncio
import logging
from collections import defaultdict
from typing import Any

from serveai.bus.base import Message, MessageBus, MessageHandler

logger = logging.getLogger("serveai.bus")


class InMemoryBus(MessageBus):
    """In-memory message bus using asyncio queues.

    Suitable for development, testing, and single-process deployments.
    For production multi-process setups, use RedisBus.

    Usage:
        bus = InMemoryBus()

        # Subscribe to messages
        async def handler(msg: Message):
            print(f"Got: {msg.payload}")

        await bus.subscribe("research-done", handler)

        # Publish
        await bus.publish("research-done", Message.create(
            source="researcher", target="writer", payload={"data": "..."}
        ))
    """

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue[Message]] = {}
        self._topic_handlers: dict[str, list[MessageHandler]] = defaultdict(list)
        self._pending_replies: dict[str, asyncio.Future[Message]] = {}
        self._all_handlers: list[MessageHandler] = []

    async def send(self, message: Message) -> None:
        """Send a message to a specific target."""
        target = message.target
        if target not in self._queues:
            self._queues[target] = asyncio.Queue()
        await self._queues[target].put(message)
        logger.debug(f"Message sent: {message.source} -> {message.target}")

        # Check if this is a reply to a pending request
        if message.reply_to and message.reply_to in self._pending_replies:
            self._pending_replies[message.reply_to].set_result(message)

    async def request(self, message: Message, timeout: float = 30.0) -> Message:
        """Send a request and wait for a reply."""
        loop = asyncio.get_event_loop()
        future: asyncio.Future[Message] = loop.create_future()
        self._pending_replies[message.id] = future

        await self.send(message)

        try:
            reply = await asyncio.wait_for(future, timeout=timeout)
            return reply
        except asyncio.TimeoutError:
            raise TimeoutError(
                f"No reply from '{message.target}' within {timeout}s"
            )
        finally:
            self._pending_replies.pop(message.id, None)

    async def publish(self, topic: str, message: Message) -> None:
        """Publish a message to all subscribers of a topic."""
        message.topic = topic
        handlers = self._topic_handlers.get(topic, [])
        if not handlers:
            logger.debug(f"No subscribers for topic: {topic}")
            return

        tasks = [handler(message) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.debug(f"Published to '{topic}': {len(handlers)} handlers notified")

    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to a topic."""
        self._topic_handlers[topic].append(handler)
        logger.debug(f"Subscribed to topic: {topic}")

    async def unsubscribe(self, topic: str, handler: MessageHandler) -> None:
        """Unsubscribe from a topic."""
        if topic in self._topic_handlers:
            self._topic_handlers[topic] = [
                h for h in self._topic_handlers[topic] if h is not handler
            ]

    async def broadcast(self, message: Message) -> None:
        """Send a message to all registered handlers across all topics."""
        all_handlers: set[int] = set()
        tasks = []
        for handlers in self._topic_handlers.values():
            for handler in handlers:
                handler_id = id(handler)
                if handler_id not in all_handlers:
                    all_handlers.add(handler_id)
                    tasks.append(handler(message))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        logger.debug(f"Broadcast to {len(tasks)} unique handlers")

    async def get_queue(self, agent_name: str) -> asyncio.Queue[Message]:
        """Get or create a message queue for an agent."""
        if agent_name not in self._queues:
            self._queues[agent_name] = asyncio.Queue()
        return self._queues[agent_name]

    def topic_count(self) -> int:
        """Number of active topics."""
        return len(self._topic_handlers)

    def subscriber_count(self, topic: str) -> int:
        """Number of subscribers for a topic."""
        return len(self._topic_handlers.get(topic, []))
