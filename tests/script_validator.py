import re
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass


@dataclass
class ValidationTestCase:
    """Represents a single validation test case."""
    variable_name: str
    test_type: str  # "type", "constraint", "format", "logic"
    description: str
    invalid_value: Any
    expected_error_pattern: str  # Regex pattern to match in error message


class ScriptVariableParser:
    """Parse JavaScript scripts to extract variable declarations and validation rules."""

    def __init__(self, script_path: str):
        self.script_path = script_path
        with open(script_path, 'r') as f:
            self.script_content = f.read()

    def get_variable_value(self, var_name: str) -> Tuple[Any, str]:
        """
        Extract variable value and type from script.

        Returns:
            Tuple of (value, type_name)
        """
        # Pattern to match: let VAR_NAME = value;
        pattern = rf'let\s+{var_name}\s*=\s*([^;]+);'
        match = re.search(pattern, self.script_content)

        if not match:
            # Try var keyword
            pattern = rf'var\s+{var_name}\s*=\s*([^;]+);'
            match = re.search(pattern, self.script_content)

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
        elif value_str.startswith('"') or value_str.startswith("'"):
            return value_str.strip('"\''), "string"
        elif value_str.startswith('['):
            return value_str, "array"
        elif re.match(r'^-?\d+$', value_str):
            return int(value_str), "number"
        elif re.match(r'^-?\d+\.\d+$', value_str):
            return float(value_str), "number"
        elif '*' in value_str or '/' in value_str:
            # Expression like "5 * 60"
            try:
                return eval(value_str), "number"
            except:
                return value_str, "expression"
        else:
            return value_str, "unknown"

    def generate_test_cases(self) -> List[ValidationTestCase]:
        """
        Generate test cases based on validation rules found in script.

        Returns:
            List of ValidationTestCase objects
        """
        test_cases = []

        # Find all validation checks
        validation_pattern = r'if\s*\((.*?)\)\s*\{\s*throw\s+new\s+Error\("(.+?)"\)'
        matches = re.findall(validation_pattern, self.script_content, re.DOTALL)

        for condition, error_msg in matches:
            # Extract variable name from error message
            var_match = re.search(r'Variable:\s*(\w+)', error_msg)
            if not var_match:
                continue

            var_name = var_match.group(1)
            current_value, var_type = self.get_variable_value(var_name)

            # Parse condition to generate appropriate test cases
            condition = condition.strip()

            # Type checks
            if f'typeof {var_name} !=' in condition or f'typeof {var_name}!=' in condition:
                if '"string"' in condition:
                    test_cases.append(ValidationTestCase(
                        variable_name=var_name,
                        test_type="type",
                        description=f"{var_name} with wrong type (number instead of string)",
                        invalid_value=12345,
                        expected_error_pattern=var_name
                    ))
                elif '"number"' in condition:
                    test_cases.append(ValidationTestCase(
                        variable_name=var_name,
                        test_type="type",
                        description=f"{var_name} with wrong type (string instead of number)",
                        invalid_value='"invalid"',
                        expected_error_pattern=var_name
                    ))
                elif '"boolean"' in condition:
                    test_cases.append(ValidationTestCase(
                        variable_name=var_name,
                        test_type="type",
                        description=f"{var_name} with wrong type (string instead of boolean)",
                        invalid_value='"invalid"',
                        expected_error_pattern=var_name
                    ))

            # Empty string check
            if f'{var_name}.length == 0' in condition or f'{var_name}.length==0' in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} with empty string",
                    invalid_value='""',
                    expected_error_pattern=var_name
                ))

            # Negative number check
            if f'{var_name} < 0' in condition or f'{var_name}<0' in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} with negative value",
                    invalid_value=-10,
                    expected_error_pattern=var_name
                ))

            # Zero or negative check
            if f'{var_name} <= 0' in condition or f'{var_name}<=0' in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} with zero value",
                    invalid_value=0,
                    expected_error_pattern=var_name
                ))
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} with negative value",
                    invalid_value=-5,
                    expected_error_pattern=var_name
                ))

            # Minimum value checks
            if '< 5' in condition and var_name in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} below minimum (4 < 5)",
                    invalid_value=4,
                    expected_error_pattern=var_name
                ))

            # Range checks (0-100)
            if f'{var_name} > 100' in condition or f'{var_name}>100' in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} above maximum (101 > 100)",
                    invalid_value=101,
                    expected_error_pattern=var_name
                ))

            # Port range checks
            if '65535' in condition and var_name in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} above maximum port (65536 > 65535)",
                    invalid_value=65536,
                    expected_error_pattern=var_name
                ))

            # MAC address format check
            if 'isValidMAC' in condition and var_name in condition:
                test_cases.extend([
                    ValidationTestCase(
                        variable_name=var_name,
                        test_type="format",
                        description=f"{var_name} with wrong length",
                        invalid_value='"AA:BB:CC:DD:EE"',
                        expected_error_pattern=var_name
                    ),
                    ValidationTestCase(
                        variable_name=var_name,
                        test_type="format",
                        description=f"{var_name} with invalid hex characters",
                        invalid_value='"GG:HH:II:JJ:KK:LL"',
                        expected_error_pattern=var_name
                    ),
                    ValidationTestCase(
                        variable_name=var_name,
                        test_type="format",
                        description=f"{var_name} with missing colons",
                        invalid_value='"AABBCCDDEEFF00"',
                        expected_error_pattern=var_name
                    )
                ])

            # URL format check
            if 'indexOf("http://"' in condition or 'indexOf("https://"' in condition:
                if var_name in condition:
                    test_cases.append(ValidationTestCase(
                        variable_name=var_name,
                        test_type="format",
                        description=f"{var_name} without http:// or https://",
                        invalid_value='"invalid-url.com"',
                        expected_error_pattern=var_name
                    ))

            # Array checks
            if 'Array.isArray' in condition and var_name in condition:
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="type",
                    description=f"{var_name} not an array",
                    invalid_value='"not-an-array"',
                    expected_error_pattern=var_name
                ))

            if f'{var_name}.length == 0' in condition and 'array' in error_msg.lower():
                test_cases.append(ValidationTestCase(
                    variable_name=var_name,
                    test_type="constraint",
                    description=f"{var_name} empty array",
                    invalid_value='[]',
                    expected_error_pattern=var_name
                ))

        # Logical constraint checks (between variables)
        # STOP_POWER > STARTUP_POWER
        if 'STOP_POWER' in self.script_content and 'STARTUP_POWER' in self.script_content:
            if 'STOP_POWER > STARTUP_POWER' in self.script_content:
                test_cases.append(ValidationTestCase(
                    variable_name='STOP_POWER',
                    test_type="logic",
                    description="STOP_POWER greater than STARTUP_POWER",
                    invalid_value=50,  # Assuming STARTUP_POWER default is 30
                    expected_error_pattern='STOP_POWER'
                ))

        # REVERSE_STOP_POWER > REVERSE_STARTUP_POWER
        if 'REVERSE_STOP_POWER' in self.script_content and 'REVERSE_STARTUP_POWER' in self.script_content:
            if 'REVERSE_STOP_POWER > REVERSE_STARTUP_POWER' in self.script_content:
                test_cases.append(ValidationTestCase(
                    variable_name='REVERSE_STOP_POWER',
                    test_type="logic",
                    description="REVERSE_STOP_POWER greater than REVERSE_STARTUP_POWER",
                    invalid_value=50,  # Assuming REVERSE_STARTUP_POWER default is 30
                    expected_error_pattern='REVERSE_STOP_POWER'
                ))

        # ONLINE_DEVICE_ID === ONLINE_DEVICE_ID_SHELLY
        if 'ONLINE_DEVICE_ID ===' in self.script_content and 'ONLINE_DEVICE_ID_SHELLY' in self.script_content:
            test_cases.append(ValidationTestCase(
                variable_name='ONLINE_DEVICE_ID',
                test_type="logic",
                description="ONLINE_DEVICE_ID same as ONLINE_DEVICE_ID_SHELLY",
                invalid_value=2,  # Same as SHELLY default
                expected_error_pattern='ONLINE_DEVICE_ID'
            ))

        return test_cases

    def modify_variable(self, var_name: str, new_value: Any) -> str:
        """
        Create a modified version of the script with a different variable value.

        Args:
            var_name: Variable name to modify
            new_value: New value (as Python object or string representation)

        Returns:
            Modified script content
        """
        # Format value for JavaScript
        if isinstance(new_value, bool):
            js_value = "true" if new_value else "false"
        elif isinstance(new_value, (int, float)):
            js_value = str(new_value)
        elif isinstance(new_value, str):
            if new_value.startswith('"') or new_value.startswith("'") or new_value.startswith('['):
                js_value = new_value
            else:
                js_value = f'"{new_value}"'
        else:
            js_value = str(new_value)

        # Replace variable declaration
        pattern = rf'(let\s+{var_name}\s*=\s*)([^;]+)(;)'
        replacement = rf'\g<1>{js_value}\g<3>'
        modified_content = re.sub(pattern, replacement, self.script_content)

        if modified_content == self.script_content:
            # Try var keyword
            pattern = rf'(var\s+{var_name}\s*=\s*)([^;]+)(;)'
            modified_content = re.sub(pattern, replacement, self.script_content)

        return modified_content
