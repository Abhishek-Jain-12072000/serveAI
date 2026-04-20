"""HTTP client for calling agent services."""

from __future__ import annotations

import uuid
from typing import Any

from serveai.contracts import ServiceRequest, ServiceResponse


class AgentClient:
    """Client for calling remote agent services over HTTP.

    Usage:
        client = AgentClient("http://localhost:8001")
        result = await client.run(topic="AI trends")
        print(result.output)
    """

    def __init__(self, base_url: str, timeout: float = 300.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    async def run(self, **kwargs: Any) -> ServiceResponse:
        """Call the agent's /run endpoint."""
        try:
            import httpx
        except ImportError:
            raise ImportError("httpx is required. Install with: pip install serveai")

        request = ServiceRequest(
            input=kwargs,
            request_id=str(uuid.uuid4()),
        )

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/run",
                json=request.model_dump(),
            )
            response.raise_for_status()
            return ServiceResponse(**response.json())

    async def health(self) -> dict[str, Any]:
        """Check service health."""
        import httpx

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()

    async def info(self) -> dict[str, Any]:
        """Get service info and stats."""
        import httpx

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{self.base_url}/info")
            response.raise_for_status()
            return response.json()

    async def contract(self) -> dict[str, Any]:
        """Get the service's contract."""
        import httpx

        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{self.base_url}/contract")
            response.raise_for_status()
            return response.json()
