#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
readonly SOURCE_DIR="$SCRIPT_DIR/../system/nillkin-pointer"

install_file() {
    local filename="$1" target="$2" mode="$3"
    local source="$SOURCE_DIR/$filename"

    if [[ -e "$target" || -L "$target" ]]; then
        if ! sudo cmp -s -- "$source" "$target"; then
            # Keep the previous .bak as a numbered backup on subsequent updates.
            sudo cp -a --backup=numbered --no-target-directory -- "$target" "$target.bak"
        fi
    fi
    sudo install -D -o root -g root -m "$mode" -- "$source" "$target"
}

install_file nillkin_pointer_bridge.py /usr/local/libexec/nillkin_pointer_bridge.py 0755
install_file nillkin-pointer@.service /etc/systemd/system/nillkin-pointer@.service 0644
install_file 90-nillkin-pointer.rules /etc/udev/rules.d/90-nillkin-pointer.rules 0644
install_file 90-nillkin-keyboard.hwdb /etc/udev/hwdb.d/90-nillkin-keyboard.hwdb 0644

sudo systemd-hwdb update
sudo systemctl daemon-reload
sudo udevadm control --reload-rules

echo "NILLKIN pointer bridge and Alt/Command swap installed. Reconnect the keyboard to apply them."
