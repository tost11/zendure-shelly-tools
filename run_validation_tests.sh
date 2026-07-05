#!/bin/bash

# Script to run variable validation tests
# Usage: ./run_validation_tests.sh [options]

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Zendure Shelly Tools - Variable Validation Tests${NC}"
echo "=================================================="
echo ""

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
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
    pytest tests/ -m smoke -v --tb=short --shelly-host="$SHELLY_HOST"
elif [ "$1" == "single" ] && [ -n "$2" ]; then
    echo "Running tests for $2..."
    pytest "tests/test_validation_$2.py" -v --tb=short --shelly-host="$SHELLY_HOST"
elif [ "$1" == "quick" ]; then
    echo "Running quick tests (stop on first failure)..."
    pytest tests/ -x -v --tb=line --shelly-host="$SHELLY_HOST"
else
    echo "Running all validation tests..."
    echo "(This may take 10-15 minutes)"
    pytest tests/ -v --tb=short --maxfail=10 --shelly-host="$SHELLY_HOST"
fi

echo ""
echo -e "${GREEN}Tests complete!${NC}"
