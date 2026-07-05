import pytest
import time
from pathlib import Path
from tests.script_validator import ScriptVariableParser, ValidationTestCase
from tests.script_test_helper import get_full_script_with_placeholders


SCRIPT_PATH = Path(__file__).parent.parent.parent / "zendure_online_monitoring" / "zendure_online_monitoring_mac.js"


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
    modified_script = parser.script_content.replace(
        'let MAC = undefined', 'let MAC = "AA:BB:CC:DD:EE:FF"'
    ).replace(
        'let SERIAL = undefined', 'let SERIAL = "TEST123"'
    ).replace(
        'let ONLINE_SYSTEM_ID = undefined', 'let ONLINE_SYSTEM_ID = "test-system"'
    ).replace(
        'let ONLINE_CLIENT_TOKEN = undefined', 'let ONLINE_CLIENT_TOKEN = "test-token"'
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
    ValidationTestCase("MAC", "type", "MAC with number", 12345, "MAC"),
    ValidationTestCase("MAC", "constraint", "MAC empty", '""', "MAC"),
    ValidationTestCase("SERIAL", "type", "SERIAL with number", 12345, "SERIAL"),
    ValidationTestCase("SERIAL", "constraint", "SERIAL empty", '""', "SERIAL"),
    ValidationTestCase("DATA_DURATION", "type", "DATA_DURATION with string", '"invalid"', "DATA_DURATION"),
    ValidationTestCase("DATA_DURATION", "constraint", "DATA_DURATION below 5", 4, "DATA_DURATION"),
    ValidationTestCase("ONLINE_DEVICE_ID", "type", "ONLINE_DEVICE_ID with string", '"invalid"', "ONLINE_DEVICE_ID"),
    ValidationTestCase("ONLINE_DEVICE_ID", "constraint", "ONLINE_DEVICE_ID zero", 0, "ONLINE_DEVICE_ID"),
    ValidationTestCase("ONLINE_DEVICE_ID_SHELLY", "type", "ONLINE_DEVICE_ID_SHELLY with string", '"invalid"', "ONLINE_DEVICE_ID_SHELLY"),
    ValidationTestCase("ONLINE_DEVICE_ID_SHELLY", "constraint", "ONLINE_DEVICE_ID_SHELLY zero", 0, "ONLINE_DEVICE_ID_SHELLY"),
    ValidationTestCase("ONLINE_DEVICE_ID", "logic", "ONLINE_DEVICE_ID same as SHELLY", 2, "ONLINE_DEVICE_ID"),
    ValidationTestCase("ONLINE_SYSTEM_ID", "type", "ONLINE_SYSTEM_ID with number", 12345, "ONLINE_SYSTEM_ID"),
    ValidationTestCase("ONLINE_SYSTEM_ID", "constraint", "ONLINE_SYSTEM_ID empty", '""', "ONLINE_SYSTEM_ID"),
    ValidationTestCase("ONLINE_URL_1", "type", "ONLINE_URL_1 with number", 12345, "ONLINE_URL_1"),
    ValidationTestCase("ONLINE_URL_1", "format", "ONLINE_URL_1 without protocol", '"invalid-url.com"', "ONLINE_URL_1"),
    ValidationTestCase("ONLINE_CLIENT_TOKEN", "type", "ONLINE_CLIENT_TOKEN with number", 12345, "ONLINE_CLIENT_TOKEN"),
    ValidationTestCase("ONLINE_CLIENT_TOKEN", "constraint", "ONLINE_CLIENT_TOKEN empty", '""', "ONLINE_CLIENT_TOKEN"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "type", "INTERVAL_RESOLVE_MAC with string", '"invalid"', "INTERVAL_RESOLVE_MAC"),
    ValidationTestCase("INTERVAL_RESOLVE_MAC", "constraint", "INTERVAL_RESOLVE_MAC zero or negative", 0, "INTERVAL_RESOLVE_MAC"),
    ValidationTestCase("DEBUG", "type", "DEBUG with string", '"true"', "DEBUG"),
], ids=lambda tc: f"{tc.variable_name}_{tc.test_type}")
def test_variable_validation(shelly_client, cleanup_test_script, test_case):
    """Test that invalid variable configuration causes expected error."""
    parser = ScriptVariableParser(str(SCRIPT_PATH))
    modified_script = parser.script_content.replace(
        'let MAC = undefined', 'let MAC = "AA:BB:CC:DD:EE:FF"'
    ).replace(
        'let SERIAL = undefined', 'let SERIAL = "TEST123"'
    ).replace(
        'let ONLINE_SYSTEM_ID = undefined', 'let ONLINE_SYSTEM_ID = "test-system"'
    ).replace(
        'let ONLINE_CLIENT_TOKEN = undefined', 'let ONLINE_CLIENT_TOKEN = "test-token"'
    )

    temp_parser = ScriptVariableParser.__new__(ScriptVariableParser)
    temp_parser.script_content = modified_script
    modified_script = temp_parser.modify_variable(test_case.variable_name, test_case.invalid_value)

    script_id = shelly_client.create_and_upload(cleanup_test_script, modified_script)
    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)
        assert error_msg is not None, f"Expected validation error for {test_case.variable_name}"
        assert test_case.variable_name in error_msg
        assert "Variable:" in error_msg
        print(f"✓ {test_case.description}")
    finally:
        shelly_client.stop_script(script_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
