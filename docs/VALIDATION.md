# Validation Record — `leo_graph_rl` v0.3.0

## 1. Environment & Regression Test Suite

- **Python / Libraries verified**: Python `3.11.18`, PyTorch (CPU), SciPy HiGHS (`scipy.optimize.linprog`), NetworkX, NumPy, official **Gymnasium**, and **SGP4** (`pip install -e ".[tle]"`).
- **Test command**: `pytest -q` (from `leo_graph_rl_env/` root, `PYTHONPATH`/editable install active).
- **Result**: **52 passed in < 10 s** covering `test_atp.py`, `test_dujo_and_milp.py`, `test_invalid.py`, `test_oracle.py`, `test_policy.py`, `test_routing.py`, `test_trace.py`, and `test_v02_fixes.py`.

## 2. Checked Physical, RL & Baseline Invariants

1. **Matching constraints**: Every terminal is incident to at most one selected LISL (`sum_e c[e,t] <= 1`) and only visible links (`c[e,t] <= visible[e,t]`) are permitted. `force_maximal=True` guarantees `nonmaximal_decision_fraction == 0.0`.
2. **Causal ATP dynamics**: Newly acquired link with `d=2` transitions strictly as `a=[0, 0, 1, 1]`; unready links occupy terminals without carrying flow; visibility drops or unselections reset acquisition age to `0`; `d=0` links become ready immediately; `export_state()` preserves age across rolling horizons.
3. **Observation masking & schema (`OBS_VERSION = 3`)**:
   - `gymnasium.utils.env_checker.check_env` passes in projection mode.
   - `obs['terminal_satellite']` matches `trace.terminal_satellite`.
   - `hide_dual=True` zeroes `price`, `price_observed`, `dual_potential`, and `edge_load`.
   - `hide_atp=True` zeroes `atp_progress`, `previous`, `ready_if_kept`, `price_observed`, `edge_load`, and `delay`.
4. **Graph encoder & PPO correctness**:
   - `_GraphLayer` masks out invisible edges (`action_mask == 0`) exactly and pools intra-satellite terminals via `sat_ids`.
   - `actor_parameters()` and `critic_parameters()` form a disjoint, complete partition of `model.parameters()`, enabling independent gradient clipping (`max_grad_norm=0.5`).
   - Initial update-1 KL divergence verified at `approx_kl = 2.52e-7` (`clip_fraction = 0.0`) after orthogonal small-gain init (`edge_query`, `edge_key`, `_GraphLayer.update`).
   - `evaluate_sequence()` and `evaluate_batch()` match rollout `old_log_prob` within `3.81e-6`.
5. **FSO channel & SGP4 TLE geometry**:
   - `fso_gaussian_capacity_gbps` matches the reference log-linear Gaussian optical beam attenuation curve and decays monotonically with distance (`{500: 4.762, 1000: 2.778, 1500: 1.669, 2000: 0.979, 3000: 0.326, 3500: 0.194}` Gbps).
   - `data/processed/starlink_suite/{train,val,test}` built with `scripts/build_tle_dataset.py` spans 24 h in non-overlapping 45-min steps (`train=16`, `val=6`, `test=10`, top-degree gateways, zero isolated gateways).
6. **Baselines & offline oracle**:
   - Exact DP clairvoyant oracle (`leo_graph_rl.oracle`) matches environment rewards on toy traces.
   - `dujo`, `myopic_milp`, `rolling_milp`, and `clairvoyant_rolling_milp` are unit-tested (`tests/test_dujo_and_milp.py`) and verified across all evaluation suites.

## 3. Verified Experimental Artifacts (`results/paper_v03/`)

- `results/paper_v03/dynamic_mesh/`: 10 test traces, 8 classical/optimization baselines + 5 RL variants × 5 seeds (`2026–2030`) -> `aggregated_summary.json`, `table_main.tex`, `table_ablation.tex`.
- `results/paper_v03/starlink_tle/`: 10 held-out 24h TLE test windows, 7 baselines + 3 RL variants × 3 seeds (`2026–2028`) with causal `myopic_milp` warm-start -> `aggregated_summary.json`, `table_main.tex`, `table_ablation.tex`.
- `results/paper_v03/sweeps/`: `atp_sweep.json` ($\tau_{\mathrm{ATP}} \in \{0,10,20,30,50\}\text{ s}$, `n=10`), `scale_sweep.json` ($S \in \{16,32,64,128\}$, `n=5`), and `load_sweep.json` (`0.6x, 1.0x, 1.5x`, `n=5`).
- `results/paper_v03/figures/`: 5 publication figures (`fig1_learning_curves` through `fig5_starlink_tle`) at 300 DPI in PNG and PDF formats.
