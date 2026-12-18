# Submission review · 12 December 2026

**Decision — revise before submission.** I treated paper_conference_6p.tex as the primary draft and paper_v04 as its evidence base. The strongest contribution is a scheduler that accounts for link setup time while making fast, feasible decisions. The experiments support a throughput advantage over +Grid in both tested settings. They leave the independent contribution of graph message passing uncertain.

## Evidence checked

All 55 local tests passed with the atp-pce-leo environment. I recomputed Graph PPO means from five saved evaluation runs per suite and reran +Grid on the matching test traces. I did not retrain the models, independently establish novelty, verify every citation, or check the compiled layout against a venue template.

For each trace, I averaged delivered volume across the five training seeds, then subtracted the comparator's corresponding mean. The intervals below use 5,000 paired trace bootstrap resamples with seed 0, following evaluate.bootstrap_ci. They describe variation across ten test cases conditional on the trained models. They exclude training-seed uncertainty and assume independent cases. Check temporal overlap and dependence before interpreting TLE intervals.

| Suite | Full minus comparator | Mean Gbit | 95% interval | Wins |
|---|---|---:|---:|---:|
| Mesh | +Grid | +494.1 | [44.8, 928.6] | 8/10 |
| Mesh | Local-MLP | +331.9 | [−15.4, 641.7] | 8/10 |
| Mesh | No Dual | −70.4 | [−250.1, 132.8] | 3/10 |
| TLE | +Grid | +866.2 | [207.3, 1673.0] | 7/10 |
| TLE | Local-MLP | −15.9 | [−115.9, 107.4] | 2/10 |
| TLE | No Dual | +94.9 | [−15.1, 258.1] | 5/10 |

## Required revisions

1. Replace both diagram placeholders in paper_conference_6p.tex lines 101 and 148. Show the observation → matching → ATP update → routing → next observation loop, then separate inference from teacher cloning and policy training. Compile again and verify page count and venue formatting. The longer paper_ieee.tex also retains an affiliation placeholder at line 35.
2. Correct the forecast description at line 180. In src/leo_graph_rl/milp.py lines 102 and 207, RH-MILP uses future geometry and holds current traffic inputs fixed. In env.py lines 181–182 the policy receives visibility averaged over the preview window. Describe which outages are predictable and why. If outages are unexpected in deployment, evaluate with that information hidden or limit the claim to known visibility schedules.
3. Qualify the ablations at lines 213 and 236. In env.py lines 191–200, No Dual also hides edge load. No ATP removes previous selection, readiness, delay, the price observation flag and edge load alongside age. Label these as feature groups or rerun isolated masks. No AR slightly exceeds Full on mesh volume. Report the observed seed spread without implying a guaranteed stability benefit.
4. Bound the latency claims. On mesh, Full gives up 15.6% of RH-MILP volume for a 28.9-fold reduction in mean scheduling time. Both reported means fit a ten-second slot. Give hardware, thread count, solver limits and end-to-end timing. Replace “intractable” with the actual tested limit unless timing or timeout evidence is available. Identify the five-trace scaling sweep separately from the ten-trace main comparison (run_paper_experiments.py line 549).
5. Complete reproduction. scripts/reproduce_paper.sh omits scripts/eval_peer_reviewed_baselines.py, which adds +Grid and LDM to summaries. Run it after sweeps and before plotting, retain its per-trace rows, and document the IEEE figure generation command. Check the final table against fresh outputs in a separate directory. Record the TLE snapshot, window boundaries and checkpoint selection rule.

## Suggested results wording

On Dynamic Mesh, Graph PPO delivered 9,965.4 Gbit on average, 5.2% above +Grid. The paired mean gain was 494.1 Gbit (95% trace bootstrap interval 44.8 to 928.6). RH-MILP delivered 11,812.2 Gbit and required 205.26 ms per decision compared with 7.11 ms for Graph PPO, excluding shared routing. On TLE-driven simulations with synthetic demand, Graph PPO exceeded +Grid by 866.2 Gbit on average. The paired intervals for comparisons with Local-MLP included zero in both suites, leaving the throughput contribution of message passing uncertain.
