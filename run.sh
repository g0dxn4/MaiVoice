#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[0;33m'
NC='\033[0m' # No Color

# Ensure we are in the script's directory
cd "$(dirname "$0")"

echo -e "${BLUE}🎙️  MaiVoice Launcher${NC}"

# --- System dependency checks ---

if ! command -v ffmpeg &> /dev/null; then
    echo -e "${RED}Error: ffmpeg is not installed.${NC}"
    echo "Please run: sudo apt install ffmpeg"
    exit 1
fi

if ! dpkg -s libportaudio2 &> /dev/null; then
    echo -e "${RED}Error: libportaudio2 is not installed (required by sounddevice).${NC}"
    echo "Please run: sudo apt install libportaudio2"
    exit 1
fi

if ! dpkg -s python3-venv &> /dev/null; then
    echo -e "${RED}Error: python3-venv is not installed (required to create virtual environments).${NC}"
    echo "Please run: sudo apt install python3-venv"
    exit 1
fi

# --- Wayland clipboard check ---

if [ "$XDG_SESSION_TYPE" = "wayland" ]; then
    if ! command -v wl-copy &> /dev/null; then
        echo -e "${RED}Error: wl-copy not found (required for clipboard on Wayland).${NC}"
        echo "Please run: sudo apt install wl-clipboard"
        exit 1
    fi
fi

# --- GNOME AppIndicator extension check (non-blocking) ---

if [ "$XDG_CURRENT_DESKTOP" = "GNOME" ] || [ "$XDG_CURRENT_DESKTOP" = "ubuntu:GNOME" ]; then
    if ! gnome-extensions list 2>/dev/null | grep -qi 'appindicator'; then
        if ! dpkg -s gnome-shell-extension-appindicator &> /dev/null 2>&1; then
            echo -e "${YELLOW}Warning: GNOME AppIndicator extension not detected.${NC}"
            echo -e "The tray icon may not appear. Install with:"
            echo -e "  sudo apt install gnome-shell-extension-appindicator"
            echo -e "  Then enable it in GNOME Extensions and log out/in."
            echo ""
        fi
    fi
fi

# --- Python version check (>= 3.10) ---

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null)

if [ -z "$PYTHON_VERSION" ]; then
    echo -e "${RED}Error: python3 not found.${NC}"
    exit 1
fi

PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || { [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]; }; then
    echo -e "${RED}Error: Python 3.10+ required (found $PYTHON_VERSION).${NC}"
    exit 1
fi

echo -e "${BLUE}Using Python $PYTHON_VERSION${NC}"

# --- Input group check (needed for evdev hotkeys) ---

if ! groups | grep -q '\binput\b'; then
    echo -e "${RED}Error: User not in 'input' group (required for global hotkeys).${NC}"
    echo "Please run: sudo usermod -aG input \$USER"
    echo "Then log out and log back in."
    exit 1
fi

# --- Virtual environment setup ---

if [ ! -d "venv" ]; then
    echo -e "${BLUE}Creating virtual environment...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    echo -e "${BLUE}Installing dependencies...${NC}"
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source venv/bin/activate
    # Check for new dependencies
    pip install -r requirements.txt > /dev/null 2>&1
fi

# --- Dynamic NVIDIA library path ---

SITE_PACKAGES="$(python3 -c 'import site; print(site.getsitepackages()[0])')"
NVIDIA_LIBS_PATH="${SITE_PACKAGES}/nvidia/cudnn/lib:${SITE_PACKAGES}/nvidia/cublas/lib"
export LD_LIBRARY_PATH="${NVIDIA_LIBS_PATH}:${LD_LIBRARY_PATH}"

# --- Run the application ---

echo -e "${GREEN}Starting MaiVoice...${NC}"
python -m src.main
