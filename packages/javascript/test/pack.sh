#!/usr/bin/env bash
# Run from packages/javascript with a disposable destination.
set -euo pipefail
target="$(mktemp -d)"
trap 'rm -rf "$target"' EXIT
npm pack --pack-destination "$target" >/dev/null
cp test/consumer.mts test/sdk.test.mjs "$target/"
cd "$target"
printf '%s\n' '{"private":true,"type":"module"}' >package.json
npm install --offline --ignore-scripts --no-audit --no-fund ./*.tgz
pkg=node_modules/@wauprianto/indodatakit
for file in index.js index.d.ts NOTICE.md README.md dist/regions.js dist/LICENSE \
    dist/licenses/WILAYAH.txt dist/licenses/DATASET-WILAYAH.txt; do
  test -s "$pkg/$file"
done
node --test sdk.test.mjs
if [[ -n "${TS_COMPILER:-}" ]]; then
  "$TS_COMPILER" --noEmit --strict --module NodeNext --target ES2022 consumer.mts
fi
