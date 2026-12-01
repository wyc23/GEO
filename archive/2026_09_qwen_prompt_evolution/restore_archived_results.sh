#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT_DIR"

for archive in artifacts/results/*.jsonl.zst; do
  output="$(basename "${archive%.zst}")"
  zstd --decompress --force "$archive" -o "$output"
done

sha256sum --check artifacts/results/SHA256SUMS
