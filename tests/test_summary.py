"""
Test Summary Generator

This script provides an overview of all validation tests and can run a quick smoke test.
"""

import sys
from pathlib import Path

# Test file mapping
TEST_FILES = {
    "power_ip": {
        "file": "test_validation_power_ip.py",
        "script": "../zendure_power_control/control_zendure_power_ip.js",
        "variables": 11,
        "test_cases": 24
    },
    "power_mac": {
        "file": "test_validation_power_mac.py",
        "script": "../zendure_power_control/control_zendure_power_mac.js",
        "variables": 12,
        "test_cases": 27
    },
    "power_find": {
        "file": "test_validation_power_find.py",
        "script": "../zendure_power_control/control_zendure_power_find_device.js",
        "variables": 14,
        "test_cases": 28
    },
    "power_ip_beta": {
        "file": "test_validation_power_ip_beta.py",
        "script": "../zendure_power_control/control_zendure_power_ip_beta.js",
        "variables": 14,
        "test_cases": 28
    },
    "power_mac_beta": {
        "file": "test_validation_power_mac_beta.py (to be created)",
        "script": "../zendure_power_control/control_zendure_power_mac_beta.js",
        "variables": 15,
        "test_cases": 31
    },
    "power_find_beta": {
        "file": "test_validation_power_find_beta.py (to be created)",
        "script": "../zendure_power_control/control_zendure_power_find_device_beta.js",
        "variables": 17,
        "test_cases": 31
    },
    "monitoring_ip": {
        "file": "test_validation_monitoring_ip.py",
        "script": "../zendure_online_monitoring/zendure_online_monitoring_ip.js",
        "variables": 10,
        "test_cases": 18
    },
    "monitoring_mac": {
        "file": "test_validation_monitoring_mac.py (to be created)",
        "script": "../zendure_online_monitoring/zendure_online_monitoring_mac.js",
        "variables": 11,
        "test_cases": 21
    },
    "monitoring_find": {
        "file": "test_validation_monitoring_find.py (to be created)",
        "script": "../zendure_online_monitoring/zendure_online_monitoring_find_device.js",
        "variables": 13,
        "test_cases": 24
    },
    "opendtu": {
        "file": "test_validation_opendtu.py (to be created)",
        "script": "../opendtu_power_control/control_opendtu_power.js",
        "variables": 17,
        "test_cases": 35
    },
    "watchdog": {
        "file": "test_validation_watchdog.py (to be created)",
        "script": "../shelly_script_checks/check_script_running.js",
        "variables": 3,
        "test_cases": 8
    }
}


def print_summary():
    """Print summary of all test files."""
    print("=" * 80)
    print("VARIABLE VALIDATION TEST SUITE SUMMARY")
    print("=" * 80)
    print()

    total_scripts = len(TEST_FILES)
    total_variables = sum(info["variables"] for info in TEST_FILES.values())
    total_tests = sum(info["test_cases"] for info in TEST_FILES.values())

    completed = sum(1 for info in TEST_FILES.values() if "to be created" not in info["file"])

    print(f"Scripts Covered:        {total_scripts}")
    print(f"Total Variables:        {total_variables}")
    print(f"Total Test Cases:       {total_tests}")
    print(f"Test Files Created:     {completed}/{total_scripts}")
    print()

    print("=" * 80)
    print("TEST FILES")
    print("=" * 80)
    print()

    for name, info in TEST_FILES.items():
        status = "✓" if "to be created" not in info["file"] else "○"
        print(f"{status} {name:20} | {info['variables']:2} vars | {info['test_cases']:2} tests | {info['file']}")

    print()
    print("=" * 80)
    print("USAGE")
    print("=" * 80)
    print()
    print("Run all tests:")
    print("  pytest tests/ -v")
    print()
    print("Run smoke tests only (fast validation):")
    print("  pytest tests/ -m smoke -v")
    print()
    print("Run specific script tests:")
    print("  pytest tests/test_validation_power_ip.py -v")
    print()
    print("Quick test with early exit:")
    print("  ./run_validation_tests.sh quick")
    print()
    print("=" * 80)


def check_files_exist():
    """Check which test files actually exist."""
    test_dir = Path(__file__).parent
    print("\nChecking test files...")

    for name, info in TEST_FILES.items():
        file_name = info["file"].split()[0]  # Remove "(to be created)"
        file_path = test_dir / file_name
        exists = file_path.exists()
        status = "✓ EXISTS" if exists else "✗ MISSING"
        print(f"  {status}: {file_name}")


if __name__ == "__main__":
    print_summary()

    if "--check" in sys.argv:
        check_files_exist()
