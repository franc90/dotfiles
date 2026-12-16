#!/usr/bin/env bash

set -euo pipefail

readonly KEYBINDINGS_SCHEMA="org.gnome.settings-daemon.plugins.media-keys"
readonly ALACRITTY_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/alacritty/"
readonly FIREFOX_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/firefox/"
readonly FILES_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/files/"
readonly WALLPAPER_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/wallpaper/"

if ! command -v gsettings >/dev/null 2>&1; then
  echo "Skipping GNOME shortcut configuration: gsettings not found."
  exit 0
fi

if [[ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
  echo "Skipping GNOME shortcut configuration: no session bus available."
  exit 0
fi

current_bindings="$(gsettings get "$KEYBINDINGS_SCHEMA" custom-keybindings)"

add_binding_value() {
  local current="$1"
  local value="$2"

  if [[ "$current" == "@as []" || "$current" == "[]" ]]; then
    printf "['%s']" "$value"
  elif [[ "$current" == *"'$value'"* ]]; then
    printf "%s" "$current"
  else
    current="${current%]}"
    printf "%s, '%s']" "$current" "$value"
  fi
}

set_binding() {
  local path="$1"
  local name="$2"
  local command="$3"
  local binding="$4"
  local schema_path="${KEYBINDINGS_SCHEMA}.custom-keybinding:${path}"

  gsettings set "$schema_path" name "$name"
  gsettings set "$schema_path" command "$command"
  gsettings set "$schema_path" binding "$binding"
}

updated_bindings="$(add_binding_value "$current_bindings" "$ALACRITTY_PATH")"
updated_bindings="$(add_binding_value "$updated_bindings" "$FIREFOX_PATH")"
updated_bindings="$(add_binding_value "$updated_bindings" "$FILES_PATH")"
updated_bindings="$(add_binding_value "$updated_bindings" "$WALLPAPER_PATH")"
gsettings set "$KEYBINDINGS_SCHEMA" custom-keybindings "$updated_bindings"

set_binding "$ALACRITTY_PATH" "Alacritty" "alacritty" "<Super>Return"
set_binding "$FIREFOX_PATH" "Firefox" "firefox" "<Super>b"
set_binding "$FILES_PATH" "Files" "nautilus --new-window \"$HOME\"" "<Super>f"
set_binding "$WALLPAPER_PATH" "Change wallpaper" "$HOME/.local/bin/changeWallpaper" "<Super>w"

# Extend GNOME's close-window shortcuts while preserving existing bindings.
current_close_bindings="$(gsettings get org.gnome.desktop.wm.keybindings close)"
updated_close_bindings="$(add_binding_value "$current_close_bindings" "<Super>F4")"
gsettings set org.gnome.desktop.wm.keybindings close "$updated_close_bindings"
