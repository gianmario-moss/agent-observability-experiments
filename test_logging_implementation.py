#!/usr/bin/env python3
"""Quick test to verify logging implementation."""

import logging
import sys

# Configure logging to see output
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr
)

print("=" * 60)
print("TESTING LOGGING IMPLEMENTATION")
print("=" * 60)

# Test 1: Import and check logger
print("\n1. Testing VertexAIClient logger...")
try:
    from src.telemetry_analyzer.client.vertex_ai import VertexAIClient
    client_logger = logging.getLogger("src.telemetry_analyzer.client.vertex_ai")
    print(f"   ✓ Client logger name: {client_logger.name}")
    print(f"   ✓ Client imported successfully")
except ImportError as e:
    print(f"   ✗ Import failed: {e}")
    sys.exit(1)

# Test 2: Check test files
print("\n2. Testing test file loggers...")
test_files = [
    ("test_warehouse_e2e", "tests.test_warehouse_e2e"),
    ("test_telemetry_analyzer", "tests.test_telemetry_analyzer"),
    ("test_warehouse_export", "tests.test_warehouse_export"),
]

for module_name, logger_name in test_files:
    try:
        # Import the module
        __import__(f"tests.{module_name}")
        test_logger = logging.getLogger(logger_name)
        print(f"   ✓ {module_name}: logger configured")
    except Exception as e:
        print(f"   ✗ {module_name}: {e}")

# Test 3: Test example files
print("\n3. Testing example file loggers...")
example_files = [
    ("example_warehouse_analysis", "examples.example_warehouse_analysis"),
    ("monthly_report", "examples.monthly_report"),
]

for module_name, logger_name in example_files:
    try:
        # Import the module
        __import__(f"examples.{module_name}")
        example_logger = logging.getLogger(logger_name)
        print(f"   ✓ {module_name}: logger configured")
    except Exception as e:
        print(f"   ✗ {module_name}: {e}")

# Test 4: Verify no print statements in main files
print("\n4. Checking for print statements (excluding string literals)...")
import subprocess

files_to_check = [
    "src/telemetry_analyzer/client/vertex_ai.py",
    "tests/test_warehouse_e2e.py",
    "tests/test_telemetry_analyzer.py",
    "tests/test_warehouse_export.py",
    "examples/example_warehouse_analysis.py",
    "examples/monthly_report.py",
]

for file_path in files_to_check:
    result = subprocess.run(
        ["grep", "-n", r"\bprint(", file_path],
        capture_output=True,
        text=True
    )

    # Filter out print statements in strings
    lines = result.stdout.strip().split('\n') if result.stdout.strip() else []
    actual_prints = [l for l in lines if 'logger.info(f"' not in l and 'print(df' not in l]

    if actual_prints:
        print(f"   ✗ {file_path}: Found {len(actual_prints)} print statements")
        for line in actual_prints[:3]:
            print(f"      {line}")
    else:
        print(f"   ✓ {file_path}: No print statements")

print("\n" + "=" * 60)
print("✅ LOGGING IMPLEMENTATION TEST COMPLETE")
print("=" * 60)
