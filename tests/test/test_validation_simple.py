"""
Simple validation test that verifies variable validation without running full script logic.

This test uses the VALIDATION_END_TEST_MARKER to extract only the configuration and validation
portion of the script, avoiding the complex logic that requires Shelly hardware interactions.
"""

import pytest
import time
from pathlib import Path
from tests.script_test_helper import get_test_script_base, get_full_script_with_placeholders, modify_variable_in_script


SCRIPT_PATH = Path(__file__).parent.parent.parent / "zendure_power_control" / "control_zendure_power_ip.js"


@pytest.mark.integration
@pytest.mark.order(1)
def test_full_script_syntax_check(shelly_client, cleanup_test_script):
    """
    Syntax check: Upload and start FULL original script.

    This verifies the original script has no JavaScript syntax errors.
    Runtime errors are acceptable (e.g., missing Shelly hardware features).
    """
    # Get full script with valid placeholders
    script_code = get_full_script_with_placeholders(str(SCRIPT_PATH))

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        # Attempt to start - syntax errors will fail here
        shelly_client.start_script(script_id)

        # Wait briefly for script to initialize
        time.sleep(2)

        # Get status
        status = shelly_client.get_status(script_id)

        # Check for SYNTAX errors only
        error_msg = status.get("error_msg", "")

        # Syntax errors we care about
        syntax_indicators = [
            "parse_error",
            "syntax_error",
            "unexpected token",
            "Uncaught SyntaxError",
        ]

        # Runtime/validation errors are OK
        acceptable_errors = [
            "Variable:",           # Validation error (means validation works!)
            "HTTP.GET",            # Missing Shelly feature
            "EM.GetStatus",        # Missing Shelly feature
            "WiFi.ListAPClients",  # Missing Shelly feature
            "not available",       # Generic feature not available
            "is not defined",      # Runtime undefined (not parse-time)
        ]

        has_syntax_error = False
        if error_msg:
            # Check if it's a syntax error
            if any(indicator in error_msg.lower() for indicator in syntax_indicators):
                # But not if it's an acceptable runtime/validation error
                if not any(acceptable in error_msg for acceptable in acceptable_errors):
                    has_syntax_error = True

        assert not has_syntax_error, f"Syntax error detected: {error_msg}"

        print(f"✓ Full script syntax check passed")
        if error_msg:
            print(f"  Note: Runtime/validation error is acceptable: {error_msg[:100]}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_host_validation_type_error(shelly_client, cleanup_test_script):
    """Test that HOST validation catches type errors"""

    # Get script with valid defaults, then modify HOST to invalid value
    script_code = get_test_script_base(str(SCRIPT_PATH))
    script_code = modify_variable_in_script(script_code, "HOST", 12345)

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        # Start script - should fail immediately
        shelly_client.start_script(script_id)

        # Wait for error
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        # Verify we got the expected validation error
        assert error_msg is not None, "Expected validation error but got none"
        assert "HOST" in error_msg, f"Expected 'HOST' in error message, got: {error_msg}"
        assert "Variable:" in error_msg, f"Expected validation error format, got: {error_msg}"

        print(f"✓ Test passed! Error message: {error_msg}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_serial_validation_empty_string(shelly_client, cleanup_test_script):
    """Test that SERIAL validation catches empty strings"""

    script_code = get_test_script_base(str(SCRIPT_PATH))
    script_code = modify_variable_in_script(script_code, "SERIAL", '""')

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        assert error_msg is not None, "Expected validation error"
        assert "SERIAL" in error_msg, f"Expected 'SERIAL' in error: {error_msg}"
        assert "Variable:" in error_msg

        print(f"✓ Test passed! Error message: {error_msg}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_max_power_validation_zero(shelly_client, cleanup_test_script):
    """Test that MAX_POWER validation catches zero values"""

    script_code = get_test_script_base(str(SCRIPT_PATH))
    script_code = modify_variable_in_script(script_code, "MAX_POWER", 0)

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        assert error_msg is not None, "Expected validation error"
        assert "MAX_POWER" in error_msg, f"Expected 'MAX_POWER' in error: {error_msg}"

        print(f"✓ Test passed! Error message: {error_msg}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_stop_power_logic_validation(shelly_client, cleanup_test_script):
    """Test that logical validation catches STOP_POWER > STARTUP_POWER"""

    script_code = get_test_script_base(str(SCRIPT_PATH))
    script_code = modify_variable_in_script(script_code, "STARTUP_POWER", 30)
    script_code = modify_variable_in_script(script_code, "STOP_POWER", 50)

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        assert error_msg is not None, "Expected validation error"
        assert "STOP_POWER" in error_msg, f"Expected 'STOP_POWER' in error: {error_msg}"

        print(f"✓ Test passed! Error message: {error_msg}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_interval_minimum_validation(shelly_client, cleanup_test_script):
    """Test that INTERVAL_RUN_MAIN_SCRIPT validation catches values < 5"""

    script_code = get_test_script_base(str(SCRIPT_PATH))
    script_code = modify_variable_in_script(script_code, "INTERVAL_RUN_MAIN_SCRIPT", 4)

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)
        error_msg = shelly_client.wait_for_error(script_id, timeout=3.0)

        assert error_msg is not None, "Expected validation error"
        assert "INTERVAL_RUN_MAIN_SCRIPT" in error_msg, f"Expected 'INTERVAL_RUN_MAIN_SCRIPT' in error: {error_msg}"

        print(f"✓ Test passed! Error message: {error_msg}")

    finally:
        shelly_client.stop_script(script_id)


@pytest.mark.integration
def test_valid_configuration_passes(shelly_client, cleanup_test_script):
    """Test that valid configuration does NOT throw errors"""

    # Get script with valid defaults - should pass validation
    script_code = get_test_script_base(str(SCRIPT_PATH))

    script_id = shelly_client.create_and_upload(cleanup_test_script, script_code)

    try:
        shelly_client.start_script(script_id)

        # Wait a moment for script to run
        time.sleep(1)

        # Check status
        status = shelly_client.get_status(script_id)
        errors = status.get("errors", [])

        # Should have no validation errors
        if errors:
            error_msg = errors[0] if isinstance(errors, list) else str(errors)
            # If there's an error, it should NOT be a validation error
            assert "Variable:" not in error_msg, f"Unexpected validation error: {error_msg}"

        print("✓ Test passed! Valid configuration did not throw validation errors")

    finally:
        shelly_client.stop_script(script_id)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
