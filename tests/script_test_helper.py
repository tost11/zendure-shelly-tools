"""
Helper functions for extracting and modifying scripts for validation testing.
"""

import re
from pathlib import Path
from typing import Tuple, Any


def get_validation_only_script(script_path: str) -> str:
    """
    Extract only the configuration and validation portion of a script.

    Uses the VALIDATION_END_TEST_MARKER comment to split the script.
    Everything before the marker (config vars + validation) is returned.
    Everything after the marker (runtime logic) is excluded.

    Args:
        script_path: Path to the JavaScript script file

    Returns:
        String containing only config variables and validation code

    Raises:
        FileNotFoundError: If script file doesn't exist
        ValueError: If script doesn't contain the test marker
    """
    script_path = Path(script_path)

    if not script_path.exists():
        raise FileNotFoundError(f"Script not found: {script_path}")

    with open(script_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split on the test marker
    if "VALIDATION_END_TEST_MARKER" not in content:
        raise ValueError(
            f"Script {script_path.name} is missing VALIDATION_END_TEST_MARKER comment. "
            f"Add '// === VALIDATION_END_TEST_MARKER ===' after the validation block."
        )

    # Extract everything before the marker
    validation_portion = content.split("VALIDATION_END_TEST_MARKER")[0].strip()

    return validation_portion


def modify_variable_in_script(script_content: str, var_name: str, new_value: Any) -> str:
    """
    Modify a variable value in script content.

    Args:
        script_content: JavaScript code as string
        var_name: Variable name to modify
        new_value: New value (Python type will be converted to JS)

    Returns:
        Modified script content
    """
    # Convert Python value to JavaScript syntax
    if isinstance(new_value, bool):
        js_value = "true" if new_value else "false"
    elif isinstance(new_value, (int, float)):
        js_value = str(new_value)
    elif isinstance(new_value, str):
        # Check if already quoted or is an array/object
        if new_value.startswith(('"', "'", '[', '{')):
            js_value = new_value
        else:
            js_value = f'"{new_value}"'
    elif new_value is None:
        js_value = "undefined"
    else:
        js_value = str(new_value)

    # Pattern to match variable declaration (with possible inline comments)
    # Matches: let VAR_NAME = <value>; or let VAR_NAME = <value>//comment
    pattern = rf'((?:let|var)\s+{re.escape(var_name)}\s*=\s*)([^;]+?)(;)'

    # First check if pattern exists
    if not re.search(pattern, script_content):
        raise ValueError(f"Variable '{var_name}' not found in script")

    # Now do the replacement
    replacement = rf'\g<1>{js_value}\g<3>'
    modified_content = re.sub(pattern, replacement, script_content, count=1)

    return modified_content


def get_variable_value(script_content: str, var_name: str) -> Tuple[Any, str]:
    """
    Extract the current value and type of a variable from script content.

    Args:
        script_content: JavaScript code as string
        var_name: Variable name to extract

    Returns:
        Tuple of (value, type_name) where type_name is one of:
        "string", "number", "boolean", "array", "undefined", "unknown"
    """
    # Pattern to match variable declaration
    pattern = rf'(?:let|var)\s+{var_name}\s*=\s*([^;]+);'
    match = re.search(pattern, script_content)

    if not match:
        return None, "unknown"

    value_str = match.group(1).strip()

    # Determine type and value
    if value_str == "undefined":
        return None, "undefined"
    elif value_str == "true":
        return True, "boolean"
    elif value_str == "false":
        return False, "boolean"
    elif value_str.startswith(('"', "'")):
        # String literal
        return value_str.strip('"\''), "string"
    elif value_str.startswith('['):
        # Array
        return value_str, "array"
    elif value_str.startswith('{'):
        # Object
        return value_str, "object"
    elif re.match(r'^-?\d+$', value_str):
        # Integer
        return int(value_str), "number"
    elif re.match(r'^-?\d+\.\d+$', value_str):
        # Float
        return float(value_str), "number"
    elif '*' in value_str or '/' in value_str or '+' in value_str:
        # Expression (try to evaluate)
        try:
            return eval(value_str), "number"
        except:
            return value_str, "expression"
    else:
        return value_str, "unknown"


def create_test_script_with_valid_placeholders(script_path: str) -> str:
    """
    Create a test-ready version of a script with valid placeholder values.

    Replaces undefined values with valid placeholders:
    - HOST -> "192.168.1.1"
    - MAC -> "AA:BB:CC:DD:EE:FF"
    - SERIAL -> "TEST123ABC"
    - *_SYSTEM_ID -> "test-system-id"
    - *_TOKEN -> "test-token-value"

    Args:
        script_path: Path to the script file

    Returns:
        Script content with valid placeholder values
    """
    content = get_validation_only_script(script_path)

    # Replace common undefined variables with valid placeholders
    replacements = {
        'HOST': '"192.168.1.1"',
        'MAC': '"AA:BB:CC:DD:EE:FF"',
        'SERIAL': '"TEST123ABC"',
        'ONLINE_SYSTEM_ID': '"test-system-id"',
        'ONLINE_CLIENT_TOKEN': '"test-token-value"',
        'INVERTER_SERIAL': '"INV123456"',
    }

    for var_name, valid_value in replacements.items():
        # Only replace if variable is set to undefined
        if f'let {var_name} = undefined' in content:
            content = content.replace(
                f'let {var_name} = undefined',
                f'let {var_name} = {valid_value}'
            )

    return content


def get_test_script_base(script_path: str) -> str:
    """
    Get validation script with undefined values replaced by valid defaults.

    This is the recommended way to start building test scripts - it gives you
    a working baseline that you can then modify for specific test cases.

    Args:
        script_path: Path to the script file

    Returns:
        Script content with validation only, undefined values set to valid defaults
    """
    return create_test_script_with_valid_placeholders(script_path)


def get_full_script_with_placeholders(script_path: str) -> str:
    """
    Get FULL script with undefined values replaced by valid placeholders.

    Unlike get_test_script_base() which only returns validation portion,
    this returns the ENTIRE script for syntax checking.

    Args:
        script_path: Path to the script file

    Returns:
        Full script content with undefined replaced by valid defaults
    """
    script_path = Path(script_path)

    if not script_path.exists():
        raise FileNotFoundError(f"Script not found: {script_path}")

    with open(script_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace common undefined variables
    replacements = {
        'HOST': '"192.168.1.1"',
        'MAC': '"AA:BB:CC:DD:EE:FF"',
        'SERIAL': '"TEST123ABC"',
        'ONLINE_SYSTEM_ID': '"test-system-id"',
        'ONLINE_CLIENT_TOKEN': '"test-token-value"',
        'INVERTER_SERIAL': '"INV123456"',
        'INVERTER_MANUFACTURER': '""',  # empty string is valid
        'AUTH_PASSWORD': '""',
    }

    for var_name, valid_value in replacements.items():
        content = content.replace(
            f'let {var_name} = undefined',
            f'let {var_name} = {valid_value}'
        )

    return content
