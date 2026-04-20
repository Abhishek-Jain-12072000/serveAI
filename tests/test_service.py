"""Tests for the agent service decorator."""

import pytest

from serveai.service import AgentService, AgentServiceConfig, agent_service
from serveai.contracts import ServiceRequest


def test_agent_service_decorator():
    @agent_service(name="test_agent", port=9001)
    async def my_agent(x: str) -> str:
        return f"result: {x}"

    assert isinstance(my_agent, AgentService)
    assert my_agent.name == "test_agent"
    assert my_agent.port == 9001


def test_agent_service_default_name():
    @agent_service(port=9002)
    async def my_func(x: str) -> str:
        return x

    assert my_func.name == "my_func"


def test_agent_service_url():
    @agent_service(name="svc", port=8080, host="0.0.0.0")
    async def svc(x: str) -> str:
        return x

    assert svc.url == "http://0.0.0.0:8080"


@pytest.mark.asyncio
async def test_invoke():
    @agent_service(name="adder", port=9003)
    async def adder(a: int, b: int) -> int:
        return a + b

    result = await adder.invoke(a=3, b=5)
    assert result == 8


@pytest.mark.asyncio
async def test_invoke_sync_func():
    @agent_service(name="sync_agent", port=9004)
    def sync_agent(name: str) -> str:
        return f"hello {name}"

    result = await sync_agent.invoke(name="world")
    assert result == "hello world"


@pytest.mark.asyncio
async def test_handle_request_success():
    @agent_service(name="echo", port=9005)
    async def echo(message: str) -> str:
        return message

    request = ServiceRequest(input={"message": "test"})
    response = await echo.handle_request(request)
    assert response.status == "success"
    assert response.output == "test"
    assert response.duration_ms > 0


@pytest.mark.asyncio
async def test_handle_request_error():
    @agent_service(name="failing", port=9006)
    async def failing(x: str) -> str:
        raise ValueError("Something went wrong")

    request = ServiceRequest(input={"x": "test"})
    response = await failing.handle_request(request)
    assert response.status == "error"
    assert "Something went wrong" in response.error


def test_rshift_creates_pipeline():
    @agent_service(name="a", port=9007)
    async def a(x: str) -> dict:
        return {"x": x}

    @agent_service(name="b", port=9008)
    async def b(x: str) -> str:
        return x

    pipeline = a >> b
    from serveai.pipeline.builder import Pipeline

    assert isinstance(pipeline, Pipeline)
    assert len(pipeline) == 2
