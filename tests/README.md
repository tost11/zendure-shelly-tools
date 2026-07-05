# Variable Validation Testing Guide

Comprehensive automated tests to verify that variable validation works correctly in all Shelly scripts (288 tests covering 11 JavaScript scripts).

## Quick Start

```bash
cd tests/
source venv/bin/activate
python -m pytest -m smoke  # Run quick smoke tests (~1 minute)
```

## Prerequisites

1. **Python 3.7+** installed
2. **Shelly Gen2 device** accessible on your network (e.g., Shelly Plus 1, Pro series)
3. **Network access** to device via HTTP

## Installation

```bash
cd tests/
python -m venv venv  # Create virtual environment (if not exists)
source venv/bin/activate
pip install -r requirements-test.txt
```

## Configuration

Configure Shelly device IP using one of these methods:

1. **Environment variable** (recommended):
   ```bash
   export SHELLY_HOST=192.168.66.171
   ```

2. **`.env` file** in project root:
   ```
   SHELLY_HOST=192.168.66.171
   SHELLY_PORT=80
   ```

3. **Command line argument**:
   ```bash
   python -m pytest --shelly-host=192.168.66.171
   ```

## Running Tests

**IMPORTANT: All commands run from `tests/` directory**

### Run All Tests
```bash
cd tests/
source venv/bin/activate
python -m pytest          # All 288 tests (~16 minutes)
python -m pytest -v       # Verbose output
```

### Run Smoke Tests Only
```bash
python -m pytest -m smoke -v    # Quick validation (~1 minute, 11 tests)
```

### Run Tests for Specific Script
```bash
python -m pytest test/test_validation_power_ip.py -v
```

### Run Single Test
```bash
python -m pytest test/test_validation_power_ip.py::test_variable_validation[HOST_type] -v
```

### Stop on First Failure
```bash
python -m pytest -x -v          # Useful for debugging
```

### Run with Detailed Output
```bash
python -m pytest -vv --tb=long  # Full error tracebacks
```

### Using Convenience Script
```bash
cd ..                      # Back to project root
./tests/run_tests.sh smoke     # Run smoke tests
./tests/run_tests.sh           # Run all tests
```

## Test Structure

```
tests/
├── pytest.ini                # pytest configuration
├── requirements-test.txt     # Test dependencies
├── run_tests.sh              # Convenience test runner
├── venv/                     # Python virtual environment
├── README.md                 # This file
├── conftest.py               # pytest fixtures
├── shelly_client.py          # Shelly API client
├── script_validator.py       # Script parser & validator
├── script_test_helper.py     # Test helper functions
└── test/                     # Test files directory
    ├── test_validation_power_ip.py              # Tests for control_zendure_power_ip.js
    ├── test_validation_power_mac.py             # Tests for control_zendure_power_mac.js
    ├── test_validation_power_find.py            # Tests for control_zendure_power_find_device.js
    ├── test_validation_power_ip_beta.py         # Tests for beta variant
    ├── test_validation_power_mac_beta.py        # Tests for beta variant
    ├── test_validation_power_find_beta.py       # Tests for beta variant
    ├── test_validation_monitoring_ip.py         # Tests for monitoring script
    ├── test_validation_monitoring_mac.py        # Tests for monitoring script
    ├── test_validation_monitoring_find.py       # Tests for monitoring script
    ├── test_validation_opendtu.py               # Tests for OpenDTU script
    ├── test_validation_simple.py                # Simple baseline tests
    └── test_validation_watchdog.py              # Tests for watchdog script
```

## What Gets Tested

The test suite verifies proper validation for:

### Type Validation
- String variables reject numbers/booleans
- Number variables reject strings/booleans
- Boolean variables reject strings/numbers
- Array variables reject non-arrays

### Constraint Validation
- Non-empty strings reject empty strings
- Positive numbers reject zero/negative values
- Minimum values (e.g., `INTERVAL_RUN_MAIN_SCRIPT >= 5`)
- Maximum values (e.g., `RAMP_RANGE_PERCENT <= 100`)
- Range validation (e.g., `PORT` 1-65535)

### Format Validation
- MAC addresses (AA:BB:CC:DD:EE:FF format)
- URLs (must start with http:// or https://)

### Logical Validation
- `STOP_POWER <= STARTUP_POWER`
- `REVERSE_STOP_POWER <= REVERSE_STARTUP_POWER`
- `ONLINE_DEVICE_ID ≠ ONLINE_DEVICE_ID_SHELLY`
- HOST XOR MAC (for OpenDTU)

## Test Types

### 1. Syntax Check Tests
- Uploads full script to verify no JavaScript syntax errors
- Runs first (marked with `@pytest.mark.order(1)`)
- Ensures script is syntactically valid before validation tests

### 2. Smoke Tests (`test_valid_configuration`)
- Verifies script starts with valid placeholder values
- Quick sanity check for each script
- Run with `-m smoke` flag

### 3. Validation Tests (`test_variable_validation`)
- Parameterized tests for each variable
- Tests invalid types, constraints, formats, and logic
- Verifies error messages contain expected variable names

## Helper Modules

### `shelly_client.py`
Provides `ShellyScriptClient` class for Shelly Gen2 RPC API interaction:
- Create, upload (chunked), start, stop, delete scripts
- Get script status and monitor for errors
- Automatic cleanup of test scripts

### `script_validator.py`
Provides `ScriptVariableParser` class for:
- Parsing JavaScript scripts to extract variables
- Generating test cases from validation patterns
- Modifying variable values for testing

### `script_test_helper.py`
Helper functions for:
- Extracting validation-only script portions
- Getting full scripts with placeholders
- Modifying variables in scripts

### `conftest.py`
pytest fixtures:
- `shelly_client`: Shared Shelly API client instance
- `test_script_name`: Unique name for each test
- `cleanup_test_script`: Automatic cleanup before/after tests
- Custom CLI options: `--shelly-host`, `--shelly-port`

## Test Execution Flow

For each validation test case:

1. **Load Script**: Read original JavaScript file
2. **Modify Variables**: Replace placeholders with valid values, set one variable to invalid
3. **Upload**: Create script on Shelly device, upload code in chunks
4. **Start**: Attempt to start the script
5. **Wait for Error**: Monitor script status (polls every 0.5s, timeout 3s)
6. **Verify**: Check error message contains expected variable name and "Variable:" prefix
7. **Cleanup**: Stop and delete test script (even if test fails)

## Test Markers

- `@pytest.mark.integration`: Tests requiring hardware (Shelly device)
- `@pytest.mark.smoke`: Quick baseline tests
- `@pytest.mark.order(n)`: Control test execution order

## Example Test Output

```
test/test_validation_power_ip.py::test_full_script_syntax_check PASSED [ 1%]
test/test_validation_power_ip.py::test_valid_configuration PASSED      [ 2%]
test/test_validation_power_ip.py::test_variable_validation[HOST_type] PASSED [ 3%]
✓ HOST with number instead of string: Variable: HOST (string) is required and not empty
test/test_validation_power_ip.py::test_variable_validation[HOST_constraint] PASSED [ 4%]
✓ HOST with empty string: Variable: HOST (string) is required and not empty
test/test_validation_power_ip.py::test_variable_validation[MAX_POWER_type] PASSED [ 5%]
✓ MAX_POWER with string: Variable: MAX_POWER (number) is required and above 0
...

========================== 288 passed in 987.84s (0:16:27) ==========================
```

## Performance

- **Single test**: ~2-3 seconds
- **Script test file**: ~1-2 minutes (20-30 tests)
- **Full suite**: ~16 minutes (288 tests)
- **Smoke tests only**: ~30-60 seconds (11 tests)

Tests run sequentially (not parallel) as they share one Shelly device.

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| `Connection refused` | Can't reach Shelly device | Verify with `curl http://192.168.66.171/rpc/Shelly.GetDeviceInfo` |
| `Module not found` | pytest not installed | Run `pip install -r requirements-test.txt` from tests/ |
| `Method not found` | Device doesn't support scripting | Use Shelly Gen2 device (Plus/Pro series) |
| Tests taking too long | Running full suite | Use `python -m pytest -m smoke` for quick tests |
| Script doesn't error | Validation not in script | Check script has validation block before `// === VALIDATION_END_TEST_MARKER ===` |
| Import errors after reorganization | Wrong working directory | Ensure you're in tests/ directory when running pytest |

## Safety

These tests are safe to run on production devices:

- ✓ Tests only create temporary scripts with `test_validation_` prefix
- ✓ All test scripts are automatically deleted after execution
- ✓ Tests use placeholder values (not real IPs/serials/passwords)
- ✓ Tests don't modify device configuration or operation
- ✓ Cleanup runs even if tests fail (via `cleanup_test_script` fixture)
- ✓ No data is written to actual devices (only validation errors tested)

## Adding New Tests

To add tests for a new script:

1. Create test file: `tests/test/test_validation_<script_name>.py`
2. Set `SCRIPT_PATH` to point to script (use `.parent.parent.parent` from test/):
   ```python
   SCRIPT_PATH = Path(__file__).parent.parent.parent / "folder" / "script.js"
   ```
3. Import helpers from tests package:
   ```python
   from tests.script_validator import ScriptVariableParser, ValidationTestCase
   from tests.script_test_helper import get_full_script_with_placeholders
   ```
4. Add syntax check test (order 1)
5. Add baseline smoke test
6. Add parameterized validation test cases

Example template:
```python
import pytest
from pathlib import Path
from tests.script_validator import ScriptVariableParser, ValidationTestCase
from tests.script_test_helper import get_full_script_with_placeholders

SCRIPT_PATH = Path(__file__).parent.parent.parent / "folder" / "script.js"

@pytest.mark.integration
@pytest.mark.order(1)
def test_full_script_syntax_check(shelly_client, cleanup_test_script):
    """Syntax check: Upload FULL original script."""
    script_code = get_full_script_with_placeholders(str(SCRIPT_PATH))
    # ... test implementation

@pytest.mark.integration
@pytest.mark.smoke
def test_valid_configuration(shelly_client, cleanup_test_script):
    """Baseline: Script starts with valid config."""
    # ... test implementation

@pytest.mark.integration
@pytest.mark.parametrize("test_case", [
    ValidationTestCase("VAR", "type", "description", invalid_value, "VAR"),
    # ... more test cases
])
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    """Test that invalid variable config causes expected error."""
    # ... test implementation
```

## Test Coverage Summary

**Status**: 11/11 scripts covered, 288 total tests

| Script | Test File | Tests | Status |
|--------|-----------|-------|--------|
| control_zendure_power_ip.js | test_validation_power_ip.py | 24 | ✓ |
| control_zendure_power_mac.js | test_validation_power_mac.py | 27 | ✓ |
| control_zendure_power_find_device.js | test_validation_power_find.py | 28 | ✓ |
| control_zendure_power_ip_beta.js | test_validation_power_ip_beta.py | 28 | ✓ |
| control_zendure_power_mac_beta.py | test_validation_power_mac_beta.py | 31 | ✓ |
| control_zendure_power_find_device_beta.js | test_validation_power_find_beta.py | 31 | ✓ |
| zendure_online_monitoring_ip.js | test_validation_monitoring_ip.py | 18 | ✓ |
| zendure_online_monitoring_mac.js | test_validation_monitoring_mac.py | 21 | ✓ |
| zendure_online_monitoring_find_device.js | test_validation_monitoring_find.py | 22 | ✓ |
| control_opendtu_power.js | test_validation_opendtu.py | 30 | ✓ |
| check_script_running.js | test_validation_watchdog.py | 10 | ✓ |

**Total**: 137 variables, 288 test cases across 11 scripts
