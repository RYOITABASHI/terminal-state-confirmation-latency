# Data

Released under CC BY 4.0 (see `../LICENSE`).

## Released

- `experiment-b-registry-v3-r2.json` — the frozen Experiment B registry definition
  (180 slots; canonical SHA-256 6aab7368396e70e4cbfa4c870bcde8e1e5b682c04a267e93487f5133a4a04f8a),
  released byte-identical to the registered definition.
- `experiment-b-sensitivity-registry.json` — the frozen sensitivity-run registry definition
  (24 slots; registry_id `expb-sens-20261212`), released byte-identical to the registered
  definition.
- `figure1-paired-diff.csv`, `figure2-trial-values.csv`, `figure3-sensitivity.csv`,
  `figure4-staged.csv`, `figure5-baseline.csv` — the aggregate values underlying Figures 2–5
  and 7 of the paper.
- `figure6-exp-c-recovery.csv` — the per-cell recovery counts underlying Figure 6.
- `table6-exp-c-cells.csv` — the per-cell aggregates underlying Table 6 (Experiment C).

## Withheld, and why

The following records are not released. The per-trial event records contain unprocessed event
timestamps and internal references of a running production practice, and the executor rollout
records and operational logs likewise contain internal operational detail that cannot be fully
anonymised without destroying their evidentiary structure.

1. Per-trial raw event records of Experiments B and C and of the sensitivity run (event-level
   timestamps and anchors), including the per-trial scoring records that carry those anchors.
2. Executor rollout records (the executing agent's session transcripts).
3. Operational run logs (driver and supervisor logs of the measurement runs).
4. The process-observation record of the research organisation (released separately, as an
   activity report; the paper refers to it but does not include it).
5. Internal working documents that are not part of the academic record (planning, decision
   drafts, and operational correspondence).

The released code (`../code/`) recomputes the statistics reported in the paper from run
records of the same form as the withheld records, and the released aggregates contain the
values underlying every figure.
