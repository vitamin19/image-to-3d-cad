#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${CAD_VENV_DIR:-$SCRIPT_DIR/.venv}"

echo "[1/3] Creating Python virtual environment at: $VENV_DIR"
python3 -m venv "$VENV_DIR"

echo "[2/3] Installing Python dependencies (trimesh, manifold3d, numpy)..."
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$SCRIPT_DIR/requirements.txt"

echo "[3/3] Verifying CLI and optional Blender..."
"$VENV_DIR/bin/python" "$SCRIPT_DIR/scripts/mesh_to_cad.py" --help >/dev/null
if command -v blender >/dev/null 2>&1; then
  echo "Found Blender: $(blender --version | head -n 1)"
else
  echo "Note: Blender not found in PATH (optional, only needed for Cycles PNG previews)."
fi

echo "Setup complete! Activate with: source \"$VENV_DIR/bin/activate\""
