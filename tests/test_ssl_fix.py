#!/usr/bin/env python3
"""Test if SSL certificate issue is fixed for Datadog."""

import asyncio
import uuid
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part
from src.agent import root_agent

load_dotenv()

async def test_ssl():
    """Quick test to trigger Datadog span sending."""
    print("Testing Datadog SSL certificate fix...")
    print("-" * 60)

    # Setup
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="receipt-chaser-test",
        auto_create_session=True
    )

    user_id = "test_user"
    session_id = str(uuid.uuid4())

    await session_service.create_session(
        app_name="receipt-chaser-test",
        user_id=user_id,
        session_id=session_id
    )

    try:
        # Send a simple message to trigger Datadog spans
        message = Content(parts=[Part(text="hello")], role="user")

        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=message
        ):
            pass  # Just process the event, don't print

        print("✅ Message sent successfully")

        # Wait a bit for Datadog to send spans
        print("Waiting 3 seconds for Datadog to send spans...")
        await asyncio.sleep(3)

        print("-" * 60)
        print("✅ Test completed")
        print("If you see SSL errors above, the fix didn't work.")
        print("If no SSL errors, the fix is working!")

    finally:
        await runner.close()

if __name__ == "__main__":
    asyncio.run(test_ssl())
