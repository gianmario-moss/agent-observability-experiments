#!/bin/bash

# Run all warehouse tests
echo "============================================================"
echo "RUNNING ALL WAREHOUSE TESTS"
echo "============================================================"

cd /Users/gianmariomoss/Documents/GitHub/agent-observability-experiments

# Clean output directories
echo ""
echo "1. Cleaning output directories..."
rm -rf test_warehouse_output test_warehouse_jsonl warehouse reports 2>/dev/null
echo "   ✅ Cleaned"

# Run end-to-end test
echo ""
echo "2. Running end-to-end warehouse test..."
echo "------------------------------------------------------------"
PYTHONPATH=src python tests/telemetry_analyzer/test_warehouse_e2e.py
E2E_RESULT=$?

# Summary
echo ""
echo "============================================================"
echo "TEST RESULTS SUMMARY"
echo "============================================================"
if [ $E2E_RESULT -eq 0 ]; then
    echo "✅ End-to-end test: PASSED"
else
    echo "❌ End-to-end test: FAILED"
fi

echo ""
if [ $E2E_RESULT -eq 0 ]; then
    echo "🎉 ALL TESTS PASSED!"
    exit 0
else
    echo "❌ SOME TESTS FAILED!"
    exit 1
fi
