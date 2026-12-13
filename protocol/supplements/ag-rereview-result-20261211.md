# AG 再レビュー結果：プロトコル v3 改訂確認レビュー（2026-12-11）

実施：2026-12-11（統括実行担当が発注・回収）。前回のブラインドレビュー（判定 Major revision required）に対する改訂確認レビュー（非ブラインド）。

- 発注経路：前回と同じ。VM `agy_call.py` → 常駐 agy ACP デーモン、cwd＝パケットディレクトリ。認証エラーなし（elapsed 428.6秒、stopReason=end_turn）
- パケット：`[MASKED]`（v3 確定版、骨子、Codex 事実確認、予備評価の実施計画と実施記録、本番レジストリ＋検証 JSON、Δ_main 決定記録、前回レビュー原文。MANIFEST.md にハッシュ記録）
- 依頼文：`[MASKED]`、出力の生データ：`[MASKED]`
- 本書の後段に AG 出力の全文を無編集で収録する。前段は統括側の要約であり、判定と指摘の正本は全文側である
- **著者への実行承認の提示は本書では行わない**（統括側の後段手続き）

## 判定

**Major revision still required**（3択のうち最も重い判定）

AG の挙げた最強の理由（要約）：v3 は v2 の統計・無作為化の欠陥のいくつかを解消したが、確定版と本番レジストリは現状では実行可能でない。(1) E5 で「δ に対して無視できる遅延」を条件に Δ_main=30秒を選んだ一方、H1 は「B3 が B2b に δ=1分以上勝つこと」と定義されており、正常運用では数学的に支持不能な**逆向きのトートロジー**になっている。(2) 本番レジストリに作業ディレクトリ分離を壊すハードコード欠陥（NC-2）と、グリッド原点の定義と b2_poller.py の実装の直接矛盾（NC-3）がある。(3) 予備評価で 64 スロット目から usage_limited が 9/9 連続したのに、180スロットの本計測にはクォータ対策・分類規則がなく、A6〜A10 等の実行前確認も未実施のまま確定版とされた。

## 前回指摘13件への対応判定（AG の判定）

| ID | 判定 | 備考 |
|---|---|---|
| C-1 主比較のトートロジー／生態学的妥当性 | **Partially resolved** | 同一基盤化・参照条件への降格・コスト指標は評価。ただし E5 と δ の組み合わせが逆向きのトートロジーを生んだ（NC-1）。同時実行の見送りは「限界として許容可」 |
| C-2 層別主判定の崩壊 | **Resolved** | 主 estimand の一本化を評価。残るのはタスクセット定義 §1.2 の同期のみ（m-1／A10） |
| C-3 ±2分ゲートの論理反転 | **Partially resolved** | ゲート廃止と −δ 境界規則は評価。ただし δ=1分の根拠が旧来スケールに較正されており NC-1 と衝突。§7.3 の精度再計算が未実施 |
| C-4 基盤交絡と T2 同定未検証 | **Partially resolved** | 同一基盤化・T3 統一・非先取りの明記は評価。A6・A7 は未実施、実運用ポーリング経路（R-1）が未確定、Env.status_of の acl.db 依存が未開示（NM-4） |
| C-5 中断の不発と位相交絡 | **Resolved**（主レジストリについて） | 計画中断 0件と位相の層化抽出・無作為割当をレジストリ実物で検証済み。予備評価側の位相割当が未順列だった点は小さい注意 |
| M-1 研究者自由度の残存 | **Partially resolved** | 区間法・無効ラン規則等は固定。usage_limited の分類、§3.5 と §7.4 の矛盾、J-V7、R-1 等が未固定 |
| M-2 層別の根拠喪失と旧帯の痕跡 | **Partially resolved** | 範囲限定と一律 timeout は評価。T-05 の structure／layer 矛盾が本番レジストリに残存。外部タスクの見送りは「限界として許容可」 |
| M-3 達成率 ≥95% の検証不能 | **Resolved** | 副次・記述指標への降格と n=72 訂正の取り込みを評価 |
| M-4 順序・順位・グリッド・作業ディレクトリ | **Partially resolved**（4点中2点解決、2点は実装で破損） | wave 無作為化と順列均衡はレジストリで検証済み。作業ディレクトリ分離（NC-2）とグリッド原点（NC-3）が実行ブロッカー |
| M-5 競合リスクの偏り | **Partially resolved** | 感度境界の追加は評価。§3.5 と §7.4 の計測欠測の扱いの矛盾と、State 3 の感度境界からの除外が未解決（NM-3） |
| m-1 文書の陳腐化 | **Unresolved** | v3 版タスクセット定義・実施計画が未作成、レジストリの taskset_ref が v2 を指したまま、起草時の印と古い未固定リストが残存 |
| m-2 mono-method bias | **Partially resolved**（限界として許容可） | 開示と独立点検の追加は評価。独立 checker 点検の実施が出版前の条件 |
| m-3 ID 表記の不一致 | **Partially resolved** | §11.2 で統一し V9 で検証済み。残るのはタスクセット定義 §6.4 の更新のみ |

## 新規指摘の一覧（AG の新規 findings）

### Critical（実行前に必須）
- **NC-1**：E5（Δ の遅延を δ に対して無視できる水準に抑える適格条件）と H1／δ=1分（B3 が B2b に1分以上勝つ）の論理的衝突＝逆向きのトートロジー。通常運用では H1 は支持不能で、支持には 60 スロット中6件（10%）以上の回収漏れが必要と AG は計算。あわせて E5 の中央値閾値 15秒は Δ=30秒の一様分布の理論中央値と一致し、30秒か5秒かは標本ノイズの 50/50 だった点、§7.3 精度再計算の未実施を指摘。修正案は2案（H1 を二部構成のアーキテクチャ検証へ組み替える推奨案／δ の再指定または負荷条件の変更）
- **NC-2**：本番レジストリの作業ディレクトリ分離の破損。slots の workdir はスロット別だが、全12タスクの instruction（SHA-256 で固定済み）・initial_state・completion_rule と harness.cwd_for_jobs が `fixtures-run/<task_id>` をハードコードしており、そのまま実行すると分離が成立しない。V7 がこれを検出できなかった点も含む
- **NC-3**：グリッド原点の矛盾。v3 §5.5／§11.3／A4 と レジストリ phase_rule は「t0＝スロット開始、照会は t0 + kΔ、投入は t0 + 位相」と定義するが、b2_poller.py の実装は「t0＝T1、照会は T1 + 位相 + kΔ（k=0,1,…）」。前者を文字どおり実装すると B2R で投入前待機が約7.5時間分生じる。実装側の意味論を正として文書側を揃える修正案
- **NC-4**：クォータ枯渇への無対策。予備評価72スロット中、64番目から usage_limited が 9/9 連続。本計測は 180 スロット（B2R 追加で +50%）なのに、ペーシング・中断再開・usage_limited の分類規則が事前登録されておらず、State 3 は再試行不可のため途中枯渇が後半 wave を毀損する。J-V3 で約束した壁時計・クォータ見積りの更新も未実施

### Major
- **NM-1**：実行前ゲートの未実施（A6〜A10、§7.3 精度再計算、J-V7、R-1、B3 常駐コスト等）が §8 の固定規則自体に反する状態で「確定版」とされた
- **NM-2**：B2R の主レジストリ収録は統計的汚染ではないが、運用負荷（API 呼び出し +50%、待ち約7.5時間）と「見出しへの密輸」リスク（副次比較で主結論を覆すことの禁止の徹底）への対処が必要
- **NM-3**：§3.5 と §7.4 の計測欠測の感度境界の扱いが直接矛盾。T2 欠測時の下限は観測済み時間でなく 0 が正しい点、State 3 の複合感度境界の追加も要求
- **NM-4**：B2b の照会先 Env.status_of が ACL のイベント駆動取り込み（turn/completed リスナー）で populated される acl.db を読む依存が未開示。あわせて予備評価での 6,225ms の照会停滞（上限 500ms の 12.5 倍）と、実施記録の「余裕がある」との記述が事実に反する点を指摘
- **NM-5**：予備評価実施記録の算術不一致。§6 のスロット表から再計算すると Δ=1秒の平均は 0.59秒（記録は 0.65秒）、Δ=5秒の平均は 2.47秒（記録は 2.32秒）。中央値・p90・最大と Δ=30／60秒の平均は一致。集計スクリプトの監査と A9 での自動生成の検証を要求。あわせて予備評価の位相割当が反復と単調対応だった点

### Minor
- **Nm-1**：T-05 の structure／layer 矛盾、taskset_ref の v2 参照、起草時の印と古い未固定リストの残存
- **Nm-2**：計画中断の分離自体は改善だが、実験B で turn_aborted 経路が実走されなくなる。A9 でのダミーログ検証と、実験C の C-F11 が B3 のみか比較か の明記を要求
- **Nm-3**：V5 の検証が (i mod 5) 型ちょうどの再現しか見ておらず弱い（今回のレジストリは実測上健全）。再生成時の強化を提案

## 実行可能性の切り分け（AG の Task 3 判定）

- 実行承認は**現時点では出せない**
- (a) 実行前に必須：NC-1 の解消と §7.3 精度再計算／NC-2 の修正とレジストリ再生成／NC-3 の意味論統一／NC-4 のクォータ対策と見積り更新／NM-3 の矛盾解消／NM-1・NM-4・NM-5 のゲート完了（A4〜A10 の実施、J-V7 の確定、6,225ms 停滞の診断、実施記録の平均値修正、文書群の同期、G5 確定後の正式GO）
- (b) 出版前に可（実行をブロックしない）：NM-4 の開示文の明確化、checker・層分類の独立点検、起草履歴の整理、実験C と T2→T4b の実施
- (c) 限界として許容可：同時実行数1、4分未満の隔離 fixture、単一著者・単一モデル・自作 fixture、B1 の不実施と実験A の歴史的扱い、T4c の除外、git タグなしの固定形式

## Sound とされた点（要約）

1. C-2・C-5・M-3 のクリーンな解消（主 estimand 一本化、計画中断の分離、達成率の降格）
2. 同一基盤化による C-4 の設計層での解消（B1 と cc-mcp B2 の主ランからの除外、completed_at の差異の定量化要求）
3. 新レジストリの無作為化の統計的性質を実物で検証（60/60/60、順列均衡、位相の層化抽出と順列化、ハッシュ再現性）
4. ±2分ゲートの廃止そのもの（NC-1 の整合が取れれば C-3 の中核修正として成立）
5. 監査可能性と逸脱報告の透明性（旧レジストリの保全、予備評価の逸脱3件の率直な記録、legacy_timeout_min の分離、T3＜T2 の非クランプ）

---

## AG 出力全文（無編集）

以下は `[MASKED]` の内容をそのまま収録したものである。

---
### (a) Verdict

**Major revision still required.**

**Single strongest reason:** Although v3 resolves several of v2’s worst statistical and randomization flaws, the finalized protocol and production registry are **not executable as written** because of three compounding blockers: (1) the revision replaces v2’s forward tautology (`0 < 450 s`) with a **self-defeating reverse tautology**—selecting $\Delta_{\text{main}} = 30\text{ s}$ via criterion E5 specifically so `B2b`’s retrieval delay is negligible relative to $\delta = 60\text{ s}$ (median $\le 15\text{ s}$, p90 $\le 30\text{ s}$), and then defining the primary hypothesis `H1` as `B3` beating `B2b` by **at least $\delta = 60\text{ s}$**, which is mathematically impossible under normal operation without $\ge 10\%$ catastrophic retrieval failures; (2) the generated production registry ([experiment-b-registry-v3-20261211.json]([MASKED])) has a **hardcoded-path defect** that breaks per-slot working-directory isolation (every slot specifies `workdir: fixtures-run/<slot_id>`, while all 12 SHA-256-pinned `tasks[].instruction` prompts, `initial_state`, `completion_rule.invocation`, and `harness.cwd_for_jobs` still hardcode `fixtures-run/<task_id>`), alongside a direct grid-origin contradiction between protocol §5.5/§11.3/A4 and `b2_poller.py`; and (3) the 72-slot preliminary run hit a **100% `usage_limited` quota wall starting at slot 64 (9/9 consecutive failures)**, yet the 180-slot main run has no quota-pacing, pause/resume, or `usage_limited` classification rule—and core pre-execution checks (`A6–A10`, §7.3 precision re-check, `J-V7`) remain unexecuted despite v3 being declared finalized.

---

### Task 1: Finding-by-Finding Sufficiency Assessment (v2 → v3)

References below cite [experiment-protocol-v3-draft.md]([MASKED]) (`v3`), [protocol-v3-skeleton-DRAFT-20261211.md]([MASKED]) (`Skeleton`), [preliminary-delta-evaluation-plan-20261211.md]([MASKED]) (`PrelimPlan`), [preliminary-delta-evaluation-results-20261211.md]([MASKED]) (`PrelimResults`), [decision-delta-main-20261211.md]([MASKED]) (`Decision`), and [experiment-b-registry-v3-20261211.json]([MASKED]) (`Registry`).

#### Critical Findings

- **C-1 (Primary comparison tautology/strawman & ecological validity) — Partially resolved (and replaced by a reverse tautology).**
  - *What works:* Same-substrate primary comparison (`v3` §5.1–§5.2), demotion of $\Delta = 15\text{ min}$ to reference arm `B2R` (§5.2), pre-registered short-interval selection (§5.3), operational cost metrics (§2.5), elevation of `T2→T4b` and Experiment C into separate pre-specified contributions (§1.3, §2.7, §6), and explicit single-job / zero-human scoping (§1.1–§1.2, §2.6).
  - *What fails:* Pairing `E5` (which forces $\Delta_{\text{main}} = 30\text{ s}$ to have delay $\le \delta/4$ median, $\le \delta/2$ p90) with `H1: B3 - B2b < -δ` ($\delta = 60\text{ s}$, `v3` §1.1, §5.6) makes `H1` mathematically impossible to support under normal polling (see **NC-1**). In addition, the empirical cost scope of the sensitivity curve (`J-V7`, `v3` §5.7) remains unfixed despite `Decision` fixing $\Delta_{\text{main}}$.
  - *Declined scope (concurrent workloads 4–8 jobs, `Skeleton` §1 C-1, `v3` §1.2):* **Acceptable as a stated limitation** for a tightly scoped DSR/systems paper *only if* claims remain strictly bounded to sequential single-job execution—though authors should recognize that at concurrency = 1, 30 s polling overhead is near zero (`0.012 s` CPU/job, `3.6` polls/job in `PrelimResults` §3), which means Experiment C (durability/fault recovery) and `T2→T4b` must carry the practical engineering motivation rather than single-job latency alone.

- **C-2 (Stratum-primary inference contradicts pooled rule and collapses at $n = 3$) — Resolved.**
  - `v3` §1.1, §5.5, §7.1, §7.4 and `Skeleton` §1 C-2 cleanly revoke stratum-primary inference, establish a single primary estimand (equal-weighted mean of 12 within-task differences `B3 - B2b`), demote work-structure strata to descriptive/exploratory only, and bound generalization to the fixed 12-task set. (Only companion-document sync of `task-set-definition` §1.2 remains under `m-1`/`A10`.)

- **C-3 (Logically inverted $\pm 2$-minute precision gate) — Partially resolved.**
  - *What works:* `v3` §5.6 and §7.3 (`Skeleton` §1 C-3) abolish the inverted $\pm 2$-minute gate (demoting it to a design-stage precision target), adopt a 3-way decision rule against $-\delta$, and separate positive differences (`B3` slower) from non-benefit.
  - *What fails:* (i) $\delta = 1\text{ min}$ was justified against the 15-min legacy cron and 5-min SLO (§5.6), not against $\Delta_{\text{main}} = 30\text{ s}$, creating the **NC-1** collision with E5; (ii) `v3` §7.3 explicitly requires redoing the precision calculation using preliminary evaluation variance *before* freezing v3, which was skipped before declaring v3 finalized (`v3` line 717).

- **C-4 (Execution substrate confounding & unverified cross-arm T2 identifiability while frozen) — Partially resolved.**
  - *What works:* `B2B`, `B2R`, and `B3` now share ACL (`v3` §5.1–§5.2); `B1` and `cc-mcp` `B2` are excluded from the main run (§5.4); `T3` is unified on common-harness matching events with mandatory quantification if `jobs.completed_at` is used as a proxy (§2.4, §12 `A6`); non-preemption is specified (§5.2, `A7`); and `G1` Stage 2 is honestly held open pending `A6` (§9.2).
  - *What fails:* `A6` (end-to-end cross-arm `T1/T2/T3` extraction, ID linkage, `completed_at` commit-offset quantification) and `A7` (non-preemption audit) remain unexecuted (`Decision` §5, `v3` line 717); the production ACL polling path (`R-1`, `PrelimPlan` §7) is still unfinalized (preliminary run used in-process `Env.status_of`); and `v3` §5.2 does not disclose that `Env.status_of` reads `acl.db`, which is itself populated by ACL’s `turn/completed` push listener (see **NM-4**).

- **C-5 (Dead 5-min mid-execution interrupts + 100% rep/phase/interrupt confounding) — Resolved (in the main registry).**
  - Planned interrupts are removed from the 180-slot main registry (`v3` §5.5, §6.4, §11.1; verified `0` planned interrupts in `Registry`) and merged with Experiment C `C-F11` using progress-checked triggering. Phase offsets for both `B2B` and `B2R` are stratified across 5 equal intervals within $[0, \Delta)$ and randomly permuted across `R1..R5` (`v3` §11.3 Rule 3; independently verified across all 12 tasks × 5 reps in `Registry`). *(Minor caveat: the preliminary run itself repeated unpermuted rep-to-stratum assignment `R1=[0,Δ/3), R2=[Δ/3,2Δ/3), R3=[2Δ/3,Δ)`.)*

#### Major Findings

- **M-1 (Open researcher degrees of freedom despite "frozen" status) — Partially resolved.**
  - *Resolved:* Primary CI estimator fixed as paired Student-$t$ ($df = 11$) (`v3` §7.1); invalid-run and 1-retry rules added (§3.5); deterministic 6-state + interrupt-flag precedence specified (§3.1); `B1` dropped (§5.4); SHA-256 pinning enforced (§8, §11).
  - *Still open despite "確定版" status:* `usage_limited` classification and quota-handling policy (`v3` §2.3, `PrelimResults` Deviation 3); internal contradiction on `計測欠測` in sensitivity bounds (`v3` §3.5 vs §7.4); `B2b` production polling path (`R-1`), retry/duplicate rules (`v3` line 711), `B3` resident CPU/IPC measurement method (`v3` line 712), and `J-V7` sensitivity-curve $\Delta$ set (§5.7); unexecuted `A9` dummy-data verification and §7.3 precision re-calculation.

- **M-2 (Structure strata lack causal rationale; legacy timeouts & `T-05` contradiction) — Partially resolved.**
  - *Resolved:* `< 4 min` isolated-fixture scope limitation is clearly stated without post-hoc exclusion of `> 4 min` runs (`v3` §5.5); strata are descriptive only (§5.5, §7.4); uniform `timeout_min = 20` and `observation_limit_min = 60` replace legacy `10/25/50` in `slots[]` (§3.5, §11.1, §11.4), with `legacy_timeout_min` isolated in `tasks[]` and no fallback.
  - *Unresolved residue:* `T-05` in the finalized `Registry` still carries `"structure": "単一"` alongside `"layer": "II（複合部品型）"` (and v3 TaskDef has not been updated, `v3` line 713).
  - *Declined scope (5–25 min real external tasks moved to external-validation frame, `Skeleton` §1 M-2, `v3` §5.5):* **Acceptable as a stated limitation**, because the protocol honestly renounces generalization to the 6.83–15.55 min historical regime.

- **M-3 (Achievement rate $\ge 95\%$ at 5 min underpowered & pseudoreplicated) — Resolved.**
  - `v3` §2.5 and §7.5 (`Skeleton` §1 M-3) demote achievement rate to a secondary descriptive metric, revoke the $\ge 95\%$ pass/fail bar (retaining 95% strictly as a non-inferential operational target), incorporate Codex’s $n = 72$ correction ([ag-review-factcheck-codex-20261211.md]([MASKED])), require eligible vs all-submitted denominators, mandate task-cluster resampling CIs, and pre-specify reporting when cluster CIs degenerate at 100%. *(Note: even with $n = 60$ eligible slots in v3 after removing planned interrupts, 60/60 yields an exact i.i.d. two-sided 95% Clopper–Pearson lower bound of $94.04\% < 95\%$, and task clustering lowers effective $n$ further, so the demotion remains mathematically required.)*

- **M-4 (Unrandomized task order, condition imbalance, ambiguous B2 grid origin, shared working directory) — Partially resolved (2 of 4 resolved; 2 of 4 broken in implementation/registry).**
  - *Resolved:* Wave-based randomized task order (`v3` §5.5, §11.3 Rule 2) and exact balanced 6-permutation blocks (`10×6`, `20/20/20` first-place, `2–3`/`3–2` per-task `B2B/B3` balance) are both verified exact in `Registry`.
  - *Broken (execution-blocking):* (i) Per-slot working-directory isolation is contradicted inside `Registry` itself (**NC-2**); (ii) `v3` §5.5/§11.3/A4 grid-origin semantics directly contradict `b2_poller.py` (**NC-3**).

- **M-5 (Competing risks / execution failure / truncation bias & negative `T3 - T2`) — Partially resolved.**
  - *Resolved:* Single-host clock discipline and mandatory defect flagging without clamping to 0 for `T3 < T2` (`v3` §3.4, §12 `A8`); composite all-submitted within-$\tau$ recovery rate (§7.4); Manski–Lee worst/best-case sensitivity bounds added (§7.4).
  - *Unresolved:* Direct internal contradiction between `v3` §3.5 line 296 and §7.4 line 500 on `計測欠測` inclusion/lower bound, plus exclusion of State 3 execution failures (including `usage_limited`) from the latency sensitivity bound itself (**NM-3**).

#### Minor Findings

- **m-1 (Document drift between protocol and companion specs) — Unresolved.** Neither v3 TaskDef nor v3 Execution Plan exists in the packet; `Registry` `taskset_ref` still points to `task-set-definition-20261211.md (v2)`; and `v3` retains drafting-history `(著者一括確認待ち：J-Vn)` markers, a `-draft` filename, and stale "unfixed" bullets at lines 709–713 (line 710 still lists the already-executed preliminary evaluation plan as unfixed).
- **m-2 (Single-author role concentration & self-authored synthetic fixtures) — Partially resolved (acceptable limitation).** Disclosed in `v3` §1.5 & §5.5 with an independent checker/classification audit added and external benchmarks deferred to a future external-validation frame. **Acceptable as a stated limitation** provided the independent checker audit is actually performed before publication and claims stay narrowly scoped.
- **m-3 (`slot_id`/`idempotency_key` hyphenation mismatch) — Partially resolved.** Standardized in `v3` §11.2 and verified across all 180 slots in `Registry` (V9 passed); pending only v3 TaskDef §6.4 update.

---

### (b) Findings Ranked by Severity (New Problems & Remaining Blockers)

#### Critical Findings (Design- or Execution-Blocking — Must Be Fixed Before Execution)

##### NC-1. Self-Defeating Logical Collision Between $\Delta_{\text{main}} = 30\text{ s}$ (Criterion E5) and `H1` / $\delta = 1\text{ min}$ (Tasks 2(i)–(ii))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §1.1, §5.3, §5.6, §7.3; [preliminary-delta-evaluation-plan-20261211.md]([MASKED]) §1, §4.1–§4.3; [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §3–§4; [decision-delta-main-20261211.md]([MASKED]) §1.
- **Problem:**
  1. **Reverse tautology:** `v3` §1.1 and §5.6 define `H1` as `B3` shortening retrieval delay relative to `B2b` ($\Delta_{\text{main}} = 30\text{ s}$) by at least $\delta = 1\text{ min} = 60\text{ s}$ (requiring the 95% CI upper bound of `B3 - B2b` to be $< -1.0\text{ min}$). Yet `PrelimPlan` §4.1 defined eligibility criterion **E5** directly from $\delta$ so that $\Delta_{\text{main}}$’s polling delay is **negligible relative to $\delta$** (median $\le \delta/4 = 15\text{ s}$, p90 $\le \delta/2 = 30\text{ s}$). Under fault-free polling at $\Delta_{\text{main}} = 30\text{ s}$ (`0.50 min`) with `B3` $\ge 0$, `B2b`’s retrieval delay is mathematically bounded in $[0, 0.50]\text{ min}$ with expectation $0.25\text{ min}$ (and `PrelimResults` §3 already measured mean $= 13.58\text{ s} = 0.226\text{ min}$, max $= 28.42\text{ s} = 0.474\text{ min}$, 0/18 misses, 0.0% poll errors). Scaling the observed task-level SD ($4.88\text{ s}$) to 12 tasks yields a projected 95% paired-$t$ CI of approximately **`[-0.28, -0.18] min`** (under i.i.d. $\text{Uniform}(0, 30\text{ s})$: `[-0.29, -0.21] min`), whose lower bound is far above $-1.0\text{ min}$.
  2. **Even catastrophic B2b failures barely move the needle:** Because a single missed retrieval ($\tau = 30\text{ min}$) on 1 of 5 reps adds $5.95\text{ min}$ to that task’s mean while exploding across-task SD, exact calculation shows `B2b` would need **at least 6 missed retrievals out of 60 slots (10.0% total retrieval loss across 6 distinct tasks)** before the 95% $t$-CI upper bound even crosses $-1.0\text{ min}$ (`[-5.20, -1.25] min`; at 1–5 misses the CI spans $-1.0\text{ min}$ and returns "inconclusive").
  3. **Why $\delta = 1\text{ min}$ does not fit $\Delta_{\text{main}} = 30\text{ s}$:** The three justifications for $\delta = 1\text{ min}$ in `v3` §5.6 (15-min legacy safety net, 5-min achievement threshold, 10.45-min Experiment A median) were calibrated to the *legacy cron scale*, not to a 30-second programmatic poller. You cannot select a comparator on the premise *"its delay is negligible relative to $\delta$"* and then frame your primary confirmatory test as *"our system beats this comparator by at least $\delta$."*
  4. **Skipped §7.3 precision check hid this:** `v3` §7.3 (line 490) and §8 (line 530) explicitly forbade freezing v3 until the precision calculation was redone using preliminary evaluation results. Doing so would have immediately exposed that the projected CI (`[-0.28, -0.18] min`) predetermines the "practical benefit $\ge \delta$ excluded" branch.
  5. **Critique of E1–E6, "largest eligible $\Delta$", fallback, and selection bias (Task 2(i)):**
     - *E1–E4 were non-binding* for all four candidates (`1 s / 5 s / 30 s / 60 s` passed E1–E4 with huge margin except `1 s` approaching the 300 polls/job cap at 271 polls on `T-10`). Only geometric **E5** filtered candidates—and for $\Delta = 30\text{ s}$, the theoretical median of $\text{Uniform}(0, 30\text{ s})$ is **exactly $15.0\text{ s}$**, sitting dead-on the E5 threshold! Monte Carlo simulation ($n = 18$) confirms `P(sample median ≤ 15.0 s) = 0.500` (`P(p90 ≤ 30.0 s) = 1.000`): whether $\Delta_{\text{main}}$ became `30 s` or dropped 6× to `5 s` was a **50/50 coin flip** of sampling noise.
     - *Fallback relaxation (`PrelimPlan` §4.3):* Relaxing only p90 ($30 \to 60\text{ s}$) while keeping median $\le 15\text{ s}$ is harmless (and was not triggered), though it only fires when the eligible set is *empty*—it does not protect against the 50/50 median coin flip dropping `30 s` to `5 s`.
     - *Post-selection bias:* Because the main run uses fresh, independent slots, selecting $\Delta_{\text{main}} = 30\text{ s}$ on preliminary data introduces **no in-sample statistical estimation bias** into $\hat{E}[B3 - B2b(30\text{ s})]$. The bias is *structural/framing-level*: selecting $\Delta_{\text{main}}$ conditional on E5 (`delay ≪ δ`) pre-decides the `H1` test against $-\delta$.
- **Concrete fix:** Resolve the contradiction *before* execution using one of two coherent designs, and complete the §7.3 precision check:
  - **Recommended (honest DSR reframing):** Keep $\Delta_{\text{main}} = 30\text{ s}$ and $\delta = 1\text{ min}$, **but stop framing `H1` as "B3 beats 30 s polling by $\ge 1\text{ min}$."** Explicitly formulate Experiment B’s primary test as a **two-part architectural verification**: (i) *practical latency parity / non-ideal tail guard* against $-\delta = -1\text{ min}$ (testing whether same-substrate 30 s polling already eliminates $\ge 1\text{ min}$ latency loss, or whether non-ideal polling stalls/misses still push the gap past $\delta$), paired with (ii) *latency–overhead Pareto characterization* across `{1 s, 5 s, 30 s, 60 s, 900 s}` vs `B3` (fixing `J-V7` before execution) and shifting the primary superiority claim of `ACL` over polling to durability/ACK/fault-recovery (Experiment C) and elimination of legacy 15-min delay (`B2R`).
  - **Alternative (if `H1` superiority over short polling must remain the primary claim):** Re-specify a sub-$\Delta$ practical margin (e.g., $\delta = 10\text{ s}$) only if honestly justified for chained/interactive agent workflows—or shift the primary workload to a regime where polling genuinely degrades (multi-job concurrency / IPC contention).

##### NC-2. Broken Per-Slot Working-Directory Isolation Inside the Finalized Production Registry (M-4 / A5 / Task 2(v))
- **References:** [experiment-b-registry-v3-20261211.json]([MASKED]) `harness.cwd_for_jobs`, `tasks[0..11].instruction`, `tasks[0..11].initial_state`, `tasks[0..11].completion_rule.invocation`, `slots[].workdir`; [experiment-protocol-v3-draft.md]([MASKED]) §5.5, §11.3 Rule 5, §11.5 (V7), §12 (A5); [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §2 (line 17).
- **Problem:** Direct inspection of the finalized production `Registry` reveals a severe internal contradiction that `V7` failed to detect:
  - Every slot in `slots[]` specifies `"workdir": "fixtures-run/<slot_id>"` (180 unique paths, so `V7` reported `true`).
  - **Yet inside the exact same JSON file:**
    - `harness.cwd_for_jobs` still reads: `"スロットごとの作業ディレクトリ（fixtures-run/<task_id> を 初期化して使用し、ジョブの cwd として指定する）"`.
    - **All 12 `tasks[].instruction` strings** (SHA-256-pinned in every slot via `instruction_sha256`!) explicitly command the agent: *"作業ディレクトリは `[MASKED]` です。すべての作業はこのディレクトリの中で行い、外のファイルは変更しないでください。"*
    - **All 12 `tasks[].initial_state`** still copy to `fixtures-run/T-XX`, and **all 12 `tasks[].completion_rule.invocation`** still invoke `check.py fixtures-run/T-XX fixtures/T-XX`.
  - `PrelimResults` §2 confirms this is not cosmetic: during the preliminary run, the driver had to abandon per-slot directories and reuse `fixtures-run/<task_id>` specifically because the fixture instructions hardcode that path.
  - Executing the current `Registry` will either misdirect every agent away from `slots[].workdir` (causing mass checker failures or edits to a non-existent/shared path) or force the harness to violate `v3` §5.5 / `A5` by reverting to shared `fixtures-run/<task_id>` directories.
- **Concrete fix:** Update all 12 task instructions to refer to the current working directory (e.g., *"現在の作業ディレクトリ（`cwd`）の中で作業し、外のファイルは変更しないでください"*) instead of hardcoded `[MASKED]`, update `harness.cwd_for_jobs`, `tasks[].initial_state`, `tasks[].completion_rule.invocation`, and TaskDef v3 to use `<slot_id>`, recompute `instruction_sha256`, extend `V7` to reject any hardcoded `fixtures-run/T-` path in instructions/harness/checker specs, and regenerate the production registry before execution.

##### NC-3. Direct Grid-Origin & First-Poll Contradiction Between Protocol v3 / Registry / A4 and `b2_poller.py` (M-4 / A4 / Task 2(v))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §5.5 (line 402), §11.3 Rule 4 (line 618), §12 (A4, line 658); [experiment-b-registry-v3-20261211.json]([MASKED]) `phase_rule`; [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §2 (line 19), §5 Deviation 2 (line 78), §6.
- **Problem:**
  - `v3` §5.5, §11.3 Rule 4, §12 `A4`, and `Registry` `phase_rule` define: $t_0 =$ slot start time, **polls at $t_0 + k\Delta$ ($k = 1, 2, \dots$)**, and **job submission $T_1 = t_0 + \phi$**.
  - `b2_poller.py` as actually executed in `PrelimResults` §5 Deviation 2 (and verified against the §6 slot table, e.g., `PD-D60-T-04-R2`: $T_1 \to T_2 = 27.2\text{ s}$, $\phi = 35.205\text{ s}$, delay $= 8.04\text{ s}$, 1 poll) implements: **$t_0 = T_1$**, and **polls at $t_0 + \phi + k\Delta$ ($k = 0, 1, 2, \dots$)**.
  - These two semantics are incompatible:
    1. Running `b2_poller.py` as-is will **fail acceptance check `A4`** (which checks alignment against $t_0 + k\Delta$).
    2. Conversely, implementing `v3` §5.5 literally forces every `B2R` ($\Delta = 15\text{ min}$) slot to sleep idle for $\phi$ (mean $7.5\text{ min}$, up to $14.9\text{ min}$) *before submitting the job*, adding **~7.5 hours of pure dead sleep** on top of execution and post-completion polling wait (~15+ hours for `B2R` alone).
    3. For a fixed $\phi$, the two formulas reverse the phase offset ($\phi$ vs $\Delta - \phi$) and differ in whether an immediate $k = 0$ poll fires at $t_0 + \phi$ (adding 1 poll for small $\phi$).
- **Concrete fix:** Adopt `b2_poller.py`’s operationally superior semantics ($t_0 = T_1$, polls at $T_1 + \phi + k\Delta$ for $k = 0, 1, 2, \dots$, zero pre-submission sleep) cleanly into `v3` §5.5, §11.3 Rule 4, §12 `A4`, and the regenerated `Registry` `phase_rule` (e.g., `grid_origin_rule: "submission_time_plus_phase"`), and verify exact alignment in `A4`.

##### NC-4. Unmitigated API Quota Exhaustion (`usage_limited` 9/9 Wall After 63 Slots) Threatens the 180-Slot Main Run (Tasks 2(iii), 2(vi))
- **References:** [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §3, §5 Deviation 3, §6 (`PD-D60-T-11-R1` through `PD-D60-T-10-R3`); [experiment-protocol-v3-draft.md]([MASKED]) §2.3 (line 188), §3.5 (lines 292–293), `J-V3` (line 701); [experiment-b-registry-v3-20261211.json]([MASKED]) `out_of_scope`.
- **Problem:**
  1. During the 72-slot preliminary evaluation (~2.2 hours), **starting at slot #64 (`PD-D60-T-11-R1`), 100% of the final 9 consecutive slots terminated with `usage_limited`** ($T_1 \to T_2$ collapsed from ~50–250 s to `4.4–16.2 s`).
  2. The main run is **2.5× larger (180 slots)**—expanded by +50% because `B2R` (60 slots) was placed in the main registry without updating the wall-clock/quota estimate as `v3` `J-V3` (line 701) explicitly promised!
  3. Worse, `v3` has **no pre-registered rule** for `usage_limited`: §2.3 still calls `usage_limited` unverified (`未実証`); `PrelimResults` Deviation 3 treated `usage_limited` as State 3 (execution failure) yet paradoxically counted all 9 failed slots as "valid" in E5/E6 (excluding them would have dropped $\Delta = 60\text{ s}$ to $9 < 15$ valid slots, failing E6); and under `v3` §3.5, State 3 execution failures **cannot be retried**. If `usage_limited` triggers midway through Wave 2, continuing to fire slots into an exhausted quota will destroy Waves 3–5 as non-retriable State 3 failures, collapsing eligible sample size and blowing up sensitivity bounds.
- **Concrete fix:** Before execution: (i) establish an explicit, mechanical **quota-pacing and pause/resume protocol** (e.g., inter-wave cool-down / quota check, automatic run pause immediately upon any `usage_limited` event *before* dispatching the next slot, and resumption only after quota recovery); (ii) pre-specify unambiguously whether a `usage_limited` slot is classified as infrastructure invalidation (retriable once after quota reset, since it is an external account-level cap unrelated to `B2b` vs `B3` mechanism) or State 3 (non-retriable); and (iii) update the wall-clock and quota budget for the 180-slot design (`J-V3`)—reconsidering whether `B2R` needs 60 full slots (or can run with fewer reps / paced across quota windows).

---

#### Major Findings (Serious Unfinished Pre-Execution Gates, Internal Contradictions, and Design Gaps)

##### NM-1. Core Pre-Execution Verifications (`A6–A10`, §7.3 Precision Check, `J-V7`, `R-1`, `B3` Cost) Remain Unexecuted Despite "Finalized" Status (M-1, C-4, m-1 / Tasks 2(v)–(vi))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) lines 3–4, 74, §5.7 (line 427), §7.3 (line 490), §8 (line 530), §12 (`A4–A10`), lines 709–717; [decision-delta-main-20261211.md]([MASKED]) §5; [preliminary-delta-evaluation-plan-20261211.md]([MASKED]) §7.
- **Problem:** `v3` was declared **確定版 (finalized)** (Revision R4) and the production registry generated (R3) while violating `v3` §8’s own freeze rule (*"§12 の受け入れ確認を通し、§7.3 の精度確認を終えるまで固定しない"*):
  - `A6` (side-by-side `B2b`/`B3` `T1/T2/T3` extraction, ID linkage, `completed_at` commit-offset quantification), `A7` (non-preemption audit), `A8` (clock & negative-interval check), and `A9` (analysis script verification on dummy data) have **not been run**.
  - `J-V7` (which $\Delta$ values will have empirical cost runs for the main sensitivity curve) was supposed to be fixed *simultaneously* with $\Delta_{\text{main}}$ (`v3` §5.7 line 427), yet remains unfixed (`PrelimResults` §7; omitted from `Decision`).
  - `B2b`’s production ACL polling path (`R-1`), retry/duplicate policy (`v3` line 711), `B3`’s resident CPU/IPC measurement protocol (`v3` line 712), and `setsid`/daemon supervision (preventing `PrelimResults` Deviation 1’s mid-run process-tree kill) remain unspecified.
  - Companion documents (v3 TaskDef and v3 Execution Plan) have not been updated (`A10` unpassed).
- **Concrete fix:** Treat `v3` as *draft-pending-acceptance* until `A4–A10`, §7.3 precision re-calculation, `J-V7` selection, `R-1`/`B3` cost definitions, and companion-document synchronization are completed and recorded with matching SHA-256 hashes.

##### NM-2. Incorporating `B2R` ($\Delta = 15\text{ min}$, 60 Slots) Into the Main Registry: Operational Drag and Headline-Smuggling Risk (Task 2(iii))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §5.2, §5.8, §11.1, `J-V3` (line 701); [experiment-b-registry-v3-20261211.json]([MASKED]).
- **Problem:**
  - *Statistical contamination:* Mechanically, `B2R` does **not** bias `B2B` vs `B3` order balance (the 6-permutation blocks are exactly balanced across all 60 blocks and 12 tasks). There is a minor within-block spacing asymmetry (`B2B` and `B3` are separated by ~9–17 min in the 20 blocks where `B2R` sits in position 2, vs back-to-back in the other 40 blocks).
  - *Operational contamination:* Adding 60 `B2R` slots increases LLM API calls by **+50%** (exacerbating **NC-4**) and adds **~7.5 hours** of post-completion polling wait (or **~15 hours** under the literal `v3` §5.5 pre-submission sleep), stretching calendar drift across waves—without the post-preliminary wall-clock review promised in `J-V3`.
  - *What may legitimately be concluded:* `B2R` legitimately anchors the $\Delta = 900\text{ s}$ point on the same-substrate (`ACL`) polling frontier and checks whether long wait windows trigger unexpected misses/timeouts. It **may not** be used to claim legacy `cc-job-harvest` equivalence (different substrate/wakeup) nor smuggled into the paper’s headline causal claim when `B3 vs B2B (30 s)` yields `-15 s` (`v3` §5.8’s prohibition on secondary comparisons overturning the primary conclusion must be strictly enforced in the eventual manuscript).
- **Concrete fix:** Fix **NC-3** (eliminating pre-submission idle sleep), produce the promised post-preliminary wall-clock/quota budget (`J-V3`), and either pace waves across quota windows or reduce `B2R`’s cost footprint if quota limits make 180 slots fragile.

##### NM-3. Internal Contradiction in Competing-Risk Sensitivity Bounds (`v3` §3.5 vs §7.4) and Omission of State 3 Failures (M-5 / Task 2(vi))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §3.5 (line 296), §7.4 (line 500).
- **Problem:**
  1. `v3` §3.5 line 296 states that `計測欠測` (completed jobs with unknown `T2`) are **excluded** from the `[lower, τ]` sensitivity bounds (*"途中打切り（…下限・上限の感度表示）の対象にも…含めない"*), whereas `v3` §7.4 line 500 **includes** `計測欠測` in the `[observed_time, τ]` sensitivity bounds (*"途中打切り・計測欠測のジョブについて、主指標の区間値を取り得る範囲（下限＝観測済み時間、上限＝τ）で両極端に置いた場合"*). Moreover, when `T2` is missing, `observed_time` is undefined—the theoretical lower bound for `T3 - T2` is `0`, not `observed_time`.
  2. While §7.4 commendably adds an all-submitted within-$\tau$ recovery rate, its formal Manski–Lee latency bound omits State 3 execution failures and accidental interrupts, so differential failure rates between arms are not reflected in the latency sensitivity interval.
- **Concrete fix:** Reconcile §3.5 and §7.4 explicitly: include `計測欠測` in the worst/best-case sensitivity bound with `[0, τ]`, keep mid-observation truncations at `[observed_time, τ]`, and add a secondary composite sensitivity bound imputing `[0, τ]` for differential State 3 / accidental-abort slots if execution failure rates differ across arms.

##### NM-4. Undisclosed Architectural Dependency in `B2b` (`Env.status_of` Reads Event-Driven `acl.db`) and Unexplained 6.2-Second Poll Stall (C-4 / Task 2(vi))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §2.2 (line 157), §5.2 (lines 361–365), §12 (`A7`); [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §2 (line 16), §3 (lines 39–40, 48).
- **Problem:**
  1. In `PrelimResults` §2, `b2_poller.py` polled `Env.status_of`, which queries `acl.db`—a table populated by ACL’s own `turn/completed` event listener (`v3` §2.2 line 157). While the poller *client* does not subscribe to push notifications (satisfying client-side non-preemption), `B2b` still relies on ACL’s event-driven ingestion pipeline underneath: any dropped `turn/completed` event or daemon crash fails `B2b` and `B3` identically, masking ingestion-layer reliability differences between pure polling (e.g., polling rollout/process state) and event-driven control. `v3` §5.2 currently overstates separation by implying `B2b` does not depend on `turn/completed`.
  2. During `PrelimResults` ($\Delta = 5\text{ s}$), a single local `Env.status_of` poll stalled for **`6,225 ms`** (vs p90 = `2 ms`)—a 3,000× tail spike (likely SQLite write-lock contention). `PrelimResults` §3 (line 48) dismissed it with a factually false claim (*"上限 500ms に対しては平均・最大の解釈いずれでも余裕がある"*—`6,225 ms` is **12.5× over 500 ms**!).
- **Concrete fix:** Clarify in `v3` §5.2 and Limitations that `B2b` tests *client-side polling of ACL’s status API* (not push-free agent polling), verify the exact production-representative polling endpoint (`R-1`) in `A6`/`A7`, and diagnose the `6,225 ms` poll stall (e.g., SQLite `busy_timeout`/WAL contention) before the 180-slot run.

##### NM-5. Arithmetic Discrepancies in Preliminary Evaluation Record & Unpermuted Preliminary Phase Assignment (Tasks 2(i), 2(vi))
- **References:** [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §2 (line 18), §3 (lines 33, 48), §6; [experiment-protocol-v3-draft.md]([MASKED]) §3.4 (line 277).
- **Problem:**
  1. Recomputing the means directly from `PrelimResults` §6’s 18-slot tables reveals two mismatches against §3’s summary table (whereas medians, p90s, maxima, and $\Delta = 30\text{ s} / 60\text{ s}$ means match exactly):
     - $\Delta = 1\text{ s}$ mean: §3 reports `0.65 s`, but the 18 values in §6 sum to `10.55` $\implies$ exact mean **`0.59 s`** (`0.5861 s`).
     - $\Delta = 5\text{ s}$ mean: §3 reports `2.32 s`, but the 18 values in §6 sum to `44.53` $\implies$ exact mean **`2.47 s`** (`2.4739 s`).
     Together with the false `6,225 ms` margin note on line 48, this suggests either manual transcription (violating `v3` §3.4) or a bug in `aggregate_prelim.py` / table generation.
  2. In `PrelimResults` §2 (line 18) and §6, preliminary phase offsets were assigned monotonically (`R1` always in `[0, Δ/3)`, `R2` in `[Δ/3, 2Δ/3)`, `R3` in `[2Δ/3, Δ)`), failing to permute stratum order across reps, and candidates ran sequentially (`1 → 5 → 30 → 60`), concentrating all `usage_limited` failures into `Δ = 60 s`. *(Neither changes E5’s rejection of `60 s`—completed-only $n = 9$ median is `23.75 s > 15 s`—but the reporting script discrepancy must be investigated before trusting main-run aggregation scripts in `A9`.)*
- **Concrete fix:** Audit `aggregate_prelim.py` against `slots.jsonl` / `summary.json`, correct the two means and line 48 in `PrelimResults`, and verify end-to-end automated table generation in `A9` so manual transcription cannot occur in the main run.

---

#### Minor Findings

##### Nm-1. Residual `T-05` Classification Contradiction and Stale Drafting Markers (`M-2`, `m-1`, `m-3`)
- **References:** [experiment-b-registry-v3-20261211.json]([MASKED]) `tasks[4]` (`T-05`), `taskset_ref`; [experiment-protocol-v3-draft.md]([MASKED]) lines 34–59, 603, 709–713.
- **Problem:** `T-05` still has `"structure": "単一"` and `"layer": "II（複合部品型）"` in `Registry`; `Registry` `taskset_ref` still points to v2 TaskDef; and `v3` retains stale `(著者一括確認待ち：J-Vn)` tags and an outdated "unfixed" list (line 710 lists the already-run preliminary evaluation plan as unfixed).
- **Concrete fix:** Fix `T-05`’s `structure` field when regenerating `Registry` (per **NC-2**), publish synchronized v3 TaskDef and Execution Plan (`A10`), and clean up stale drafting annotations in `v3`.

##### Nm-2. Removal of Planned Interrupts Leaves `turn_aborted` Untested in Experiment B Unless Experiment C Covers Comparative Behavior (Task 2(iv))
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §3.1, §6.4, §12 (`A9`).
- **Problem:** Moving planned interrupts out of Experiment B is a net improvement (nothing needed for `H1` is lost, and full 5/5 reps and phase balance are restored). However, Experiment B will no longer exercise the `turn_aborted` pipeline in live execution, and if Experiment C (`C-F11`, still unapproved) tests only `B3`, comparative interrupt handling (`B2b` vs `B3`) will not be evaluated.
- **Concrete fix:** Ensure `A9` tests `turn_aborted` handling on synthetic dummy logs before Experiment B, and state clearly in Experiment C whether `C-F11` is `B3`-only fault tolerance or comparative.

##### Nm-3. Weak Non-Confounding Assertion in `V5` (`v3` §11.5)
- **References:** [experiment-protocol-v3-draft.md]([MASKED]) §11.5 (`V5`).
- **Problem:** `V5` checks only that phases do not match the exact `(i mod 5)` rule, which would miss other deterministic rep-phase patterns (e.g., reversed order). *(In the current `seed = 20261213` registry, empirical mixing across `R1..R5` is genuinely healthy, so this did not fail here.)*
- **Concrete fix:** Strengthen `V5` to verify that each repetition wave covers multiple phase strata (e.g., $\chi^2$ / rank-correlation threshold against rep index) when regenerating the registry.

---

### Task 3: Execution Readiness Separation

**Can approval for the main measurement run be granted now?** **No.** The items below separate true execution blockers from publication-stage work and acceptable limitations:

#### (a) Must Be Fixed BEFORE Execution (Execution-Blocking)
1. **Resolve the `H1` ($\delta = 1\text{ min}$) vs $\Delta_{\text{main}} = 30\text{ s}$ (E5) reverse tautology** (**NC-1**) and **execute the mandatory §7.3 precision re-calculation** using preliminary evaluation variance.
2. **Fix the broken per-slot workdir paths across all 12 instructions, `harness.cwd_for_jobs`, `initial_state`, and `completion_rule.invocation`, fix `T-05` metadata, extend `V7`, and regenerate the production registry** (**NC-2**, **Nm-1**).
3. **Unify polling grid semantics** between `v3` §5.5/§11.3/§12 `A4`, `Registry` `phase_rule`, and `b2_poller.py` (**NC-3**).
4. **Define a pre-registered `usage_limited` quota-pacing, pause/resume, and classification protocol**, and update the 180-slot wall-clock/quota budget for `B2R` (`J-V3`) (**NC-4**, **NM-2**).
5. **Reconcile `v3` §3.5 vs §7.4 on `計測欠測` sensitivity bounds** and decide State 3 handling (**NM-3**).
6. **Complete all unexecuted pre-execution gates and specifications** (**NM-1**, **NM-4**, **NM-5**): finalize `B2b` production polling path (`R-1`) and retry/duplicate rules, `B3` resident cost measurement, `J-V7` empirical sensitivity-curve $\Delta$ set, `setsid`/daemon supervision; diagnose the `6,225 ms` poll stall; fix the `PrelimResults` §3 mean mismatches; execute `A4–A9` (cross-arm `T1/T2/T3`, `completed_at` delta quantification, non-preemption audit, clock/negative-interval check, dummy-data analysis verification); synchronize v3 TaskDef and Execution Plan (`A10`); and obtain formal GO after `G5` confirmation (`v3` §9).

#### (b) Can Be Fixed Before Publication (Non-Blocking for Execution)
1. Clarify in the manuscript/protocol methods section that `B2b` polls ACL’s status API backed by ACL’s event-driven DB (`acl.db`), distinguishing client-side polling from push-free agent polling (**NM-4**).
2. Perform the independent audit of the 12 task checkers and descriptive structure-stratum classifications (`m-2`, `v3` §1.5).
3. Clean up editorial drafting history (`-draft` filename, residual `(著者一括確認待ち)` annotations, stale lines 709–713 in `v3`) once the pre-execution revision is locked.
4. Execute Experiment C (including `C-F11` progress-checked interrupts) and `T2→T4b` analysis per their separate pre-registered criteria before drafting final contribution claims (`v3` §1.3, §2.7, §6.4).

#### (c) Acceptable as Stated Limitations
1. **Sequential, single-job execution (`concurrency = 1`)** (`C-1`, `v3` §1.2), with multi-job concurrent workloads deferred to future external validation—provided manuscript framing matches this scope strictly.
2. **Short (`< 4 min`) isolated synthetic fixtures** (`M-2`, `v3` §5.5) without generalization claims to the 6.83–15.55 min historical regime, with 5–25 min real OSS tasks deferred to external validation.
3. **Single-author role concentration, single CLI/model, and self-authored fixtures** (`m-2`, `v3` §1.5), paired with mechanized aggregation, independent review, and independent checker auditing.
4. **Exclusion of `B1`** (`v3` §5.4) and retention of Experiment A as a historical motivation record without causal/before-after comparison (§4), plus exclusion of `T4c` from quantitative evaluation (§2.6).
5. **SHA-256 + GitHub main freeze without git tags** (`J-V6`, `v3` §8), provided every synchronized artifact hash is recorded before slot 1 runs.

---

### (c) Points Judged Sound

1. **Clean resolution of `C-2`, `C-5`, and `M-3`:** Revoking stratum-primary inference in favor of a single pooled 12-task paired-$t$ estimand (`v3` §7.1, §7.4), removing dead planned interrupts from Experiment B (§6.4, §11.1), and demoting the 5-minute achievement rate to a cluster-interval descriptive metric (§7.5, incorporating Codex’s $n = 72$ correction) are statistically clean, principled fixes.
2. **Same-substrate architectural unification (`C-4` design layer):** Moving `B2b`, `B2R`, and `B3` onto ACL, removing unspecifiable `B1` and substrate-confounded `cc-mcp` `B2` from the main run, and requiring explicit quantification of any `jobs.completed_at` commit offset (`v3` §2.4, §5.1–§5.4) eliminate v2’s fatal cross-substrate confound in principle.
3. **Verified statistical properties of the new randomization scheme (`v3` §11):** Independent verification of [experiment-b-registry-v3-20261211.json]([MASKED]) confirms exact 60/60/60 counts, 0 planned interrupts, wave-based task randomization across all 5 waves, exact balanced 6-permutation blocks (`10×6`, `20/20/20` first-place, `2–3`/`3–2` per-task `B2B`/`B3` order balance), stratified continuous phase draws properly permuted across repetitions for both `B2B` and `B2R`, and exact file and canonical SHA-256 hash reproducibility matching [experiment-b-registry-v3-20261211.verification.json]([MASKED]).
4. **Abolition of the inverted $\pm 2$-minute gate (`C-3` core fix):** Replacing the half-width suspension gate with a boundary-based decision rule against $-\delta$, separating worse-than-zero (`B3` slower) outcomes, and demoting $\pm 2\text{ min}$ to a design-stage precision target (`v3` §5.6, §7.3) fixes v2’s logical inversion cleanly (once **NC-1** aligns the hypothesis and $\delta$ with $\Delta_{\text{main}}$).
5. **Exemplary auditability and transparent reporting of deviations:** Preserving the v2 registry unchanged with SHA-256 cross-references, documenting all three preliminary-run deviations candidly in [preliminary-delta-evaluation-results-20261211.md]([MASKED]) §5 (including the `attempt1-aborted` preservation and `usage_limited` outbreak), isolating `legacy_timeout_min` with no fallback (`v3` §11.4), and pre-specifying non-clamping defect flagging for `T3 < T2` (`v3` §3.4) reflect strong scientific discipline.

