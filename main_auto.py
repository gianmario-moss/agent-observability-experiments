#!/usr/bin/env python3
"""Interactive mode for receipt chaser agent using ADK SDK.

This version relies on AUTOMATIC instrumentation via ddtrace-run.
Run with: ./scripts/run_with_ddtrace.sh or ./scripts/run_ddtrace_direct.sh

The scripts:
1. Set SSL_CERT_FILE to fix macOS Python 3.13 SSL issues
2. Set DD_LLMOBS_MANUAL_INIT=0 to prevent double initialization
3. Run ddtrace-run which automatically instruments Google ADK

For manual instrumentation (explicit LLMObs.workflow calls), use main.py instead.
"""

import asyncio
import uuid
from dotenv import load_dotenv
from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai.types import Content, Part
from src.agent import root_agent

# Note: LLMObs is initialized by ddtrace-run, NOT by importing src.agent
# The DD_LLMOBS_MANUAL_INIT=0 flag prevents manual initialization
# ddtrace automatically instruments Runner.run_async() - no manual spans needed


async def run_interactive():
    """Run the receipt chaser agent in interactive mode using ADK SDK."""
    print("="*80)
    print("Receipt Chaser Agent - Interactive Mode (ADK SDK)")
    print("="*80)
    print()
    print("Running with DATADOG automatic instrumentation (ddtrace-run)")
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

            # Run agent and stream events
            # ddtrace-run automatically traces Runner.run_async()
            print(f"\n{root_agent.name}: ", end="", flush=True)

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

            print("\n")

    except KeyboardInterrupt:
        print("\n\nInterrupted. Goodbye!")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Clean up runner
        # Note: ddtrace-run automatically flushes spans on exit
        await runner.close()


def main():
    """Entry point for the interactive agent."""
    # Load environment variables
    load_dotenv()

    # Run the async interactive loop
    asyncio.run(run_interactive())


if __name__ == "__main__":
    main()
