#!/usr/bin/env python3
"""実験B 感度ラン専用レジストリの生成と機械検証.

設計正本: protocol/sensitivity-run-design-20261212.md §2.5.
本計測の生成ツール（agent-control/drills/registry_gen.py）は3条件の
本計測専用であるため流用せず, 本スクリプトが感度ラン専用の小生成器
として次を固定する:

  - registry_id `expb-sens-20261212`, seed 20261214（本計測 r2 の
    20261213 とは別系列. 結果を見て選び直さない）
  - B2B のみ 24 スロット（12タスク × 反復2回）, Δ_base = 5秒
  - 位相: タスクごとに2反復が [0, 2.5秒) と [2.5秒, 5秒) の異なる
    半区間に落ちる（設計 §2.3）
  - 実行順序: wave 方式の縮小適用（wave 1 = R1 の12タスク,
    wave 2 = R2 の12タスク, wave 内は seed 付き無作為化）
  - グリッド原点規則は本計測と同じ `submission_t1`
  - タスク定義は本計測レジストリ r2 から逐語複写する（fixture は
    本計測と同一ハッシュ）

乱数系列の消費順序（seed.procedure と一致させること）:
  (1) タスク順 T-01..T-12 に, 半区間 [0,2.5) と [2.5,5) から一様抽出
      した2点を shuffle して R1／R2 へ割り当てる
  (2) wave 1 のタスク順 shuffle
  (3) wave 2 のタスク順 shuffle

検証は設計 §2.5 の縮小版（S1〜S6）: 構成・位相の範囲と半区間分布・
workdir 一意性・同一 seed での再生成バイト一致・SHA-256 の記録.
本スクリプトは感度ランを実行しない（生成と検証のみ）.
"""
import argparse, hashlib, json, os, random, sys
from datetime import datetime, timezone, timedelta

REGISTRY_ID = "expb-sens-20261212"
SEED = 20261214
DELTA_BASE_SEC = 5
N_TASKS = 12
REPS = 2
TIMEOUT_MIN = 20
OBSERVATION_LIMIT_MIN = 60
TAIL_SEC = 900
SOURCE_REGISTRY_REL = "[MASKED]"
OUT_REL = "[MASKED]"
VERIFICATION_REL = ("[MASKED]"
                    "-20261212.verification.json")
JST = timezone(timedelta(hours=9))

SEED_PROCEDURE = (
    "Python random.Random(20261214) の単一系列を、(1) タスク順 "
    "T-01..T-12 に半区間 [0,2.5秒) と [2.5秒,5秒) から一様抽出した"
    "2点の shuffle と R1／R2 への割当て、(2) wave 1 のタスク順 "
    "shuffle、(3) wave 2 のタスク順 shuffle、の順に消費する決定的手順")


def canonical_bytes(registry):
    """registered_at_jst を除いた正規形（本計測 registry_gen と同一）."""
    stripped = {k: v for k, v in registry.items()
                if k != "registered_at_jst"}
    return json.dumps(stripped, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def canonical_sha256(registry):
    return hashlib.sha256(canonical_bytes(registry)).hexdigest()


def serialize(registry):
    """ファイル書式（決定的）: indent=1・末尾改行."""
    return json.dumps(registry, ensure_ascii=False, indent=1) + "\n"


def load_source(repo):
    path = os.path.join(repo, SOURCE_REGISTRY_REL)
    with open(path, "rb") as fh:
        raw = fh.read()
    source = json.loads(raw.decode("utf-8"))
    return source, hashlib.sha256(raw).hexdigest()


def generate(repo, registered_at_jst):
    """レジストリ dict を決定的に生成する（ファイルには書かない）."""
    source, _raw_sha = load_source(repo)
    tasks = source["tasks"]
    assert len(tasks) == N_TASKS, f"source tasks: {len(tasks)}"
    task_ids = [t["task_id"] for t in tasks]

    rng = random.Random(SEED)
    # (1) 位相: タスクごとに半区間ペアを抽出し shuffle して割り当てる
    phase_sec = {}  # (task_id, rep) -> 秒
    for tid in task_ids:
        pair = [rng.uniform(0.0, 2.5), rng.uniform(2.5, 5.0)]
        rng.shuffle(pair)
        phase_sec[(tid, 1)] = pair[0]
        phase_sec[(tid, 2)] = pair[1]
    # (2)(3) wave 内タスク順
    wave_order = {}
    for rep in (1, 2):
        order = list(task_ids)
        rng.shuffle(order)
        wave_order[rep] = order

    task_by_id = {t["task_id"]: t for t in tasks}
    slots = []
    execution_index = 0
    for rep in (1, 2):
        for tid in wave_order[rep]:
            execution_index += 1
            nn = tid.split("-")[1]
            slot_id = f"ES-T-{nn}-B2B-R{rep}"
            task = task_by_id[tid]
            slots.append({
                "slot_id": slot_id,
                "idempotency_key": f"expb-sens-t-{nn}-b2b-r{rep}",
                "task_id": tid,
                "stratum": task["layer"],
                "condition": "B2B",
                "delta_sec": DELTA_BASE_SEC,
                "rep": rep,
                "wave": rep,
                "block_id": f"BLK-T-{nn}-R{rep}",
                "order_in_block": 1,
                "execution_index": execution_index,
                "phase_offset_min": phase_sec[(tid, rep)] / 60.0,
                "grid_origin_rule": "submission_t1",
                "workdir": f"fixtures-run/{slot_id}",
                "interrupt": {"planned": False},
                "timeout_min": TIMEOUT_MIN,
                "observation_limit_min": OBSERVATION_LIMIT_MIN,
                "fixture_manifest_sha256":
                    task["fixture_ref"]["manifest_sha256"],
                "instruction_sha256": task["instruction_sha256"],
            })

    registry = {
        "registry_id": REGISTRY_ID,
        "purpose": (
            "実験B 感度ラン（プロトコル v3 §5.7）の事前登録。主ランの "
            "B2B 照会ログからは間引き導出ができない（選択バイアス）"
            "ため、検知後も照会を続けた基礎ログ（Δ_base=5秒）を主ラン"
            "と分離して取得する。感度ランが供給するのは遅延の間引き"
            "推定のみであり、コストの数値は取らない。"),
        "protocol_ref": (
            "protocol/experiment-protocol-v3-draft.md §5.7（感度曲線）"
            "・§11.4（スロット記録形式）"),
        "design_ref": "protocol/sensitivity-run-design-20261212.md",
        "registered_at_jst": registered_at_jst,
        "seed": {"value": SEED, "procedure": SEED_PROCEDURE},
        "fixed_values": {
            "n_tasks": N_TASKS,
            "conditions": ["B2B"],
            "reps": REPS,
            "delta_base_sec": DELTA_BASE_SEC,
            "timeout_min": TIMEOUT_MIN,
            "observation_limit_min": OBSERVATION_LIMIT_MIN,
            "tail_rule_sec": TAIL_SEC,
            "derived_deltas_sec": [10, 30, 60, 120, 300, 600, 900],
        },
        "inputs": {
            "source_registry_file": SOURCE_REGISTRY_REL,
            "source_registry_canonical_sha256":
                canonical_sha256(source),
            "fixture_manifest_sha256_by_task": {
                t["task_id"]: t["fixture_ref"]["manifest_sha256"]
                for t in tasks},
        },
        "taskset_ref": source["taskset_ref"],
        "harness": source["harness"],
        "phase_rule": (
            "タスクごとに2反復の位相が [0, 2.5秒) と [2.5秒, 5秒) の"
            "異なる半区間に落ちるよう seed 付き疑似乱数で一様抽出する"
            "（設計 §2.3）。グリッド原点は投入時刻 T1（submission_t1）、"
            "照会は T1 + 位相オフセット + k・Δ_base（k=0, 1, …）。"),
        "order_rule": (
            "wave 方式の縮小適用: wave 1 = R1 の12タスク、wave 2 = "
            "R2 の12タスク。wave 内のタスク順は seed 付き無作為化、"
            "同時実行数1（設計 §2.2）。"),
        "workdir_rule": source["workdir_rule"],
        "timeout_rule": source["timeout_rule"],
        "population_rule": (
            "母集団は本レジストリの全24スロットで固定する。状態3-Q "
            "（usage_limited 終端）で T2 が同定できないジョブは間引き"
            "導出の n から自然に外れる（設計 §4.2・§4.3）。"),
        "tail_rule": (
            "各スロットの照会は T2 の確定後も継続し、T2 + 900秒を"
            "超えた最初の基礎グリッド点の照会を記録した時点で打ち"
            "切る。ハード上限は観測上限（T1 + 60分）（設計 §2.4）。"),
        "interrupt_rule_ref": (
            "計画中断スロットは置かない（本計測 v3 §11.1 と同じ）。"),
        "registration_rule": (
            "本レジストリは全スロットの投入前に作成し SHA-256 で"
            "固定する。投入後に内容を変更しない。"),
        "approval_ref": (
            "本レジストリの生成は感度ランの実施準備であり、実行の"
            "承認を意味しない。実施は実験C の完了後（直列化の原則、"
            "設計 §4.1）。"),
        "out_of_scope": [
            "コスト（負荷・失敗率）の数値は感度ランから取らない"
            "（J-V7。実測のみ）",
            "本番環境への書き込み・干渉の禁止",
            "実験C・本計測との同時実行の禁止",
        ],
        "tasks": tasks,
        "slots": slots,
    }
    return registry


def verify(registry, repo):
    """設計 §2.5 の機械検証（縮小版 S1〜S6）. 戻り値: 結果 dict."""
    slots = registry["slots"]
    tasks = {t["task_id"]: t for t in registry["tasks"]}
    results = {}

    # S1 構成: 24スロット・全件 B2B／Δ=5・12タスク × 反復 {1,2}
    pairs = {(s["task_id"], s["rep"]) for s in slots}
    results["S1"] = (
        len(slots) == 24
        and all(s["condition"] == "B2B" for s in slots)
        and all(s["delta_sec"] == DELTA_BASE_SEC for s in slots)
        and pairs == {(tid, rep) for tid in tasks for rep in (1, 2)})

    # S2 位相: 範囲と半区間分布（タスクごとに一方が [0,2.5)、
    # 他方が [2.5,5) 秒）
    def half_ok(tid):
        secs = sorted(s["phase_offset_min"] * 60.0 for s in slots
                      if s["task_id"] == tid)
        return (len(secs) == 2 and 0.0 <= secs[0] < 2.5
                and 2.5 <= secs[1] < 5.0)
    results["S2"] = all(half_ok(tid) for tid in tasks) and all(
        0.0 <= s["phase_offset_min"] < DELTA_BASE_SEC / 60.0
        for s in slots)

    # S3 一意性と順序: slot_id／workdir 一意、execution_index は
    # 1..24 の置換、wave 1 = 全 R1・wave 2 = 全 R2
    results["S3"] = (
        len({s["slot_id"] for s in slots}) == 24
        and len({s["workdir"] for s in slots}) == 24
        and sorted(s["execution_index"] for s in slots)
        == list(range(1, 25))
        and all(s["wave"] == s["rep"] for s in slots)
        and all(s["workdir"] == f"fixtures-run/{s['slot_id']}"
                for s in slots))

    # S4 ハッシュ整合: fixture／instruction がタスク定義と一致
    results["S4"] = all(
        s["fixture_manifest_sha256"]
        == tasks[s["task_id"]]["fixture_ref"]["manifest_sha256"]
        and s["instruction_sha256"]
        == tasks[s["task_id"]]["instruction_sha256"]
        for s in slots)

    # S5 再生成の決定性: 同一 seed・同一 registered_at で再生成し、
    # ファイルバイト列と正規形ハッシュが一致する
    regen = generate(repo, registry["registered_at_jst"])
    results["S5"] = (
        serialize(regen) == serialize(registry)
        and canonical_sha256(regen) == canonical_sha256(registry))

    # S6 実行属性: timeout／観測上限・グリッド原点規則・中断なし
    results["S6"] = all(
        s["timeout_min"] == TIMEOUT_MIN
        and s["observation_limit_min"] == OBSERVATION_LIMIT_MIN
        and s["grid_origin_rule"] == "submission_t1"
        and s["interrupt"] == {"planned": False}
        for s in slots)

    return {
        "registry_file": OUT_REL,
        "registry_id": registry["registry_id"],
        "seed": registry["seed"]["value"],
        "verification": results,
        "all_passed": all(results.values()),
        "registry_canonical_sha256": canonical_sha256(registry),
        "registry_file_sha256": hashlib.sha256(
            serialize(registry).encode("utf-8")).hexdigest(),
        "source_registry_canonical_sha256":
            registry["inputs"]["source_registry_canonical_sha256"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=os.path.expanduser(
        "[MASKED]"))
    ap.add_argument("--registered-at", default=None,
                    help="registered_at_jst の上書き（再現用）")
    ap.add_argument("--check-only", action="store_true",
                    help="既存ファイルを検証だけする（書かない）")
    args = ap.parse_args(argv)
    repo = os.path.abspath(args.repo)
    out_path = os.path.join(repo, OUT_REL)
    ver_path = os.path.join(repo, VERIFICATION_REL)

    if args.check_only:
        with open(out_path, encoding="utf-8") as fh:
            registry = json.load(fh)
        result = verify(registry, repo)
        print(json.dumps(result, ensure_ascii=False, indent=1))
        return 0 if result["all_passed"] else 1

    registered_at = args.registered_at or datetime.now(JST).isoformat()
    registry = generate(repo, registered_at)
    result = verify(registry, repo)
    if not result["all_passed"]:
        print(json.dumps(result, ensure_ascii=False, indent=1),
              file=sys.stderr)
        print("verification FAILED; registry not written",
              file=sys.stderr)
        return 1
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(serialize(registry))
    with open(ver_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"registry: {OUT_REL}")
    print(f"canonical sha256: {result['registry_canonical_sha256']}")
    print(f"file sha256:      {result['registry_file_sha256']}")
    print(f"verification: {VERIFICATION_REL} (all_passed="
          f"{result['all_passed']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
