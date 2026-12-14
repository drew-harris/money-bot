#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# Thermal resolves the bridge and runtime relative to the compiler source.
# Keep the Cargo cache between installs but replace the source tree as a unit.
mkdir -p .thermal
rm -rf .thermal/crates .thermal/packages .thermal/editors
tar -xzf vendor/thermal-src.tar.gz -C .thermal
# Tree-sitter loads grammar.js as CommonJS even in an ESM application.
printf '%s\n' '{"type":"commonjs"}' > .thermal/editors/package.json
ln -s ../../../node_modules .thermal/packages/ts-bridge/node_modules
esbuild .thermal/packages/runtime/src/runtime.ts .thermal/packages/runtime/src/gateway.ts \
    --bundle --platform=node --target=node22 --format=esm \
    --outdir=.thermal/packages/runtime/dist --out-extension:.js=.mjs
cargo build --release --locked --manifest-path .thermal/Cargo.toml \
    --target-dir .thermal/target -p thermal-cli
ln -sf ../../.thermal/target/release/thermal node_modules/.bin/thermal
