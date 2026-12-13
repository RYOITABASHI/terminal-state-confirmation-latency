#!/usr/bin/env python3
"""Extract staged latency (T4a) for Experiment B main run -> staged JSON.

Separate extraction for Figure 4 (runbook
protocol/postrun-pipeline-runbook-20261212.md section 4.2). The main-run
records do not carry T4a/T4b; this script joins the locked records with
the per-segment ACL databases of the run:

  t2, t3 : locked records.jsonl (postrun inputs copy)
  t4a    : receiver.db inbox.received_at of the segment backend that
           served the job (protocol v3 section 2.5: earliest time the
           receiving side's persistent storage can be confirmed;
           jobs.acknowledged_at is the separate ACK-confirmation column
           and is NOT used as t4a)
  t4b    : null for every main-run job. No main-run job was
           conversation-scoped (submitted_by='drill', delivery channel
           'receiver' only, no relay/posting records exist for the run),
           so the jobs are out of scope for T4b (protocol v3 sections
           2.5/2.7) -- not missing data and not "not displayed".

The original databases under [MASKED] are copied
to a work directory first and only the copies are opened; the originals
and the locked inputs are never modified.

Output JSON format (runbook section 4.2):
  {"note": ..., "jobs": [{"job_id", "condition", "t2", "t3", "t4a",
                          "t4b", "displayed"}]}     (epoch seconds)

Usage:
  python3 drills/extract_staged_latency.py \
    --records [MASKED] \
    --run-root [MASKED] \
    --workdir [MASKED] \
    --out [MASKED] \
    --table [MASKED]
"""
import argparse, csv, json, os, shutil, sqlite3, statistics, sys

SEGMENTS = ['expb-main-20261212'] + [f'expb-main-20261212-r{i}' for i in range(1, 10)]


def load_dbs(run_root, workdir):
    """Copy the segment DBs into workdir and read jobs/inbox from copies."""
    jobs, inbox = {}, {}
    for seg in SEGMENTS:
        src = os.path.join(run_root, seg)
        dst = os.path.join(workdir, seg)
        os.makedirs(dst, exist_ok=True)
        for name in ('acl.db', 'acl.db-wal', 'acl.db-shm',
                     'receiver.db', 'receiver.db-wal', 'receiver.db-shm'):
            p = os.path.join(src, name)
            if os.path.exists(p):
                shutil.copy2(p, os.path.join(dst, name))
        con = sqlite3.connect(os.path.join(dst, 'acl.db'))
        con.row_factory = sqlite3.Row
        for row in con.execute(
                'SELECT job_id, state, turn_status, completed_at, '
                'delivered_at, acknowledged_at, submitted_by FROM jobs'):
            jobs[row['job_id']] = dict(row, segment=seg)
        con.close()
        con = sqlite3.connect(os.path.join(dst, 'receiver.db'))
        con.row_factory = sqlite3.Row
        for row in con.execute('SELECT job_id, seq, received_at FROM inbox'):
            inbox.setdefault(row['job_id'], []).append(dict(row))
        con.close()
    return jobs, inbox


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--records', required=True)
    ap.add_argument('--run-root', required=True)
    ap.add_argument('--workdir', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--table')
    args = ap.parse_args()

    records = [json.loads(l) for l in open(args.records)]
    jobs, inbox = load_dbs(os.path.expanduser(args.run_root), args.workdir)

    staged, table_rows, problems = [], [], []
    for r in records:
        jid = r['job_id']
        job = jobs.get(jid)
        rows = inbox.get(jid) or []
        if job is None:
            problems.append(f'{jid}: not found in any segment acl.db')
            continue
        if len(rows) != 1:
            problems.append(f'{jid}: inbox rows = {len(rows)} (expected 1)')
            continue
        t4a = rows[0]['received_at']
        # Ordering evidence (R10): storage stamp must sit between the
        # controller-side completion and the ACK confirmation.
        if not (job['completed_at'] <= job['delivered_at'] <= t4a
                <= job['acknowledged_at']):
            problems.append(f'{jid}: ordering violated '
                            f"(completed={job['completed_at']}, "
                            f"delivered={job['delivered_at']}, "
                            f"received={t4a}, ack={job['acknowledged_at']})")
        if t4a < r['t2']:
            problems.append(f"{jid}: t4a < t2 ({t4a} < {r['t2']})")
        staged.append({'job_id': jid, 'condition': r['arm'],
                       't2': r['t2'], 't3': r['t3'], 't4a': t4a,
                       't4b': None, 'displayed': False})
        table_rows.append({
            'job_id': jid, 'task_id': r['task_id'], 'condition': r['arm'],
            'trial': r['trial'], 'segment': job['segment'],
            't2': r['t2'], 't3': r['t3'],
            'acl_completed_at': job['completed_at'],
            'acl_delivered_at': job['delivered_at'],
            't4a_received_at': t4a,
            'ack_acknowledged_at': job['acknowledged_at'],
            't4a_minus_t2_sec': t4a - r['t2'],
            'ack_minus_t4a_sec': job['acknowledged_at'] - t4a,
            'turn_status': r['turn_status'],
            'terminal_state': r['terminal_state']})

    if problems:
        print('PROBLEMS:', file=sys.stderr)
        for p in problems:
            print(' ', p, file=sys.stderr)
        return 1

    note = ('Experiment B main run (expb-main-20261212), locked records '
            'joined with per-segment ACL receiver.db inbox.received_at '
            '(T4a, protocol v3 sec. 2.5). t4b is null for all jobs: no '
            'main-run job was conversation-scoped, so T4b is out of '
            'scope (not missing, not "not displayed"). See '
            'protocol/figure4-extraction-20261212.md.')
    with open(args.out, 'w') as f:
        json.dump({'note': note, 'jobs': staged}, f, indent=1)

    if args.table:
        with open(args.table, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(table_rows[0].keys()))
            w.writeheader()
            w.writerows(table_rows)

    for arm in ('B2B', 'B2R', 'B3'):
        xs = [s['t4a'] - s['t2'] for s in staged if s['condition'] == arm]
        print(f'T4a-T2 [{arm}]: n={len(xs)} median={statistics.median(xs):.4f}s '
              f'min={min(xs):.4f}s max={max(xs):.4f}s')
    print(f'staged jobs: {len(staged)} (records: {len(records)}), '
          f'ordering violations: 0')
    return 0


if __name__ == '__main__':
    sys.exit(main())
