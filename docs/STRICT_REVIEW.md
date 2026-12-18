# Referee report on ATP-Aware Graph Reinforcement Learning for Dynamic Laser Inter-Satellite Link Scheduling

**Recommendation — weak reject in the current round.** The measured trade-off is interesting. The paper misstates the hardware budget and comparator, attributes effects to components that were changed together, and draws scaling conclusions from runs that were skipped. These affect the central argument. I would reconsider a revision with narrower claims and targeted controls.

References to lines below use the original paper_conference_6p.tex. Code paths are relative to leo_graph_rl_env. I inspected all six rendered pages, source, saved build log, experiment scripts, saved traces and results. The earlier paired analysis is in SUBMISSION_REVIEW.md. I did not retrain policies, recompile TeX, verify every reference or assume a specific conference template.

## 1. What the numbers establish

| Test | Full | Comparator | Interpretation |
|---|---:|---:|---|
| Mesh, 20 s | 9,965.4 | Grid heuristic 9,471.3 | +5.2%, paired 95% interval for the gain [44.8, 928.6] Gbit |
| Mesh, 20 s | 9,965.4 | RH-MILP 11,812.2 | 15.6% less volume, 7.11 vs 205.26 ms per decision |
| Mesh, 20 s | 9,965.4 | Local-MLP 9,633.5 | Paired gain interval [−15.4, 641.7] Gbit includes zero |
| Mesh, 50 s | 6,878 | Local-MLP 7,207, grid 7,094 | Beats the four-slot solver, trails two simpler policies |
| TLE, 20 s | 2,668.1 | Grid heuristic 1,801.9 | +48.1% against this implementation |
| TLE, 20 s | 2,668.1 | MRate 2,647.0, Local-MLP 2,684.1 | Neither paired difference excludes zero |
| Mesh, 128 satellites | 9,028 | Local-MLP 8,514 | Promising transfer across five traces. Full takes 17.16 ms vs 14.46 ms |

Volumes are Gbit per 600 s episode. Intervals resample paired traces after averaging the trained seeds. They are conditional on these checkpoints. Ten windows from one interleaved day do not establish performance across days or constellations. An interval spanning zero establishes neither superiority nor equivalence.

## 2. Major issues and remedies

### A. Terminal count changes the feasible set (lines 109, 180)

All ten TLE test files contain 24 satellites and 48 terminals. The generator assigns two terminals per satellite (src/leo_graph_rl/orbits.py, lines 247–253 and 316–319). Four would permit 48 simultaneous links before visibility constraints, whereas these traces permit at most 24. Report two in both suites. Describe the along-track versus cross-track direction test in orbits.py, lines 164–170. A four-terminal claim requires regenerated geometry, retraining and reevaluation. Correcting the reported two-terminal setup alone requires no rerun.

### B. The reference topology is misidentified (lines 80, 89–91, 199, 213, 236)

In src/leo_graph_rl/baselines.py, lines 19–32 and 81–94, the matcher first retains visible previous links. It fills remaining terminals greedily using an adjacency bonus, visibility fraction and a small rate term. Cross-plane offsets are not fixed. A permanently fixed topology would not use these decisions. Replace “reproduced +Grid” with “grid-biased persistence” throughout, including figure legends. Remove the causal claim that rigid rings explain the gap. For a claim against published +Grid, implement an explicitly defined static port assignment under the same two-port budget, document unavailable neighbors and report both variants. A ring with two neighbors already consumes both ports.

### C. Unknown traffic and known geometry are conflated (lines 136, 180)

RH-MILP reads future visibility AND capacity within the window, holding current gateway supply and demand fixed (milp.py, lines 101–103 and 207). The actor receives the visible fraction over slots t through min(t+11,T−1), including the present (env.py, lines 181–182). These are different information sets. Amend P1 to allow current supply, demand and capacities and specify precisely which schedules are known. Explicitly assume scheduled synthetic outages are predictable. If they represent unannounced failures, rerun with forecast-only inputs. Avoid calling this future traffic leakage.

### D. The horizon argument needs a control (lines 80, 89, 136, 236)

For a fresh link started at t, the first payload slot is t+d. A W-slot plan ends at t+W−1. The first invisible payoff therefore occurs at d ≥ W, including equality. Previously held links can still pay off. The sweep jumps from 30 to 50 s and misses the 40 s boundary. The code caps W at four (milp.py, lines 359–363). The result is specific to that horizon and terminal objective.

Add 40 s and compare W=4 with W=6 or 8 at 40 and 50 s using identical traces. Report time limits, achieved gaps, feasible incumbent rates and latency. For W=6 at 50 s there is one possible payload slot for a fresh link. Keep a matched-time-budget comparison. Without this control, report the observed decline and remove the claim that bootstrapping caused robustness.

### E. Scalability and real-time conclusions exceed the timing evidence (lines 80, 213, 236, 240)

scripts/run_paper_experiments.py, lines 424–426, skips RH-MILP above 32 satellites. Missing results cannot establish intractability. The default solver budget is 250 ms with a 1% target gap (milp.py, lines 356–357). Both 7.11 and 205.26 ms are below a 10,000 ms slot on average. At S=16 and 32 the blossom matchers are faster than Full. Full becomes faster at 64 and 128 in the saved sweep.

Write “We evaluated RH-MILP through S=32.” Report CPU, threads, batch size, warm-up and p95/p99 total times. The recorded lp_ms_per_slot includes maximality checks, ATP transition and feature construction (evaluate.py, lines 103–110). Rename it or time the LP separately. Explain why the five-trace scaling run reports 3.18 ms at S=16 while Table I reports 7.11 ms. Use a common timing protocol before comparing across runs.

### F. Component attribution is too strong (lines 156, 213, 236)

No Dual also removes edge load. No ATP also removes the previous selection, readiness, delay, observation flag and edge load (env.py, lines 191–200). Rename these grouped masks and list their contents. To claim an isolated dual effect, retain load and remove only price-related channels, then run a load-only removal. On mesh, No Dual and No AR both have higher mean volume than Full. On TLE the paired Full minus No Dual interval is [−15.1, 258.1] Gbit. Report the reduction in starts from 90.4 to 24.1 separately. Avoid inferring stability from five seed SDs alone.

For a GNN contribution claim, prioritize paired Full vs Local-MLP on fresh independent windows and larger meshes. Match training budgets and disclose parameter counts. Include a teacher-only checkpoint if attributing TLE performance to PPO after cloning. Avoid selecting new hyperparameters based on the current test windows.

### G. Model realism and fairness (lines 109, 120, 180, 213)

The TLEs drive orbital geometry. Gateway satellites are selected offline using accumulated visibility across the window, with a preference for nonadjacent sources (orbits.py, lines 275–302). Supply stays fixed. This is a topology-conditioned synthetic feeder model. State it explicitly and avoid suggesting that terrestrial feeder contacts were simulated. Test fixed gateway placement or independent windows if claiming deployment robustness.

State the range cutoff, field-of-regard angle, Earth blockage rule, port mounting and TLE epoch from the actual generation record. Define the divergence convention and whether noise current is integrated over bandwidth. The constant ATP delay is a slot-quantized assumption. Distinguish deterministic outage-adjusted rates from sampled pointing failures. Report a sensitivity case if claiming hardware robustness.

Define Jain's index over positive-demand destination satellites, using x_i = total served / total demand and J = (Σx_i)² / (n Σx_i²), consistent with evaluate.py, lines 78–81 and 141. This is satellite-level satisfaction. A sum-rate LP can have multiple optimal service allocations. Check fairness sensitivity to tie-breaking or use a secondary fairness objective before attributing fairness to the scheduler.
The evaluator assigns J=1 when all satisfaction ratios are zero. Treat this case as undefined and report zero-service frequency separately. All 620 rows in the available two-suite per_trace.csv files had positive volume, so this edge case does not explain those results. The separately merged grid and LDM summaries lack these rows.

## 3. Equations, notation and implementation

| Lines | Problem | Correction |
|---|---|---|
| 120–127 | Equation (2) maximizes positive throughput but attaches nonpositive solver marginals directly to it. | Use nonnegative dual variables for the written maximization. Define the negative marginals separately for the equivalent minimization. Specify s ≠ d and quantify arcs, sources and destinations. |
| 120, 89 | routing.py uses linprog(method='highs'). The text asserts dual revised simplex and conflates an LP algorithm with the integer solver. | Say “HiGHS solves the fixed-path rate LP.” Describe the MILP separately. State that its internal flow planning differs from the common fixed-path evaluation. |
| 127, 136 | Arc prices become edge prices without a mapping. | Define λ_e,t = λ_{σ(u),σ(v),t} for a ready terminal pair and state how inactive entries are encoded. Distinguish a heuristic potential from a dual derivative. |
| 131–138 | P1 optimizes a sequence with causality only in prose. | Write max over causal policies of E[Σ Δt Y*t], with c_t sampled from π(· given information available at t). Specify initial conditions and distinguish this from the discounted training objective. |
| 138, 175 | env.py:164 clamps exogenous inputs to T−1 while ppo.py:62–63 bootstraps from the returned observation. The boundary mixes updated ATP state with repeated external inputs. | Disclose the approximation. For continuing training supply a real next snapshot and lookahead padding. For a finite episode terminate with zero continuation. Compare before claiming a bootstrap benefit. |
| 169–175 | The symbol K counts edges but the sequence also contains STOP. S_k alone does not define the feasible mask. | Use K selections plus a forced STOP of probability one. Condition each distribution on the selected prefix or on both summary and mask. Define the loss for an empty matching. |
| 175 | The normalized ratio is the Kth root of the joint likelihood ratio. | Retain “PPO-inspired.” At K=10 a normalized ratio of 1.2 corresponds to a joint ratio of about 6.19. Avoid implying a standard joint PPO clipping guarantee. |
| 180, 209 | The note claims all deterministic baselines have zero seed SD. A timed MILP can return different incumbents. | Say “Baseline values use one evaluation per trace. RL SD is computed across five training-seed means.” Record solver status and repeated-run variation. |

## 4. Language and visual presentation

The saved XeLaTeX log ends successfully and contains no recorded undefined references or overfull boxes. I found no demonstrated fatal LaTeX syntax error. The following are editorial and layout issues.

| Location | Problem | Suggested replacement |
|---|---|---|
| Abstract | Two long sentences combine physical assumptions, solver behavior and contributions. | Use the shorter abstract below. |
| 87 | “Unlike idealized RF links” compares different modeling assumptions. | “We model acquisition as a period during which both optical terminals are occupied and carry no payload.” |
| 89 | The long list mixes algorithm names, verbs and inserted clauses. | “MRate maximizes instantaneous link rate. LDM favors long visibility intervals. Neither directly optimizes delivered volume under the routing LP.” |
| 91 | “ad-hoc switching penalties” and “multi-seed bootstrap intervals” | “ad hoc switching penalties” and “trace bootstrap intervals after averaging training seeds” |
| 120 | “determined by solving … by minimizing” | “We maximize the sum of feasible end-to-end rates over fixed paths.” |
| 169 | “the Critic applies a single message-passing layer and pool” | “The critic applies one message-passing layer and pools the resulting embeddings.” |
| 213, 236 | “collapses,” “fails to scale,” “consistent gains” | Report specific differences with the tested horizon, sizes and intervals. |
| 236 | “removing dual feedback … raises ATP starts nearly fourfold” | “The feature-group ablation increased mean starts from 24.1 to 90.4 per window.” |

**Pages 2–3.** Figures 1 and 2 are empty dashed boxes. Combine them into one vector diagram if space is limited. Show the one-slot feedback delay explicitly. Separate the offline teacher from deployment. Break the dense inline FSO model into displayed equations and a compact parameter table.

**Pages 4–6.** Results text is on page 4, all quantitative displays are on page 5 and page 6 has unused space. Table I shrinks eleven columns and bolds the entire proposed row even where another method wins. Split by suite or move intervals to a paired-difference panel. Use bold only for the method label or define its meaning. Increase plot text size, simplify gridlines and mark the missing 40 s measurement. Define ZS, bars, sample counts and timing scope in captions.

**Template.** The source uses a one-column A4 article, custom margins, page numbers and absolute Linux font paths. If the venue requires a two-column conference class, migrate before enforcing length. Six current pages do not establish compliance. Verify anonymity, bibliography metadata, and page-number rules against the chosen venue.

## 5. Proposed replacement abstract

Laser inter-satellite links occupy both terminals during acquisition, so a schedule that maximizes instantaneous link rate can reduce delivered traffic. We study terminal matching with slot-based acquisition delays and fixed-path rate allocation. A graph actor–critic uses acquisition state and delayed congestion feedback to select feasible matchings. On ten 16-satellite synthetic traces, the policy delivered 9,965 Gbit per 600 s episode, 5.2% more than a grid-biased persistence heuristic. A four-slot receding-horizon MILP delivered 11,812 Gbit. Mean decision times were 7.11 ms for the learned policy and 205.26 ms for the MILP, excluding routing. The policy also ran without retraining on synthetic meshes of up to 128 satellites. On ten 24-satellite windows generated from Starlink orbital elements with synthetic demand, the graph policy delivered 2,668 Gbit compared with 2,684 Gbit for a local neural policy. These results show a trade-off between scheduling time and delivered volume. The throughput benefit of message passing remains uncertain on the two primary test suites.

## 6. Revision order

1. Correct hardware, baseline identity, forecast inputs, solver limits, metrics and claims. Update all captions and legends consistently.
2. Run the horizon control and a faithful static topology if keeping those comparisons. Preserve per-trace results, seed IDs, solver status and timing. Add scripts/eval_peer_reviewed_baselines.py after sweep generation in the reproduction workflow.
3. Prioritize isolated feature controls and independent windows if retaining mechanistic claims. Freeze the analysis before evaluating fresh test data.
4. Replace the placeholders, apply the target template and inspect the final PDF at print size.
