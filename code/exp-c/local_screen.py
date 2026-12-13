#!/usr/bin/env python3
"""実験C ランログ一次スクリーニング（ローカルLLM第一パス、読み取り専用）.

著者のローカルファースト規則（2026-12-12）の研究ライン第一号。
ドライバの台帳・状態ファイル・クォータイベントを読み、決定的ルールで
構造化ファクトと異常候補を抽出し、llm-box 常駐モデル
（MiniCPM5-15B-A2.5B、llama.cpp server）に候補の精査と進捗要約ドラフトを
作らせる。計測・監督・ウォッチドッグには一切干渉しない（入力は読み取り
のみ、書き込みは <run-dir>/local-screen/ 配下だけ）。

判定の境界：本スクリプトの出力は「異常候補」と「要約ドラフト」まで。
異常の確定判定と著者への報告は、ウォッチ側が一次証跡で確認してから行う。
本出力のみを根拠に確定判定してはならない。

使い方:
  local_screen.py --run-dir DIR [--planned-total N] [--no-llm]
出力:
  <run-dir>/local-screen/screen.jsonl      1回1行の一次記録
  <run-dir>/local-screen/latest-summary.md 最新回の人間可読ドラフト
  <run-dir>/local-screen/state.json        増分ウォーターマーク
"""
import argparse
import base64
import glob
import http.client
import json
import os
import pathlib
import sys
import time
import urllib.parse
from collections import Counter, defaultdict

BOUNDARY = (
    "本出力はローカルLLMによる一次スクリーニングの「異常候補」と"
    "「要約ドラフト」である。異常の確定判定および著者への報告は、"
    "ウォッチ側が一次証跡で確認した後に行う。本出力のみを根拠に"
    "確定判定してはならない。"
)

LLM_HOST, LLM_PORT = "[MASKED]", 8080  # llm-box llama.cpp server
LLM_MODEL = "MiniCPM5-15B-A2.5B-Q4_K_M.gguf"

CANDIDATE_TYPES = [
    "stall_suspected",       # 長時間無前進の疑い
    "repeated_failure",      # 繰り返す失敗パターン
    "quota_frequent",        # クォータイベントの頻発
    "inconsistency",         # 台帳と状態ファイルの不整合
    "partial_records",       # 分類を欠く部分レコード（計測器側の失敗）
    "driver_error_event",    # driver_error イベントの発生
    "cell_bias",             # セル別の偏り・失敗集中
    "other",
]

STALL_STATUS_SEC = 600       # 状態 push（20秒間隔）が10分途絶えたら候補
LEDGER_SILENCE_SEC = 2700    # 台帳の前進が45分無ければ候補（最長試行に余裕）
QUOTA_WINDOW_SEC = 3600
QUOTA_FREQ_MIN = 2           # 直近1時間に quota_stop が2回以上で候補

# 「回復しなかった」側と数える分類（ハーネスの語彙に合わせる。
# control_completed / natural_restart 等はここに入れない）
NEGATIVE_CLASSIFICATIONS = {"recovery_failed", "not_recovered",
                            "injection_failed", "measurement_fault"}
# llama.cpp 常駐の API キー（judge クライアントと同一ファイル。値を出力しない）
LLM_KEY_FILE = os.path.expanduser("~/.config/judge/api_key")


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return rows


def read_json(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError):
        return None


def load_inputs(run_dir):
    ledger = read_jsonl(os.path.join(run_dir, "ledger.jsonl"))
    # 分離形（W8b2 等）: *-analysis.jsonl の classification/metrics を trial_id で統合
    analysis = {}
    for path in sorted(glob.glob(os.path.join(run_dir, "*-analysis.jsonl"))):
        for row in read_jsonl(path):
            tid = row.get("trial_id")
            if tid:
                analysis[tid] = row
    for rec in ledger:
        extra = analysis.get(rec.get("trial_id"))
        if extra:
            if rec.get("classification") is None and extra.get("classification"):
                rec["classification"] = extra["classification"]
            if rec.get("metrics") is None and extra.get("metrics"):
                rec["metrics"] = extra["metrics"]
    status = read_json(os.path.join(run_dir, "driver-status.json"))
    manifest = read_json(os.path.join(run_dir, "run-manifest.json"))
    quota_events = read_jsonl(os.path.join(run_dir, "quota-events.jsonl"))
    return ledger, status, manifest, quota_events


def compute_facts(ledger, status, manifest, quota_events, now, planned_total):
    classified = [r for r in ledger if r.get("classification")]
    partial = [r for r in ledger if not r.get("classification")]
    by_class = Counter(r["classification"] for r in classified)
    by_cell = {}
    cell_acc = defaultdict(lambda: {"attempts": 0, "classified": 0,
                                    "recovered": 0, "negative": 0,
                                    "other_classified": 0})
    attempts = Counter()
    err_codes = Counter()
    for r in ledger:
        cell = r.get("cell_id") or "(no-cell)"
        attempts[r.get("trial_id")] += 1
        cell_acc[cell]["attempts"] += 1
        if r.get("classification"):
            cell_acc[cell]["classified"] += 1
            if r["classification"] == "recovered":
                cell_acc[cell]["recovered"] += 1
            elif r["classification"] in NEGATIVE_CLASSIFICATIONS:
                cell_acc[cell]["negative"] += 1
            else:
                cell_acc[cell]["other_classified"] += 1
        jf = r.get("job_final") or {}
        ei = jf.get("error_info")
        if ei:
            try:
                code = json.loads(ei).get("codexErrorInfo") or "?"
            except (json.JSONDecodeError, AttributeError):
                code = "unparsed"
            if not isinstance(code, str):
                code = json.dumps(code, sort_keys=True, ensure_ascii=False)
            err_codes[code] += 1
    for cell, acc in sorted(cell_acc.items()):
        by_cell[cell] = dict(acc)
    finished = [r["finished_at"] for r in ledger if r.get("finished_at")]
    started = [r["started_at"] for r in ledger if r.get("started_at")]
    q_types = Counter(e.get("event") for e in quota_events)
    q_recent_stop = sum(
        1 for e in quota_events
        if e.get("event") == "quota_stop" and now - e.get("at", 0) <= QUOTA_WINDOW_SEC)
    facts = {
        "ledger_lines": len(ledger),
        "classified": len(classified),
        "partial_records": len(partial),
        "partial_trial_ids": [r.get("trial_id") for r in partial],
        "by_classification": dict(by_class),
        "by_cell": by_cell,
        "retries": sum(1 for r in ledger if r.get("is_retry")),
        "multi_attempt_trials": {t: n for t, n in attempts.items() if n > 1},
        "error_codes": dict(err_codes),
        "last_finished_at": max(finished) if finished else None,
        "last_started_at": max(started) if started else None,
        "quota_event_counts": dict(q_types),
        "quota_stops_recent_1h": q_recent_stop,
    }
    if status:
        facts["driver_state"] = status.get("state")
        facts["segment"] = status.get("segment")
        facts["status_records"] = status.get("records")
        facts["status_age_sec"] = round(now - status.get("updated_at", now), 1)
    if manifest:
        facts["manifest_state"] = manifest.get("state")
        facts["manifest_records"] = manifest.get("records")
        q = manifest.get("quota") or {}
        facts["quota_stops_total"] = q.get("stops")
        facts["quota_cumulative_wait_sec"] = q.get("cumulative_wait_sec")
        facts["t_cap_deadline"] = manifest.get("t_cap_deadline")
        run_started = manifest.get("run_started_at")
    else:
        run_started = min(started) if started else None
    if planned_total is None and manifest:
        subj = manifest.get("subject") or {}
        planned_total = subj.get("total_slots") or subj.get("planned_total")
    facts["planned_total"] = planned_total
    if run_started:
        # 走行中は now まで、終端・状態ファイル無しのランは最終レコードまで
        state = facts.get("manifest_state") or facts.get("driver_state")
        if state == "running":
            end_ref = now
        else:
            end_candidates = [t for t in finished if t]
            if manifest and manifest.get("updated_at"):
                end_candidates.append(manifest["updated_at"])
            end_ref = max(end_candidates) if end_candidates else now
        elapsed = max(end_ref - run_started, 0.0)
        facts["elapsed_sec"] = round(elapsed, 1)
        done = len(classified)
        if done > 0 and elapsed > 0:
            per = elapsed / done
            facts["sec_per_completed"] = round(per, 1)
            if planned_total:
                facts["eta_remaining_sec"] = round(per * max(planned_total - done, 0), 1)
                facts["progress_ratio"] = round(done / planned_total, 4)
    return facts


def rule_candidates(facts, quota_events, status, manifest, ledger, now, delta):
    cands = []

    def add(type_, severity, target, evidence, detail):
        cands.append({"type": type_, "severity_hint": severity,
                      "status": "candidate", "source": "rule",
                      "target": target, "evidence": evidence, "detail": detail})

    state = facts.get("driver_state") or facts.get("manifest_state")
    if state == "running":
        age = facts.get("status_age_sec")
        if age is not None and age > STALL_STATUS_SEC:
            add("stall_suspected", "high", "driver-status",
                {"status_age_sec": age},
                "状態 push の更新が %d 秒途絶えている（間隔は20秒）" % age)
        last_fin = facts.get("last_finished_at")
        if (last_fin and now - last_fin > LEDGER_SILENCE_SEC
                and facts["planned_total"]
                and facts["classified"] < facts["planned_total"]):
            add("stall_suspected", "medium", "ledger",
                {"silence_sec": round(now - last_fin, 1)},
                "台帳の前進が %d 秒ない" % (now - last_fin))
    if facts["partial_records"] > 0:
        add("partial_records", "medium", "ledger",
            {"count": facts["partial_records"],
             "trial_ids": facts["partial_trial_ids"],
             "new_in_delta": delta.get("new_partial", 0)},
            "分類を欠く部分レコード（計測器側の失敗）がある。"
            "ポストランでは分母に入れず装置故障レコードとして切り分ける前例がある")
    for cell, acc in facts["by_cell"].items():
        if acc["negative"] >= 2:
            add("repeated_failure", "medium", cell,
                dict(acc), "同一セルで「回復しなかった」側の分類が繰り返している")
        if acc["classified"] >= 2 and acc["recovered"] == 0 and acc["negative"] >= 1:
            add("cell_bias", "medium", cell, dict(acc),
                "同一セルで複数試行があり recovered が無い")
    for code, n in facts["error_codes"].items():
        if n >= 2:
            add("repeated_failure", "low", "error_info",
                {"codexErrorInfo": code, "count": n},
                "同一のエラーコードが繰り返し出ている")
    if facts["quota_stops_recent_1h"] >= QUOTA_FREQ_MIN:
        add("quota_frequent", "medium", "quota-events",
            {"stops_recent_1h": facts["quota_stops_recent_1h"]},
            "直近1時間の quota_stop が頻発している")
    if (facts.get("quota_stops_total") or 0) >= 3:
        add("quota_frequent", "low", "run-manifest",
            {"stops_total": facts["quota_stops_total"],
             "cumulative_wait_sec": facts.get("quota_cumulative_wait_sec")},
            "クォータ停止の累積回数が多い")
    new_driver_errors = [e for e in delta.get("new_quota_events", [])
                         if e.get("event") == "driver_error"]
    if new_driver_errors:
        add("driver_error_event", "high", "quota-events",
            {"events": new_driver_errors},
            "新規の driver_error イベントが発生した")
    # 不整合チェック
    sr, mr, ll = (facts.get("status_records"), facts.get("manifest_records"),
                  facts["ledger_lines"])
    if sr is not None and mr is not None and sr != mr:
        add("inconsistency", "medium", "records",
            {"status_records": sr, "manifest_records": mr},
            "状態ファイルと manifest の records が一致しない")
    if mr is not None and mr != ll:
        add("inconsistency", "medium", "records",
            {"manifest_records": mr, "ledger_lines": ll},
            "manifest の records と台帳の行数が一致しない")
    return cands


def llm_complete(prompt, n_predict=2000, timeout=900):
    """llm-box の llama.cpp server へ tailnet プロキシ経由で投入する。

    素の /completion を使う。チャット形式では本モデルの推論部が生成上限を
    食い尽くし本文が空になる事象が実測されたため。/completion では指示文の
    エコーが混ざることがあるが、抽出側（extract_json）が末尾側の本命 JSON を
    拾うので実害はない（いずれも W8b2 実走で確認済み）。
    """
    proxy = os.environ.get("HTTPS_PROXY")
    if not proxy:
        raise RuntimeError("HTTPS_PROXY not set")
    u = urllib.parse.urlparse(proxy)
    conn = http.client.HTTPConnection(u.hostname, 3130, timeout=timeout)
    headers = {}
    if u.username:
        creds = "%s:%s" % (urllib.parse.unquote(u.username),
                           urllib.parse.unquote(u.password or ""))
        headers["Proxy-Authorization"] = "Basic " + base64.b64encode(
            creds.encode()).decode()
    conn.set_tunnel(LLM_HOST, LLM_PORT, headers=headers)
    req_headers = {"Content-Type": "application/json"}
    if os.path.exists(LLM_KEY_FILE):
        with open(LLM_KEY_FILE, encoding="utf-8") as fh:
            req_headers["Authorization"] = "Bearer " + fh.read().strip()
    body = {"prompt": prompt, "n_predict": n_predict, "temperature": 0.0,
            "stop": ["\nユーザー:", "\n---", "ユーザー:"]}
    conn.request("POST", "/completion",
                 body=json.dumps(body).encode("utf-8"), headers=req_headers)
    r = conn.getresponse()
    data = json.loads(r.read().decode("utf-8"))
    conn.close()
    if r.status != 200:
        raise RuntimeError("llama.cpp HTTP %d" % r.status)
    t = data.get("timings", {})
    timings = {"prompt_n": t.get("prompt_n"),
               "predicted_n": t.get("predicted_n"),
               "finish_reason": "length" if data.get("truncated") else "stop"}
    return data.get("content", ""), timings


def _repair_unescaped_quotes(text):
    """文字列内の未エスケープ引用符を修復する（小型モデルの頻出壊れ方）。

    文字列の中の引用符のうち、後続（空白を除く）が構造区切り
    （, } ] :）でないものはリテラルの引用符とみなしてエスケープする。
    """
    out = []
    in_str = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < n:
                out.append(text[i:i + 2])
                i += 2
                continue
            if ch == '"':
                j = i + 1
                while j < n and text[j] in " \t\r\n":
                    j += 1
                if j < n and text[j] in ",}]:":
                    in_str = False
                    out.append(ch)
                else:
                    out.append('\\"')
                i += 1
                continue
            out.append(ch)
            i += 1
        else:
            if ch == '"':
                in_str = True
            out.append(ch)
            i += 1
    return "".join(out)


def extract_json(text):
    """モデル出力から summary_draft を含む JSON オブジェクトを取り出す。

    think タグ除去後、末尾側の "{" から順に raw_decode を試す
    （前段にエコーや別の JSON が混ざっても最後の本命を拾うため）。
    厳密パースが失敗した場合は未エスケープ引用符の修復を挟んで再試行する。
    """
    import re as _re
    cleaned = _re.sub(r"<think>.*?</think>", "", text, flags=_re.S)
    dec = json.JSONDecoder()
    positions = [m.start() for m in _re.finditer(r"\{", cleaned)]
    for variant in (cleaned, _repair_unescaped_quotes(cleaned)):
        for pos in reversed(positions):
            try:
                obj, _ = dec.raw_decode(variant[pos:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and ("summary_draft" in obj
                                          or "candidates" in obj):
                return obj
    return None


def llm_pass(facts, rule_cands, delta):
    # LLM 向けダイジェストでは (no-cell) を by_cell から外して件数だけにする
    # （仕様どおりの無セル試行をモデルが「不整合候補」に拾うノイズの実測対策。
    # ルール側と一次記録は完全な facts のまま）
    llm_facts = dict(facts)
    by_cell = dict(facts.get("by_cell") or {})
    no_cell = by_cell.pop("(no-cell)", None)
    llm_facts["by_cell"] = by_cell
    if no_cell:
        llm_facts["no_cell_trials_by_design"] = no_cell["attempts"]
    llm_facts["digest_notes"] = [
        "by_cell はセルを持つ試行のみの集計。分類済み件数（classified）に"
        "はセルを持たない試行種別（仕様）も含まれるため、by_cell の合計と"
        "classified が一致しないことがある。これは不整合ではない。",
        "elapsed_sec は、走行中は現在時刻まで、終了したランでは最終"
        "レコードまでの実績時間。sec_per_completed はその単純平均であり、"
        "試行回数を推し量る材料ではない。",
    ]
    digest = {
        "facts": llm_facts,
        "rule_candidates": [
            {"type": c["type"], "target": c["target"], "detail": c["detail"]}
            for c in rule_cands],
        "delta": {
            "new_ledger_records": delta.get("new_records", []),
            "new_quota_events": delta.get("new_quota_events", []),
        },
    }
    # 対話形式の枠組みにする。素の文書形式だと本モデルがプロンプトを
    # 「続きを書くべき文書」として反復・継続する事象が実測されたため。
    prompt = (
        "あなたは実験ランの一次スクリーニング担当アシスタントです。"
        "ユーザーから計測ランの構造化ダイジェスト（台帳・状態ファイル・"
        "クォータイベントから機械抽出）を受け取り、異常候補と進捗要約"
        "ドラフトを JSON で返します。\n\n"
        "ユーザー:\n次のダイジェストをスクリーニングしてください。\n"
        + json.dumps(digest, ensure_ascii=False, indent=1)
        + "\n\n条件:\n"
        "- 異常の「候補」のみを挙げる（確定判定はしない）。type は次の"
        "いずれか: " + ", ".join(CANDIDATE_TYPES) + "\n"
        "- 要約ドラフトは日本語で3〜5文。完了数・分類の内訳・注目点を"
        "含め、数値はダイジェストの値だけを使う。\n"
        "- cell_id を持たない試行種別（by_cell の \"(no-cell)\"）があるのは"
        "仕様であり、それ自体は候補にしない。\n"
        "- 候補の目安: quota_frequent は直近1時間の quota_stop が2回以上の"
        "とき、repeated_failure は同一セルで negative 分類が2件以上のとき、"
        "stall_suspected は状態更新が10分を超えて途絶えたとき。"
        "目安に届かないものを候補にしない。\n"
        "- 返すのは次の形式の JSON だけ（説明文は付けない）: "
        '{"candidates":[{"type":"...","target":"...","reason":"..."}],'
        '"summary_draft":"..."}\n\n'
        "アシスタント:\n"
    )
    t0 = time.time()
    text, timings = llm_complete(prompt)
    latency = time.time() - t0
    parsed = extract_json(text)
    parse_ok = parsed is not None
    if not parse_ok:
        parsed = {"candidates": [], "summary_draft": ""}
    cands = []
    self_negated = 0
    for c in parsed.get("candidates", []):
        if isinstance(c, dict) and c.get("type") in CANDIDATE_TYPES:
            detail = str(c.get("reason", ""))
            # モデル自身が「不整合ではない」等と結論している候補はノイズとして落とす
            if any(p in detail for p in ("不整合ではない", "異常ではない",
                                         "問題ではない", "異常候補はない")):
                self_negated += 1
                continue
            cands.append({"type": c["type"], "severity_hint": "medium",
                          "status": "candidate", "source": "llm",
                          "target": str(c.get("target", "")),
                          "evidence": {}, "detail": detail})
    return {
        "status": "ok", "model": LLM_MODEL, "latency_sec": round(latency, 1),
        "prompt_tokens": timings.get("prompt_n"),
        "generated_tokens": timings.get("predicted_n"),
        "parse_ok": parse_ok,
        "finish_reason": timings.get("finish_reason"),
        "filtered_self_negated": self_negated,
        "candidates": cands,
        "summary_draft": parsed.get("summary_draft", ""),
        "raw_text": text if not parse_ok else None,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--planned-total", type=int, default=None)
    ap.add_argument("--no-llm", action="store_true")
    args = ap.parse_args()

    run_dir = os.path.abspath(args.run_dir)
    if not os.path.isdir(run_dir):
        print("run dir not found: %s" % run_dir, file=sys.stderr)
        return 2
    out_dir = args.out_dir or os.path.join(run_dir, "local-screen")
    os.makedirs(out_dir, exist_ok=True)
    state_path = os.path.join(out_dir, "state.json")
    prev = read_json(state_path) or {}

    now = time.time()
    ledger, status, manifest, quota_events = load_inputs(run_dir)

    prev_ledger_n = prev.get("ledger_lines", 0)
    prev_quota_n = prev.get("quota_lines", 0)
    new_records = [
        {"trial_id": r.get("trial_id"), "cell_id": r.get("cell_id"),
         "classification": r.get("classification")}
        for r in ledger[prev_ledger_n:]]
    new_partial = sum(1 for r in ledger[prev_ledger_n:]
                      if not r.get("classification"))
    delta = {"new_records": new_records, "new_partial": new_partial,
             "new_quota_events": quota_events[prev_quota_n:]}

    facts = compute_facts(ledger, status, manifest, quota_events, now,
                          args.planned_total)
    cands = rule_candidates(facts, quota_events, status, manifest, ledger,
                            now, delta)

    llm_result = {"status": "skipped"}
    if not args.no_llm:
        try:
            llm_result = llm_pass(facts, cands, delta)
            cands = cands + llm_result.pop("candidates", [])
        except Exception as exc:  # ローカルLLM不達でもルール分は残す
            llm_result = {"status": "unavailable", "error": str(exc)[:300]}

    record = {
        "screened_at": now,
        "screened_at_iso": time.strftime(
            "%Y-%m-%dT%H:%M:%S+09:00", time.gmtime(now + 9 * 3600)),
        "run_dir": run_dir,
        "run_state": facts.get("manifest_state") or facts.get("driver_state"),
        "boundary": BOUNDARY,
        "facts": facts,
        "delta": {"new_ledger_lines": len(new_records),
                  "new_partial": new_partial,
                  "new_quota_events": len(delta["new_quota_events"])},
        "candidates": cands,
        "summary_draft": llm_result.get("summary_draft"),
        "llm": {k: v for k, v in llm_result.items() if k != "summary_draft"},
    }
    with open(os.path.join(out_dir, "screen.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    lines = ["# 実験C ラン一次スクリーニング（ローカルLLM・ドラフト）", "",
             "> " + BOUNDARY, "",
             "- スクリーニング時刻: %s" % record["screened_at_iso"],
             "- ラン状態: %s / 分類済み %d 件（部分レコード %d 件）"
             % (record["run_state"], facts["classified"],
                facts["partial_records"]),
             "- 分類内訳: %s" % json.dumps(facts["by_classification"],
                                          ensure_ascii=False),
             ""]
    if record["summary_draft"]:
        lines += ["## 進捗要約ドラフト", "", record["summary_draft"], ""]
    lines += ["## 異常候補（未確定）", ""]
    if cands:
        for c in cands:
            lines.append("- [%s/%s] %s（対象: %s）: %s"
                         % (c["source"], c["type"], c["severity_hint"],
                            c["target"], c["detail"]))
    else:
        lines.append("- 候補なし")
    lines.append("")
    with open(os.path.join(out_dir, "latest-summary.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))

    state = {"ledger_lines": len(ledger), "quota_lines": len(quota_events),
             "last_screened_at": now, "run_state": record["run_state"]}
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)

    print(json.dumps({"screened_at": record["screened_at_iso"],
                      "classified": facts["classified"],
                      "candidates": len(cands),
                      "llm_status": llm_result.get("status"),
                      "out_dir": out_dir}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
