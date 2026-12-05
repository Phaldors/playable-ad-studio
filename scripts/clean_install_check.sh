#!/usr/bin/env bash
# Clean-clone install check: clones the COMMITTED state of this repository into a temporary directory, builds a fresh
# virtual environment, installs requirements.txt exactly as the README says, and runs the CLI and the tests there.
# It catches tests or docs that only work because of files that are not in git (assets/, runs/, studio/ext_modules/).
#   scripts/clean_install_check.sh            # offline tests only (about 1 minute)
#   scripts/clean_install_check.sh --full     # whole suite in a real browser (needs Chrome; about 8 minutes)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python3.12}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

git clone -q "$ROOT" "$TMP/repo"
cd "$TMP/repo"
echo "commit under test: $(git log --oneline -1)"
"$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m studio.pipeline --help > /dev/null
echo "install + CLI: ok"

if [ "${1:-}" = "--full" ]; then
  .venv/bin/python -m pytest tests -q -p no:cacheprovider -n 16 --timeout=1800
else
  .venv/bin/python -m pytest -q -p no:cacheprovider \
    tests/test_config.py tests/test_orchestrator.py tests/test_orchestrator_fuzz.py tests/test_revise.py \
    tests/test_variants.py tests/test_ab_explain.py tests/test_abresults.py tests/test_studio_ab_brand.py \
    tests/test_brandkit_lang.py tests/test_analytics.py tests/test_sim_agent.py tests/test_rag.py \
    tests/test_export_and_tweaker.py tests/test_assetfix.py -k "not g18"
fi
echo "clean-clone check: PASSED"
