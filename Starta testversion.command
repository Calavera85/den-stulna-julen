#!/bin/bash
# Dubbelklicka för att starta testversionen av Den stulna julen:
# alla luckor öppna och spelbart på tangentbordet utan mobiler. Sparar i en egen profil.
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 saknas. Installera det genom att köra:  xcode-select --install"
  read -p "Tryck Enter för att stänga."
  exit 1
fi
python3 server.py --test
