#!/bin/bash
# Dubbelklicka för att spela Den stulna julen i tv:ns webbläsare.
# Startar spelet på Macen utan att öppna något fönster här; tv:n öppnar adressen som skrivs ut nedan.
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 saknas. Installera det genom att köra:  xcode-select --install"
  read -p "Tryck Enter för att stänga."
  exit 1
fi
python3 server.py --tv
