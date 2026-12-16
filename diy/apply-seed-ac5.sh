#!/usr/bin/env bash
# ============================================================================
# Inject the BeeconMini SEED AC5 board support into a fresh fanchmwrt checkout.
# Usage:  bash apply-seed-ac5.sh /path/to/fanchmwrt
# ============================================================================
set -euo pipefail

ADAPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${1:?usage: apply-seed-ac5.sh <fanchmwrt-repo-dir>}"

if [ ! -f "$REPO/target/linux/mediatek/image/filogic.mk" ]; then
  echo "ERROR: $REPO does not look like a fanchmwrt checkout" >&2
  exit 1
fi

echo "[1/4] install board DTS"
cp "$ADAPT_DIR/mt7987a-beeconmini-seed-ac5.dts" \
   "$REPO/target/linux/mediatek/dts/mt7987a-beeconmini-seed-ac5.dts"

echo "[2/4] append device definition to filogic.mk"
if ! grep -q "Device/beeconmini_seed-ac5" "$REPO/target/linux/mediatek/image/filogic.mk"; then
  cat "$ADAPT_DIR/files/filogic.mk.snippet" \
    >> "$REPO/target/linux/mediatek/image/filogic.mk"
fi

echo "[3/4] install .config"
cp "$ADAPT_DIR/files/seed-ac5.config" "$REPO/.config"

echo "[4/4] done. Next:"
echo "    cd $REPO"
echo "    make defconfig"
echo "    make -j\$(nproc)"
