#!/bin/bash
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo 'Python 3 est nécessaire : https://www.python.org/downloads/macos/'
  read -r -p 'Entrée pour fermer.'; exit 1
fi
exec python3 server.py "$@"
