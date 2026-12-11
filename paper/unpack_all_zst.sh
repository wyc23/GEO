#!/usr/bin/env bash
# One-click decompression helper for collaborators analyzing the GEO full-320 paper package.
# Usage:
#   bash unpack_all_zst.sh           # Unpacks core JSONL results & raw datasets (~390 MB)
#   bash unpack_all_zst.sh --all     # Also unpacks all per-query raw HTTP/LLM service_calls logs (~4.2 GB)
set -euo pipefail

PAPER_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PAPER_DIR"

if ! command -v zstd >/dev/null 2>&1; then
  echo "ERROR: 'zstd' is not installed. Install via: sudo apt install zstd  (or: brew install zstd / conda install zstd)" >&2
  exit 1
fi

UNPACK_CALL_LOGS=0
if [[ "${1:-}" == "--all" ]]; then
  UNPACK_CALL_LOGS=1
fi

echo "=== [1/2] Decompressing all .jsonl.zst dataset & experiment result files ==="
while IFS= read -r -d '' zf; do
  out="${zf%.zst}"
  echo "  -> $out"
  zstd -d -f -q "$zf" -o "$out"
done < <(find . -type f -name "*.jsonl.zst" -print0 | sort -z)

if [[ "$UNPACK_CALL_LOGS" -eq 1 ]]; then
  echo "=== [2/2] Extracting all .tar.zst raw intermediate LLM API call trace archives ==="
  while IFS= read -r -d '' tf; do
    dest_dir="$(dirname "$tf")/$(basename "$tf" .tar.zst)"
    mkdir -p "$dest_dir"
    echo "  -> $dest_dir/"
    tar --use-compress-program=zstd -xf "$tf" -C "$dest_dir"
  done < <(find . -type f -name "*.tar.zst" -print0 | sort -z)
else
  echo "=== [2/2] Skipped multi-GB raw API call archives (*.tar.zst). Pass '--all' to extract them too. ==="
fi

echo "Done!"
