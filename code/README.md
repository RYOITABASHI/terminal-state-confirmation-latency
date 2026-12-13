# Code

Released under the MIT License (see `../LICENSE-code`).

This directory contains the measurement code used for the results reported in the paper:
the Experiment B harness, run drivers and quota handling, the sensitivity-run driver, the
Experiment C harness (isolated replica topology, fault injectors, notification shim,
periodic-reconciliation variant, scoring), and the aggregation and analysis code, together
with their unit tests and the figure-generation scripts.

The system under study (the agent controller itself) is a separate, private codebase and is
not part of this release; what is released here is the measurement apparatus — the harnesses,
drivers, injectors, scoring and analysis code — that produced the reported numbers from run
records of the form described in the paper. Internal paths, host names and identifiers in the
code have been masked or generalised for release; the masking does not change the measurement
logic. Fixture values appearing in tests and registries are synthetic.
