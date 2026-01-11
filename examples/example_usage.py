"""Example usage of the onboarding agent system."""
import asyncio
import aiohttp
import json


async def example_question():
    """Example: Ask a question."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://localhost:8000/api/answer",
            json={
                "question": "How do we handle authentication in our API?",
                "user_id": "user123"
            }
        ) as response:
            result = await response.json()
            print("Answer:", json.dumps(result, indent=2))


async def example_find_expert():
    """Example: Find an expert."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://localhost:8000/api/find-expert",
            json={"domain": "payment"}
        ) as response:
            result = await response.json()
            print("Experts:", json.dumps(result, indent=2))


async def example_proactive_help():
    """Example: Get proactive help."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://localhost:8000/api/proactive-help",
            json={
                "user_id": "user123",
                "context": {
                    "type": "first_deploy",
                    "activity": {"type": "first_deploy"}
                }
            }
        ) as response:
            result = await response.json()
            print("Proactive Help:", json.dumps(result, indent=2))


async def example_get_patterns():
    """Example: Get learned patterns."""
    async with aiohttp.ClientSession() as session:
        async with session.get(
            "http://localhost:8000/api/patterns"
        ) as response:
            result = await response.json()
            print("Patterns:", json.dumps(result, indent=2))


async def main():
    """Run all examples."""
    print("=== Example: Answer Question ===")
    await example_question()
    print("\n=== Example: Find Expert ===")
    await example_find_expert()
    print("\n=== Example: Proactive Help ===")
    await example_proactive_help()
    print("\n=== Example: Get Patterns ===")
    await example_get_patterns()


if __name__ == "__main__":
    asyncio.run(main())


