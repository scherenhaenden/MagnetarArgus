#!/bin/zsh
set -u

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

clear
echo "MagnetarArgus launcher"
echo

if ! ./run_app.sh; then
  status=$?
  echo
  echo "Launcher failed with exit code $status"
  echo "Press Enter to close..."
  read -r _
  exit "$status"
fi
