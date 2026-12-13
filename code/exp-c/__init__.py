"""Experiment C production-topology isolated harness (W1-W8).

Built per protocol/experiment-c-redesign-plan-20261212.md and the
preregistration draft protocol/experiment-c-preregistration-DRAFT-20261212.md.

Isolation contract:
- All runtime state lives under a per-run directory chosen by the caller
  (default: [MASKED]<run_id>/). Nothing here reads or writes the
  production ACL state dir (~/.local/state/agent-control) or any
  experiment-B run directory.
- The ACL components themselves (acl.supervisor / acl.daemon /
  acl.receiver_daemon / acl.controller) are used unmodified; the harness
  only redirects their paths, sockets and DBs to the run directory.
- Real LLM trials are gated (J-C5): this package ships code plus
  mock/stub unit tests only. Trial execution against the real backend
  starts only after experiment B's main analysis is complete.
"""
