"""Pipeline builder — compose agent services with the >> operator."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, TYPE_CHECKING

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from serveai.service import AgentService

logger = logging.getLogger("serveai.pipeline")


class StageResult(BaseModel):
    """Result from a single pipeline stage."""

    stage_name: str
    output: Any = None
    error: str | None = None
    duration_ms: float = 0
    status: str = "success"


class PipelineResult(BaseModel):
    """Result from a complete pipeline execution."""

    output: Any = None
    stages: list[StageResult] = Field(default_factory=list)
    total_duration_ms: float = 0
    status: str = "success"

    @property
    def success(self) -> bool:
        return self.status == "success"


class Pipeline:
    """Compose agent services into a sequential pipeline.

    Data flows through each stage — the output of one becomes the input of the next.

    Usage:
        # Using the >> operator
        pipeline = researcher >> writer >> reviewer

        # Or build manually
        pipeline = Pipeline(stages=[researcher, writer, reviewer])

        # Execute
        result = await pipeline.run(topic="AI trends")
        print(result.output)
    """

    def __init__(
        self,
        stages: list[AgentService] | None = None,
        name: str = "pipeline",
    ) -> None:
        self.stages: list[AgentService] = stages or []
        self.name = name

    def add(self, service: AgentService) -> Pipeline:
        """Add a stage to the pipeline."""
        self.stages.append(service)
        return self

    def __rshift__(self, other: Any) -> Pipeline:
        """Enable chaining: pipeline >> service."""
        from serveai.service import AgentService

        if isinstance(other, AgentService):
            return Pipeline(stages=self.stages + [other], name=self.name)
        elif isinstance(other, Pipeline):
            return Pipeline(stages=self.stages + other.stages, name=self.name)
        raise TypeError(f"Cannot chain Pipeline with {type(other)}")

    async def run(self, **kwargs: Any) -> PipelineResult:
        """Execute the pipeline, passing data through each stage sequentially."""
        if not self.stages:
            raise ValueError("Pipeline has no stages.")

        start = time.monotonic()
        stages: list[StageResult] = []
        current_input = kwargs

        for service in self.stages:
            stage_start = time.monotonic()
            stage_name = service.name

            try:
                logger.info(f"[{self.name}] Running stage: {stage_name}")
                result = await service.invoke(**current_input)

                duration = (time.monotonic() - stage_start) * 1000
                stage_result = StageResult(
                    stage_name=stage_name,
                    output=result,
                    duration_ms=round(duration, 2),
                    status="success",
                )
                stages.append(stage_result)

                # Prepare input for next stage
                if isinstance(result, dict):
                    current_input = result
                else:
                    current_input = {"input": result}

            except Exception as e:
                duration = (time.monotonic() - stage_start) * 1000
                logger.error(f"[{self.name}] Stage '{stage_name}' failed: {e}")
                stages.append(
                    StageResult(
                        stage_name=stage_name,
                        error=str(e),
                        duration_ms=round(duration, 2),
                        status="error",
                    )
                )
                total_duration = (time.monotonic() - start) * 1000
                return PipelineResult(
                    output=None,
                    stages=stages,
                    total_duration_ms=round(total_duration, 2),
                    status="error",
                )

        total_duration = (time.monotonic() - start) * 1000
        final_output = stages[-1].output if stages else None

        return PipelineResult(
            output=final_output,
            stages=stages,
            total_duration_ms=round(total_duration, 2),
            status="success",
        )

    def __len__(self) -> int:
        return len(self.stages)

    def __repr__(self) -> str:
        names = " >> ".join(s.name for s in self.stages)
        return f"Pipeline({names})"


class ParallelStage:
    """Run multiple agent services in parallel and collect all results.

    Usage:
        parallel = ParallelStage([researcher_a, researcher_b])
        results = await parallel.run(topic="AI")
    """

    def __init__(self, services: list[AgentService], name: str = "parallel") -> None:
        self.services = services
        self.name = name

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        """Execute all services concurrently."""
        async def run_one(service: AgentService) -> tuple[str, Any]:
            result = await service.invoke(**kwargs)
            return service.name, result

        tasks = [run_one(s) for s in self.services]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        output: dict[str, Any] = {}
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"[{self.name}] Parallel stage error: {result}")
            else:
                name, data = result
                output[name] = data

        return output
