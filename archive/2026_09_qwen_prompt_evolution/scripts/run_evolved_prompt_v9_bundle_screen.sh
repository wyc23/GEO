#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-../../miniconda3/envs/geo/bin/python}"

"$PYTHON" screen_evolved_prompt_v9_bundles.py --resume
"$PYTHON" validate_evolved_prompt_v9_bundles.py
