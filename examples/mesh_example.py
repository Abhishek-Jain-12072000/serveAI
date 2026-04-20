"""ServeAI Mesh Example — Service discovery, message bus, and dashboard."""

import asyncio

from serveai import ServiceRegistry, agent_service
from serveai.bus import InMemoryBus, Message


@agent_service(name="analyzer", port=8001, tags=["analysis"])
async def analyzer(data: str) -> dict:
    return {"analysis": f"Analysis of: {data}", "score": 0.85}


@agent_service(name="reporter", port=8002, tags=["reporting"])
async def reporter(analysis: str, score: float = 0.0) -> str:
    return f"Report: {analysis} (confidence: {score})"


async def main() -> None:
    # === Service Registry ===
    registry = ServiceRegistry()
    registry.register("analyzer", "http://localhost:8001", port=8001, tags=["analysis"])
    registry.register("reporter", "http://localhost:8002", port=8002, tags=["reporting"])

    print(f"Registered services: {len(registry)}")

    svc = registry.get("analyzer")
    if svc:
        print(f"Found analyzer at: {svc.url}")

    analysis_services = registry.find_by_tag("analysis")
    print(f"Services with 'analysis' tag: {len(analysis_services)}")

    # === Message Bus ===
    bus = InMemoryBus()
    received: list[Message] = []

    async def on_analysis_complete(msg: Message) -> None:
        received.append(msg)
        print(f"Event received: {msg.payload}")

    await bus.subscribe("analysis-complete", on_analysis_complete)

    await bus.publish(
        "analysis-complete",
        Message.create(
            source="analyzer",
            target="reporter",
            payload={"analysis": "Market trends positive", "score": 0.92},
        ),
    )

    print(f"Messages received: {len(received)}")

    # === Pipeline with local invoke ===
    pipeline = analyzer >> reporter
    result = await pipeline.run(data="Q1 earnings data")
    print(f"Pipeline result: {result.output}")


if __name__ == "__main__":
    asyncio.run(main())
