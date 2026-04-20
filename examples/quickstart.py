"""ServeAI Quick Start — Create and run an agent microservice."""

from serveai import agent_service


@agent_service(name="researcher", port=8001, description="Researches any topic")
async def researcher(topic: str, max_sources: int = 5) -> dict:
    """A simple research agent service."""
    # In a real app, this would call an LLM
    return {
        "topic": topic,
        "findings": f"Here are key findings about {topic}...",
        "source_count": max_sources,
    }


if __name__ == "__main__":
    # This starts a FastAPI server on port 8001
    # - POST http://localhost:8001/run  → Run the agent
    # - GET  http://localhost:8001/health → Health check
    # - GET  http://localhost:8001/info → Service info
    # - GET  http://localhost:8001/docs → OpenAPI docs
    researcher.serve()
