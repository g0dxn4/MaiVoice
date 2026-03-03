#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[0;33m'
NC='\033[0m'

echo -e "${BLUE}MaiVoice Uninstaller${NC}"
echo ""

REMOVED=0

# --- Remove desktop entry ---

DESKTOP_FILE="$HOME/.local/share/applications/maivoice.desktop"
if [ -f "$DESKTOP_FILE" ]; then
    rm "$DESKTOP_FILE"
    echo -e "${GREEN}Removed desktop entry: $DESKTOP_FILE${NC}"
    REMOVED=$((REMOVED + 1))
fi

# --- Remove autostart entry ---

AUTOSTART_FILE="$HOME/.config/autostart/maivoice.desktop"
if [ -f "$AUTOSTART_FILE" ]; then
    rm "$AUTOSTART_FILE"
    echo -e "${GREEN}Removed autostart entry: $AUTOSTART_FILE${NC}"
    REMOVED=$((REMOVED + 1))
fi

# --- Remove icon ---

ICON_FILE="$HOME/.local/share/icons/hicolor/256x256/apps/maivoice.png"
if [ -f "$ICON_FILE" ]; then
    rm "$ICON_FILE"
    echo -e "${GREEN}Removed icon: $ICON_FILE${NC}"
    REMOVED=$((REMOVED + 1))
fi

# --- Update desktop database ---

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null

# --- Summary ---

echo ""
if [ "$REMOVED" -eq 0 ]; then
    echo -e "${YELLOW}Nothing to remove — MaiVoice was not installed.${NC}"
else
    echo -e "${GREEN}Uninstall complete ($REMOVED items removed).${NC}"
    echo ""
    echo "The project directory and Python venv were left in place."
    echo "To remove them manually: rm -rf $(cd "$(dirname "$0")" && pwd)"
fi
