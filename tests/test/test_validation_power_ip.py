import pytest
import time
import os
from pathlib import Path
from tests.script_validator import ScriptVariableParser, ValidationTestCase


# Script configuration
SCRIPT_PATH = Path(__file__).parent.parent.parent / "zendure_power_control" / "control_zendure_power_ip.js"
SCRIPT_NAME = "test_validation_power_ip"


@pytest.fixture(scope="module")
def parser():
    """Create script parser"""
    return ScriptVariableParser(str(SCRIPT_PATH))


@pytest.fixture(scope="module")
def test_cases(parser):
    """Generate all test cases for this script"""
    return parser.generate_test_cases()


@pytest.mark.integration
@pytest.mark.smoke
def test_valid_configuration(shelly_client, cleanup_test_script):
    """
    Baseline test: Script should start successfully with valid configuration.
    This uses placeholder values that pass validation.
    """
    parser = ScriptVariableParser(str(SCRIPT_PATH))

    # Modify script with valid placeholder values
    modified_script = parser.script_content
    modified_script = parser.modify_variable("HOST", '"192.168.1.1"')
    modified_script = ScriptVariableParser.__new__(ScriptVariableParser)
    modified_script.script_content = parser.modify_variable("HOST", '"192.168.1.1"')
    modified_script = modified_script.script_content.replace(
        'let HOST = undefined',
        'let HOST = "192.168.1.1"'
    )
    modified_script = modified_script.replace(
        'let SERIAL = undefined',
        'let SERIAL = "TEST123ABC"'
    )

    # Create and upload script
    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)

    # Start script
    try:
        shelly_client.start_script(script_id)

        # Wait a moment for script to initialize
        time.sleep(1)

        # Check status
        status = shelly_client.get_status(script_id)

        # Script should be running or have stopped gracefully (not due to validation error)
        errors = status.get("errors", [])
        if errors:
            error_msg = errors[0] if isinstance(errors, list) else str(errors)
            # Should not be a validation error
            assert "Variable:" not in error_msg, f"Unexpected validation error with valid config: {error_msg}"

    finally:
        # Stop and clean up
        shelly_client.stop_script(script_id)


@pytest.mark.integration
@pytest.mark.parametrize("test_case", [
    ValidationTestCase("HOST", "type", "HOST with number instead of string", 12345, "HOST"),
    ValidationTestCase("HOST", "constraint", "HOST with empty string", '""', "HOST"),
    ValidationTestCase("SERIAL", "type", "SERIAL with number instead of string", 12345, "SERIAL"),
    ValidationTestCase("SERIAL", "constraint", "SERIAL with empty string", '""', "SERIAL"),
    ValidationTestCase("MAX_POWER", "type", "MAX_POWER with string instead of number", '"invalid"', "MAX_POWER"),
    ValidationTestCase("MAX_POWER", "constraint", "MAX_POWER with zero", 0, "MAX_POWER"),
    ValidationTestCase("MAX_POWER", "constraint", "MAX_POWER with negative", -100, "MAX_POWER"),
    ValidationTestCase("MAX_POWER_REVERSE", "type", "MAX_POWER_REVERSE with string", '"invalid"', "MAX_POWER_REVERSE"),
    ValidationTestCase("MAX_POWER_REVERSE", "constraint", "MAX_POWER_REVERSE with zero", 0, "MAX_POWER_REVERSE"),
    ValidationTestCase("REVERSE", "type", "REVERSE with string instead of boolean", '"true"', "REVERSE"),
    ValidationTestCase("STARTUP_POWER", "type", "STARTUP_POWER with string", '"invalid"', "STARTUP_POWER"),
    ValidationTestCase("STARTUP_POWER", "constraint", "STARTUP_POWER with negative", -10, "STARTUP_POWER"),
    ValidationTestCase("STOP_POWER", "type", "STOP_POWER with string", '"invalid"', "STOP_POWER"),
    ValidationTestCase("STOP_POWER", "constraint", "STOP_POWER with negative", -10, "STOP_POWER"),
    ValidationTestCase("STOP_POWER", "logic", "STOP_POWER greater than STARTUP_POWER", 50, "STOP_POWER"),
    ValidationTestCase("REVERSE_STARTUP_POWER", "type", "REVERSE_STARTUP_POWER with string", '"invalid"', "REVERSE_STARTUP_POWER"),
    ValidationTestCase("REVERSE_STARTUP_POWER", "constraint", "REVERSE_STARTUP_POWER negative", -10, "REVERSE_STARTUP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "type", "REVERSE_STOP_POWER with string", '"invalid"', "REVERSE_STOP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "constraint", "REVERSE_STOP_POWER negative", -10, "REVERSE_STOP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "logic", "REVERSE_STOP_POWER > REVERSE_STARTUP_POWER", 50, "REVERSE_STOP_POWER"),
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "type", "INTERVAL_RUN_MAIN_SCRIPT with string", '"invalid"', "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "constraint", "INTERVAL_RUN_MAIN_SCRIPT below minimum", 4, "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("DEBUG", "type", "DEBUG with string instead of boolean", '"true"', "DEBUG"),
], ids=lambda tc: f"{tc.variable_name}_{tc.test_type}_{tc.description.replace(' ', '_')[:40]}")
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    """
    Test that invalid variable configuration causes expected error.

    This test uploads a script with one invalid variable value and verifies:
    1. The script fails to start or stops with an error
    2. The error message mentions the specific variable name
    """
    parser = ScriptVariableParser(str(SCRIPT_PATH))

    # Start with valid baseline
    modified_script = parser.script_content
    modified_script = modified_script.replace(
        'let HOST = undefined',
        'let HOST = "192.168.1.1"'
    )
    modified_script = modified_script.replace(
        'let SERIAL = undefined',
        'let SERIAL = "TEST123ABC"'
    )

    # Now apply the invalid value for the test case
    temp_parser = ScriptVariableParser.__new__(ScriptVariableParser)
    temp_parser.script_content = modified_script
    modified_script = temp_parser.modify_variable(test_case.variable_name, test_case.invalid_value)

    # Create and upload script
    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)

    try:
        # Try to start script
        shelly_client.start_script(script_id)

        # Wait for error
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        # Verify we got an error
        assert error_msg is not None, f"Expected validation error for {test_case.variable_name}, but script started successfully"

        # Verify error message contains the variable name
        assert test_case.variable_name in error_msg, \
            f"Expected error message to contain '{test_case.variable_name}', but got: {error_msg}"

        # Verify error message contains "Variable:"
        assert "Variable:" in error_msg, \
            f"Expected validation error format with 'Variable:', but got: {error_msg}"

        print(f"✓ {test_case.description}: {error_msg[:100]}")

    finally:
        # Clean up
        shelly_client.stop_script(script_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
