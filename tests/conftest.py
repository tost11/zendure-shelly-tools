import pytest
import os
import sys
from pathlib import Path

# Add tests directory to path
sys.path.insert(0, str(Path(__file__).parent))

from shelly_client import ShellyScriptClient


def pytest_addoption(parser):
    """Add custom command-line options"""
    parser.addoption(
        "--shelly-host",
        action="store",
        default=os.getenv("SHELLY_HOST", "192.168.66.171"),
        help="Shelly device IP address or hostname"
    )
    parser.addoption(
        "--shelly-port",
        action="store",
        default=int(os.getenv("SHELLY_PORT", "80")),
        type=int,
        help="Shelly device port"
    )


@pytest.fixture(scope="session")
def shelly_host(request):
    """Get Shelly host from command line or environment"""
    return request.config.getoption("--shelly-host")


@pytest.fixture(scope="session")
def shelly_port(request):
    """Get Shelly port from command line or environment"""
    return request.config.getoption("--shelly-port")


@pytest.fixture(scope="session")
def shelly_client(shelly_host, shelly_port):
    """Create Shelly client instance for the session"""
    client = ShellyScriptClient(shelly_host, shelly_port)

    # Clean up any leftover test scripts from previous runs
    client.cleanup_test_scripts("test_validation_")

    yield client

    # Clean up after all tests
    client.cleanup_test_scripts("test_validation_")


@pytest.fixture(scope="function")
def test_script_name(request):
    """Generate unique test script name for each test (max 49 chars)"""
    # Use shorter names to fit Shelly's 50 char limit
    module_name = request.module.__name__.replace("test_validation_", "")
    func_name = request.node.name

    # Shorten common names
    func_name = func_name.replace("test_valid_configuration", "valid_cfg")
    func_name = func_name.replace("test_variable_validation", "var_val")

    # Generate name and truncate if needed
    name = f"test_{module_name}_{func_name}"
    if len(name) > 49:
        # Truncate but keep it unique
        import hashlib
        hash_suffix = hashlib.md5(name.encode()).hexdigest()[:6]
        name = f"test_{module_name[:20]}_{hash_suffix}"

    return name


@pytest.fixture(scope="function")
def cleanup_test_script(shelly_client, test_script_name):
    """Clean up test script before and after test"""
    # Clean up before test
    shelly_client.delete_by_name(test_script_name)

    yield test_script_name

    # Clean up after test
    shelly_client.delete_by_name(test_script_name)
