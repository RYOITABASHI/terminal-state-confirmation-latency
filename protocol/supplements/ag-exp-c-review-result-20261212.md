# AG ブラインドレビュー結果：実験C（障害耐性）設計（2026-12-12）

- 発注：2026-12-12、統括（Muse）→ AG 席。経路は前回までと同じ（VM `agy_call.py` → 常駐 agy ACP デーモン、cwd＝パケットディレクトリ）。認証エラーなし、経過 271.6 秒、stopReason=end_turn で着地
- ブラインド条件：他席の評価（GPT の審議・票、統括の推奨）はパケットに含めていない。収録物は設計の一次資料4点のみ（パケット：`[MASKED]`、MANIFEST に SHA-256 と収録理由。依頼文：`[MASKED]`、生出力：`[MASKED]`、34,402 バイト）
- 本書は AG 出力の全文を無編集で収録する（後半）。以下は統括による要約であり、判定の正本は AG 出力そのもの

## 判定

**Major revision required**

最強の理由（AG の要約）：提案されている実行ハーネス（`drills/harness.py` の `Env`）が中核の障害耐性テストを構造的に無効化している——`acl/supervisor.py` を欠くため C-F1 の「自動復旧」はドライバの手動再起動の測定になり、C-F4 はトートロジーになる。Receiver がインプロセス（`--with-receiver`）である点も同様。あわせて 13 fault 中 5 件の注入手段が未確立または構成概念妥当性を欠き、事前登録の中核要素（fault ごとの観測上限、C-F4／C-F10 の合格基準、インシデント対応表、対照スロット数）が欠落または内部矛盾し、設計草案がプロトコル v3（R1–R7）からドリフトしている。

## 指摘一覧（統括要約、重大度順）

### (a) fault 分類と網羅性
- **Critical**：関連性の高い障害様式の欠落——Receiver 単独の crash／到達不能／保存前 crash、ACK 多重喪失による backoff 枯渇、ハング（PID 生存・ループ停止）型、永続化層の障害（SQLite ロック、turn/completed 到着後・DB commit 前の死）、複合障害、計測経路自体の障害。修正案：Receiver を別プロセス化し最低限の追加 fault を入れるか、対象外は Limitations に明示する
- **Major**：インシデント母集団（20件）の1対1対応表が未作成で、要約の算術自体が矛盾（14＋6＝20 としながら、非端末系16 ID＋端末系6 ID＝22 ID を列挙）
- **Major**：C-F12 が群3に誤分類され ACL の実アーキテクチャ（ローカル stdio）と不整合。群3は「非成功終端状態の扱い」と改称し基盤障害の集計と分けるべき
- **Moderate**：C-F4 の定義が設計草案と実施準備で相違（supervisor kill のはずが Controller kill＋再起動なしに変質）。U-C2 が usage_limited（状態3-Q）の実在を未反映で、人間通知の唯一の経路が未検証のまま

### (b) 注入手段の妥当性と証拠汚染
- **Critical**：`Env` ハーネス（supervisor 無し、Receiver インプロセス、backoff 短縮）が C-F1／C-F3／C-F4／C-F6／C-F7 を無効化。本番トポロジの隔離ハーネス（実 supervisor＋別プロセス Receiver＋本番 backoff）が必要。C-F3 は kill 時点の状態（completed_at 有・acknowledged_at 無）を保証する同期バリアが要る
- **Critical**：C-F5（通知欠落）はアーキテクチャ検査の時点で決定的に失敗する（定常時の定期照合なし）。再起動トリガを足すと C-F1／C-F2 への汚染になる。純粋な形で実施して 0/5 を正直に報告するか、実験前に定期照合を実装して被検体版を固定するかの二択
- **Major**：C-F12 の SIGSTOP／SIGCONT は「接続断・再接続」の構成概念として無効（パイプは切れない）。上流ネットワーク障害として再定義するか、プロセス凍結 fault として正直に改称する
- **Major**：通知中継シム（C-F5／F8／F9）は原理的に妥当だが3つの罠——対照もシム経由（pass-through）で回すこと、C-F8 の重複通知は状態6「重複実行」と別物として報告すること、C-F9 のフレーム順列を事前に正確に指定すること
- **Moderate**：C-F10（modelNotFound）は推論前失敗として妥当だが範囲が狭く外部バックエンド依存。主張範囲を限定し事前プローブを維持する
- **Moderate**：C-F11 は着地層の決定的な目標づけがなく、v3 §6.4 の発火状態記録も欠落。孤児プロセスの後片付け手続きも未指定

### (c) 観測上限・試行回数・対照
- **Critical**：合格基準と M8 が拘束力ある形で事前登録されていない。C-F4 の「未回収だが検出可能＝合格」化と C-F10 の「人間へ通知」再定義は、結果を見た後の基準緩和（ゴールポスト移動）リスク。実行承認前に fault ごとの事前登録表（fixture、注入パラメータ、開始アンカー、M8、二値の合格基準）を凍結すること
- **Critical**：対照スロット予算の内部矛盾——fault ごとのブロック内交互配置なら対照は55件必要なのに予算は5〜10件。fixture と装置構成が fault ごとに異なり、プールした対照では M4 の基準にならない。ランダム化した wave 方式への置換と、v3 §5.9 のクォータ規則の取り込みを要求
- **Major**：n=5 は信頼性主張には薄い（5/5 でも両側95% Clopper–Pearson は [47.8%, 100%]）。層・水準ごとに n=5 を配分し（C-F11 は10、C-F7 は水準ごと5）、競合窓のある fault は窓を決定的に固定するか n=10 に。「再現可能な機能実証」と明示し統計的信頼性には言及しない
- **Major**：M8 の群ごと設定は群内の時間スケールのばらつきに耐えず、C-F5 では導出式自体が成立しない（定期照合が無い）。fault ごとにアーキテクチャ上の上限から導くこと
- **Major**：ドリル証拠の引用で C-F2／C-F3／C-F6 を再実施しない方針（J-C6）は v3 §6.3・§3.3 違反（n=1 の Demonstration を Evaluation に流用）。4 fault とも統括ハーネスで再実施すべき

### (d) 実験B との独立性と主張範囲
- **Major**：T2 定義への暗黙の依存——C-F1／C-F4／C-F11 はいずれも `interrupted` で終わり T2 が取得できないため M4（T2→T3）が計算不能。J-C6 の C-F1 再実施の根拠自体が崩れる。fault ごとの指標適用行列を事前登録し、interrupted 系は M3 を主とし M4 は構造的に N/A とすること
- **Major**：装置の結合と版ドリフト——実験C は実験B の `Env` を流用できず独自の多プロセスハーネスが要る（＝B の B3 ランは C の無障害ベースラインにならない）。設計草案は凍結済み v2 前提のまま（撤回済み H1、B1／B2／B3 の旧腕、§6.4・§5.9・状態3-Q の欠落）。実験B と同一のライブクォータを共有する運用結合も指摘（同時実行は B を汚染する）
- **Moderate**：正直な主張範囲の提示——現設計のまま実施した場合に支持できる最強の主張と、支持できない主張（統計的信頼性、B2b に対する優位、機構別の因果帰属、人間通知の end-to-end、同時多重ジョブ負荷・複合障害・DB 破損・VM 全損への耐性）を AG が文面レベルで列挙

### J-C1〜J-C6 への AG の票
- **J-C1：分割**（C-F13 は賛成＝Limitations のみ。C-F4 は現設計に反対——実 supervisor で実施し自動復旧なしを fail と採点するか、実施せず Limitations に書くかの二択）
- **J-C2：原則賛成、ただし実施準備で確立済みのため枠組み替えが必要**。新たに必要なのは C-F10 の通知 discrepancy（failed ターンで notifications 行が書かれない）への事前登録上の決定
- **J-C3：反対**（群ごとではなく fault ごとに、アーキテクチャ上の上限から導く）
- **J-C4：反対**（層・水準ごとの配分と、競合 fault の増回または窓固定が必要）
- **J-C5：賛成（小さな修正つき）**（待つべきは B の計測完了とデータ／計測整合性 QA までで、最終的な統計の書き上げまでは不要。非 LLM の準備は並行可）
- **J-C6：強く反対**（C-F1／F2／F3／F6 の全てを統一ハーネス・全指標で再実施すべき）

### Sound とされた点（7件）
全 fault の全数開示の規律、C-F13 の Limitations 限定の正直さ、C-F10 注入手段の確立作業の質、準備段階で C-F5／C-F10 のアーキテクチャ欠陥を事前に表面化させた検証姿勢、インシデント駆動の fault 選択原則、実験B の主比較からの概念的分離、M1–M9 の機械判定・一次記録ベースの指標枠組み。

---

## AG 出力全文（無編集）

### 1. Verdict

**Verdict: Major revision required**

**Single strongest reason:** The proposed execution harness (`drills/harness.py`'s `Env`) structurally invalidates the core fault-tolerance tests — it omits `acl/supervisor.py` (turning C-F1's "automatic recovery" into a manual driver restart and C-F4 into a tautological "kill and don't restart" check) and runs the receiver in-process (`--with-receiver`), while 5 of 13 injection mechanisms remain unestablished or construct-invalid, core pre-registration elements (per-fault observation limits, unrelaxed pass criteria for C-F4/C-F10, the reconciled 1-to-1 incident mapping table, and control-slot counts) are missing or internally contradictory, and the design draft has drifted behind protocol v3 (R1–R7).

---

### 2. Findings by Area (Ranked by Severity)

*(Document abbreviations: **DD** = [experiment-c-design-DRAFT-20261211.md]([MASKED]), **PR** = [experiment-c-preparation-20261211.md]([MASKED]), **v3** = [experiment-protocol-v3-draft.md]([MASKED]), **S2** = [preliminary-verification-results-stage2-20261211.md]([MASKED]).)*

#### (a) Fault Taxonomy and Coverage

1. **[Critical] High-relevance failure modes of ACL's architecture are omitted, leaving the "zero loss / zero duplication / automatic recovery" claims under-tested** (DD §1.1–1.2, §2.2; PR §1, §4.1; S2 §0).
   - **No Receiver-only crash, unavailability, or restart test:** Group 1 kills Controller (C-F1), app-server (C-F2), or the full group (C-F3), and Group 2 only drops/delays an ACK *after* inbox commit (C-F6/C-F7). Nowhere is the Receiver process itself killed, unreachable (connection refused / transport error), or crashed *between* receiving a delivery and committing to `receiver.db`. Because `Env` runs Receiver in-process (`--with-receiver`, S2 §0), this entire fault boundary is invisible.
   - **No multi-ACK loss / retry-backoff exhaustion:** C-F6 drops only a single ACK (`drop_next_ack`, PR §1). Nothing tests whether exceeding `delivery_backoff` permanently loses a result or enters a recoverable dead-letter/retry state.
   - **No partial degradation / hung processes:** All Group 1 faults use clean `SIGKILL` (immediate PID death + OS pipe EOF). Yet `acl/supervisor.py` specifically monitors **heartbeat freshness** as well as PID liveness (PR §4.1). A deadlocked/frozen Controller or app-server (PID alive, event loop stalled) is never tested.
   - **No persistence/storage-layer faults:** ACL's core claim rests on "DB-first persistence" (v3 §1.4, §2.2), yet no fault tests SQLite lock contention (`SQLITE_BUSY`), write failure/read-only DB, or Controller death in the narrow window *after* `turn/completed` arrives and *before* `acl.db` commit (C-F3 only kills *after* `completed_at` is already committed).
   - **No compound/simultaneous faults (despite citing one):** DD §2.4 claims INC-20261130-06 ("simultaneous death of TLS & Shizuku") is mapped as a "cross-group observation perspective," yet no deliberate compound-fault test exists (aside from C-F4's accidental redefinition in PR §4.1 as supervisor absent + Controller kill).
   - **No measurement-path fault checks:** PR §4.3 and §6 already revealed extraction-script defects during prep. Additionally, killing Controller *before* `thread_id`/`turn_id` is persisted to `acl.db` threatens both Reconciler recovery and harness rollout matching; C-F1 does not probe this boundary.
   - **Fix:** Separate the Receiver into its own process and add (at minimum) Receiver crash/unreachability, retry-backoff exhaustion (or explicit multi-ACK drop), a Controller/app-server hang (`SIGSTOP` to test heartbeat-based supervisor restart), and a pre-`turn_id` vs. post-`turn_id` kill distinction in C-F1. Explicitly scope out storage corruption, compound cascades, and T4b relay/watchdog failures in the Limitations/Claim-Scope section rather than claiming broad coverage.

2. **[Major] The 20-incident population mapping is missing and internally inconsistent** (DD §2.1, §2.2, §2.4, §6.2-1; PR §5; v3 §6.2).
   - Both DD §6.2-1 and PR §5(d) admit the actual 1-to-1 incident-to-fault mapping table does not yet exist, preventing verification that fault selection is non-arbitrary (DD §6.3).
   - Worse, the summary already fails basic arithmetic: DD §2.1 and §2.4 state there are **14** intervention incidents (`incident-list-initial-20261130.md`) and **6** device-recovery incidents (20 total), yet DD §2.2 (C-F5) and §2.4 enumerate **16 distinct non-device-recovery incident IDs** (`INC-20261115-01/-02`, `INC-20261119-01`, `INC-20261125-01/-02/-03/-04/-05`, `INC-20261128-01`, `INC-20261129-01/-02/-03/-04/-05/-06`, `INC-20261130-01`) plus the 6 device-recovery IDs (`INC-20261130-02` through `-07`) = **22 IDs**.
   - **Fix:** Produce and freeze the complete, audited 1-to-1 incident mapping table (every incident row, its exact source file, its classification, and either its mapped C-Fn or explicit exclusion reason) *before* finalizing Experiment C, and include it in the review packet.

3. **[Major] C-F12 is misclassified in Group 3 and architecturally mismatched with ACL; Group 3 mixes job outcomes with transport faults** (DD §2.2; PR §1, §3.1).
   - C-F12 ("mid-execution connection drop & reconnect") is placed in Group 3 ("job terminal-state anomalies"), even though its source observation (`ff71c966`, DD §2.2) finished as `completed`, not an abnormal terminal state.
   - Architecturally, Controller ↔ app-server communicates over local stdio pipes with no reconnectable network link (PR §1); the real disconnects observed (`responseStreamDisconnected` in PR §3.1; `ff71c966` errors in DD §2.2) occur on the *upstream* app-server ↔ LLM-backend / MCP path, not the stdio pipe.
   - Meanwhile, C-F10 (`turn_status=failed`) and C-F11 (user/harness `interrupt`) are normal non-success job states/commands rather than infrastructure faults. Grouping them with C-F12 conflates system fault tolerance with state-machine completeness.
   - **Fix:** Move C-F12 out of Group 3 and redefine it cleanly as either (i) upstream LLM-backend transient network disruption (Group 2/network) or (ii) process stall/freeze (Group 1/degradation). Label Group 3 explicitly as "Non-success terminal-state handling" and report it separately from infrastructure fault-tolerance tallies.

4. **[Moderate] C-F4's design draft and preparation record define different faults; `usage_limited` (state 3-Q) status is stale** (DD §2.2 C-F4, §6.4 U-C2; PR §4.1–4.2; v3 §3.1, §5.9).
   - DD §2.2 C-F4 specifies killing `supervisor` and letting a job complete; PR §4.1–4.2 instead kills `Controller` with no restart (a compound fault: supervisor absent + Controller crash).
   - DD §6.4 U-C2 still claims `usage_limited` has no real samples, ignoring the 9 consecutive `usage_limited` events recorded in preliminary Δ evaluation and formally codified as state `3-Q` in v3 §3.1/§5.9. Because `usage_limited` is the *only* terminal state that triggers `notify_human` in `_finalize_turn` (PR §3.4), omitting it without updating U-C2 leaves ACL's only human-notification path untested.
   - **Fix:** Reconcile C-F4's fault definition (see J-C1 and (b)-1 below), and update U-C2 to either inject a simulated `usage_limited` event via the notification shim or explicitly state why `3-Q` recovery is out of scope.

---

#### (b) Injection Means (Validity and Contamination)

1. **[Critical] Running in `drills/harness.py`'s `Env` (no supervisor, in-process `--with-receiver`, shortened backoff) invalidates C-F1, C-F3, C-F4, C-F6, and C-F7** (DD §2.2; PR §0, §1, §4.1–4.3; S2 §0).
   - **C-F1 (Controller kill):** DD §2.2 requires observing *supervisor-driven restart* and reading supervisor logs. Because `Env` has no supervisor (PR §4.1), the test driver restarts the daemon manually. Thus M2 (automatic recovery rate) and M3 (recovery time) measure the test script, not ACL's recovery system. Worse, because `--with-receiver` runs Receiver inside the Controller daemon (S2 §0), `Env.kill_daemon()` simultaneously kills Receiver, contaminating a Controller-only fault with a Receiver outage.
   - **C-F4 (supervisor death):** PR §4.1–4.2 kills Controller in a supervisor-less harness and deliberately withholds calling restart. That is a tautology (confirming a dead process stays dead when nobody restarts it) and tests zero lines of `acl/supervisor.py`. Furthermore, in PR §4.3's validation run (`run/cf4-norestart3`), killing Controller during `sleep 45` caused the job to finalize as **`state=interrupted`, `turn_status=interrupted`** (likely via stdio pipe closure aborting the turn), NOT a completed job as DD §2.2 specified ("その状態でジョブを完了させる"). Thus neither C-F1 (drill A2 → `interrupted`) nor C-F4 actually tests recovery of *completed* work after a Controller crash.
   - **C-F3 (post-save full stop):** Without a deterministic synchronization barrier between `jobs.completed_at` commit and delivery/ACK, external polling + `kill_group()` races against a 100–250ms delivery+ACK window (S2 §2). A trial where ACK already landed before `kill_group()` fires is a silent false pass.
   - **C-F6 & C-F7 (ACK drop/delay):** `Env` runs with test-shortened `delivery_backoff=[1,2,4,8]` (S2 §0, PR §1), biasing M3/M4 downward relative to production. For C-F7 (`set_delay_ack`, unverified), running Receiver inside the same daemon process (`--with-receiver`) risks event-loop or worker-thread coupling between the artificial delay and Controller's retry/monitoring loop.
   - **Fix:** Build an isolated **production-topology harness** for Experiment C: run `acl/supervisor.py` (pointing strictly to the isolated run directory/socket/DB), run Receiver as a **separate OS process**, and use documented production (or explicitly disclosed and justified) `delivery_backoff` and heartbeat parameters. For C-F3, assert `jobs.completed_at IS NOT NULL AND jobs.acknowledged_at IS NULL` at kill time (or block delivery via the separate Receiver/hook until kill lands) so the intended fault window is guaranteed. Distinguish *in-flight abort recovery* (C-F1 mid-turn) from *completed-result recovery* (C-F3 post-save).

2. **[Critical] C-F5 (notification loss) already fails deterministically by architectural inspection; adding a restart trigger would contaminate the test** (DD §2.2 C-F5, §5 J-C3; PR §1, §2 U-C3, §5).
   - PR §1 and §2 establish from `controller.py` that `reconcile()` fires *only* at Controller startup and adapter death, with **no periodic reconciliation in steady state**. Dropping `turn/completed` while both processes stay alive therefore yields infinite detection delay (100% failure at M8).
   - PR §5 J-C3 hints at deciding whether C-F5's definition "includes a firing trigger." Injecting a daemon restart or adapter kill to wake Reconciler during C-F5 would contaminate C-F5 into C-F1/C-F2 and hide a genuine architectural defect.
   - **Fix:** Keep C-F5 strictly pure (drop `turn/completed` with no artificial restart) and either (a) execute it as-is and report the honest 0/5 failure as a major empirical finding, OR (b) implement periodic reconciliation in ACL *before* locking the artifact under test (documenting the pre-experiment system revision cleanly).

3. **[Major] The proposed `SIGSTOP`/`SIGCONT` injection for C-F12 is construct-invalid for "connection drop & reconnect"** (DD §2.2 C-F12; PR §1, §3.1).
   - Pausing `app-server` with `SIGSTOP` and resuming with `SIGCONT` never severs the stdio pipe, never produces a connection error, and never triggers reconnection logic — directly contradicting DD §2.2's detection criteria (`job_events` connection error + reconnect records).
   - **Fix:** Either re-scope C-F12 as an upstream transient network outage (e.g., an isolated forward proxy that cuts/resets LLM API connections for a fixed window *after* `task_started`, avoiding the MCP startup pollution seen in PR §3.3) OR rename/reclassify `SIGSTOP`/`SIGCONT` honestly as a **process freeze / liveness stall** fault (Group 1).

4. **[Major] The proposed notification-relay shim for C-F5, C-F8, and C-F9 is sound in principle, but has three design traps that must be controlled** (DD §2.2 C-F5/F8/F9; PR §1, §5(b)).
   - Intercepting the app-server ↔ Controller JSON-RPC stdio stream in a separate wrapper process is sound *in principle* if Controller remains completely blind to the shim (no conditional branches in `controller.py`, no shared store/process).
   - **Trap 1 (Control contamination):** Fault-free controls for C-F5/F8/F9 MUST also run through the shim in pass-through mode so shim IPC overhead is controlled out of M4.
   - **Trap 2 (C-F8 scope conflation):** Duplicating `turn/completed` tests *idempotent finalization/delivery* of one execution, NOT v3 §3.1 State 6 ("duplicate execution" of the job itself). Report these separately.
   - **Trap 3 (C-F9 incoherent second example):** DD §2.2 lists both app-server event reordering (`turn/completed` delayed past "subsequent progress events" — note: no progress events follow `turn/completed` unless the shim explicitly holds an earlier `item/completed` or delta event and releases it *after* `turn/completed`) AND "ACK arriving before delivery-completion record" (which is on the Controller ↔ Receiver path, outside the app-server stdio shim). Specify the exact JSON-RPC frame permutation(s) before execution.

5. **[Moderate] C-F10 (`nonexistent-model-zzz-20261211`) is valid for pre-inference rejection, but narrow and externally coupled** (PR §3.2, §3.4).
   - PR §3.2 cleanly establishes a repeatable `turn_status=failed` path without MCP pollution. However, `modelNotFound` fails before generation (`result_items=0`, ~48s) and depends on external ChatGPT account backend behavior (which can change or interact with quota). It does not test mid-turn execution failures with partial `result_items`.
   - **Fix:** Retain the `modelNotFound` injection, explicitly scope C-F10's claim to pre-inference `turn_status=failed` turns, and keep PR §3.2's 1-slot pre-run probe check.

6. **[Moderate] C-F11 (mid-execution interrupt) lacks deterministic stratum targeting and misses v3 §6.4's firing-status logging; orphan-process cleanup is unspecified** (DD §2.2 C-F11, §4.3; PR §1, §4.2–4.3; S2 §1; v3 §6.4).
   - S2 §1 showed naive `interrupt` after `state=running` landed ~0.2s after `task_started`, *before* shell execution started (2/2). Post-hoc classification alone (PR §1) risks repeatedly missing the "during shell execution" and "post-`agentMessage`" strata.
   - DD §2.2 C-F11 omits v3 §6.4's mandatory distinction between `発火予定` (scheduled), `実発火` (actually fired), and `既完了のため発火不能` (already completed before trigger).
   - PR §4.2 notes that `SIGKILL` on Controller leaves `app-server` and its `sleep 45` shell child orphaned, yet DD §4.3 specifies no process-group/cgroup teardown verification between trials.
   - **Fix:** Engineer deterministic fixtures for C-F11's two strata (e.g., file-marker signal once `sleep` starts for stratum (i); explicit multi-step prompt emitting a first message before a second `sleep` for stratum (ii)), add v3 §6.4's firing-state logging, and enforce process-group cleanup + zero-survivor assertions between trials.

---

#### (c) Observation Limits, Trial Counts, and Controls

1. **[Critical] Pass criteria and M8 observation limits are not yet bindingly pre-registered, with active goalpost-moving risks on C-F4 and C-F10** (DD §2.2, §3, §5 J-C1/J-C3, §6.2–6.4; PR §3.4, §5).
   - **C-F4 criteria relaxation risk:** DD §2.2 and §5 J-C1 propose possibly scoring *"remains detectably unrecovered in DB"* as a "pass." Calling an unrecovered job (with no automated detector, PR §1, and requiring human restart) a "pass" contradicts DD §1.1(3) and H-C1 and looks like post-hoc softening (the exact risk flagged in DD §6.3).
   - **C-F10 criteria drift risk:** DD §2.2 requires "人間へ通知され" ("notified to human"), while PR §3.4 discovered `_finalize_turn` does not write a `notifications` row for `failed` turns. Quietly redefining "human notification" as "receiver inbox delivery + ACK" after seeing PR §3.4 would likewise relax criteria post-hoc.
   - **Missing bindings:** No concrete values exist for M8 (U-C5), C-F7 delay durations, C-F12 duration, C-F11 stratum boundaries (U-C4), fixture definitions (DD §6.2-4), or fault-level pass rules (e.g., whether 5/5 is required per fault).
   - **Fix:** Before execution approval, freeze a single pre-registration table listing every fault's exact fixture, injection parameter, start-time anchor (`t_inject` vs. `T1` vs. `T2`), M8 value, and binary pass criterion. For C-F4, score absence of auto-recovery honestly as `M1=fail, M2=0%, M9=1`, while reporting DB-level auditability and post-restart recovery as secondary diagnostic facts. For C-F10, explicitly align the criterion with ACL's actual T4a scope (delivery+ACK of `turn_status=failed` payload) *and* report the absence of a `notifications` row as an explicit limitation/gap.

2. **[Critical] Control-slot budget directly contradicts the block design, and fault-blocked ordering invites time/quota confounding** (DD §4.1, §4.3, §6.1; v3 §5.5, §5.9).
   - DD §4.3 specifies *"blocking by fault, alternating fault trials with control trials within each block."* Across 11 faults × 5 trials = 55 fault trials, alternating controls inside every block requires **55 control trials**, contradicting DD §4.1's budget of **5–10 control slots**.
   - Different faults use different fixtures (trivial prompt vs. `sleep 45` vs. multi-step) and different wrappers (pass-through notification shim for C-F5/F8/F9 vs. unshimmed for others). A pooled 5–10 slot control cannot validly anchor M4 (`fault − control` delay) across heterogeneous fixtures/apparatus.
   - Running all 5 trials of one fault consecutively in a block confounds specific faults with external LLM API latency drift and quota exhaustion (`usage_limited`), and DD has **no quota-handling protocol** (unlike v3 §5.9).
   - **Fix:** Replace fault-blocked execution with **randomized wave ordering** (Wave 1 runs 1 rep of every fault plus 1 matched fault-free control per distinct `(fixture, wrapper)` configuration in fixed-seed randomized order; repeat for Waves 2–5). Reconcile the exact control slot count in §4.1 (e.g., 5 controls per distinct `(fixture, wrapper)` pair, or 1-to-1 paired controls if alternating) and import v3 §5.9's quota stop/probe/classification rules verbatim.

3. **[Major] `n = 5` trials per fault is too thin for reliability claims, multi-stratum faults, and race windows** (DD §1.2, §4.1, §5 J-C4; v3 §7.5).
   - With `n = 5` and 5/5 passes, the exact two-sided 95% Clopper–Pearson CI is **[47.8%, 100%]** (one-sided 95% lower bound **54.9%**). A fault handler with a 10% failure rate passes 5/5 with **59.0%** probability.
   - Worse, DD §4.1 allocates only **5 slots total** to C-F11 (which has **2 landing strata**) and **5 slots total** to C-F7 (which proposes **2 delay levels**, e.g., 30s and 5m) — yielding only 2–3 trials per cell!
   - **Fix:** Allocate trials **per stratum/parameter level** (e.g., C-F11: 5 × 2 strata = 10; C-F7: 5 × 2 delay regimes = 10 — one below and one above the client/backoff timeout). For race-sensitive faults (C-F1, C-F2, C-F3), either deterministically pin the target window (e.g., pre-ACK barrier for C-F3; pre-`turn_id` vs. post-`turn_id` for C-F1) or expand to `n = 10`. Explicitly frame `n = 5` results as *repeatable functional demonstrations*, never statistical reliability bounds.

4. **[Major] Per-group M8 derivation fails intra-group heterogeneity and breaks on C-F5** (DD §3 M3/M8, §5 J-C3; PR §2, §5; v3 §6.3).
   - DD §5 J-C3 proposes setting M8 *per fault group*, but intra-group timescales span orders of magnitude (e.g., Group 2 includes sub-20s ACK drops, a 5-minute injected ACK delay, and an unbounded C-F5 hang; Group 1 includes fast restarts and non-recovering C-F4).
   - J-C3's formula for C-F5 (`照合周期×2＋余裕`) is undefined because no periodic reconciler exists (PR §2).
   - M3/M8 start anchors are ambiguous for config-level faults (C-F10 has no mid-run `t_inject`) and long-running tasks.
   - **Fix:** Set M8 **per fault** (matching v3 §6.3 and DD §3 M8) from **architectural bounds** (e.g., `heartbeat_timeout + restart_budget + reconcile_budget` for C-F1; `sum(delivery_backoff) + margin` for C-F6; `injected_delay + sum(delivery_backoff) + margin` for C-F7; an explicit finite cap like 5–10 min for C-F5), and fix the exact start timestamp anchor per fault.

5. **[Major] Reusing Step 03 drills without re-running C-F2, C-F3, and C-F6 (J-C6) violates v3 §6.3 and §3.3** (DD §2.3, §5 J-C6; PR §5; v3 §3.3, §6.3).
   - Drills A3, A4, and A5 were **n = 1** pre-protocol *Demonstration* runs on trivial tasks with no paired controls, no rollout T2, and no M3/M4 latency metrics (PR §5 confirms M3 was never measured). Citing them in Experiment C directly violates v3 §6.3 ("single-run success shall not be generalized") and v3 §3.3 (Demonstration vs. Evaluation separation) to save only 15 slots (~30–60 min).
   - **Fix:** Re-run C-F1, C-F2, C-F3, and C-F6 inside Experiment C with the unified harness, controls, and full M1–M9 metrics. Cite Step 03 drills solely as prior Demonstration evidence.

---

#### (d) Independence and Claim Scope

1. **[Major] Silent dependency on Experiment B's T2 definition makes M4 (`T2→T3` delay impact) undefined for C-F1, C-F4, and C-F11** (DD §2.2, §3 M4, §5 J-C6; PR §4.3; S2 §3–4; v3 §2.3, §2.4).
   - S2 §3–4 proved that `interrupted` turns emit `turn_aborted`, never `task_complete`, yielding **0/2 T2 acquisition** under v3 §2.3's locked T2 definition.
   - Yet C-F1 (drill A2, DD §2.2), C-F4 (PR §4.3), and C-F11 (DD §2.2) all terminate in `interrupted`! Consequently, **M4 (`T2→T3`, `T2→T4a`) cannot be computed for C-F1** — directly contradicting DD §5 J-C6's primary rationale for re-running C-F1 ("M3・M4 で遅延の定量を取り直す").
   - Similarly, for C-F3 (kill *after* `jobs.completed_at`), T3 occurs *before* the fault is injected, so only `T2→T4a` (not `T2→T3`) is affected. And v3 §2.4 prohibits substituting save/ACK time for T3 on restart, which must be reconciled with DD §2.2 C-F5's T3 definition.
   - **Fix:** Explicitly map which metrics apply to each fault in a pre-registered applicability matrix: for faults that abort turns (`interrupted`), report **M3 (`t_inject` or `t_restart` → `acknowledged_at`)** and mark M4 (`T2→T3`) as structurally `N/A` (or separately report diagnostic `turn_aborted → acknowledged_at` without calling it primary T2). For C-F3, designate `T2→T4a` as the affected delay metric.

2. **[Major] Unresolved apparatus coupling and version drift behind Protocol v3 (R1–R7)** (DD header, §1.2–1.3, §2.2, §6.1, §6.4; PR §0, §4.1; v3 §1.1, §5.2, §6.4).
   - DD §1.3 and §6.1 claim Experiment C reuses Experiment B's B3 harness, yet PR §0/§4.1 uses `drills/harness.py`'s `Env` (`--with-receiver`, no supervisor). While `Env` is adequate for Experiment B's normal-operation polling vs. push timing, it is **unfit** for Experiment C's process/supervisor/receiver fault injection. Thus Experiment C actually needs a *divergent* multi-process harness — meaning B's B3 runs cannot serve as C's fault-free baseline (resolving DD §6.1's open question decisively: C *must* run its own controls).
   - DD is still written against frozen **v2**: it cites withdrawn **H1** (DD §1.2), lists removed **B1/B2/B3** arms (DD §1.3), omits v3 §6.4's C-F11 interrupt firing-status rules, omits v3 §5.9's quota protocol, and ignores state `3-Q` (v3 §3.1).
   - **Operational coupling:** Experiment B (started 2026-12-12) and Experiment C share the same live LLM account quota (`usage_limited` wall observed at slot 64 in v3 §5.9). Running them simultaneously would contaminate B.
   - **Fix:** Rewrite DD against v3 (R7), decouple C's harness spec from B's `Env` shortcut (adding real supervisor + separate Receiver), mandate C-internal matched controls, and keep C's live execution strictly sequential after B's data collection finishes.

3. **[Moderate] Honest claim scope — what Experiment C CAN and CANNOT support** (DD §1.1–1.2, §2.2; PR §1–4; v3 §1.2–1.3).
   - **Independence from B's results:** Conceptually **sound** — C's fault-recovery findings stand regardless of where B's `B3 − B2b` delay estimate lands, provided C fixes the T2/harness/version couplings above.
   - **Strongest claim honestly supportable *if executed as currently written*:** Only that *in a single-VM, single-job isolated test harness without a live supervisor and with an in-process receiver, ACL's state machine reproducibly handled a selected set of synthetic crash, single-ACK-drop, notification-perturbation, model-error, and interrupt scenarios across 5 runs each without DB corruption or double-processing, while failing or requiring manual intervention under absent-supervisor restart (C-F4), steady-state notification loss (C-F5), and total VM loss (C-F13).*
   - **Claims NOT supportable (even after revisions, unless scope expands):**
     - No claim of statistical reliability bounds (e.g., "≥95% recovery" or "zero loss in general") from `n = 5`.
     - No claim of fault tolerance superiority over B2b (B2b is not tested in Experiment C) or isolated per-mechanism causal attribution (v3 §1.2).
     - No claim of end-to-end human notification under failure (T4b/relay/watchdog is outside the harness, and `failed` turns emit no `notifications` rows).
     - No claim of resilience under concurrent multi-job load, multi-fault cascades, disk/DB corruption, or host/VM loss.

---

### 3. Evaluation of Author-Decision Items (J-C1–J-C6)

- **J-C1 (Execute C-F4; do not execute C-F13, Limitations only): Disagree (split — agree on C-F13, disagree on C-F4 as designed).**
  - *C-F13:* **Agree.** On a single-VM architecture with no off-VM store, VM destruction trivially causes 100% loss by construction; adding off-VM replication is a new design project, not an evaluation of the current artifact. Placing single-VM scope in Limitations is honest and appropriate.
  - *C-F4:* **Disagree with executing PR §4's version.** Killing Controller in a supervisor-less harness and withholding driver restart is a tautology that tests nothing about `acl/supervisor.py`, aborts the in-flight job (`interrupted`) instead of letting it complete, and carries an unacceptable risk of defining "detectably unrecovered" as "pass." Either (i) run C-F4 with a real isolated `acl/supervisor.py` (testing both supervisor-only death during a live job AND supervisor+Controller death, strictly scoring lack of auto-recovery as `M1=fail, M2=0%, M9=1`), OR (ii) document the absence of a supervisor-of-supervisor in Limitations alongside C-F13 rather than running a tautological test.

- **J-C2 (Permit bounded attempt to establish C-F10 injection means; report unexecuted if it fails): Agree in principle — now superseded by PR §3.2 and requires reframing.**
  - PR §3.2 already established a clean, reproducible `turn_status=failed` injection (`-c model="nonexistent-model-zzz-20261211"`, 1/1, 48s, `task_complete` present). No further exploratory budget is needed; execute C-F10 with the 1-slot pre-run check recommended in PR §3.2 and scope the claim to pre-inference failed turns.
  - However, J-C2 must now be replaced by an explicit pre-registration decision on the **PR §3.4 notification discrepancy**: `_finalize_turn` does not write to `notifications` on `failed` turns. Pre-register whether C-F10's recovery criterion is strictly T4a (delivery+ACK of `turn_status=failed`) with human-notification gap disclosed, or whether missing `notifications` counts as failure — do not leave this ambiguous until after execution.

- **J-C3 (Set M8 observation limits per fault group from measured bases rather than one uniform value): Disagree.**
  - Rejecting a single global timeout is right, but setting M8 **per fault group** fails because faults within the same group have vastly different timescales (e.g., C-F6 sub-20s vs. C-F7 5-min delay vs. C-F5 infinite hang; C-F1–F3 seconds vs. C-F4 never). Furthermore, J-C3's proposed C-F5 formula (`照合周期×2＋余裕`) is invalid because PR §2 proved no periodic reconciler exists.
  - Set M8 **per fault** (consistent with v3 §6.3 and DD §3 M8), derived from **architectural bounds** (heartbeat/restart budgets, backoff sums, injected delay + margin, and a fixed finite cutoff such as 5–10 min for C-F5), with explicit start-time anchors fixed before execution.

- **J-C4 (5 trials per fault): Disagree.**
  - `n = 5` is inadequate as a uniform allocation: (i) 5/5 gives only a 47.8% two-sided (54.9% one-sided) 95% lower bound, so any statistical reliability or "zero loss" generalization is unsupportable; (ii) C-F11 (2 landing strata) and C-F7 (multiple delay levels) would be split into 2–3 trials per cell if capped at 5 total; (iii) race-window faults (C-F1, C-F2, C-F3) can silently miss narrow failure windows in 5 trials.
  - Fix: Keep `n = 5` *per stratum/level* only for deterministic functional demonstrations (explicitly disclaiming statistical reliability bounds), expand multi-stratum faults (C-F11 → 10, C-F7 → 5 per delay regime), and either pin exact fault windows deterministically (pre-ACK barrier for C-F3; pre-/post-`turn_id` for C-F1) or raise race-fault repetitions to `n = 10`.

- **J-C5 (Run Experiment C after Experiment B's main measurement and primary analysis; allow prep in parallel): Agree (with minor refinement).**
  - Running C's live LLM trials **after Experiment B's data collection finishes** is essential — even more strongly than DD states — because both share the same live account quota pool that hit a 9-slot `usage_limited` wall after 63 slots in preliminary Δ evaluation (v3 §5.9). Concurrent execution would contaminate Experiment B's timing and trigger its §5.9 pauses/circuit breakers. Non-LLM prep (20-incident mapping table, multi-process harness upgrade, notification shim, synthetic extraction tests) can safely run in parallel.
  - *Refinement:* Experiment C need only wait for B's **measurement completion and data/measurement-integrity QA** (to catch any B3 T2 defects per DD §6.1), not necessarily for B's final narrative/statistical write-up; finalizing C's pre-registration before interpreting B's full results better preserves independence.

- **J-C6 (Re-run only C-F1 quantitatively; cite Step 03 drill evidence for C-F2, C-F3, C-F6 without re-running): Strongly disagree.**
  - Citing n = 1 historical Demonstration drills (A3, A4, A5) without M3/M4 metrics or paired controls violates v3 §6.3 (no generalizing from single trials) and v3 §3.3 (separating pre-protocol Demonstration from pre-registered Evaluation). Skipping C-F2 (app-server crash), C-F3 (post-save full stop — the core zero-loss/zero-duplication boundary), and C-F6 (ACK drop — the core ACK contract test) saves only ~15 slots (~30–60 min) while hollowing out the quantitative core of Experiment C — especially since C-F1 alone cannot even yield M4 (`T2→T3`) when Controller kill aborts the turn to `interrupted`. Re-run all four under the unified Experiment C harness and metrics.

---

### 4. Points Judged Sound

1. **Full-disclosure, no-cherry-picking reporting discipline** (DD §1.2, §2.1, §3; PR §3, §4.3): Requiring every fault's outcome (success, failure, unexecuted) in one unified table, keeping negative findings visible (C-F4, C-F5), and documenting aborted prep runs (`cf4-norestart`, `cf4-norestart2`) and rejected probes (`deadprov`, `deadproxy`) are strong methodological practices.
2. **Honest scoping of C-F13 (total VM loss) to Limitations** (DD §2.2, §5 J-C1; PR §1): Correctly recognizes that validating off-VM survival requires redesigning the artifact first, and refusing to run a meaningless "delete local folder" check preserves scientific honesty.
3. **Clean empirical establishment of C-F10 (`modelNotFound`) and resolution of Stage-2's T2 open item** (PR §3.1–3.2): Testing three candidate triggers, rejecting the dead-proxy path specifically because it introduced `mcp_failure` side-effect contamination, and confirming that `task_complete` is recorded while `result_items` is empty on a genuine `turn_status=failed` turn is exemplary preparation work.
4. **Early source-code & runtime probing that surfaced genuine architectural gaps** (PR §1–2 U-C3, §3.4): Uncovering the lack of periodic reconciliation (C-F5) and the absence of `notifications` rows on `failed` turns (C-F10) *before* execution demonstrates the value of systematic pre-experiment verification.
5. **Incident-driven fault-selection principle** (DD §2.1, §2.4; v3 §6.2): Grounding the fault population in recorded baseline incidents with explicit rules for additions and exclusions is the right DSR methodology (once the actual reconciled 1-to-1 table is completed).
6. **Conceptual separation from Experiment B's primary comparison and rejection of single-mechanism overclaiming** (DD §1.1–1.3, §6.3; v3 §1.2–1.3, §6.1): Keeping Experiment C's evaluation metrics independent of Experiment B's primary estimand and forbidding unsupported attribution to individual sub-mechanisms are sound design boundaries.
7. **Machine-judged, primary-record metrics framework** (DD §3 M1–M9): Anchoring recovery judgments to `acl.db`, `receiver.db` (`processed_count`), `rollout` cross-checks, and intervention counts rather than manual post-hoc judgment is sound in structure once the open pass-criteria ambiguities and M4 applicability matrix are locked.
