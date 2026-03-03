#!/usr/bin/env python3
"""Example of programmatically testing the receipt chaser agent."""

import asyncio
import uuid
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part
from src.agent import root_agent


async def send_message(runner, user_id, session_id, message_text):
    """Send a message to the agent and collect the response."""
    message = Content(parts=[Part(text=message_text)], role="user")

    response_parts = []
    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=message
    ):
        if hasattr(event, 'content') and event.content:
            for part in event.content.parts:
                if hasattr(part, 'text') and part.text:
                    response_parts.append(part.text)

    return ''.join(response_parts)


async def test_scenario_1():
    """Test basic conversation flow."""
    print("="*80)
    print("Test Scenario 1: Basic Conversation")
    print("="*80)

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
        # Test conversation
        print("\n[USER]: gm")
        response = await send_message(runner, user_id, session_id, "gm")
        print(f"[AGENT]: {response}")

        print("\n[USER]: anything outstanding?")
        response = await send_message(runner, user_id, session_id, "anything outstanding?")
        print(f"[AGENT]: {response}")

        print("\n✓ Test completed successfully")

    finally:
        await runner.close()


async def test_scenario_2():
    """Test receipt upload flow."""
    print("\n" + "="*80)
    print("Test Scenario 2: Receipt Upload Flow")
    print("="*80)

    # Setup
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="receipt-chaser-test",
        auto_create_session=True
    )

    user_id = "alice"
    session_id = str(uuid.uuid4())

    await session_service.create_session(
        app_name="receipt-chaser-test",
        user_id=user_id,
        session_id=session_id
    )

    try:
        # Test upload flow
        print("\n[USER]: alice")
        response = await send_message(runner, user_id, session_id, "alice")
        print(f"[AGENT]: {response}")

        print("\n[USER]: show me my account summary")
        response = await send_message(runner, user_id, session_id, "show me my account summary")
        print(f"[AGENT]: {response}")

        print("\n✓ Test completed successfully")

    finally:
        await runner.close()


async def main():
    """Run all test scenarios."""
    load_dotenv()

    print("\nRunning programmatic agent tests...")
    print("Datadog observability is enabled if DD_LLMOBS_ENABLED=1")
    print()

    # Run test scenarios
    await test_scenario_1()
    await test_scenario_2()

    print("\n" + "="*80)
    print("All tests completed!")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
