"""Run all warehouse tests without pytest."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import all test functions from test_local_warehouse.py
from tests.telemetry_analyzer.test_local_warehouse import (
    test_warehouse_write_and_load,
    test_warehouse_append,
    test_warehouse_deduplication,
    test_warehouse_get_available_dates,
    test_warehouse_filter_by_category,
    test_warehouse_session_objects,
)


def run_test(test_func):
    """Run a single test function."""
    test_name = test_func.__name__
    try:
        print(f"\n{'='*60}")
        print(f"Running: {test_name}")
        print('='*60)
        test_func()
        print(f"✅ {test_name} PASSED")
        return True
    except AssertionError as e:
        print(f"❌ {test_name} FAILED: {e}")
        return False
    except Exception as e:
        print(f"❌ {test_name} ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all warehouse tests."""
    print("="*60)
    print("WAREHOUSE UNIT TESTS")
    print("="*60)

    tests = [
        test_warehouse_write_and_load,
        test_warehouse_append,
        test_warehouse_deduplication,
        test_warehouse_get_available_dates,
        test_warehouse_filter_by_category,
        test_warehouse_session_objects,
    ]

    results = []
    for test in tests:
        results.append(run_test(test))

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    passed = sum(results)
    total = len(results)
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("\n✅ ALL TESTS PASSED!")
        sys.exit(0)
    else:
        print(f"\n❌ {total - passed} TEST(S) FAILED!")
        sys.exit(1)


if __name__ == "__main__":
    main()
