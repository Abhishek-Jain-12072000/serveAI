"""Tests for service registry."""

import pytest
import time

from serveai.router.registry import ServiceRegistry


def test_register_service():
    registry = ServiceRegistry()
    info = registry.register("agent_a", "http://localhost:8001", port=8001)
    assert info.name == "agent_a"
    assert info.url == "http://localhost:8001"
    assert len(registry) == 1


def test_register_with_tags():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001", tags=["research", "ai"])
    results = registry.find_by_tag("research")
    assert len(results) == 1
    assert results[0].name == "svc"


def test_get_service():
    registry = ServiceRegistry()
    registry.register("my_agent", "http://localhost:8001")
    svc = registry.get("my_agent")
    assert svc is not None
    assert svc.name == "my_agent"


def test_get_nonexistent():
    registry = ServiceRegistry()
    assert registry.get("unknown") is None


def test_deregister():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001")
    registry.deregister("svc")
    assert "svc" not in registry


def test_deregister_by_url():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001", port=8001)
    registry.register("svc", "http://localhost:8002", port=8002)
    assert len(registry) == 2
    registry.deregister("svc", url="http://localhost:8001")
    assert len(registry) == 1


def test_duplicate_url_updates_heartbeat():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001")
    info1 = registry.get("svc")
    time.sleep(0.01)
    registry.register("svc", "http://localhost:8001")
    info2 = registry.get("svc")
    assert info2.last_heartbeat >= info1.last_heartbeat
    assert len(registry) == 1


def test_contains():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001")
    assert "svc" in registry
    assert "unknown" not in registry


def test_list_services():
    registry = ServiceRegistry()
    registry.register("a", "http://localhost:8001")
    registry.register("b", "http://localhost:8002")
    services = registry.list_services()
    assert "a" in services
    assert "b" in services


@pytest.mark.asyncio
async def test_heartbeat():
    registry = ServiceRegistry()
    registry.register("svc", "http://localhost:8001")
    result = await registry.heartbeat("svc", "http://localhost:8001")
    assert result is True


@pytest.mark.asyncio
async def test_heartbeat_unknown():
    registry = ServiceRegistry()
    result = await registry.heartbeat("unknown", "http://localhost:9999")
    assert result is False
