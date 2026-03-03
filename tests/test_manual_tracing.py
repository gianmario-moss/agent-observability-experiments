#!/usr/bin/env python3
"""Test manual LLMObs tracing of agent interactions."""

import os
os.environ['DD_TRACE_DEBUG'] = 'true'

from dotenv import load_dotenv
load_dotenv()

import asyncio
import uuid
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part
from src.agent import root_agent
from ddtrace.llmobs import LLMObs

async def test_with_manual_tracing():
    """Test agent with manual LLMObs tracing."""
    print("="*80)
    print("Testing Manual LLMObs Tracing")
    print("="*80)
    print()

    # Create session
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="receipt-chaser-agent",
        auto_create_session=True
    )

    user_id = "test_user_001"
    session_id = str(uuid.uuid4())

    await session_service.create_session(
        app_name="receipt-chaser-agent",
        user_id=user_id,
        session_id=session_id
    )

    print(f"Session: {session_id[:8]}...")
    print()

    # Manually create a workflow span
    print("Creating manual LLMObs workflow span...")
    with LLMObs.workflow(
        name="receipt-chaser-interaction"
    ):
        LLMObs.annotate(
            input_data="show me my account summary",
            metadata={"user_id": user_id, "session_id": session_id}
        )

        # Run agent
        message = Content(
            parts=[Part(text="show me my account summary")],
            role="user"
        )

        agent_response = []
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=message
        ):
            if hasattr(event, 'content') and event.content:
                for part in event.content.parts:
                    if hasattr(part, 'text') and part.text:
                        agent_response.append(part.text)

        full_response = ''.join(agent_response)

        LLMObs.annotate(
            output_data=full_response[:200],  # First 200 chars
            metadata={"response_length": len(full_response)}
        )

        print(f"✅ Agent response received ({len(full_response)} chars)")

    print()
    print("Flushing LLMObs data...")
    LLMObs.flush()
    print("✅ Done - check for 'sent X LLMObs span events' message above")
    print()

    await runner.close()

if __name__ == "__main__":
    asyncio.run(test_with_manual_tracing())
