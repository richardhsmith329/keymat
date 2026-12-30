#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 richardhsmith329
# SPDX-License-Identifier: GPL-3.0-or-later

# Adds Keymat to your applications menu (no sudo needed).
# Remove it again with: ./install.sh --uninstall
set -euo pipefail

here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
menu_dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
entry="$menu_dir/keymat.desktop"

if [[ "${1:-}" == "--uninstall" ]]; then
    rm -f -- "$entry"
    echo "Removed from the applications menu."
    exit 0
fi

if ! python3 -c "import PyQt6.QtWidgets" 2>/dev/null; then
    echo "PyQt6 is missing. On Ubuntu: sudo apt install python3-pyqt6" >&2
    exit 1
fi

mkdir -p -- "$menu_dir"
cat > "$entry" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Keymat
GenericName=Password Generator
Comment=Generate secure passwords and passphrases
Exec="$here/keymat"
Icon=$here/keymat_app/data/keymat.svg
Terminal=false
Categories=Utility;Security;
Keywords=password;passphrase;security;generator;
DESKTOP
echo "Added to the applications menu. If you move this folder, run this script again."
