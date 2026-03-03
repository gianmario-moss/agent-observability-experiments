#!/bin/bash
# Test script for ADK agent

source .venv/bin/activate

echo "Testing ADK Agent with CLI..."
echo ""
echo "Sending query: What is my account status?"
echo ""

# Use printf to send input and then exit signal
printf "What's my account status for user test_user_001?\nexit\n" | adk run src.agent

echo ""
echo "Test complete!"
