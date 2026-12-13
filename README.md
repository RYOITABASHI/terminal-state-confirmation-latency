# Quantifying Terminal-State Confirmation Latency under External Observation in Asynchronous LLM-Agent Collaboration: Design and Evaluation of a Persistent, Event-Driven Execution-Management Layer

**Ryo Itabashi**
Rebuild Factoryz Co., Ltd. (株式会社Rebuild Factoryz)

This is an unreviewed technical paper (preprint). It has not been peer reviewed, and the assignment of a DOI does not imply peer review.

This repository accompanies the technical paper above (English version, with a Japanese
companion version). It contains the paper, its protocol and supplementary records, the
aggregate data and registry definitions, and the measurement code, so that the reported
results can be inspected and recomputed.

- Version: 1.0.0
- Date: 2026-12-13
- Version DOI: 10.5281/zenodo.25153888
- Concept DOI: [DOI-CONCEPT — to be inserted at publication]
- Repository: https://github.com/RYOITABASHI/terminal-state-confirmation-latency

## Contents

- `paper/` — the paper (`manuscript.md`, English, the version of record; `manuscript.pdf`,
  a PDF rendering of the English manuscript; `manuscript-ja.md`, Japanese companion version)
  and its figures (`paper/figures/`).
- `protocol/` — the pre-registered Experiment B protocol (`experiment-protocol-v3.md`) and the
  supplementary records (`protocol/supplements/`): task definitions, the systematic literature
  search record, prior-work verification notes, review records and fact-check records, in
  anonymised form.
- `data/` — aggregate datasets and registry definitions. See `data/README.md` for the released
  scope, what is withheld, and why.
- `code/` — the measurement harness, run drivers, scoring, aggregation and analysis code used
  for Experiments B and C and the sensitivity run. See `code/README.md`.
- `AI-DISCLOSURE.md` — how AI systems were involved in this research and in the preparation of
  the paper, and the division of responsibility.

## Data and code availability

The protocol, task definitions, the Experiment B registry and the sensitivity registry (with
SHA-256 hashes), the measurement harness, drivers, scoring, aggregation and analysis code, and
the aggregate datasets underlying the figures and the per-cell aggregates of Table 6 are
available in this repository. Raw run records are not released: the per-trial event records
contain unprocessed event timestamps and internal references of a running production practice,
and the executor rollout records and operational run logs likewise contain internal operational
detail that cannot be fully anonymised without destroying their evidentiary structure. The
records withheld, and the reasons, are enumerated in `data/README.md`; the released code
recomputes the statistics reported in the paper from run records of the same form, and the
released aggregates contain the values underlying every figure.

## Licences

- Paper and data: CC BY 4.0 (see `LICENSE`).
- Code: MIT License (see `LICENSE-code`).

## Citation

See `CITATION.cff`.
