#!/usr/bin/env python3
"""Test script to verify observability provider conflict detection.

This script verifies that the application correctly detects and prevents
multiple observability providers from being enabled simultaneously.

Usage:
    python test_observability_conflict.py
"""

import os
import sys

print("=" * 60)
print("Observability Provider Conflict Detection Test")
print("=" * 60)
print()

# Test 1: Multiple providers enabled (should fail)
print("Test 1: Multiple providers enabled (should raise error)")
print("-" * 60)

os.environ["DD_LLMOBS_ENABLED"] = "1"
os.environ["DD_LLMOBS_MANUAL_INIT"] = "1"
os.environ["LANGFUSE_ENABLED"] = "1"
os.environ["PHOENIX_ENABLED"] = "0"

print("Settings:")
print(f"  DD_LLMOBS_ENABLED=1")
print(f"  LANGFUSE_ENABLED=1")
print(f"  PHOENIX_ENABLED=0")
print()

try:
    # Clear any previously imported modules
    if 'src.agent' in sys.modules:
        del sys.modules['src.agent']

    from src.agent import root_agent
    print("❌ FAILED: No error raised (expected RuntimeError)")
    sys.exit(1)
except RuntimeError as e:
    if "Multiple observability providers enabled" in str(e):
        print(f"✓ PASSED: Correct error raised")
        print(f"  Error: {e}")
    else:
        print(f"❌ FAILED: Wrong error raised")
        print(f"  Error: {e}")
        sys.exit(1)
except Exception as e:
    print(f"❌ FAILED: Unexpected error type: {type(e).__name__}")
    print(f"  Error: {e}")
    sys.exit(1)

print()

# Test 2: Single provider enabled (should succeed)
print("Test 2: Single provider enabled (should succeed)")
print("-" * 60)

os.environ["DD_LLMOBS_ENABLED"] = "0"
os.environ["LANGFUSE_ENABLED"] = "0"
os.environ["PHOENIX_ENABLED"] = "1"
os.environ["PHOENIX_ENDPOINT"] = "http://localhost:6006"

print("Settings:")
print(f"  DD_LLMOBS_ENABLED=0")
print(f"  LANGFUSE_ENABLED=0")
print(f"  PHOENIX_ENABLED=1")
print()

try:
    # Clear previously imported modules
    if 'src.agent' in sys.modules:
        del sys.modules['src.agent']
    if 'src.observability.phoenix_integration' in sys.modules:
        del sys.modules['src.observability.phoenix_integration']

    from src.agent import root_agent
    print(f"✓ PASSED: Agent imported successfully")
    print(f"  Agent name: {root_agent.name}")
except Exception as e:
    print(f"❌ FAILED: Unexpected error")
    print(f"  Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()

# Test 3: All three providers enabled (should fail)
print("Test 3: All providers enabled (should raise error)")
print("-" * 60)

os.environ["DD_LLMOBS_ENABLED"] = "1"
os.environ["DD_LLMOBS_MANUAL_INIT"] = "1"
os.environ["LANGFUSE_ENABLED"] = "1"
os.environ["PHOENIX_ENABLED"] = "1"

print("Settings:")
print(f"  DD_LLMOBS_ENABLED=1")
print(f"  LANGFUSE_ENABLED=1")
print(f"  PHOENIX_ENABLED=1")
print()

try:
    # Clear previously imported modules
    if 'src.agent' in sys.modules:
        del sys.modules['src.agent']

    from src.agent import root_agent
    print("❌ FAILED: No error raised (expected RuntimeError)")
    sys.exit(1)
except RuntimeError as e:
    if "Multiple observability providers enabled" in str(e):
        # Verify all three providers are mentioned
        if "Datadog" in str(e) and "Langfuse" in str(e) and "Phoenix" in str(e):
            print(f"✓ PASSED: Correct error raised with all providers")
            print(f"  Error: {e}")
        else:
            print(f"❌ FAILED: Error doesn't mention all providers")
            print(f"  Error: {e}")
            sys.exit(1)
    else:
        print(f"❌ FAILED: Wrong error raised")
        print(f"  Error: {e}")
        sys.exit(1)
except Exception as e:
    print(f"❌ FAILED: Unexpected error type: {type(e).__name__}")
    print(f"  Error: {e}")
    sys.exit(1)

print()
print("=" * 60)
print("✓ All tests passed!")
print("=" * 60)
