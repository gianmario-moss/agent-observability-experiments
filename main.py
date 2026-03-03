#!/usr/bin/env python3
"""Interactive mode for receipt chaser agent using ADK SDK."""

import asyncio
import os
import uuid
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part
from src.agent import root_agent

# Import LLMObs for manual tracing (only if Datadog is enabled)
try:
    from ddtrace.llmobs import LLMObs
    LLMOBS_ENABLED = os.getenv("DD_LLMOBS_ENABLED", "0").lower() in ("1", "true", "yes")
except ImportError:
    LLMOBS_ENABLED = False


async def run_interactive():
    """Run the receipt chaser agent in interactive mode using ADK SDK."""
    print("="*80)
    print("Receipt Chaser Agent - Interactive Mode (ADK SDK)")
    print("="*80)
    print()
    print("Type your messages and press Enter. Type 'exit', 'quit', or 'bye' to end.")
    print("="*80)
    print()

    # Create session service (in-memory for testing)
    session_service = InMemorySessionService()

    # Create runner with our agent
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="receipt-chaser-agent",
        auto_create_session=True
    )

    # Generate session and user IDs
    user_id = "user_interactive"
    session_id = str(uuid.uuid4())

    # Create session
    await session_service.create_session(
        app_name="receipt-chaser-agent",
        user_id=user_id,
        session_id=session_id
    )

    print(f"Session started (ID: {session_id[:8]}...)")
    print()

    try:
        while True:
            # Get user input
            user_input = input("You: ").strip()

            # Check for exit commands
            if user_input.lower() in ['exit', 'quit', 'bye']:
                print("\nGoodbye!")
                break

            if not user_input:
                continue

            # Create message content
            message = Content(
                parts=[Part(text=user_input)],
                role="user"
            )

            # Run agent and stream events (with manual LLMObs tracing)
            print(f"\n{root_agent.name}: ", end="", flush=True)

            agent_response = []

            # Start LLMObs workflow span if enabled
            if LLMOBS_ENABLED:
                workflow_span = LLMObs.workflow(name="receipt-chaser-interaction")
                workflow_span.__enter__()
                LLMObs.annotate(
                    input_data=user_input,
                    metadata={
                        "user_id": user_id,
                        "session_id": session_id,
                        "agent_name": root_agent.name
                    }
                )

            try:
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

                # Annotate with output if LLMObs is enabled
                if LLMOBS_ENABLED:
                    full_response = ''.join(agent_response)
                    LLMObs.annotate(
                        output_data=full_response[:1000],  # First 1000 chars
                        metadata={"response_length": len(full_response)}
                    )
            finally:
                # Close workflow span
                if LLMOBS_ENABLED:
                    workflow_span.__exit__(None, None, None)

            print("\n")

    except KeyboardInterrupt:
        print("\n\nInterrupted. Goodbye!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Flush LLMObs data before closing
        if LLMOBS_ENABLED:
            LLMObs.flush()

        # Clean up runner
        await runner.close()


def main():
    """Entry point for the interactive agent."""
    # Load environment variables
    load_dotenv()

    # Run the async interactive loop
    asyncio.run(run_interactive())


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
