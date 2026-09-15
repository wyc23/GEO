#!/usr/bin/env bash
set -euo pipefail

PYTHON="${PYTHON:-../../miniconda3/envs/geo/bin/python}"

"$PYTHON" run_evolved_prompt_v9_bundle_experiment.py --resume
"$PYTHON" validate_evolved_prompt_v9_bundle_experiment.py
