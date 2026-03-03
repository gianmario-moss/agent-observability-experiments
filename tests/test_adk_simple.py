#!/usr/bin/env python3
"""Simple test of ADK agent."""

import os
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("="*80)
print("Testing ADK Receipt Chaser Agent")
print("="*80)
print()

# Import the agent
from src.agent import root_agent

print("✓ Agent imported successfully")
print(f"  Name: {root_agent.name}")
print(f"  Model: {root_agent.model}")
print(f"  Description: {root_agent.description}")
print(f"  Tools: {len(root_agent.tools)} tools configured")
print()

# Check environment
print("Environment Configuration:")
print(f"  GOOGLE_GENAI_USE_VERTEXAI: {os.getenv('GOOGLE_GENAI_USE_VERTEXAI')}")
print(f"  GOOGLE_CLOUD_PROJECT: {os.getenv('GOOGLE_CLOUD_PROJECT')}")
print(f"  GOOGLE_CLOUD_LOCATION: {os.getenv('GOOGLE_CLOUD_LOCATION')}")
print()

print("="*80)
print("To interact with the agent, use one of these commands:")
print("="*80)
print()
print("1. Command-line interface:")
print("   adk run src.agent")
print()
print("2. Web interface:")
print("   adk web")
print("   Then open http://localhost:8000 in your browser")
print()
print("="*80)
