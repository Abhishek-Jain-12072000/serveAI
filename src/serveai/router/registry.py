"""Service registry — agents register themselves and discover each other."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from pydantic import BaseModel, Field

logger = logging.getLogger("serveai.router")


class ServiceInfo(BaseModel):
    """Metadata about a registered agent service."""

    name: str
    url: str
    port: int
    tags: list[str] = Field(default_factory=list)
    description: str = ""
    healthy: bool = True
    registered_at: float = Field(default_factory=time.time)
    last_heartbeat: float = Field(default_factory=time.time)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ServiceRegistry:
    """In-memory service registry for agent discovery.

    Agents register themselves on startup. Other agents or pipelines
    can discover services by name or tags.

    Usage:
        registry = ServiceRegistry()

        # Register a service
        registry.register("researcher", "http://localhost:8001", port=8001, tags=["research"])

        # Discover services
        service = registry.get("researcher")
        research_services = registry.find_by_tag("research")
    """

    def __init__(self, heartbeat_timeout: float = 60.0) -> None:
        self._services: dict[str, list[ServiceInfo]] = {}
        self._heartbeat_timeout = heartbeat_timeout

    def register(
        self,
        name: str,
        url: str,
        port: int = 8000,
        tags: list[str] | None = None,
        description: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> ServiceInfo:
        """Register an agent service."""
        info = ServiceInfo(
            name=name,
            url=url.rstrip("/"),
            port=port,
            tags=tags or [],
            description=description,
            metadata=metadata or {},
        )

        if name not in self._services:
            self._services[name] = []

        # Check for duplicate URL
        for existing in self._services[name]:
            if existing.url == info.url:
                existing.last_heartbeat = time.time()
                existing.healthy = True
                logger.info(f"Updated heartbeat for {name} at {url}")
                return existing

        self._services[name].append(info)
        logger.info(f"Registered service: {name} at {url}")
        return info

    def deregister(self, name: str, url: str | None = None) -> None:
        """Remove a service from the registry."""
        if name not in self._services:
            return
        if url:
            self._services[name] = [s for s in self._services[name] if s.url != url]
        else:
            del self._services[name]
        logger.info(f"Deregistered service: {name}" + (f" at {url}" if url else ""))

    def get(self, name: str) -> ServiceInfo | None:
        """Get a healthy service instance by name (round-robin if multiple replicas)."""
        instances = self._services.get(name, [])
        healthy = [s for s in instances if s.healthy]
        if not healthy:
            return None
        # Simple round-robin: pick the one with the oldest heartbeat
        return min(healthy, key=lambda s: s.last_heartbeat)

    def get_all(self, name: str) -> list[ServiceInfo]:
        """Get all instances of a service (including unhealthy)."""
        return self._services.get(name, [])

    def find_by_tag(self, tag: str) -> list[ServiceInfo]:
        """Find all services with a specific tag."""
        results = []
        for instances in self._services.values():
            for service in instances:
                if tag in service.tags and service.healthy:
                    results.append(service)
        return results

    def list_services(self) -> dict[str, list[ServiceInfo]]:
        """List all registered services."""
        return dict(self._services)

    def health_check(self) -> None:
        """Mark services as unhealthy if their heartbeat has expired."""
        now = time.time()
        for instances in self._services.values():
            for service in instances:
                if now - service.last_heartbeat > self._heartbeat_timeout:
                    if service.healthy:
                        logger.warning(f"Service {service.name} at {service.url} marked unhealthy")
                        service.healthy = False

    async def heartbeat(self, name: str, url: str) -> bool:
        """Update the heartbeat for a service."""
        instances = self._services.get(name, [])
        for service in instances:
            if service.url == url:
                service.last_heartbeat = time.time()
                service.healthy = True
                return True
        return False

    def __len__(self) -> int:
        return sum(len(v) for v in self._services.values())

    def __contains__(self, name: str) -> bool:
        return name in self._services and len(self._services[name]) > 0
