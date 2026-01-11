"""Main entry point for the onboarding agent system."""
import asyncio
from agents.coordinator import coordinator
from api.server import app
import uvicorn


async def main():
    """Start the coordinator and API server."""
    # Start coordinator
    await coordinator.start()
    
    # Start API server
    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
    server = uvicorn.Server(config)
    await server.serve()


if __name__ == "__main__":
    asyncio.run(main())


