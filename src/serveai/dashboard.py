"""Built-in dashboard — web UI for monitoring the agent mesh."""

from __future__ import annotations

from typing import Any

from serveai.router.registry import ServiceRegistry


def build_dashboard_app(registry: ServiceRegistry, port: int = 9000) -> Any:
    """Build a FastAPI dashboard app for monitoring the mesh.

    Usage:
        from serveai.dashboard import build_dashboard_app
        from serveai.router.registry import ServiceRegistry

        registry = ServiceRegistry()
        # ... register services ...

        app = build_dashboard_app(registry)
        # Run with: uvicorn.run(app, port=9000)
    """
    try:
        from fastapi import FastAPI
        from fastapi.responses import HTMLResponse
    except ImportError:
        raise ImportError("fastapi is required. Install with: pip install serveai")

    app = FastAPI(title="ServeAI Dashboard", version="0.1.0")

    @app.get("/", response_class=HTMLResponse)
    async def dashboard() -> str:
        """Render the dashboard HTML."""
        services = registry.list_services()
        rows = ""
        for name, instances in services.items():
            for svc in instances:
                status = "healthy" if svc.healthy else "unhealthy"
                color = "#22c55e" if svc.healthy else "#ef4444"
                tags = ", ".join(svc.tags) if svc.tags else "-"
                rows += f"""
                <tr>
                    <td>{svc.name}</td>
                    <td><a href="{svc.url}/docs" target="_blank">{svc.url}</a></td>
                    <td>{svc.port}</td>
                    <td><span style="color:{color};font-weight:bold">{status}</span></td>
                    <td>{tags}</td>
                    <td>{svc.description[:80]}</td>
                </tr>"""

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>ServeAI Dashboard</title>
            <style>
                * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                        background: #0f172a; color: #e2e8f0; padding: 2rem; }}
                h1 {{ font-size: 1.8rem; margin-bottom: 0.5rem; color: #38bdf8; }}
                p {{ color: #94a3b8; margin-bottom: 1.5rem; }}
                table {{ width: 100%; border-collapse: collapse; background: #1e293b;
                         border-radius: 8px; overflow: hidden; }}
                th {{ background: #334155; padding: 12px 16px; text-align: left;
                      font-size: 0.85rem; text-transform: uppercase; color: #94a3b8; }}
                td {{ padding: 12px 16px; border-bottom: 1px solid #334155; }}
                tr:hover {{ background: #334155; }}
                a {{ color: #38bdf8; text-decoration: none; }}
                a:hover {{ text-decoration: underline; }}
                .empty {{ text-align: center; padding: 3rem; color: #64748b; }}
            </style>
        </head>
        <body>
            <h1>ServeAI Dashboard</h1>
            <p>Agent microservice mesh — {len(registry)} services registered</p>
            <table>
                <thead>
                    <tr>
                        <th>Service</th>
                        <th>URL</th>
                        <th>Port</th>
                        <th>Status</th>
                        <th>Tags</th>
                        <th>Description</th>
                    </tr>
                </thead>
                <tbody>
                    {rows if rows else '<tr><td colspan="6" class="empty">No services registered yet.</td></tr>'}
                </tbody>
            </table>
        </body>
        </html>
        """

    @app.get("/api/services")
    async def api_services() -> dict[str, Any]:
        """API endpoint for service list."""
        services = registry.list_services()
        return {
            "total": len(registry),
            "services": {
                name: [s.model_dump() for s in instances]
                for name, instances in services.items()
            },
        }

    @app.post("/api/health-check")
    async def run_health_check() -> dict[str, str]:
        """Trigger a health check on all services."""
        registry.health_check()
        return {"status": "done"}

    return app
