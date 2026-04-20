"""Redis-backed message bus — for production multi-process deployments."""

from __future__ import annotations

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any

from serveai.bus.base import Message, MessageBus, MessageHandler

logger = logging.getLogger("serveai.bus")


class RedisBus(MessageBus):
    """Redis-backed message bus for distributed agent communication.

    Requires: pip install serveai[redis]

    Usage:
        bus = RedisBus(redis_url="redis://localhost:6379")
        await bus.connect()

        await bus.subscribe("research-done", handler)
        await bus.publish("research-done", message)
    """

    def __init__(self, redis_url: str = "redis://localhost:6379") -> None:
        try:
            import redis.asyncio as aioredis
        except ImportError:
            raise ImportError(
                "redis is required for RedisBus. "
                "Install with: pip install serveai[redis]"
            )
        self._redis_url = redis_url
        self._redis = aioredis.from_url(redis_url, decode_responses=True)
        self._pubsub = self._redis.pubsub()
        self._topic_handlers: dict[str, list[MessageHandler]] = defaultdict(list)
        self._listener_task: asyncio.Task[None] | None = None

    async def connect(self) -> None:
        """Connect to Redis and start the listener."""
        await self._redis.ping()
        logger.info(f"Connected to Redis at {self._redis_url}")

    async def close(self) -> None:
        """Close the Redis connection."""
        if self._listener_task:
            self._listener_task.cancel()
        await self._pubsub.close()
        await self._redis.close()

    async def send(self, message: Message) -> None:
        """Send a message to a target agent's queue."""
        queue_key = f"serveai:queue:{message.target}"
        await self._redis.rpush(queue_key, message.model_dump_json())
        logger.debug(f"Message queued: {message.source} -> {message.target}")

    async def request(self, message: Message, timeout: float = 30.0) -> Message:
        """Send a request and wait for a reply on a temporary channel."""
        reply_channel = f"serveai:reply:{message.id}"
        await self.send(message)

        # Wait for reply on the dedicated channel
        result = await self._redis.blpop(reply_channel, timeout=int(timeout))
        if result is None:
            raise TimeoutError(f"No reply from '{message.target}' within {timeout}s")

        _, data = result
        return Message(**json.loads(data))

    async def publish(self, topic: str, message: Message) -> None:
        """Publish a message to a Redis pub/sub channel."""
        message.topic = topic
        channel = f"serveai:topic:{topic}"
        await self._redis.publish(channel, message.model_dump_json())
        logger.debug(f"Published to topic: {topic}")

    async def subscribe(self, topic: str, handler: MessageHandler) -> None:
        """Subscribe to a topic."""
        self._topic_handlers[topic].append(handler)
        channel = f"serveai:topic:{topic}"
        await self._pubsub.subscribe(channel)

        # Start listener if not running
        if self._listener_task is None or self._listener_task.done():
            self._listener_task = asyncio.create_task(self._listen())

    async def unsubscribe(self, topic: str, handler: MessageHandler) -> None:
        """Unsubscribe from a topic."""
        if topic in self._topic_handlers:
            self._topic_handlers[topic] = [
                h for h in self._topic_handlers[topic] if h is not handler
            ]
            if not self._topic_handlers[topic]:
                channel = f"serveai:topic:{topic}"
                await self._pubsub.unsubscribe(channel)

    async def broadcast(self, message: Message) -> None:
        """Broadcast to all topics."""
        for topic in self._topic_handlers:
            await self.publish(topic, message)

    async def _listen(self) -> None:
        """Background listener for pub/sub messages."""
        try:
            async for raw_message in self._pubsub.listen():
                if raw_message["type"] != "message":
                    continue
                channel = raw_message["channel"]
                # Extract topic from channel name
                topic = channel.replace("serveai:topic:", "")
                data = json.loads(raw_message["data"])
                message = Message(**data)

                handlers = self._topic_handlers.get(topic, [])
                tasks = [h(message) for h in handlers]
                await asyncio.gather(*tasks, return_exceptions=True)
        except asyncio.CancelledError:
            pass
