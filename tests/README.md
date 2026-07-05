# Variable Validation Tests

Automated tests to verify that variable validation logic works correctly in all Shelly scripts.

## Overview

These tests upload scripts to a real Shelly device, attempt to start them with invalid configurations, and verify that validation errors are correctly reported.

## Prerequisites

1. **Shelly Gen2 Device**: A Shelly device with scripting support (e.g., Shelly Plus 1, Pro series)
2. **Network Access**: The device must be accessible via HTTP
3. **Python 3.7+**: For running pytest

## Setup

1. Install test dependencies:
```bash
pip install -r requirements-test.txt
```

2. Configure Shelly device IP (one of):
   - Set environment variable: `export SHELLY_HOST=192.168.66.171`
   - Create `.env` file (copy from `.env.example`)
   - Pass as command line argument: `--shelly-host=192.168.66.171`

## Running Tests

### Run all tests
```bash
pytest tests/
```

### Run tests for specific script
```bash
pytest tests/test_validation_power_ip.py
```

### Run only smoke tests (baseline valid configuration tests)
```bash
pytest tests/ -m smoke
```

### Run with custom Shelly host
```bash
pytest tests/ --shelly-host=192.168.1.100
```

### Stop after first failure (fast debugging)
```bash
pytest tests/ -x
```

### Run with detailed output
```bash
pytest tests/ -vv
```

## Test Structure

Each test file corresponds to one script:

- `test_validation_power_ip.py` → `control_zendure_power_ip.js`
- `test_validation_power_mac.py` → `control_zendure_power_mac.js`
- `test_validation_power_find.py` → `control_zendure_power_find_device.js`
- `test_validation_power_ip_beta.py` → `control_zendure_power_ip_beta.js`
- etc.

### Test Types

1. **Smoke Test** (`test_valid_configuration`):
   - Verifies script starts with valid placeholder values
   - Quick sanity check
   - Run with `-m smoke`

2. **Validation Tests** (`test_variable_validation`):
   - Parameterized tests for each variable
   - Tests invalid types, constraints, formats, and logic
   - Verifies error messages contain variable names

## Test Case Categories

### Type Validation
- String variable with number value
- Number variable with string value
- Boolean variable with string value

### Constraint Validation
- Empty strings
- Negative numbers where positive required
- Values below minimum (e.g., `DATA_DURATION < 5`)
- Values above maximum (e.g., `RAMP_RANGE_PERCENT > 100`)
- Port out of range (0 or > 65535)

### Format Validation
- MAC address format (wrong length, invalid characters, missing colons)
- URL format (missing http:// or https://)

### Logical Validation
- `STOP_POWER > STARTUP_POWER`
- `REVERSE_STOP_POWER > REVERSE_STARTUP_POWER`
- `ONLINE_DEVICE_ID == ONLINE_DEVICE_ID_SHELLY`
- HOST and MAC mutual exclusion (OpenDTU script)

## Helper Modules

### `shelly_client.py`
Provides `ShellyScriptClient` class for interacting with Shelly Gen2 RPC API:
- Create, upload, start, stop, delete scripts
- Get script status and errors
- Cleanup test scripts

### `script_validator.py`
Provides `ScriptVariableParser` class for:
- Parsing JavaScript scripts to extract variables
- Generating test cases from validation rules
- Modifying variable values for testing

### `conftest.py`
pytest fixtures:
- `shelly_client`: Shared client instance
- `test_script_name`: Unique name for each test
- `cleanup_test_script`: Automatic cleanup before/after tests

## Test Execution Flow

For each test case:

1. **Load Script**: Read original script file
2. **Modify Variables**: Replace placeholder values with test values
3. **Upload**: Create script on device and upload modified code
4. **Start**: Attempt to start the script
5. **Wait for Error**: Monitor script status for validation error
6. **Verify**: Check that error message contains expected variable name
7. **Cleanup**: Stop and delete test script

## Troubleshooting

### Connection Errors
```
Failed to call Script.List: Connection refused
```
**Solution**: Check that `SHELLY_HOST` is correct and device is reachable:
```bash
curl http://192.168.66.171/rpc/Shelly.GetDeviceInfo
```

### Script Not Stopping
```
Script still running after 5 seconds
```
**Solution**: Some validation errors may not be detected immediately. The test will timeout and report this.

### Permission Errors
```
RPC error: {'code': -32601, 'message': 'Method not found'}
```
**Solution**: Ensure your Shelly device supports scripting (Gen2 devices only).

## Adding New Tests

To add tests for a new script:

1. Create test file: `tests/test_validation_<script_name>.py`
2. Set `SCRIPT_PATH` to point to the script file
3. Copy test structure from existing test file
4. Add parameterized test cases for all variables

Example:
```python
SCRIPT_PATH = Path(__file__).parent.parent / "folder" / "script.js"

@pytest.mark.parametrize("test_case", [
    ValidationTestCase("VAR_NAME", "type", "description", invalid_value, "VAR_NAME"),
    # ... more test cases
])
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    # Test implementation
```

## CI/CD Integration

To run tests in CI/CD:

1. Ensure Shelly device is accessible from CI environment
2. Set `SHELLY_HOST` environment variable
3. Run: `pytest tests/ --maxfail=5`

Example GitHub Actions:
```yaml
- name: Run validation tests
  env:
    SHELLY_HOST: ${{ secrets.SHELLY_TEST_DEVICE_IP }}
  run: pytest tests/ -v
```

## Performance

- **Single Test**: ~2-3 seconds (upload + start + wait for error)
- **Full Suite**: ~10-15 minutes (500-1000 test cases across 11 scripts)
- **Smoke Tests Only**: ~30-60 seconds (11 baseline tests)

## Safety

These tests are safe to run on production devices:
- Tests create temporary scripts with `test_validation_` prefix
- All test scripts are cleaned up after execution
- Scripts use placeholder values (not real device IPs/serials)
- Tests don't affect device operation or configuration
- Cleanup runs even if tests fail

## Notes

- Tests must run sequentially (not in parallel) as they share one device
- Each test gets a unique script name to avoid conflicts
- Test scripts are automatically deleted before and after each test
- Error messages are validated to ensure proper validation implementation
