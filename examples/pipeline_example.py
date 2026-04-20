"""ServeAI Pipeline Example — Chain agents with the >> operator."""

import asyncio

from serveai import agent_service
from serveai.pipeline.builder import Pipeline


@agent_service(name="researcher", port=8001)
async def researcher(topic: str) -> dict:
    """Research a topic."""
    return {
        "findings": f"Key findings about {topic}: AI agents are transforming automation.",
        "topic": topic,
    }


@agent_service(name="writer", port=8002)
async def writer(findings: str, topic: str = "") -> dict:
    """Write content from research."""
    return {
        "article": f"# {topic}\n\n{findings}\n\nThis article explores the latest trends.",
    }


@agent_service(name="reviewer", port=8003)
async def reviewer(article: str) -> str:
    """Review and approve content."""
    return f"APPROVED: {article[:200]}"


async def main() -> None:
    # Chain agents into a pipeline
    pipeline = researcher >> writer >> reviewer

    print(f"Pipeline: {pipeline}")
    print(f"Stages: {len(pipeline)}")
    print()

    # Run the pipeline
    result = await pipeline.run(topic="The Future of AI Agents")

    print("=== Pipeline Result ===")
    print(f"Status: {result.status}")
    print(f"Duration: {result.total_duration_ms:.0f}ms")
    print(f"Output: {result.output}")
    print()

    for stage in result.stages:
        print(f"  Stage '{stage.stage_name}': {stage.status} ({stage.duration_ms:.0f}ms)")


if __name__ == "__main__":
    asyncio.run(main())
