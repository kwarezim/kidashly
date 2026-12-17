#!/bin/bash
set -eu
DOMAIN="gui/$(id -u)"
for LABEL in local.kidashly.menu local.kidashly.server; do
 launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
 rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
done
rm -rf "$HOME/Applications/KiDashly.app" "$HOME/Library/Application Support/KiDashly"
echo "Services désinstallés. Les favoris Markdown et les journaux sont conservés."
read -r -p 'Entrée pour fermer.' || true
