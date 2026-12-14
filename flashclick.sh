#!/bin/bash
#
# flashclick.sh - Wrapper script for flashclick.py
# 
# This script automatically creates and manages a Python virtual environment,
# installs dependencies, and runs flashclick.py with all provided arguments.
#
# Usage:
#   ./flashclick.sh [--mode active|passive] [--hz HZ] [--image PATH] [--sound PATH] [--fullscreen]
#   ./flashclick.sh --learn [LESSON]
#
# Examples:
#   ./flashclick.sh                              # Default 40Hz
#   ./flashclick.sh --hz 60                      # 60Hz
#   ./flashclick.sh --image custom.svg           # Custom image
#   ./flashclick.sh --sound low_click.wav        # Custom sound
#   ./flashclick.sh --hz 100 --fullscreen        # 100Hz fullscreen
#   ./flashclick.sh --learn arithmetic/add       # Learning quiz
#
# Created by Frank Font 2026
#
# WARNING: Do not use this program if you or someone nearby is at risk of seizures.
#

set -e  # Exit on error

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Virtual environment paths
VENV_DIR="$SCRIPT_DIR/venv"
VENV_PYTHON="$VENV_DIR/bin/python3"
VENV_PIP="$VENV_DIR/bin/pip3"

# Color output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}FlashClick Launcher${NC}"
echo

# Step 1: Create virtual environment if it doesn't exist
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${BLUE}Creating virtual environment...${NC}"
    python3 -m venv "$VENV_DIR"
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment already exists${NC}"
fi

# Step 2: Install/update requirements
if [ -f "$SCRIPT_DIR/requirements.txt" ]; then
    echo -e "${BLUE}Installing dependencies...${NC}"
    "$VENV_PIP" install -q -r "$SCRIPT_DIR/requirements.txt"
    echo -e "${GREEN}✓ Dependencies installed${NC}"
else
    echo -e "${BLUE}Warning: requirements.txt not found${NC}"
fi

# Step 3: Generate assets if they don't exist
if [ ! -f "$SCRIPT_DIR/assets/images/misc/happy_face.svg" ] || [ ! -f "$SCRIPT_DIR/assets/sounds/click.wav" ]; then
    echo -e "${BLUE}Generating assets...${NC}"
    "$VENV_PYTHON" "$SCRIPT_DIR/generate_assets.py"
    echo -e "${GREEN}✓ Assets generated${NC}"
else
    echo -e "${GREEN}✓ Assets already exist${NC}"
fi

# Step 4: Run flashclick.py with all passed arguments
echo -e "${BLUE}Starting FlashClick...${NC}"
echo

"$VENV_PYTHON" "$SCRIPT_DIR/flashclick.py" "$@"
EXIT_CODE=$?

exit $EXIT_CODE
