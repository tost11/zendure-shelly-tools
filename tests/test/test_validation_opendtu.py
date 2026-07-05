import pytest
import time
from pathlib import Path
from tests.script_validator import ScriptVariableParser, ValidationTestCase
from tests.script_test_helper import get_full_script_with_placeholders


SCRIPT_PATH = Path(__file__).parent.parent.parent / "opendtu_power_control" / "control_opendtu_power.js"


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
    # HOST/MAC validation
    ValidationTestCase("HOST", "logic", "HOST and MAC both set", '"192.168.1.1"', "HOST"),
    ValidationTestCase("HOST", "type", "HOST with number", 12345, "HOST"),
    ValidationTestCase("PORT", "type", "PORT with string", '"invalid"', "PORT"),
    ValidationTestCase("PORT", "constraint", "PORT with zero", 0, "PORT"),
    ValidationTestCase("PORT", "constraint", "PORT above 65535", 70000, "PORT"),
    # Inverter configuration
    ValidationTestCase("INVERTER_SERIAL", "type", "INVERTER_SERIAL with number", 12345, "INVERTER_SERIAL"),
    ValidationTestCase("INVERTER_SERIAL", "constraint", "INVERTER_SERIAL empty", '""', "INVERTER_SERIAL"),
    ValidationTestCase("INVERTER_MANUFACTURER", "type", "INVERTER_MANUFACTURER with number", 12345, "INVERTER_MANUFACTURER"),
    ValidationTestCase("MAX_INVERTER_POWER", "type", "MAX_INVERTER_POWER with string", '"invalid"', "MAX_INVERTER_POWER"),
    ValidationTestCase("MAX_INVERTER_POWER", "constraint", "MAX_INVERTER_POWER zero", 0, "MAX_INVERTER_POWER"),
    ValidationTestCase("MAX_LIMIT_WATT", "type", "MAX_LIMIT_WATT with string", '"invalid"', "MAX_LIMIT_WATT"),
    ValidationTestCase("MAX_LIMIT_WATT", "constraint", "MAX_LIMIT_WATT negative", -10, "MAX_LIMIT_WATT"),
    ValidationTestCase("MIN_LIMIT_PERCENTAGE", "type", "MIN_LIMIT_PERCENTAGE with string", '"invalid"', "MIN_LIMIT_PERCENTAGE"),
    ValidationTestCase("MIN_LIMIT_PERCENTAGE", "constraint", "MIN_LIMIT_PERCENTAGE negative", -1, "MIN_LIMIT_PERCENTAGE"),
    ValidationTestCase("MIN_LIMIT_PERCENTAGE", "constraint", "MIN_LIMIT_PERCENTAGE above 100", 101, "MIN_LIMIT_PERCENTAGE"),
    # Timeouts
    ValidationTestCase("TIMEOUT_RESEND_LIMIT", "type", "TIMEOUT_RESEND_LIMIT with string", '"invalid"', "TIMEOUT_RESEND_LIMIT"),
    ValidationTestCase("TIMEOUT_RESEND_LIMIT", "constraint", "TIMEOUT_RESEND_LIMIT zero", 0, "TIMEOUT_RESEND_LIMIT"),
    ValidationTestCase("TIMEOUT_DEVICE_UNREACHABLE", "type", "TIMEOUT_DEVICE_UNREACHABLE with string", '"invalid"', "TIMEOUT_DEVICE_UNREACHABLE"),
    ValidationTestCase("TIMEOUT_DEVICE_UNREACHABLE", "constraint", "TIMEOUT_DEVICE_UNREACHABLE zero", 0, "TIMEOUT_DEVICE_UNREACHABLE"),
    # Intervals
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "type", "INTERVAL_RUN_MAIN_SCRIPT with string", '"invalid"', "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("INTERVAL_RUN_MAIN_SCRIPT", "constraint", "INTERVAL_RUN_MAIN_SCRIPT below 5", 4, "INTERVAL_RUN_MAIN_SCRIPT"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "type", "INTERVAL_RESOLVE_MAC with string", '"invalid"', "INTERVAL_RESOLVE_MAC"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "constraint", "INTERVAL_RESOLVE_MAC zero", 0, "INTERVAL_RESOLVE_MAC"),
    ValidationTestCase("INTERVAL_FETCH_CURRENT_LIMIT", "type", "INTERVAL_FETCH_CURRENT_LIMIT with string", '"invalid"', "INTERVAL_FETCH_CURRENT_LIMIT"),
    ValidationTestCase("INTERVAL_FETCH_CURRENT_LIMIT", "constraint", "INTERVAL_FETCH_CURRENT_LIMIT zero", 0, "INTERVAL_FETCH_CURRENT_LIMIT"),
    # INPUT_DEVIDER
    ValidationTestCase("INPUT_DEVIDER", "type", "INPUT_DEVIDER with string", '"invalid"', "INPUT_DEVIDER"),
    ValidationTestCase("INPUT_DEVIDER", "constraint", "INPUT_DEVIDER zero", 0, "INPUT_DEVIDER"),
    ValidationTestCase("INPUT_DEVIDER", "constraint", "INPUT_DEVIDER above 1", 1.5, "INPUT_DEVIDER"),
    # DEBUG
    ValidationTestCase("DEBUG", "type", "DEBUG with string", '"true"', "DEBUG"),
], ids=lambda tc: f"{tc.variable_name}_{tc.test_type}")
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    """Test that invalid variable configuration causes expected error."""
    parser = ScriptVariableParser(str(SCRIPT_PATH))
    modified_script = parser.script_content

    # Special handling for HOST/MAC logic test
    if test_case.variable_name == "HOST" and test_case.test_type == "logic":
        # Set both HOST and MAC to trigger validation error
        modified_script = modified_script.replace(
            'let HOST = "192.168.178.2"',
            'let HOST = "192.168.1.1"'
        )
        modified_script = modified_script.replace(
            'let MAC = ""',
            'let MAC = "AA:BB:CC:DD:EE:FF"'
        )
    else:
        temp_parser = ScriptVariableParser.__new__(ScriptVariableParser)
        temp_parser.script_content = modified_script
        modified_script = temp_parser.modify_variable(test_case.variable_name, test_case.invalid_value)

    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)
    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)
        assert error_msg is not None, f"Expected validation error for {test_case.variable_name}"
        assert test_case.variable_name in error_msg or (test_case.test_type == "logic" and "MAC" in error_msg)
        assert "Variable:" in error_msg
        print(f"✓ {test_case.description}")
    finally:
        shelly_client.stop_script(script_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
