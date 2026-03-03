#!/usr/bin/env python3
"""Test if Google GenAI is being automatically instrumented."""

import os
os.environ['DD_TRACE_DEBUG'] = 'true'

from dotenv import load_dotenv
load_dotenv()

print("="*80)
print("Testing Google GenAI Automatic Instrumentation")
print("="*80)
print()

# Import agent (triggers Datadog + instrumentation)
from src.agent import root_agent
from ddtrace.llmobs import LLMObs

print()
print("Making a test GenAI call...")
print()

# Make a direct GenAI call
from google import genai

client = genai.Client(
    vertexai=True,
    project=os.getenv('GOOGLE_CLOUD_PROJECT'),
    location=os.getenv('GOOGLE_CLOUD_LOCATION')
)

response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents='Say hello in exactly one word'
)

print(f"✅ Response: {response.text}")
print()
print("Flushing LLMObs data...")
LLMObs.flush()
print("✅ Done")
print()
print("Check for 'sent X LLMObs span events' in output above")
