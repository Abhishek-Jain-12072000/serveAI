"""Tests for the pipeline builder."""

import pytest

from serveai.service import agent_service
from serveai.pipeline.builder import Pipeline, ParallelStage


@agent_service(name="step_a", port=9100)
async def step_a(value: str) -> dict:
    return {"result": f"A({value})"}


@agent_service(name="step_b", port=9101)
async def step_b(result: str) -> dict:
    return {"result": f"B({result})"}


@agent_service(name="step_c", port=9102)
async def step_c(result: str) -> str:
    return f"C({result})"


def test_pipeline_creation():
    pipeline = Pipeline(stages=[step_a, step_b])
    assert len(pipeline) == 2


def test_pipeline_rshift():
    pipeline = step_a >> step_b >> step_c
    assert isinstance(pipeline, Pipeline)
    assert len(pipeline) == 3


def test_pipeline_repr():
    pipeline = step_a >> step_b
    assert "step_a" in repr(pipeline)
    assert "step_b" in repr(pipeline)


@pytest.mark.asyncio
async def test_pipeline_run():
    pipeline = step_a >> step_b
    result = await pipeline.run(value="hello")
    assert result.success
    assert len(result.stages) == 2
    assert result.stages[0].stage_name == "step_a"
    assert result.stages[1].stage_name == "step_b"
    assert result.total_duration_ms > 0


@pytest.mark.asyncio
async def test_pipeline_error_handling():
    @agent_service(name="failing_step", port=9103)
    async def failing_step(x: str) -> str:
        raise RuntimeError("Boom!")

    pipeline = step_a >> failing_step
    result = await pipeline.run(value="test")
    assert not result.success
    assert result.status == "error"
    assert result.stages[-1].error is not None


@pytest.mark.asyncio
async def test_empty_pipeline_raises():
    pipeline = Pipeline()
    with pytest.raises(ValueError, match="no stages"):
        await pipeline.run(x="test")


@pytest.mark.asyncio
async def test_parallel_stage():
    parallel = ParallelStage([step_a, step_b])
    results = await parallel.run(value="test")
    assert "step_a" in results
    # step_b expects "result" not "value", so it may error,
    # but the parallel stage should still return partial results
