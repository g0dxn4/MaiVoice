#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${BLUE}🎙️  MaiVoice — System Dependency Installer${NC}"
echo ""

PACKAGES=(
    ffmpeg
    libportaudio2
    python3-venv
    gnome-shell-extension-appindicator
)

MISSING=()

for pkg in "${PACKAGES[@]}"; do
    if ! dpkg -s "$pkg" &> /dev/null; then
        MISSING+=("$pkg")
    fi
done

if [ ${#MISSING[@]} -eq 0 ]; then
    echo -e "${GREEN}All system dependencies are already installed.${NC}"
    exit 0
fi

echo -e "Missing packages: ${RED}${MISSING[*]}${NC}"
echo ""

sudo apt update && sudo apt install -y "${MISSING[@]}"

if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}Installation failed. Check the output above for errors.${NC}"
    exit 1
fi

echo ""
echo -e "${GREEN}All packages installed.${NC}"

# Add user to 'input' group (needed for evdev hotkeys)
if ! groups | grep -q '\binput\b'; then
    echo ""
    echo -e "${BLUE}Adding $USER to 'input' group (required for global hotkeys)...${NC}"
    sudo usermod -aG input "$USER"
    echo -e "${RED}You must log out and log back in for group changes to take effect.${NC}"
else
    echo -e "You can now run: ${BLUE}./run.sh${NC}"
fi
