#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
trap 'echo "Installation interrompue. Consulte les messages ci-dessus."; read -r -p "Entrée pour fermer." || true' ERR
if [[ $(uname) != Darwin ]]; then echo "macOS requis"; exit 1; fi
PY=$(command -v python3 || true)
if [[ -z "$PY" ]]; then echo "Installe Python 3 depuis python.org."; exit 1; fi
"$PY" -c 'import sys; assert sys.version_info >= (3,8)'
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Installe les outils Apple avec : xcode-select --install ; puis relance cet installateur."; read -r; exit 1
fi
if /usr/sbin/lsof -nP -iTCP:8765 -sTCP:LISTEN 2>/dev/null | grep -q LISTEN; then
  if ! launchctl print "gui/$(id -u)/local.favorismac.server" >/dev/null 2>&1; then
    echo "Le port 8765 est déjà utilisé. Ferme la V5 (Ctrl+C dans son Terminal), puis relance."; read -r; exit 1
  fi
fi
SUP="$HOME/Library/Application Support/FavorisMac"
APP="$HOME/Applications/FavorisMac.app"
AG="$HOME/Library/LaunchAgents"
LOG="$HOME/Library/Logs/FavorisMac"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$SUP" "$HOME/Applications" "$AG" "$LOG" "$HOME/Documents/FavorisMac" "$TMP/FavorisMac.app/Contents/MacOS"
# Compile before stopping the previous installation.
xcrun swiftc -swift-version 5 -O -framework AppKit Menu.swift -o "$TMP/FavorisMac.app/Contents/MacOS/FavorisMac"
cp Info.plist "$TMP/FavorisMac.app/Contents/Info.plist"
codesign --force --sign - "$TMP/FavorisMac.app"
DOMAIN="gui/$(id -u)"
for LABEL in local.favorismac.menu local.favorismac.server; do launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true; done
cp server.py enhancements.py editor.html "$SUP/"
if [[ -d "$APP" ]]; then rm -rf "$APP"; fi
mv "$TMP/FavorisMac.app" "$APP"
"$PY" - "$PY" "$SUP" "$APP" "$AG" "$LOG" <<'PYCODE'
import sys, plistlib
from pathlib import Path
python, support, app, agents, logs = sys.argv[1:]
for label, args, extra in [
 ('local.favorismac.server',[python,'-u',support+'/server.py'],{'KeepAlive':True,'EnvironmentVariables':{'FAVORIS_NO_BROWSER':'1'},'WorkingDirectory':support}),
 ('local.favorismac.menu',[app+'/Contents/MacOS/FavorisMac'],{'LimitLoadToSessionType':'Aqua'})]:
 d=dict(Label=label,ProgramArguments=args,RunAtLoad=True,StandardOutPath=logs+'/'+label+'.log',StandardErrorPath=logs+'/'+label+'.error.log',**extra)
 with open(Path(agents)/(label+'.plist'),'wb') as f: plistlib.dump(d,f)
PYCODE
for LABEL in local.favorismac.server local.favorismac.menu; do
  launchctl enable "$DOMAIN/$LABEL"
  launchctl bootstrap "$DOMAIN" "$AG/$LABEL.plist"
done
for i in {1..15}; do
  if curl -fsS --max-time 1 http://127.0.0.1:8765/api/health | grep -q FavorisMac; then echo "FavorisMac installé. Étoile dans la barre de menus."; open http://127.0.0.1:8765/live; exit 0; fi
  sleep 1
done
echo "Le serveur ne répond pas. Journaux : $LOG"; open "$LOG"; read -r; exit 1
