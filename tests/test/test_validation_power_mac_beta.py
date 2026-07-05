import pytest
import time
from pathlib import Path
from tests.script_validator import ScriptVariableParser, ValidationTestCase
from tests.script_test_helper import get_full_script_with_placeholders


SCRIPT_PATH = Path(__file__).parent.parent.parent / "zendure_power_control" / "control_zendure_power_mac_beta.js"
SCRIPT_NAME = "test_validation_power_mac_beta"


@pytest.mark.integration
@pytest.mark.order(1)
def test_full_script_syntax_check(shelly_client, cleanup_test_script):
    """Syntax check: Upload and start FULL original script."""
    script_code = get_full_script_with_placeholders(str(SCRIPT_PATH))
    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)
        time.sleep(2)
        status = shelly_client.get_status(script_id)
        error_msg = status.get("error_msg", "")

        syntax_indicators = ["parse_error", "syntax_error", "unexpected token", "Uncaught SyntaxError"]
        acceptable_errors = ["Variable:", "HTTP.GET", "EM.GetStatus", "WiFi.ListAPClients", "not available", "is not defined"]

        has_syntax_error = False
        if error_msg:
            if any(indicator in error_msg.lower() for indicator in syntax_indicators):
                if not any(acceptable in error_msg for acceptable in acceptable_errors):
                    has_syntax_error = True

        assert not has_syntax_error, f"Syntax error detected: {error_msg}"
        print(f"✓ Full script syntax check passed")
        if error_msg:
            print(f"  Note: Runtime/validation error is acceptable: {error_msg[:100]}")
    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
@pytest.mark.smoke
def test_valid_configuration(shelly_client, cleanup_test_script):
    """Baseline test: Script should start with valid configuration."""
    parser = ScriptVariableParser(str(SCRIPT_PATH))

    modified_script = parser.script_content
    modified_script = modified_script.replace(
        'let MAC = undefined',
        'let MAC = "AA:BB:CC:DD:EE:FF"'
    )
    modified_script = modified_script.replace(
        'let SERIAL = undefined',
        'let SERIAL = "TEST123ABC"'
    )

    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)

    try:
        shelly_client.start_script(script_id)
        time.sleep(1)

        status = shelly_client.get_status(script_id)
        errors = status.get("errors", [])
        if errors:
            error_msg = errors[0] if isinstance(errors, list) else str(errors)
            assert "Variable:" not in error_msg, f"Unexpected validation error: {error_msg}"
    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
@pytest.mark.parametrize("test_case", [
    # All base validation tests
    ValidationTestCase("MAC", "type", "MAC with number", 12345, "MAC"),
    ValidationTestCase("MAC", "constraint", "MAC with empty string", '""', "MAC"),
    ValidationTestCase("SERIAL", "type", "SERIAL with number", 12345, "SERIAL"),
    ValidationTestCase("SERIAL", "constraint", "SERIAL with empty string", '""', "SERIAL"),
    ValidationTestCase("MAX_POWER", "type", "MAX_POWER with string", '"invalid"', "MAX_POWER"),
    ValidationTestCase("MAX_POWER", "constraint", "MAX_POWER with zero", 0, "MAX_POWER"),
    ValidationTestCase("MAX_POWER_REVERSE", "type", "MAX_POWER_REVERSE with string", '"invalid"', "MAX_POWER_REVERSE"),
    ValidationTestCase("MAX_POWER_REVERSE", "constraint", "MAX_POWER_REVERSE with zero", 0, "MAX_POWER_REVERSE"),
    ValidationTestCase("REVERSE", "type", "REVERSE with string", '"true"', "REVERSE"),
    ValidationTestCase("STARTUP_POWER", "type", "STARTUP_POWER with string", '"invalid"', "STARTUP_POWER"),
    ValidationTestCase("STARTUP_POWER", "constraint", "STARTUP_POWER with negative", -10, "STARTUP_POWER"),
    ValidationTestCase("STOP_POWER", "type", "STOP_POWER with string", '"invalid"', "STOP_POWER"),
    ValidationTestCase("STOP_POWER", "constraint", "STOP_POWER with negative", -10, "STOP_POWER"),
    ValidationTestCase("STOP_POWER", "logic", "STOP_POWER > STARTUP_POWER", 50, "STOP_POWER"),
    ValidationTestCase("REVERSE_STARTUP_POWER", "type", "REVERSE_STARTUP_POWER with string", '"invalid"', "REVERSE_STARTUP_POWER"),
    ValidationTestCase("REVERSE_STARTUP_POWER", "constraint", "REVERSE_STARTUP_POWER negative", -10, "REVERSE_STARTUP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "type", "REVERSE_STOP_POWER with string", '"invalid"', "REVERSE_STOP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "constraint", "REVERSE_STOP_POWER negative", -10, "REVERSE_STOP_POWER"),
    ValidationTestCase("REVERSE_STOP_POWER", "logic", "REVERSE_STOP_POWER > REVERSE_STARTUP_POWER", 50, "REVERSE_STOP_POWER"),
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "type", "INTERVAL_RUN_MAIN_SCRIPT with string", '"invalid"', "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "constraint", "INTERVAL_RUN_MAIN_SCRIPT below minimum", 4, "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "type", "INTERVAL_RESOLVE_MAC with string", '"invalid"', "INTERVAL_RESOLVE_MAC"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "constraint", "INTERVAL_RESOLVE_MAC zero or negative", 0, "INTERVAL_RESOLVE_MAC"),
    # Beta-specific: Ramp feature validation
    ValidationTestCase("ENABLE_BATTERY_RAMP", "type", "ENABLE_BATTERY_RAMP with string", '"true"', "ENABLE_BATTERY_RAMP"),
    ValidationTestCase("RAMP_RANGE_PERCENT", "type", "RAMP_RANGE_PERCENT with string", '"invalid"', "RAMP_RANGE_PERCENT"),
    ValidationTestCase("RAMP_RANGE_PERCENT", "constraint", "RAMP_RANGE_PERCENT with negative", -10, "RAMP_RANGE_PERCENT"),
    ValidationTestCase("RAMP_RANGE_PERCENT", "constraint", "RAMP_RANGE_PERCENT above 100", 101, "RAMP_RANGE_PERCENT"),
    ValidationTestCase("RAMP_MIN_POWER", "type", "RAMP_MIN_POWER with string", '"invalid"', "RAMP_MIN_POWER"),
    ValidationTestCase("RAMP_MIN_POWER", "constraint", "RAMP_MIN_POWER with negative", -10, "RAMP_MIN_POWER"),
    # DEBUG
    ValidationTestCase("DEBUG", "type", "DEBUG with string", '"true"', "DEBUG"),
], ids=lambda tc: f"{tc.variable_name}_{tc.test_type}")
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    """Test that invalid variable configuration causes expected error."""
    parser = ScriptVariableParser(str(SCRIPT_PATH))

    modified_script = parser.script_content
    modified_script = modified_script.replace(
        'let MAC = undefined',
        'let MAC = "AA:BB:CC:DD:EE:FF"'
    )
    modified_script = modified_script.replace(
        'let SERIAL = undefined',
        'let SERIAL = "TEST123ABC"'
    )

    temp_parser = ScriptVariableParser.__new__(ScriptVariableParser)
    temp_parser.script_content = modified_script
    modified_script = temp_parser.modify_variable(test_case.variable_name, test_case.invalid_value)

    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)

    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        assert error_msg is not None, f"Expected validation error for {test_case.variable_name}"
        assert test_case.variable_name in error_msg, f"Expected '{test_case.variable_name}' in error"
        assert "Variable:" in error_msg, f"Expected validation error format"

        print(f"✓ {test_case.description}: {error_msg[:100]}")
    finally:
        shelly_client.stop_script(script_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
