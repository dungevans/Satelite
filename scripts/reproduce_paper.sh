#!/usr/bin/env bash
# Full publication reproduction pipeline for leo_graph_rl v0.4.0.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON_BIN:-python}"
if [[ -x ".venv/bin/python" ]]; then PY=".venv/bin/python"; fi

"$PY" -m pytest -q
"$PY" scripts/build_tle_dataset.py

"$PY" scripts/run_paper_experiments.py multiseed \
  --config configs/dynamic_mesh.yaml \
  --variants graph mlp no_ar no_dual no_atp delay_surrogate \
  --seeds 2026 2027 2028 2029 2030 \
  --workers 10 \
  --out results/paper_v04/dynamic_mesh

"$PY" scripts/run_paper_experiments.py starlink \
  --config configs/starlink_tle.yaml \
  --variants graph mlp no_dual \
  --seeds 2026 2027 2028 2029 2030 \
  --workers 10 \
  --out results/paper_v04/starlink_tle

"$PY" scripts/run_paper_experiments.py atp-sweep --config configs/dynamic_mesh.yaml --mesh-dir results/paper_v04/dynamic_mesh --out results/paper_v04/sweeps
"$PY" scripts/run_paper_experiments.py scale-sweep --config configs/dynamic_mesh.yaml --mesh-dir results/paper_v04/dynamic_mesh --out results/paper_v04/sweeps
"$PY" scripts/run_paper_experiments.py load-sweep --config configs/dynamic_mesh.yaml --mesh-dir results/paper_v04/dynamic_mesh --out results/paper_v04/sweeps
"$PY" scripts/run_paper_experiments.py oracle-bench --config configs/dynamic_mesh.yaml --mesh-dir results/paper_v04/dynamic_mesh --workers 8 --out results/paper_v04/sweeps

"$PY" scripts/plot_paper_figures.py --root results/paper_v04 --out results/paper_v04/figures
