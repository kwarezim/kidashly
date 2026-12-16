#!/bin/bash
set -eu
DOMAIN="gui/$(id -u)"
for LABEL in local.favorismac.menu local.favorismac.server; do
 launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
 rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
done
rm -rf "$HOME/Applications/FavorisMac.app" "$HOME/Library/Application Support/FavorisMac"
echo "Services désinstallés. Les favoris Markdown et les journaux sont conservés."
read -r -p 'Entrée pour fermer.' || true
