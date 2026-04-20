"""Tests for the in-memory message bus."""

import pytest

from serveai.bus.memory import InMemoryBus
from serveai.bus.base import Message


@pytest.mark.asyncio
async def test_publish_subscribe():
    bus = InMemoryBus()
    received = []

    async def handler(msg: Message) -> None:
        received.append(msg)

    await bus.subscribe("test-topic", handler)
    await bus.publish("test-topic", Message.create(
        source="a", target="b", payload={"key": "value"}
    ))

    assert len(received) == 1
    assert received[0].payload["key"] == "value"


@pytest.mark.asyncio
async def test_multiple_subscribers():
    bus = InMemoryBus()
    results_a = []
    results_b = []

    async def handler_a(msg: Message) -> None:
        results_a.append(msg)

    async def handler_b(msg: Message) -> None:
        results_b.append(msg)

    await bus.subscribe("topic", handler_a)
    await bus.subscribe("topic", handler_b)

    await bus.publish("topic", Message.create(source="x", target="y", payload={}))

    assert len(results_a) == 1
    assert len(results_b) == 1


@pytest.mark.asyncio
async def test_unsubscribe():
    bus = InMemoryBus()
    received = []

    async def handler(msg: Message) -> None:
        received.append(msg)

    await bus.subscribe("topic", handler)
    await bus.unsubscribe("topic", handler)
    await bus.publish("topic", Message.create(source="a", target="b", payload={}))

    assert len(received) == 0


@pytest.mark.asyncio
async def test_no_subscribers():
    bus = InMemoryBus()
    # Should not raise
    await bus.publish("empty-topic", Message.create(source="a", target="b", payload={}))


@pytest.mark.asyncio
async def test_send_to_queue():
    bus = InMemoryBus()
    msg = Message.create(source="a", target="b", payload={"x": 1})
    await bus.send(msg)

    queue = await bus.get_queue("b")
    assert not queue.empty()
    received = await queue.get()
    assert received.payload["x"] == 1


@pytest.mark.asyncio
async def test_broadcast():
    bus = InMemoryBus()
    results = []

    async def h1(msg: Message) -> None:
        results.append("h1")

    async def h2(msg: Message) -> None:
        results.append("h2")

    await bus.subscribe("topic1", h1)
    await bus.subscribe("topic2", h2)

    await bus.broadcast(Message.create(source="x", target="all", payload={}))
    assert "h1" in results
    assert "h2" in results


def test_topic_count():
    bus = InMemoryBus()
    assert bus.topic_count() == 0


def test_message_create():
    msg = Message.create(source="agent_a", target="agent_b", payload={"data": 42})
    assert msg.source == "agent_a"
    assert msg.target == "agent_b"
    assert msg.payload["data"] == 42
    assert msg.id  # auto-generated
