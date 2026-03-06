#!/usr/bin/env python3
"""Test script for Phoenix observability integration.

This script verifies that Phoenix integration works correctly with Google ADK.

Prerequisites:
1. Phoenix running at http://localhost:6006
   docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:latest

2. Environment variables set:
   PHOENIX_ENABLED=1
   PHOENIX_ENDPOINT=http://localhost:6006
   PHOENIX_PROJECT_NAME=receipt-chaser-agent

Usage:
    python test_phoenix.py
"""

import os
import sys

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Set Phoenix configuration for testing
os.environ["PHOENIX_ENABLED"] = "1"
os.environ["PHOENIX_ENDPOINT"] = os.getenv("PHOENIX_ENDPOINT", "http://localhost:6006")
os.environ["PHOENIX_PROJECT_NAME"] = os.getenv("PHOENIX_PROJECT_NAME", "receipt-chaser-agent")

# Disable other observability providers
os.environ["DD_LLMOBS_ENABLED"] = "0"
os.environ["LANGFUSE_ENABLED"] = "0"

print("=" * 60)
print("Phoenix Observability Integration Test")
print("=" * 60)
print()

# Import agent (this will automatically initialize Phoenix)
print("1. Importing receipt chaser agent (Phoenix will auto-initialize)...")
from src.agent import root_agent

print(f"✓ Agent imported: {root_agent.name}")
print()

# Run a simple interaction
print("2. Testing agent interaction with Phoenix tracing...")
print()

async def test_agent():
    """Test agent with Phoenix tracing."""
    from google.adk import Runner
    from google.adk.sessions.in_memory_session_service import InMemorySessionService
    from google.genai.types import Content, Part
    import uuid

    # Create session service
    session_service = InMemorySessionService()

    # Create runner
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="receipt-chaser-agent",
        auto_create_session=True
    )

    # Generate IDs
    user_id = "user_123"
    session_id = str(uuid.uuid4())

    # Create session
    await session_service.create_session(
        app_name="receipt-chaser-agent",
        user_id=user_id,
        session_id=session_id
    )

    user_message = "Hello! I'm user_123. Can you give me a summary of my account?"
    print(f"User: {user_message}")
    print()

    # Create message content
    message = Content(
        parts=[Part(text=user_message)],
        role="user"
    )

    # Run the agent (collect all events)
    print(f"Agent: ", end="", flush=True)
    agent_response = []

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session_id,
        new_message=message
    ):
        # Handle different event types
        if hasattr(event, 'content') and event.content:
            # Extract text from content parts
            for part in event.content.parts:
                if hasattr(part, 'text') and part.text:
                    print(part.text, end="", flush=True)
                    agent_response.append(part.text)

    print()  # New line after response
    print()

    print("=" * 60)
    print("✓ Test completed successfully!")
    print()
    print("Check Phoenix UI at http://localhost:6006 to see traces")
    print("=" * 60)

try:
    import asyncio
    asyncio.run(test_agent())
except Exception as e:
    print(f"\n✗ Test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
