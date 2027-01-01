#!/bin/bash
#
# instalar:
# WINEPREFIX="/userdata/saves/windows/cuphead" winetricks d3dx9 vcrun2015
#
set -euo pipefail

GAME_DIR="$(cd "$(dirname "$0")" && pwd)"
GAME_EXE="Broforce.exe"
PREFIX="/userdata/saves/windows/broforce"
LOG="$GAME_DIR/launch.log"

export WINEPREFIX="$PREFIX"
export WINEARCH=win64

RUNNER="wine"

[ ! -d "$PREFIX" ] && mkdir -p "$PREFIX" && $RUNNER wineboot -u >> "$LOG" 2>&1

cd "$GAME_DIR"
exec $RUNNER "$GAME_EXE" >> "$LOG" 2>&1