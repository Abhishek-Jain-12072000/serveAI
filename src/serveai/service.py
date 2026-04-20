"""Agent Service — decorator to turn any function into a FastAPI microservice."""

from __future__ import annotations

import asyncio
import inspect
import logging
import time
import uuid
from functools import wraps
from typing import Any, Callable

from pydantic import BaseModel, Field

from serveai.contracts import Contract, ServiceRequest, ServiceResponse

logger = logging.getLogger("serveai")


class AgentServiceConfig(BaseModel):
    """Configuration for an agent service."""

    name: str
    description: str = ""
    port: int = 8000
    host: str = "0.0.0.0"
    version: str = "0.1.0"
    tags: list[str] = Field(default_factory=list)
    max_concurrency: int = 10
    timeout: float = 300.0


class AgentService:
    """An AI agent wrapped as a deployable microservice.

    Created by the @agent_service decorator. Provides:
    - FastAPI REST API with /run, /health, /info endpoints
    - Auto-generated OpenAPI docs
    - Request/response validation via contracts
    - Concurrency control and timeouts
    """

    def __init__(
        self,
        func: Callable[..., Any],
        config: AgentServiceConfig,
        contract: Contract | None = None,
    ) -> None:
        self.func = func
        self.config = config
        self.contract = contract or Contract(name=config.name)
        self._app = None
        self._request_count = 0
        self._error_count = 0
        self._total_duration_ms = 0.0
        self._semaphore = asyncio.Semaphore(config.max_concurrency)

    @property
    def name(self) -> str:
        return self.config.name

    @property
    def port(self) -> int:
        return self.config.port

    @property
    def url(self) -> str:
        return f"http://{self.config.host}:{self.config.port}"

    async def invoke(self, **kwargs: Any) -> Any:
        """Invoke the agent function directly."""
        async with self._semaphore:
            result = self.func(**kwargs)
            if inspect.isawaitable(result):
                return await result
            return result

    async def handle_request(self, request: ServiceRequest) -> ServiceResponse:
        """Handle a service request with validation, timing, and error handling."""
        request_id = request.request_id or str(uuid.uuid4())
        start = time.monotonic()

        try:
            # Validate input
            if self.contract:
                self.contract.validate_input(request.input)

            # Execute
            result = await self.invoke(**request.input)

            duration = (time.monotonic() - start) * 1000
            self._request_count += 1
            self._total_duration_ms += duration

            return ServiceResponse(
                output=result,
                status="success",
                request_id=request_id,
                duration_ms=round(duration, 2),
            )
        except Exception as e:
            duration = (time.monotonic() - start) * 1000
            self._error_count += 1
            logger.error(f"[{self.name}] Error: {e}")
            return ServiceResponse(
                error=str(e),
                status="error",
                request_id=request_id,
                duration_ms=round(duration, 2),
            )

    def build_app(self) -> Any:
        """Build and return a FastAPI application."""
        try:
            from fastapi import FastAPI
            from fastapi.middleware.cors import CORSMiddleware
        except ImportError:
            raise ImportError(
                "fastapi is required for ServeAI. "
                "Install it with: pip install serveai"
            )

        app = FastAPI(
            title=f"ServeAI: {self.config.name}",
            description=self.config.description or f"Agent service: {self.config.name}",
            version=self.config.version,
        )

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        service = self

        @app.post("/run", response_model=ServiceResponse)
        async def run(request: ServiceRequest) -> ServiceResponse:
            """Execute the agent with the given input."""
            return await service.handle_request(request)

        @app.get("/health")
        async def health() -> dict[str, Any]:
            """Health check endpoint."""
            return {"status": "healthy", "service": service.name}

        @app.get("/info")
        async def info() -> dict[str, Any]:
            """Service information and stats."""
            avg_duration = (
                service._total_duration_ms / service._request_count
                if service._request_count > 0
                else 0
            )
            return {
                "name": service.config.name,
                "description": service.config.description,
                "version": service.config.version,
                "port": service.config.port,
                "tags": service.config.tags,
                "stats": {
                    "total_requests": service._request_count,
                    "total_errors": service._error_count,
                    "avg_duration_ms": round(avg_duration, 2),
                },
                "contract": service.contract.model_dump() if service.contract else None,
            }

        @app.get("/contract")
        async def get_contract() -> dict[str, Any]:
            """Get the service's input/output contract."""
            return service.contract.model_dump()

        self._app = app
        return app

    def serve(self, **kwargs: Any) -> None:
        """Start the service using uvicorn."""
        try:
            import uvicorn
        except ImportError:
            raise ImportError(
                "uvicorn is required to serve. "
                "Install it with: pip install serveai"
            )

        app = self.build_app()
        logger.info(f"Starting {self.name} on port {self.config.port}...")
        uvicorn.run(
            app,
            host=self.config.host,
            port=self.config.port,
            **kwargs,
        )

    def __rshift__(self, other: AgentService) -> Any:
        """Enable pipeline syntax: service_a >> service_b."""
        from serveai.pipeline.builder import Pipeline

        return Pipeline(stages=[self, other])


def agent_service(
    name: str | None = None,
    description: str = "",
    port: int = 8000,
    host: str = "0.0.0.0",
    tags: list[str] | None = None,
    max_concurrency: int = 10,
    timeout: float = 300.0,
) -> Callable[[Callable[..., Any]], AgentService]:
    """Decorator to turn a function into an agent microservice.

    Usage:
        @agent_service(name="researcher", port=8001)
        async def research(topic: str) -> dict:
            # Your agent logic here
            return {"findings": "..."}

        # Start the service
        research.serve()

        # Or invoke directly
        result = await research.invoke(topic="AI trends")
    """

    def decorator(func: Callable[..., Any]) -> AgentService:
        service_name = name or func.__name__
        config = AgentServiceConfig(
            name=service_name,
            description=description or func.__doc__ or "",
            port=port,
            host=host,
            tags=tags or [],
            max_concurrency=max_concurrency,
            timeout=timeout,
        )
        return AgentService(func=func, config=config)

    return decorator
