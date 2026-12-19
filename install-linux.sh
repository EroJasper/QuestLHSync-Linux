#!/bin/sh
# Builds QuestLHSync from this checkout and installs it for the current user, for one of the two ways Linux runs VR.
# Nothing goes outside $HOME and nothing needs root. Run it again after a `git pull` to update.
#
#   ./install-linux.sh steamvr     the SteamVR driver and its dashboard app: builds the SteamVR installer AppImage and
#                                  runs it headless, which copies the driver to ~/.local/share/QuestLHSync/questlhsync
#                                  and registers it with SteamVR (vrpathreg). Close SteamVR first.
#   ./install-linux.sh wivrn       questlhsync-xr for WiVRn/Monado: the AppImage in ~/.local/lib/questlhsync, an app-menu
#                                  entry "QuestLHSync for WiVRn" and a user service (questlhsync-xr.service, not enabled:
#                                  `systemctl --user enable --now questlhsync-xr` starts it with every login, no window)
#   ./install-linux.sh ctl         only qlhs-ctl, the terminal status tool (both of the above install it too)
#   ./install-linux.sh uninstall   removes what the three above put in (keeps ~/.local/share/QuestLHSync: your
#                                  alignment, stations.json and logs)
#
# Builds run in Valve's Steam Runtime SDK image (podman or docker; see scripts/engine.sh), as the release builds do.
set -e
cd "$(dirname "$0")"
SRC=$PWD
BIN=$HOME/.local/bin
LIB=$HOME/.local/lib/questlhsync
APPS=${XDG_DATA_HOME:-$HOME/.local/share}/applications
UNITS=${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user

usage() { sed -n '2,/^set -e/p' "$0" | grep '^#' | sed 's/^# \{0,1\}//'; }

steamvr_running() { pgrep -x vrserver >/dev/null 2>&1 || pgrep -x vrmonitor >/dev/null 2>&1; }

install_ctl() {
  mkdir -p "$LIB" "$BIN"
  install -m 755 src/tools/qlhs_ctl.py "$LIB/qlhs_ctl.py"
  ln -sf "$LIB/qlhs_ctl.py" "$BIN/qlhs-ctl"
  echo "installed qlhs-ctl ($BIN/qlhs-ctl): 'qlhs-ctl watch', 'qlhs-ctl recalibrate', 'qlhs-ctl --help'"
  case ":$PATH:" in *":$BIN:"*) ;; *) echo "note: $BIN isn't on your PATH" ;; esac
}

install_steamvr() {
  if steamvr_running; then
    echo "SteamVR is running: close it first (the installer would stop it), then run this again" >&2
    exit 1
  fi
  ./build.sh --installer
  out/QuestLHSync-steamvr-installer.AppImage --install
  out/QuestLHSync-steamvr-installer.AppImage --status || true
  install_ctl
  echo "done: start SteamVR; QuestLHSync's page is in the SteamVR dashboard"
}

install_wivrn() {
  ./build.sh --wivrn
  mkdir -p "$LIB" "$APPS" "$UNITS"
  # a copy, not a link into the checkout, so a rebuild in progress never runs half written
  install -m 755 out/QuestLHSync-wivrn.AppImage "$LIB/QuestLHSync-wivrn.AppImage.new"
  mv -f "$LIB/QuestLHSync-wivrn.AppImage.new" "$LIB/QuestLHSync-wivrn.AppImage"
  out/questlhsync-xr --icon "$LIB/questlhsync-wivrn.png"
  cat > "$APPS/questlhsync-wivrn.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=QuestLHSync for WiVRn
Comment=Lines lighthouse trackers up with the headset's own tracking, under WiVRn or Monado
Exec=$LIB/QuestLHSync-wivrn.AppImage
Icon=$LIB/questlhsync-wivrn.png
Categories=Utility;Game;
Terminal=false
EOF
  cat > "$UNITS/questlhsync-xr.service" <<EOF
[Unit]
Description=QuestLHSync for WiVRn/Monado (no window; status with qlhs-ctl)
After=graphical-session.target

[Service]
ExecStart=$LIB/QuestLHSync-wivrn.AppImage --no-window
Restart=on-failure
RestartSec=5

[Install]
WantedBy=graphical-session.target
EOF
  systemctl --user daemon-reload 2>/dev/null || true
  update-desktop-database "$APPS" 2>/dev/null || true
  install_ctl
  echo "installed QuestLHSync for WiVRn: open it from the app menu (start lighthouse devices before the headset connects)"
}

uninstall() {
  if [ -x out/QuestLHSync-steamvr-installer.AppImage ]; then
    if steamvr_running; then echo "SteamVR is running: close it first" >&2; exit 1; fi
    out/QuestLHSync-steamvr-installer.AppImage --uninstall || true
  else
    echo "no out/QuestLHSync-steamvr-installer.AppImage here: if the SteamVR driver is installed, remove it with that" \
         "AppImage's --uninstall"
  fi
  systemctl --user disable --now questlhsync-xr.service 2>/dev/null || true
  rm -f "$UNITS/questlhsync-xr.service" "$APPS/questlhsync-wivrn.desktop" "$BIN/qlhs-ctl"
  rm -rf "$LIB"
  systemctl --user daemon-reload 2>/dev/null || true
  echo "removed (your data in ${XDG_DATA_HOME:-$HOME/.local/share}/QuestLHSync stays)"
}

case "$1" in
  steamvr) install_steamvr ;;
  wivrn) install_wivrn ;;
  ctl) install_ctl ;;
  uninstall) uninstall ;;
  -h|--help|"") usage ;;
  *) echo "install-linux.sh: unknown command $1" >&2; usage >&2; exit 2 ;;
esac
