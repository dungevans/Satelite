#!/usr/bin/env bash
# Ablation launcher on dynamic_mesh.yaml using best validation checkpoints.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON_BIN:-python}"
if [[ -x ".venv/bin/python" ]]; then PY=".venv/bin/python"; fi
CFG="${1:-configs/dynamic_mesh.yaml}"

"$PY" -m leo_graph_rl.train --config "$CFG" --out results/ablation_graph
"$PY" -m leo_graph_rl.train --config "$CFG" --out results/ablation_no_dual --no-dual
"$PY" -m leo_graph_rl.train --config "$CFG" --out results/ablation_no_atp --no-atp-observation
"$PY" -m leo_graph_rl.train --config "$CFG" --out results/ablation_delay_surr --delay-surrogate
"$PY" -m leo_graph_rl.train --config "$CFG" --out results/ablation_mlp --encoder mlp

for label in graph no_dual no_atp delay_surr mlp; do
  "$PY" -m leo_graph_rl.evaluate --config "$CFG" \
    --checkpoint "results/ablation_${label}/best_model.pt" \
    --out "results/ablation_${label}_eval"
done
