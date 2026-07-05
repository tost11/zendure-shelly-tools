# Variable Validation Testing Guide

## Quick Start

This project includes comprehensive automated tests to verify that variable validation works correctly in all Shelly scripts.

### Prerequisites

1. Python 3.7+ installed
2. Shelly Gen2 device accessible on your network (e.g., at 192.168.66.171)
3. Test dependencies installed

### Installation

```bash
# Install test dependencies
pip install -r requirements-test.txt
```

### Running Tests

```bash
# Set your Shelly device IP
export SHELLY_HOST=192.168.66.171

# Run all tests (takes 10-15 minutes, ~275 test cases)
pytest tests/ -v

# Run smoke tests only (fast, ~1 minute, 11 test cases)
pytest tests/ -m smoke -v

# Run tests for one script only
pytest tests/test_validation_power_ip.py -v

# Or use the convenience script
./run_validation_tests.sh smoke
```

## What Gets Tested

The tests verify that each script properly validates:

### Type Validation
- String variables reject numbers/booleans
- Number variables reject strings/booleans  
- Boolean variables reject strings/numbers
- Array variables reject non-arrays

### Constraint Validation
- Non-empty strings reject empty strings
- Positive numbers reject zero/negative values
- Minimum values (e.g., DATA_DURATION >= 5)
- Maximum values (e.g., RAMP_RANGE_PERCENT <= 100)
- Range validation (e.g., PORT 1-65535)

### Format Validation
- MAC addresses (AA:BB:CC:DD:EE:FF format)
- URLs (must start with http:// or https://)

### Logical Validation
- STOP_POWER <= STARTUP_POWER
- REVERSE_STOP_POWER <= REVERSE_STARTUP_POWER
- ONLINE_DEVICE_ID ≠ ONLINE_DEVICE_ID_SHELLY
- HOST XOR MAC (for OpenDTU)

## Test Structure

```
tests/
├── shelly_client.py              # Shelly API client
├── script_validator.py           # Script parser and test generator
├── conftest.py                   # pytest fixtures
├── test_validation_power_ip.py   # Tests for control_zendure_power_ip.js
├── test_validation_power_mac.py  # Tests for control_zendure_power_mac.js
├── test_validation_power_find.py # Tests for control_zendure_power_find_device.js
├── test_validation_power_ip_beta.py    # Tests for beta variant
└── ... (7 more test files for remaining scripts)
```

## Test Progress

Current status: **5 of 11** test files created

✓ Completed:
- control_zendure_power_ip.js (24 tests)
- control_zendure_power_mac.js (27 tests)
- control_zendure_power_find_device.js (28 tests)
- control_zendure_power_ip_beta.js (28 tests)
- zendure_online_monitoring_ip.js (18 tests)

○ Remaining:
- control_zendure_power_mac_beta.js
- control_zendure_power_find_device_beta.js
- zendure_online_monitoring_mac.js
- zendure_online_monitoring_find_device.js
- control_opendtu_power.js
- check_script_running.js

**Total:** 137 variables, 275 test cases across 11 scripts

Run `python tests/test_summary.py --check` for current status.

## How Tests Work

1. **Upload Script**: Test uploads a modified script to your Shelly device
2. **Invalid Value**: One variable is set to an invalid value
3. **Start Script**: Test attempts to start the script
4. **Wait for Error**: Test monitors script status for validation error
5. **Verify Error**: Checks that error message mentions the variable name
6. **Cleanup**: Script is stopped and deleted

All test scripts have `test_validation_` prefix and are automatically cleaned up.

## Example Test Output

```
tests/test_validation_power_ip.py::test_valid_configuration PASSED     [  1%]
tests/test_validation_power_ip.py::test_variable_validation[HOST_type] PASSED [  2%]
tests/test_validation_power_ip.py::test_variable_validation[HOST_constraint] PASSED [  3%]
tests/test_validation_power_ip.py::test_variable_validation[MAX_POWER_type] PASSED [  4%]
tests/test_validation_power_ip.py::test_variable_validation[MAX_POWER_constraint] PASSED [  5%]
...
✓ HOST with number instead of string: Variable: HOST (string) is required and not empty
✓ HOST with empty string: Variable: HOST (string) is required and not empty
✓ MAX_POWER with string instead of number: Variable: MAX_POWER (number) is required and above 0
...

========================== 24 passed in 48.23s ==========================
```

## Running Individual Tests

```bash
# Test one specific variable validation
pytest tests/test_validation_power_ip.py::test_variable_validation[HOST_type] -v

# Test just the baseline (smoke test)
pytest tests/test_validation_power_ip.py::test_valid_configuration -v

# Stop on first failure (for debugging)
pytest tests/ -x -v

# Show detailed output
pytest tests/ -vv --tb=long
```

## Troubleshooting

### Can't connect to Shelly device
```
Failed to call Script.List: Connection refused
```
**Solution:** Verify device is reachable:
```bash
curl http://192.168.66.171/rpc/Shelly.GetDeviceInfo
```

### Tests taking too long
```
Test suite running for > 20 minutes
```
**Solution:** Run smoke tests only:
```bash
pytest tests/ -m smoke
```

### Script doesn't error as expected
```
Expected validation error for HOST, but script started successfully
```
**Solution:** Check that validation was actually added to the script. Read the script file and verify the validation block exists.

## Safety

These tests are safe to run on production devices:
- Tests only create temporary scripts with `test_validation_` prefix
- All test scripts are automatically deleted after execution
- Tests use placeholder values (not real IPs/serials)
- Tests don't affect device configuration or operation
- Cleanup happens even if tests fail

## Adding More Tests

To add tests for remaining scripts, copy an existing test file and modify:

```python
# 1. Set script path
SCRIPT_PATH = Path(__file__).parent.parent / "folder" / "script.js"

# 2. Update placeholder values in test_valid_configuration
modified_script = modified_script.replace(
    'let VAR = undefined', 'let VAR = "valid-value"'
)

# 3. Add test cases in @pytest.mark.parametrize
ValidationTestCase("VAR_NAME", "type", "description", invalid_value, "VAR_NAME"),
```

## CI/CD Integration

To run in CI/CD pipelines:

```yaml
# GitHub Actions example
- name: Run validation tests
  env:
    SHELLY_HOST: ${{ secrets.SHELLY_TEST_DEVICE_IP }}
  run: |
    pip install -r requirements-test.txt
    pytest tests/ -v --maxfail=10
```

## Performance

- **Single test:** ~2-3 seconds
- **Script test file:** ~1-2 minutes (20-30 tests)
- **Full suite:** ~10-15 minutes (275 tests)
- **Smoke tests only:** ~30-60 seconds (11 tests)

Run smoke tests frequently, full suite less often.
