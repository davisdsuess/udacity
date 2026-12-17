#!/usr/bin/env bash
# Runs the seven Phase 1 test scripts and saves each terminal output to
# starter/phase_1/outputs/<script>_output.txt. Needs the proxy (or a real key) configured in .env.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-$ROOT/.venv/bin/python}"
cd "$ROOT/starter/phase_1"
mkdir -p outputs
scripts=("${@:-direct_prompt_agent augmented_prompt_agent knowledge_augmented_prompt_agent rag_knowledge_prompt_agent evaluation_agent routing_agent action_planning_agent}")
for name in ${scripts[@]}; do
  out="outputs/${name}_output.txt"
  echo ">>> $name"
  {
    echo "\$ python ${name}.py"
    echo "# run at $(date -u +%Y-%m-%dT%H:%M:%SZ), OPENAI_BASE_URL from .env (local Codex proxy)"
    echo
    "$PY" -u "${name}.py" 2>&1
  } | tee "$out"
done
rm -f chunks-*.csv embeddings-*.csv
