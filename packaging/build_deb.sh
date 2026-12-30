#!/usr/bin/env bash
set -eu

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
VERSION="${1:-1.0.0}"
ARCH="$(dpkg --print-architecture)"
STAGING_DIR="$(mktemp -d)"
OUTPUT_DIR="$ROOT_DIR/dist"
PACKAGE_DIR="$STAGING_DIR/aichat"

trap 'rm -rf "$STAGING_DIR"' EXIT

install -d "$PACKAGE_DIR/DEBIAN" "$PACKAGE_DIR/opt/aichat" \
  "$PACKAGE_DIR/usr/bin" "$PACKAGE_DIR/usr/share/applications" \
  "$PACKAGE_DIR/usr/share/doc/aichat"

cat > "$PACKAGE_DIR/DEBIAN/control" <<EOF
Package: aichat
Version: $VERSION
Section: net
Priority: optional
Architecture: $ARCH
Depends: python3, python3-tk
Maintainer: AI-with-API
Description: AI-with-API desktop application
 A bilingual AI chat and coding assistant desktop application.
EOF

install -m 0644 "$ROOT_DIR/gui.py" "$ROOT_DIR/agent_engine.py" \
  "$ROOT_DIR/accounts_manager.py" "$ROOT_DIR/extensions_manager.py" \
  "$ROOT_DIR/i18n.py" "$PACKAGE_DIR/opt/aichat/"
install -m 0755 "$ROOT_DIR/packaging/linux/aichat" "$PACKAGE_DIR/usr/bin/aichat"
install -m 0644 "$ROOT_DIR/packaging/linux/aichat.desktop" \
  "$PACKAGE_DIR/usr/share/applications/aichat.desktop"
install -m 0644 "$ROOT_DIR/LICENSE" \
  "$PACKAGE_DIR/usr/share/doc/aichat/LICENSE"
install -m 0644 "$ROOT_DIR/THIRD_PARTY_NOTICES.md" \
  "$PACKAGE_DIR/usr/share/doc/aichat/THIRD_PARTY_NOTICES.md"
install -m 0644 "$ROOT_DIR/README.MD" "$ROOT_DIR/README_VN.md" \
  "$ROOT_DIR/README_EN.md" "$PACKAGE_DIR/usr/share/doc/aichat/"

mkdir -p "$OUTPUT_DIR"
dpkg-deb --build --root-owner-group "$PACKAGE_DIR" \
  "$OUTPUT_DIR/ai-with-api_${VERSION}_${ARCH}.deb"
