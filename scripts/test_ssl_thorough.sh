#!/bin/bash
# Test main.py with user input and look for SSL errors

echo "Starting main.py with test input..."
echo ""

# Send commands to main.py and capture all output
(
  sleep 2
  echo "test_user_001"
  sleep 2
  echo "ciao"
  sleep 5  # Wait longer for Datadog to try sending
  echo "exit"
) | uv run python main.py 2>&1 | tee /tmp/test_output.txt

echo ""
echo "=========================================="
echo "Checking for SSL errors..."
echo "=========================================="

if grep -q "SSLCertVerificationError" /tmp/test_output.txt; then
  echo "❌ SSL ERRORS FOUND:"
  grep -A 5 "SSLCertVerificationError" /tmp/test_output.txt
  exit 1
else
  echo "✅ No SSL certificate verification errors found"
fi

if grep -q "certificate verify failed" /tmp/test_output.txt; then
  echo "❌ SSL certificate verification failed"
  exit 1
else
  echo "✅ No certificate verification failures"
fi

echo ""
echo "All SSL-related output:"
grep -i "ssl\|certificate\|failed to send" /tmp/test_output.txt || echo "  (none found)"
