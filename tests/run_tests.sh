#!/bin/bash

# Script to run variable validation tests
# Usage: ./tests/run_tests.sh [options]
# Note: Script changes to tests/ directory automatically

set -e

# Change to tests directory (script location)
cd "$(dirname "$0")"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Zendure Shelly Tools - Variable Validation Tests${NC}"
echo "=================================================="
echo "Working directory: $(pwd)"
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo -e "${RED}Virtual environment not found in tests/venv${NC}"
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Check if pytest is installed
if ! python -m pytest --version &> /dev/null; then
    echo -e "${RED}pytest is not installed${NC}"
    echo "Installing test dependencies..."
    pip install -r requirements-test.txt
fi

# Check if SHELLY_HOST is set
if [ -z "$SHELLY_HOST" ]; then
    echo -e "${YELLOW}Warning: SHELLY_HOST not set${NC}"
    echo "Using default: 192.168.66.171"
    echo "Set with: export SHELLY_HOST=your.device.ip"
    echo ""
    SHELLY_HOST="192.168.66.171"
fi

echo "Shelly Device: $SHELLY_HOST"
echo ""

# Test connection
echo "Testing connection to Shelly device..."
if curl -s --connect-timeout 3 "http://$SHELLY_HOST/rpc/Shelly.GetDeviceInfo" > /dev/null 2>&1; then
    echo -e "${GREEN}✓ Connection successful${NC}"
else
    echo -e "${RED}✗ Cannot connect to Shelly device at $SHELLY_HOST${NC}"
    echo "Please check:"
    echo "  1. Device is powered on"
    echo "  2. IP address is correct"
    echo "  3. Device is reachable from this machine"
    exit 1
fi

echo ""
echo "Running tests..."
echo "----------------"

# Run tests based on arguments
if [ "$1" == "smoke" ]; then
    echo "Running smoke tests only (baseline validation)..."
    python -m pytest -m smoke -v --tb=short --shelly-host="$SHELLY_HOST"
elif [ "$1" == "single" ] && [ -n "$2" ]; then
    echo "Running tests for $2..."
    python -m pytest "test/test_validation_$2.py" -v --tb=short --shelly-host="$SHELLY_HOST"
elif [ "$1" == "quick" ]; then
    echo "Running quick tests (stop on first failure)..."
    python -m pytest -x -v --tb=line --shelly-host="$SHELLY_HOST"
else
    echo "Running all validation tests..."
    echo "(This may take 15-20 minutes)"
    python -m pytest -v --tb=short --maxfail=10 --shelly-host="$SHELLY_HOST"
fi

echo ""
echo -e "${GREEN}Tests complete!${NC}"
