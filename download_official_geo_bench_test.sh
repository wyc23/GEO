#!/usr/bin/env bash
set -euo pipefail

revision="d60a5051227ab4b7e8f63429a3d25a574a827f9f"
expected_sha256="33d721e7e779f9ac71892893680954bc8c5bbc4441effc6e11cc8e8c52ea55a6"
output="${1:-official_geo_bench_test.jsonl}"
url="https://huggingface.co/datasets/GEO-Optim/geo-bench/resolve/${revision}/test.jsonl"

if [[ -f "$output" ]] && [[ "$(sha256sum "$output" | awk '{print $1}')" == "$expected_sha256" ]]; then
  echo "Official GEO-Bench test data already verified: $output"
  exit 0
fi

tmp="${output}.download"
rm -f "$tmp"
env -u ALL_PROXY -u all_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  -u http_proxy -u https_proxy \
  curl -L --fail --retry 3 --progress-bar -o "$tmp" "$url"

actual_sha256="$(sha256sum "$tmp" | awk '{print $1}')"
if [[ "$actual_sha256" != "$expected_sha256" ]]; then
  echo "SHA-256 mismatch: expected $expected_sha256, got $actual_sha256" >&2
  exit 1
fi

mv "$tmp" "$output"
echo "Downloaded and verified $output"
