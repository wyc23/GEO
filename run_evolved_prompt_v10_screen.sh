#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-../../miniconda3/envs/geo/bin/python}"

"$PYTHON" screen_evolved_prompt_v9_bundles.py \
  --prompt-file evolved_prompt_v10.md \
  --verifier-profile v10 \
  --resume \
  --output-jsonl evolved_v10_generated_bundle_dev18_screen.jsonl \
  --output-md EVOLVED_PROMPT_V10_GENERATED_BUNDLE_DEV18_SCREEN.md

"$PYTHON" validate_evolved_prompt_v9_bundles.py \
  --prompt-file evolved_prompt_v10.md \
  --verifier-profile v10 \
  --screen-jsonl evolved_v10_generated_bundle_dev18_screen.jsonl \
  --output EVOLVED_PROMPT_V10_GENERATED_BUNDLE_DEV18_SCREEN_VALIDATION.md
