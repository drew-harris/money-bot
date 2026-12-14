#!/bin/sh
# Refresh the unpublished compiler and runtime from a Thermal source checkout.
set -eu
src=$(realpath "${1:?usage: sh scripts/vendor-thermal.sh /path/to/thermal}")
cd "$(dirname "$0")/.."
mkdir -p vendor
archive="$PWD/vendor/thermal-src.tar.gz"
trap 'rm -f "$archive.tmp"' EXIT
cd "$src"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
    -czf "$archive.tmp" Cargo.toml Cargo.lock \
    crates/thermal-*/Cargo.toml crates/thermal-*/src \
    editors/tree-sitter-thermal/grammar.js editors/tree-sitter-thermal/install-helix.sh \
    editors/tree-sitter-thermal/queries/*.scm \
    packages/runtime/src packages/runtime/package.json \
    packages/ts-bridge/bridge.mjs packages/ts-bridge/shape.mjs \
    packages/ts-bridge/src packages/ts-bridge/package.json
mv "$archive.tmp" "$archive"
