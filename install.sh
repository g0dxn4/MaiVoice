#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

# Resolve the absolute path of the project directory
INSTALL_DIR="$(cd "$(dirname "$0")" && pwd)"

echo -e "${BLUE}MaiVoice Installer${NC}"
echo ""

# --- Install system dependencies ---

echo -e "${BLUE}[1/5] Installing system dependencies...${NC}"
"$INSTALL_DIR/install-deps.sh"
if [ $? -ne 0 ]; then
    echo -e "${RED}System dependency installation failed. Aborting.${NC}"
    exit 1
fi
echo ""

# --- Set up Python venv and install pip dependencies ---

echo -e "${BLUE}[2/5] Setting up Python environment...${NC}"
cd "$INSTALL_DIR"

if [ ! -d "venv" ]; then
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
else
    source venv/bin/activate
    pip install -r requirements.txt > /dev/null 2>&1
fi
echo -e "${GREEN}Python environment ready.${NC}"
echo ""

# --- Install icon ---

echo -e "${BLUE}[3/5] Installing app icon...${NC}"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
mkdir -p "$ICON_DIR"
cp "$INSTALL_DIR/assets/maivoice.png" "$ICON_DIR/maivoice.png"
echo -e "${GREEN}Icon installed to $ICON_DIR/maivoice.png${NC}"
echo ""

# --- Install desktop entry (app launcher) ---

echo -e "${BLUE}[4/5] Installing desktop entry...${NC}"
APP_DIR="$HOME/.local/share/applications"
mkdir -p "$APP_DIR"
sed "s|INSTALL_DIR|$INSTALL_DIR|g" "$INSTALL_DIR/maivoice.desktop" > "$APP_DIR/maivoice.desktop"
echo -e "${GREEN}Desktop entry installed to $APP_DIR/maivoice.desktop${NC}"
echo ""

# --- Install autostart entry ---

echo -e "${BLUE}[5/5] Enabling autostart on login...${NC}"
AUTOSTART_DIR="$HOME/.config/autostart"
if [ ! -w "$AUTOSTART_DIR" ]; then
    echo -e "${BLUE}Fixing ownership of $AUTOSTART_DIR (currently owned by root)...${NC}"
    sudo chown -R "$USER:$USER" "$AUTOSTART_DIR"
fi
mkdir -p "$AUTOSTART_DIR"
sed "s|INSTALL_DIR|$INSTALL_DIR|g" "$INSTALL_DIR/maivoice.desktop" > "$AUTOSTART_DIR/maivoice.desktop"
echo -e "${GREEN}Autostart entry installed to $AUTOSTART_DIR/maivoice.desktop${NC}"
echo ""

# --- Update desktop database ---

update-desktop-database "$APP_DIR" 2>/dev/null

# --- Summary ---

echo -e "${GREEN}Installation complete!${NC}"
echo ""
echo "  App launcher:  $APP_DIR/maivoice.desktop"
echo "  Autostart:     $AUTOSTART_DIR/maivoice.desktop"
echo "  Icon:          $ICON_DIR/maivoice.png"
echo ""
echo -e "You can now launch MaiVoice from your application menu."
echo -e "It will also start automatically on login."
echo ""
echo -e "To uninstall, run: ${BLUE}./uninstall.sh${NC}"
