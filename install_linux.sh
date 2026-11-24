#!/bin/bash
# ==============================================================================
# ShiftLog Pro - Linux VM Offline Installer & Setup Script
# Run this once after transferring the project to /opt/shiftlog on the VM
# ==============================================================================
set -e

echo "======================================================================"
echo " ShiftLog Pro - Initializing Virtual Environment & Offline Packages"
echo "======================================================================"

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR" || exit 1

# 1. Verify Python 3
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] python3 not found. Please ensure Python 3.10+ (recommended 3.12) is installed on the VM."
    exit 1
fi

echo "[*] Using Python: $(python3 --version)"

# 2. Create virtual environment if not present
if [ ! -d ".venv" ]; then
    echo "[*] Creating Python virtual environment in $APP_DIR/.venv..."
    python3 -m venv .venv
else
    echo "[*] Existing virtual environment found at $APP_DIR/.venv."
fi

# 3. Activate virtual environment
source .venv/bin/activate

# 4. Install offline wheels
echo "[*] Installing Python dependencies offline from $APP_DIR/wheels/..."
pip install --no-index --find-links=wheels -r backend/requirements.txt

echo "[OK] Offline dependencies installed successfully into virtual environment!"

# 5. Fix permissions
echo "[*] Setting script execution permissions..."
chmod +x run.py
chmod -R 755 frontend/dist

echo "======================================================================"
echo " Setup complete!"
echo " To start ShiftLog Pro manually:"
echo "   source .venv/bin/activate"
echo "   python run.py"
echo ""
echo " To register and start as a systemd service:"
echo "   sudo cp deployment/shiftlog.service /etc/systemd/system/"
echo "   sudo systemctl daemon-reload"
echo "   sudo systemctl enable --now shiftlog"
echo "======================================================================"
