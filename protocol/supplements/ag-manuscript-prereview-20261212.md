# AG ブラインド査読（事前圧力テスト）— 第1論文原稿

- 実施：2026-12-12。AG 席（この VM の agy）へ英語版原稿 `papers/manuscript-full-draft-20261211.md` のみを渡して実施した、査読付きジャーナル投稿前の査読シミュレーション。
- ブラインド条件：他席の評価（GPT の節目レビュー、過去の AG レビューの結論、統括の見立て）は一切開示していない。AG へ伝えたのは次の2点のみ——(1) 査読シミュレーションとして却下理由を積極的に探すこと、(2) 実験C（障害耐性）は未実施で §5.8 は未完であることが原稿自体に明記されている前提で、それ以外の弱点を探すこと。
- 原稿への編集はしていない。本書は所見の記録である。

## 統括要約

- **AG の総合判定：Reject**
- **件数：Critical 5件（C1–C5）／Major 8件（M1–M8）／Minor 8件（m1–m8）**

### 切り分け

**実験C の完了後に（部分的に）解消するもの**
- C2・M7 のうち「無故障・単一並行の条件下でのみ評価されている」という批判の一部：実験C は障害注入下の評価であり、§5.8 が埋まることで「評価の欠落」という側面は解消する。ただし並行度（concurrency = 1）への批判は C でも解消しない。
- C5 のうち「原稿が未完である」という側面の一部（§5.8 の空欄）。

**今すぐ直せるもの（編集・机上作業・既存記録からの再集計で対応可能）**
- C3：ポーリングハーネスと突合スクリプトの監査、およびグリッド原点の符号表記の訂正。ただし T3 が実測時刻か予定時刻かの監査結果次第では、実測ログからの再抽出が要る。
- C4：失敗ジョブ（EB-T-05-B3-R3）の会計の一貫性（Tables 2–4 と §5.2・§5.7・§6.2 の訂正）と、感度境界に関する §7 の記述の訂正。
- C5 の大半：プレースホルダの実記入、実験環境・モデルのマニフェスト表、12タスクの記述表、§3 への図と実装仕様の追加、図1–5 の埋め込み。再現パッケージの公開可否そのものは公開フェーズの判断に依存する。
- M1：条件別コストの再集計（条件ごとの境界で測り直す。既存記録で足りなければ再測が必要）。
- M2：PRISM の全文精読と Table 1 への追加、未完の検索クエリの完遂（または探索の位置づけの正直な格下げ）。
- M3：セグメント別の監査表（9つの境界の原因、再起動前後のスロット）の作成。
- M4：Δ_main 選択の数値閾値と予備評価の内訳の開示。感度ランの実行自体は実験C の後という既定順序に属する。
- M5：約束した解析（ブートストラップ／Hodges–Lehmann、介入記録14件の質的分析、設計原則の事後評価、ベースラインの個別値と IQR、層別要約）の実施と掲載。既存データで実施可能。
- M6：§5.3 の符号反転の訂正と、固定タスク集合における t 区間の解釈の明確化。
- M8：AI 支援レビューの呼称の正確化と、プロトコル改訂履歴の圧縮（付録への移行）。
- Minor m1–m8 の全件（§8 の記述、原則6の欠落注記、参考文献の整備、単位と精度、表記統一、9.5時間インシデントの出典、ドリル表、ドラフトメタデータの除去）。

**上記二分のどちらにも入らないもの（再設計・再実行の判断事項）**
- C1（実験B の条件設計そのものへの批判）と C2 の中核（LLM 管理型の比較条件の欠如）は、編集でも実験C の完了でも解消しない。著者・チームの判断事項として残る。

**手続き上の注記**：C3・C4・M3 は本計測の実行時の事実関係（ポーリング時刻の実測性、失敗ジョブの集計、再起動とセグメントの内訳）に踏み込む主張を含むため、対応の前にロック済み一次記録との照合が必要。

---

## AG 出力全文（無編集）

原文の保全：`[MASKED]`（以下はその全文と同一）。

### 1. Overall recommendation

**Reject**

Despite commendable methodological candour, careful error accounting, and disciplined restraint against overclaiming from historical records, this manuscript cannot be accepted for publication in a peer-reviewed journal because its core empirical evaluation (Experiment B) suffers from fatal construct, architectural, and instrumentation flaws that cannot be resolved without redesigning and re-executing the study. Specifically, the staged-latency results (§5.7) inadvertently reveal that the Agent Controller’s event-driven delivery, persistent storage, and ACK contract ran continuously across *all three experimental conditions* (delivering and persistently storing results in ~0.3 s even under 30-second and 15-minute polling), meaning Experiment B did not compare two retrieval architectures at all—it merely compared how an external test driver observed an already event-driven substrate—while inverting the manuscript’s own `T2→T3→T4a` temporal model in 146 of 180 jobs. Compounding this, neither primary arm involves an LLM in execution management (leaving the paper’s stated thesis—separating execution management from the LLM—empirically untested) and single-concurrency, fault-free execution reduces the headline −0.245 min estimate to the trivial `Δ/2` geometry of a 30-second timer. Further critical defects—an impossible `1.2 × 10⁻⁷ s` poll-grid residual corresponding to IEEE-754 float64 rounding of scheduled timestamps rather than physical poll execution, direct contradictions in population accounting and sensitivity bounds around the failed `EB-T-05-B3-R3` job, and severe reproducibility omissions (unstated models, CLI versions, hardware, task descriptions, figures, and unavailable artifacts)—preclude publication.

---

### 2. Critical findings

#### C1. Fatal architectural confound in Experiment B and inversion of the `T2→T3→T4a` construct
* **Location:** §4.3, §4.6.2, §5.7, §6.3
  > §4.6.2: *"effects are claimed at the level of the configuration as a whole ('the difference made by replacing programmatic polling with event-driven detection plus persistent management and the ACK contract, on a common substrate')"*
  > §5.7: *"the ordering completed ≤ delivered ≤ stored ≤ acknowledged held on all 180 jobs, without exception. The median T4a−T2 was 0.281 s under B2R (range 0.091–2.251 s), 0.301 s under B2B (range 0.137–1.339 s), and 0.293 s under B3 (range 0.127–1.080 s): receiver-side storage followed completion by about 0.3 s under every condition, independently of how retrieval was detected — against median T3−T2 of 489.8 s (B2R), 14.56 s (B2B), and 0.384 s (B3). ... T4a precedes T3 in 146 of the 180 jobs. The storage path (Controller→Receiver) and the detection path (the driver's polling or monitoring) run in parallel, and storage normally completes first."*
* **The problem:** In both polling arms (B2b and B2R), the Agent Controller’s event-driven delivery, persistent receiver storage, and ACK contract were still active underneath and completed in ~0.3 s on every single job. The arms did not differ by *"event-driven detection plus persistent management and the ACK contract"*; the only thing that differed was how an external measurement driver queried the Controller’s already-updated state (30 s timer, 15 min timer, or event subscription). Moreover, `T4a` (persistent receiver storage + ACK) preceded `T3` ("retrieval detection") in 146/180 jobs—including at least 26/60 jobs in B3 itself (median `T4a−T2` = 0.293 s < median `T3−T2` = 0.384 s)—contradicting the manuscript’s sequential four-time-point model (`T2→T3→T4a`, §§1.4, 4.2, 4.3). Finally, §5.7’s claim that *"control-layer improvement propagates to storage essentially immediately and independently of the detection condition"* is logically incoherent when the 15-minute polling control (B2R) achieved the exact same 0.281 s storage latency.
* **Why it is fatal:** The experiment does not implement the treatment contrast it claims to test, and `T3` does not measure the system’s retrieval latency prior to storage—it measures an artificial test-harness observer polling an already event-driven controller. All causal and comparative architectural claims drawn from Experiment B are invalidated.
* **What would fix it:** Redesign Experiment B so that the polling arm genuinely uses polling as the sole completion-detection and result-delivery path (disabling event-driven Controller→Receiver push/ACK in the polling arm), and operationalize `T3` strictly as an internal system retrieval event that causally precedes or coincides with persistent storage (`T2 ≤ T3 ≤ T4a`).

#### C2. Disconnect between the paper’s thesis and Experiment B, leaving a trivial geometric tautology
* **Location:** Abstract, §1.3, §4.6.2, §5.1, §5.4, §6.1
  > Abstract: *"The contribution is not the mechanisms themselves — event-driven delivery, acknowledgement, and idempotent redelivery are established patterns — but the separation of retrieval responsibility from the LLM into a deterministic control layer, and the quantitative measurement of latency over the completion-to-retrieval interval"*
  > §1.3: *"The problem setting of this study is to move the bearer of execution management from the AI to a deterministic program. ... The study asks what changes under this separation. The effect on the delay between an agent's completion and the retrieval of its result is examined primarily in a controlled comparison (Experiment B)"*
  > §4.6.2: *"B2b | Programmatic polling: a deterministic program (no LLM involvement) queries job state at a fixed interval Δ_main on the ACL substrate."* / *"The former condition B1 (a reconstruction of the legacy arrangement — notification dependence plus LLM active checking) is not run"* / *"Concurrency is held at 1."*
  > §6.1: *"The empirical content of Experiment B is the deviation from that geometry on a real substrate — poll failures, response delays, missed retrievals, and the load that shorter intervals impose"*
* **The problem:** Neither B2b nor B3 involves an LLM in execution management; Experiment A is explicitly disclaimed as non-causal (§4.6.1); H2 (monitoring burden) could not be evaluated (§4.2, §5.10); `T4b` (display) was out of scope in Experiment B (§5.7); and `T4c` (human confirmation) was uninstrumented (§4.3). Consequently, the paper provides *zero* comparative empirical evidence regarding its stated problem—moving execution management out of an LLM. Meanwhile, what Experiment B actually ran (a single-concurrency, zero-fault local loop polling every 30 s vs. an event socket) yielded 0/197 poll failures, 0 missed retrievals, 0.001 s polling CPU per job, a B2b mean of 0.2515 min (against the theoretical `Δ/2 = 0.250 min`), and a B3 mean of 0.0069 min, for a difference of −0.245 min. The v2 blind review rejected the 15-minute comparison as *"a geometric near-tautology"* (§9); shortening `Δ` to 30 s on a zero-stress substrate merely scaled that tautology down from 7.5 min to 15 s.
* **Why it is fatal:** Because the authors explicitly concede that the design mechanisms are established distributed-systems patterns (§1.3, §2.3, §6.4), the paper’s entire scholarly contribution must rest on its empirical evaluation. An experiment that neither tests LLM-vs.-deterministic execution management nor produces measurable empirical deviation from `E[U(0, Δ)] = Δ/2` does not meet the contribution bar of a peer-reviewed journal.
* **What would fix it:** Empirically evaluate the actual thesis: (1) include a reproducible LLM-managed polling/checking comparator (with explicitly specified, parameterized checking policies rather than abandoning B1 altogether), and/or (2) evaluate programmatic polling vs. event-driven control under conditions where real-world deviations from ideal geometry occur (multi-agent concurrency `N > 1`, IPC/SQLite contention, network latency, and conversation-layer `T4a→T4b` delivery).

#### C3. Physically impossible `1.2 × 10⁻⁷ s` poll-grid residual and grid-origin sign contradiction
* **Location:** §4.6.2, §5.2, §6.5
  > §4.6.2: *"The grid origin is per-slot: polls run at t0 + kΔ (k = 1, 2, …) from the slot's start t0, and submission (T1) is placed at t0 + phase offset."*
  > §5.2: *"every poll of the polling arms lay on its slot's own grid (origin = the slot's T1 plus its assigned phase; maximum residual ≈ 1.2 × 10⁻⁷ s), so resumption introduced no grid displacement."*
  > §6.5: *"the reconciliation of §5.2 verified mechanically that every T3 arose from its own condition's detection path (poll-grid residuals of ≈10⁻⁷ s for the polling arms; no back-filled timestamps)."*
* **The problem:** First, §4.6.2 specifies `T1 = t0 + phase` (meaning `t0 = T1 − phase`), whereas §5.2 states `origin = T1 + phase`—a sign contradiction. Second, and far more seriously, a maximum residual of `1.2 × 10⁻⁷ s` (120 nanoseconds) across 263 polls on a virtual machine is physically impossible for real timer wakeups and IPC/database poll responses, which exhibit OS scheduling and I/O jitter of `10⁻⁴` to `10⁻² s`. At December 2026 Unix epoch (`~1.80 × 10⁹ s`, lying in `[2³⁰, 2³¹)`), half a unit in the last place (0.5 ULP) of an IEEE-754 double-precision float is `2⁻²³ = 1.192 × 10⁻⁷ s`. That exact number proves the residual check was evaluating floating-point rounding error on *scheduled* grid formulas (`origin + kΔ`) rather than actual wall-clock poll execution/response timestamps.
* **Why it is fatal:** This indicates either (a) that §5.2 and §6.5 misrepresent a trivial check of scheduled grid arithmetic as mechanical verification of actual poll execution and `T3` provenance, or (b) worse, that the polling arms recorded *scheduled* grid times as `T3` rather than actual wall-clock poll-response times—which would invalidate the latency measurements and erase actual poll-response delay.
* **What would fix it:** Audit the polling harness and reconciliation scripts to verify whether `T3` uses actual wall-clock poll-response receipt timestamps or scheduled timestamps; if scheduled times were used for `T3`, re-run or re-extract `T3` from actual wall-clock poll completion logs; report actual timer jitter and poll round-trip latency distributions; and correct the `T1 − phase` vs. `T1 + phase` discrepancy.

#### C4. Direct internal contradictions in population accounting, failed-job handling (`EB-T-05-B3-R3`), and invalid sensitivity-bound claims
* **Location:** §5.2, Table 2, Table 3, Table 4, §5.7, §6.2, §7
  > §5.2: *"Under B3, 59 of 60 were completed and retrieved; the remaining job (EB-T-05-B3-R3) terminated with usage_limited and is classified state 3 (execution failed)"* ... *"Over the full submitted denominator, B3's 5-minute achievement is 59/60"* ... *"The within-τ retrieval proportion over the full submitted denominator was 100% in all three conditions."*
  > Table 3: `State 1 — recovered: B3 = 59 (98.3%)`, `State 3 — execution failed: B3 = 1 (1.7%)`, yet `Retrieved within τ (of all submitted): B3 = 60 (100.0%)`.
  > §6.2: *"the usage-limited job of §5.2 could be represented as 'terminated, not retrieved, retained in the denominator'"*
  > §5.7: *"The single state-3-Q job (§5.2) also delivered and stored its result (T4a−T2 = 0.264 s)"*
  > §5.2: *"The pre-specified worst-case/best-case sensitivity bounds for the primary estimand (Section 4.7) collapse onto the estimate itself ... [−0.245, −0.245] min"* vs. §7: *"If interruption or failure rates differ by condition, the eligible-only comparison carries a selection risk; the pre-specified sensitivity bounds and full-denominator reporting of Section 4.7 bound and expose this risk"*
* **The problem:** Job `EB-T-05-B3-R3` is counted inconsistently across every table and section: (1) excluded from Table 2 (`B3 n = 4` for T-05), yet included in Table 4’s execution-duration table (`B3 n = 5` for T-05) without explanation; (2) excluded from State 1 (59/60), excluded from 5-minute achievement (59/60), and explicitly called *"not retrieved"* in §6.2, yet counted as **60/60 (100.0%)** in Table 3’s *"Retrieved within τ (of all submitted)"* and §5.2’s text, and reported in §5.7 as having *"delivered and stored its result (T4a−T2 = 0.264 s)"*. (3) Crucially, §7 asserts that the pre-specified sensitivity bounds bound selection risk from differential failure rates across conditions—yet §5.2’s bounds omitted this excluded state-3 failure and collapsed to `[−0.245, −0.245]`. Had that single excluded B3 job been bounded at `τ = 30 min`, T-05’s B3 mean would jump from 0.008 min to 6.006 min, flipping the 12-task primary estimand from `−0.245 min` to **`+0.255 min`** (reversing the sign).
* **Why it is fatal:** Contradictory accounting of the same job inside the headline results tables undermines the manuscript’s claim of *"zero data errors"* (§5), and §7 makes a mathematically false claim about the robustness of the primary estimate against differential failure-rate selection bias.
* **What would fix it:** Enforce a single consistent definition distinguishing terminal-error observation from completed-result retrieval across Tables 2–4 and §§5.2, 5.7, and 6.2 (if `EB-T-05-B3-R3` is state 3 / not retrieved, *"Retrieved within τ (of all submitted)"* for B3 must be 59/60 = 98.3%, and its inclusion or exclusion in Table 4 must be reconciled); and either extend the worst-case/best-case sensitivity bounds to include excluded state-3 failures or correct §7 to acknowledge that the bounds do *not* bound selection from differential execution failures.

#### C5. Severe specification and reproducibility omissions violating journal standards and the paper’s own cited guidelines
* **Location:** §1.1, §1.3, §2.1, §3.2–3.8, §4.5, §4.6.2, §5.1–5.9, §7, §9
  > §2.1: *"empirical studies involving LLMs (Baltes et al., 2026), whose guidelines on declaring LLM use, recording model versions and settings, documenting the tool architecture around the model, and stating limitations correspond directly to weaknesses identified in our own baseline records"*
  > §4.6.2: *"executor model/CLI, common harness, the B2b polling program, the substrate, and the aggregation scripts are pinned by version and hash in a run manifest"*
  > §7: *"As of this draft, third-party reproduction is not yet possible: the reproducibility package ... is specified in the protocol but is assembled at protocol fixation and after data collection."*
  > §1.1 / §1.3 / §9: `[AUTHOR'S ACCOUNT: …]`, `[PLACEHOLDER — at publication: …]`
* **The problem:** Despite citing Baltes et al. (2026) and emphasizing run-manifest rigour, the manuscript omits fundamental scientific and technical information: (a) **no executor identity, model version, inference parameters, CLI version, OS, or VM hardware** used in Experiment B is ever stated (the reader does not even know whether Codex, Claude Code, or the local LLM ran the 180 slots); (b) **none of the 12 benchmark tasks (`T-01`–`T-12`) are described** (no domain, prompt, fixture structure, or checker criteria); (c) **no concrete architecture diagram, state-transition diagram, database schema, IPC protocol, implementation language, or backoff/retry parameters** are provided for the Agent Controller; (d) **all five figures (Figures 1–5) are missing** (captions only); (e) **author sections and availability statements are still empty placeholders**; and (f) despite Experiment B data being locked, **no reproducibility package or locked v3/dataset SHA-256 hashes** are provided.
* **Why it is fatal:** Without knowing what models, tasks, hardware, or software implementation were evaluated—and without figures or artifacts—reviewers cannot assess external validity, construct validity, or computational correctness, and the manuscript is incomplete for submission.
* **What would fix it:** Populate all `[AUTHOR'S ACCOUNT]` and `[PLACEHOLDER]` blocks; add a full experimental environment and model manifest table (exact model IDs, CLI versions, parameters, VM CPU/RAM/OS); add a table describing all 12 tasks and their verification checkers; provide concrete architectural/state diagrams and implementation specifications in §3; embed all finalized figures; and make the locked reproducibility package (protocol v3, task fixtures, raw/locked datasets, analysis scripts, and SHA-256 hashes) available for review.

---

### 3. Major findings

#### M1. Confounded and asymmetric operational cost comparison
* **Location:** §5.4, Table 5, Abstract, §6.1, §8
  > §5.4: *"B2b (Δ_main = 30 s) issued 197 polls over its 60 jobs (3.28 per job), with zero failed polls and 0.08 s of polling-program CPU time in total. ... B3 issues no polls. Its corresponding cost is the resident control layer ... the ACL daemon process only (controller, store, control socket, and receiver stand-in threads combined; the executor's app-server excluded), sampled every 10 s across the run's ten segments (4,644 samples). Over the run, the daemon accumulated 242.4 s of CPU time, with a median resident set size of 17.3 MB (maximum 20.3 MB)."*
* **The problem:** Sampling every 10 s for 4,644 samples spans ~12.9 hours—the entire 180-slot, three-condition experiment (B2b + B2R + B3 + the 1,806.8 s quota wait). Charging all 242.4 s of ACL daemon CPU solely to B3 is invalid because the same daemon ran continuously throughout B2b and B2R to manage jobs, perform storage/ACK (§5.7), and service all 263 poll queries. Conversely, B2b’s reported `0.08 s` measures only the external polling script, omitting the server-side daemon cost of handling B2b jobs and responding to its polls.
* **Why it is a major flaw:** The manuscript promotes the latency-vs.-operational-cost trade-off (polling query cost vs. B3’s resident cost) as its primary transferable empirical result (Abstract, §6.1, §8), yet the cost figures misattribute three arms’ daemon CPU to one arm and measure asymmetric system boundaries.
* **What would fix it:** Measure total CPU (daemon + client/poller) and memory separately per condition (either in isolated per-arm runs or via per-slot delta CPU accounting) so that both arms are priced on an identical system boundary.

#### M2. Closest competing work (PRISM) assessed only at the abstract level, and an inadequate "systematic search"
* **Location:** §2, §2.6, Table 1, §7
  > §2: *"A systematic search for directly competing work (OpenAlex and Semantic Scholar keyword searches plus bidirectional citation-graph tracing ...)"*
  > §2.6: *"PRISM (Park, 2026; preprint, assessed at abstract level, including the author's own summary) is the closest work on the mechanism axis. ... detection-delay statistics appear as one component of its resource model, but an effect-size estimate of the wall-clock completion-to-detection delay is not among its primary estimands."*
  > §7: *"two of the five Semantic Scholar keyword queries could not be retrieved (HTTP 429 rate limiting despite an API key and repeated retries) ... screening covered the top 10 hits per OpenAlex query by relevance ... not an exhaustive screening of result sets that reached tens of thousands of hits."*
* **The problem:** (1) PRISM addresses the exact problem of §1.2 (an LLM controller polling long-running jobs), replaces polling with an independent event-driven observation layer, and evaluates it across 8 real workloads and 720 episodes—yet the authors never read PRISM’s full text, omitted it from Table 1, and still assert what is or is not among its estimands while admitting it reports detection-delay statistics. (2) Screening only the top 10 hits per OpenAlex query while 2 of 5 Semantic Scholar queries failed is not a systematic literature search by empirical SE standards, and §2.2–§2.3 omits major durable-execution and workflow-orchestration substrates (e.g., Temporal, Restate, Ray, Celery/Airflow) directly relevant to asynchronous job supervision and at-least-once delivery.
* **Why it is a major flaw:** The manuscript’s novelty claim rests heavily on being the first to quantify completion-to-retrieval latency; dismissing its closest mechanism-axis competitor without reading the full text renders that claim unverified.
* **What would fix it:** Perform and document a full-text close reading of PRISM and add it as a column in Table 1; complete the failed Semantic Scholar queries and search SE/systems databases (ACM DL, IEEE Xplore, DBLP) with explicit inclusion/exclusion screening (or accurately reframe the search as a targeted scoping review and moderate the novelty claim accordingly).

#### M3. Unexplained operational anomalies during Experiment B (six VM restarts, ten segments vs. eight expected, all six restarts landing cleanly before B2R)
* **Location:** §5.2
  > §5.2: *"The main run was executed on a virtual machine that was restarted six times during the run for infrastructure reasons unrelated to the experiment; the driver resumed the registry order after each restart, and the run is recorded as ten execution segments in the run manifest. ... No record straddles a restart boundary — all six restarts fell between slots, and no measurement was interrupted mid-interval. ... the six records immediately following a driver resumption and the one record immediately following the quota resumption — seven records, all in the reference condition B2R."*
* **The problem:** Three anomalies go unexplained: (1) 6 restarts plus 1 quota pause yield 8 execution segments, not 10—two segment boundaries are never accounted for; (2) if 6 restarts were truly caused by unrelated infrastructure events during a ~13-hour run where slots occupy the vast majority of wall-clock time, having 6/6 occur strictly *between* slots (zero mid-slot interruptions) *and* 6/6 occur immediately prior to B2R slots (chance probability `(1/3)⁶ ≈ 0.0014` under uniform slot boundaries) is highly anomalous and strongly suggests either restarts were linked to B2R execution/waits or interrupted slots were discarded and retried without being logged; (3) because all excluded records fell in B2R, the restart sensitivity analysis provided zero test of restart effects on the primary B2b vs. B3 contrast.
* **Why it is a major flaw:** Unexplained execution interruptions, missing segment explanations, and statistically implausible restart clustering raise serious internal-validity concerns about silent retries or unlogged failures.
* **What would fix it:** Provide a complete segment-by-segment audit table (start/end timestamps, cause of each of the 9 boundaries, preceding/following slots), verify from host/executor logs that zero in-flight slots were aborted and re-executed without logging, and explain why every restart fell immediately before a B2R slot.

#### M4. Opaque selection of `Δ_main = 30 s` and a provisional, spliced sensitivity analysis
* **Location:** §4.6.2, §5.5, Figure 3
  > §4.6.2: *"Selection criteria — stability ceilings, sustainability ceilings, and the cost/latency trade-off rule — are fixed numerically in the preliminary-evaluation plan ... the selected value, Δ_main = 30 s, and its grounds are recorded as a decision record"*
  > §5.5: *"Figure 3 is provisional: it contains measured points only. Latency values derived by thinning a high-frequency poll log ... are absent, because the sensitivity run has not been executed ... The measured points are: from the preliminary evaluation, Δ = 1, 5, 30, 60 s (median retrieval latency 0.64, 2.04, 12.84, 28.81 s; polls per job 85.6, 16.4, 3.6, 1.3; poll failure rate 0 at every point); and from the main run, Δ = 30 s (median 14.56 s) and Δ = 900 s (median 489.8 s; 1.10 polls per job)."*
* **The problem:** First, the numerical thresholds used to pick `Δ_main = 30 s` are omitted from the manuscript, even though §5.5 shows `Δ = 5 s` (median 2.04 s, 16.4 polls/job) and `Δ = 1 s` (median 0.64 s, 85.6 polls/job) had **0% poll failure rate** and negligible CPU cost (extrapolating from Table 5’s 0.0004 s/poll yields ~0.007 s/job at 5 s and ~0.03 s/job at 1 s). Choosing 30 s over 5 s or 1 s magnified B3’s latency advantage by ~7×–20× without visible justification. Second, Figure 3 splices an undescribed preliminary run (unknown task subset, unknown `n`) with the main run (yielding two discordant medians at `Δ = 30 s`: 12.84 s vs. 14.56 s) while the pre-specified sensitivity run remains unexecuted.
* **Why it is a major flaw:** Because the primary effect size (`−0.245 min`) is dictated almost entirely by `Δ_main`, an unexplained choice of `Δ_main` undermines comparator fairness, and a provisional sensitivity curve assembled from mismatched runs cannot carry the paper’s claimed transferable contribution.
* **What would fix it:** Report the exact numerical selection thresholds, task subset, repetition count, and measured CPU/IPC loads from the preliminary evaluation justifying why `Δ = 1 s` and `5 s` were rejected; execute the planned sensitivity run on a uniform protocol before submission (and clearly distinguish preliminary from main-run data).

#### M5. Multiple promised analyses and core DSR deliverables are absent from the manuscript
* **Location:** §2.4, §4.1, §4.2, §4.5, §4.7, §5.1, §5.9, §5.10, §6
  > §4.7: *"alternatives (task-level percentile bootstrap, Hodges–Lehmann) are confined to sensitivity analysis."*
  > §2.4: *"the intervention records are analysed qualitatively, for which the Parasuraman–Riley classification provides one available lens."*
  > §4.1: *"Design principles are presented in two separated groups — principles stated in advance (the design charter, Section 3.1) and principles that survive or are revised after evaluation"*
  > §4.7: *"For the n = 9 baseline, all nine individual values are shown, with median, interquartile range, mean, and maximum"*
* **The problem:** Four explicitly promised analytical elements never appear anywhere in the text or tables: (1) the task-level percentile bootstrap CI and Hodges–Lehmann sensitivity estimate; (2) any qualitative analysis, coding, or Parasuraman–Riley breakdown of the 14 baseline intervention incidents (§5.10 asserts they are *"used qualitatively only"* without presenting a single categorized incident or finding); (3) the post-evaluation survival/revision assessment of the Section 3.1 design principles; and (4) the baseline IQR and 9 individual values. Likewise, §4.5 devotes ~800 words to redefining three task strata, yet zero stratum-level descriptive summaries are reported in Section 5.
* **Why it is a major flaw:** Omitting pre-specified sensitivity checks, qualitative findings, and the DSR synthesis leaves major claimed components of the paper empty and violates the paper’s own reporting commitments.
* **What would fix it:** Report the bootstrap and Hodges–Lehmann sensitivity estimates in §5.1; add a structured qualitative analysis table of the 14 intervention records (problem classes, frequencies, Parasuraman–Riley mapping); add a Section 6 synthesis table mapping each ex-ante design principle from §3.1 to its post-evaluation status (supported / untested / revised); report the baseline’s 9 individual values and IQR; and report descriptive summaries for Strata I–III.

#### M6. Factual sign inversion in §5.3’s reading of Table 4 and unstated statistical meaning of the fixed-task `t`-interval
* **Location:** §4.7, §5.1, §5.3, Table 4
  > §5.3: *"The within-task differences of means (B3 − B2b) ranged from −0.28 to +0.10 min — nine of twelve positive, three negative — ... (they favour B2b, the slower-executing arm in nine of twelve tasks, if anything)"*
  > §4.7: *"Its 95% confidence interval is the paired t interval on the 12 task-level differences (df = 11) ... Generalisation is limited to the fixed set of 12 tasks and the scope of Section 4.6.2; the interval's meaning under this fixed-task design is stated as such."*
* **The problem:** First, §5.3 inverts Table 4: when `B3 − B2b` is positive in 9 of 12 tasks (T-01, T-02, T-03, T-05, T-06, T-07, T-10, T-11, T-12), **B3** is the slower-executing arm in 9 of 12 tasks, not B2b. Moreover, the two largest negative differences (T-04: −0.28 min; T-08: −0.22 min) stem from right-skewed B2b outliers (T-04 mean 0.79 vs. median 0.60; T-08 mean 0.89 vs. median 0.73), while B3 medians exceed B2b medians in 9 of 12 tasks—a subtle execution-overhead pattern that deserves checking rather than dismissal via an inverted statement. Second, §4.7 claims *"the interval's meaning under this fixed-task design is stated as such,"* yet never explains what a `df = 11` paired `t`-interval estimates for a fixed, self-authored set of 12 tasks (where the between-task dispersion of B2b means—0.188 to 0.337 min—is largely Monte Carlo sampling noise from 5 uniform phase draws per task rather than task-level heterogeneity).
* **Why it is a major flaw:** Misstating the direction of one’s own table damages analytical credibility, and applying a random-sample `t`-interval to a fixed task set without clarifying the inferential estimand misrepresents what the confidence interval covers.
* **What would fix it:** Correct the sign inversion in §5.3 and inspect whether B3 introduces a small systematic execution overhead (or whether the 9/12 positive pattern is noise via a paired check); and clarify in §4.7 the exact inferential interpretation of the `df = 11` interval (or complement it with a finite-task randomization/permutation interval aligned to the balanced wave design).

#### M7. Mismatch between multi-agent problem framing and the sterile single-concurrency, non-conversation experimental regime
* **Location:** §1.1, §4.5, §4.6.2, §5.7, §6.3, §7
  > §1.1: *"routinely delegates heterogeneous work — implementation, research, device operation, writing — to several AI agents"*
  > §4.6.2: *"Concurrency is held at 1."* / §7: *"all conditions run at concurrency 1, matching the studied practice's sequential operation"*
  > §5.7: *"T4b is out of scope for the main run, not missing: its jobs are not conversation-scoped ... while whether it propagates to display cannot be assessed from Experiment B."*
* **The problem:** The paper motivates the system around continuing delegation across multiple agents and end-to-end delivery to a practitioner, yet Experiment B removes every operational stressor: concurrency is held at 1 (directly contradicting §1.1’s multi-agent framing), task durations are short synthetic fixtures (0.49–4.13 min vs. historical 6.83 min median / 15.55 min max), and conversation-scoped display (`T4b`)—the exact boundary where the authors’ own prior logs identified 106–1,266 s delays—is excluded entirely.
* **Why it is a major flaw:** Testing an execution-management substrate only at concurrency 1 on short synthetic jobs outside the conversation layer fails to test either multi-agent contention or the real end-to-end bottleneck experienced by the operator.
* **What would fix it:** Reconcile the sequential vs. multi-agent framing; include a concurrent-job experiment (e.g., 4–10 simultaneous jobs) to test polling load, database lock contention, and delivery stability; and evaluate conversation-scoped jobs so `T4a→T4b` is actually measured under controlled conditions.

#### M8. Overstatement of AI-assisted critique as "independent blind review" / "external research advisor" and excessive meta-procedural narration
* **Location:** §4.2, §4.7, §9
  > §4.2: *"an independent re-review of protocol v3 showed ... and the author adopted the external adviser's recommendation"*
  > §9: *"a blind-review seat (Antigravity/Gemini, 'AG'), which reviewed the experimental design without access to the other seats' evaluations ... and an external research advisor (GPT), consulted through a public issue tracker"* / *"adopting the external adviser's vote on Issue #17"*
* **The problem:** Describing an LLM instance orchestrated inside the author’s own agent pipeline as *"independent blind review"* and describing an LLM on an issue tracker as an *"external research advisor"* casting a *"vote"* overstates their independence and authority. Furthermore, a very large share of the manuscript (§§4.1–4.7, §5.2, §9) is spent narrating internal protocol-revision diaries (v2 defects, audits, governance votes, superseded registry hashes), crowding out technical depth.
* **Why it is a major flaw:** Mischaracterizing LLM prompts as independent external reviewers/advisors compromises methodological transparency, and the process-diary structure obscures the core engineering and empirical contributions expected of a journal article.
* **What would fix it:** Refer accurately to LLM critiques as *"AI-assisted adversarial design checks"* and *"LLM consultation"* (never *"independent blind review"* or *"external research advisor"*); condense the v2→v3 protocol revision history into one concise Methods subsection and move the detailed governance/audit trail to an online appendix.

---

### 4. Minor findings

#### m1. Conclusion contradicts §§5.7 and 6.3 on whether propagation to persistent storage (`T4a`) was measured
* **Location:** §8 vs. §5.7, §6.3
  > §8: *"whether the improvement propagates through persistent storage to display remains open in this draft"*
  > §6.3: *"Whether the control-layer improvement propagated through persistent storage can now be answered, and the answer separates exactly at the storage boundary."*
* **The problem:** §8 retains stale pre-extraction phrasing stating that propagation through persistent storage remains open, contradicting §5.7 and §6.3.
* **Why it matters:** Leaves the reader with a contradictory summary of what the paper actually measured.
* **What would fix it:** Revise §8 to state accurately that `T2→T4a` was measured (~0.3 s across all arms) and only `T4a→T4b` (display) remained out of scope in Experiment B.

#### m2. Missing Principle 6 in the numbered list of design principles
* **Location:** §3.1
  > §3.1: *"5. Do not let the end of a session be the end of the context. / 7. Convert experience gained from failures into persistent mechanisms."*
* **The problem:** The numbered list jumps from 5 to 7 without mentioning why Principle 6 is omitted.
* **Why it matters:** Appears as an editing error rather than an intentional excerpt from the 10-principle charter.
* **What would fix it:** Either include Principle 6 or add a brief parenthetical noting that numbering follows the 10-principle charter with Principle 6 omitted as outside this paper’s scope.

#### m3. Unverified bibliographic notes, ambiguous citations, incomplete author lists, and formatting errors
* **Location:** §2.2, §2.3, §2.5, References
  > §2.3 & §2.5: both cite *"Gupta (2026)"* without disambiguating `Gupta, A. (2026)` and `Gupta, D. (2026)`.
  > §2.2 & References: *"Microsoft (2025a)"* with no `Microsoft (2025b)`.
  > References: *"[First initial as recorded in standard citations; to be re-verified at final bibliographic check.]"*, *"[Full author list to be completed from the source at final verification.]"*, *"Van de Vyvere, Colpaert, & Verborgh. (2020)"*, plus broken italic markdown on Bainbridge (1983), Garcia-Molina & Salem (1987), and Peffers et al. (2007), and `et al.` truncation on eight reference entries.
* **The problem:** The reference list is unfinished, contains unresolved internal ledger notes, fails to disambiguate same-surname/same-year citations, and has malformed formatting.
* **Why it matters:** Fails basic journal bibliographic and copy-editing standards.
* **What would fix it:** Disambiguate `A. Gupta (2026)` vs. `D. Gupta (2026)`, change `Microsoft (2025a)` to `Microsoft (2025)`, complete all author names and initials, remove all internal verification brackets, and fix italicization.

#### m4. Unit inconsistency, loss of numerical precision in Table 2, and missing arm-level / B2R summary tables
* **Location:** §4.3, §5.1, §5.6, Table 2
  > §4.3: *"The primary endpoint is T2→T3 (result-retrieval latency), summarised by mean, median, and maximum together."*
  > Table 2: B3 task means reported as `0.005`–`0.009` min; no overall B2b or B3 mean/median/max row.
  > §5.6: B2R reported only as per-task mean range (`6.84–9.85 min`) and overall median (`489.8 s ≈ 8.16 min`).
* **The problem:** Mixing seconds and minutes erratically across adjacent sentences and reporting sub-second B3 latencies in 3-decimal minutes (`0.005 min`) reduces precision to one significant figure. Furthermore, overall arm-level mean/median/max statistics promised in §4.3 are omitted from Table 2, and B2R lacks per-task results.
* **Why it matters:** Obscures latency precision and fails to follow the paper’s own summary-statistics rule.
* **What would fix it:** Standardize on seconds (or provide seconds alongside minutes consistently), add overall arm-level mean/median/max rows to Table 2, and report per-task B2R statistics in Table 2 or a dedicated table.

#### m5. Inconsistent terminology, condition casing, and opaque external protocol citations
* **Location:** §4.3, §5.2, Tables 2–5
  > §4.3: *"(1) completed and retrieved ... (2) completed but unretrieved"* vs. Table 3: *"State 1 — recovered"*, *"State 2 — unrecovered"*.
  > Prose: *"B2b"* vs. Tables 2–5 & §5.7: *"B2B"*.
  > §5.2: *"the pre-registered quota procedure (protocol v3, §5.9) fired ... probed at the registered interval"* (interval never stated).
* **The problem:** Table 3 replaces "retrieved" with "recovered" (conflating routine retrieval with fault recovery); condition names alternate between `B2b` and `B2B`; cross-references alternate between `Section X` and `§X`; and §5.2 cites an unavailable external section (`protocol v3, §5.9`) without stating the actual probe interval or resumption criteria.
* **Why it matters:** Creates avoidable ambiguity in a paper built around strict operational definitions.
* **What would fix it:** Standardize on `B2b`, *"completed and retrieved"* / *"completed and unretrieved"*, and one section-reference style, and summarize the quota-handling parameters inline.

#### m6. Unanchored "nine and a half hours" incident and undefined project codename ("Muse")
* **Location:** §1.2, §3.2, §4.4
  > §1.2: *"a case in which retrieval of a finished result stalled for about 95 minutes, and another in which a result remained unretrieved for roughly nine and a half hours (intervention incident records)."*
  > §3.2: *"the instructing side (Muse: instruction, dialogue, task management)"*
* **The problem:** The frozen baseline (§4.4) has maximum `T2→T3 = 94.12 min`, leaving the "nine and a half hours" incident unlinked to any dated record, table, or population. Separately, *"Muse"* appears without explanation in §3.2 and is only explained in §9 as `a coordinating agent (Muse)`.
* **Why it matters:** Headline motivating figures must be traceable to documented records, and project codenames should not appear undefined.
* **What would fix it:** Explicitly document the 9.5-hour incident’s provenance and distinction from the `n = 9` baseline in the qualitative incident table, and define *"Muse"* at first mention (or replace project codenames with generic architectural terms).

#### m7. Unsubstantiated DSR "demonstration" drills
* **Location:** §3.8, §4.1
  > §3.8: *"In drills conducted under test conditions prior to this study's evaluation phase (fifteen fault drills, all passed; same virtual machine, Unix-socket communication, trivial tasks), the median completion-to-acknowledgement interval was 0.19 s."*
  > §4.1: *"demonstration by the pre-existing drill evidence (Section 3.8)"*
* **The problem:** The 15 drills carry the entire DSR "demonstration" step, yet no list of drills, trial counts, pass criteria, or latency spread is presented.
* **Why it matters:** A single unsubstantiated summary sentence is insufficient evidence for a formal DSR evaluation stage.
* **What would fix it:** Include a concise table summarizing the 15 drills (fault scenario, pass criterion, trial count, latency median/max) in §3.8 or an appendix.

#### m8. Uncleaned internal draft metadata header and preprint banner
* **Location:** Manuscript top matter (prior to Abstract)
  > Preamble: *"# Manuscript — Full Draft (Experiment B results integrated)"* / *"This file integrates papers/draft-background-methods-20261211.md..."* / *"*Technical paper (unreviewed preprint).*"*
* **The problem:** Internal drafting notes, local file paths, and a preprint notice remain attached to the manuscript.
* **Why it matters:** Must be stripped before submission (and anonymized for double-blind review if applicable).
* **What would fix it:** Remove the internal status block and local file paths prior to submission.

---

### 5. Strengths

* **Genuine, practical problem motivation:** Separating deterministic execution state (execution, delivery, acknowledgement) from LLM inference is a real, well-motivated engineering problem in long-running agentic systems, and the four-time-point decomposition (`T1`–`T4a`/`T4b`/`T4c`) is a conceptually useful analytical lens once properly operationalized.
* **Exemplary epistemic candour and anti-p-hacking discipline:** The authors are unusually forthright about limitations—openly correcting their own earlier `T1→T3` vs. `T2→T3` baseline conflation (§4.4), demoting H2 rather than fabricating proxies (§4.2), declining to make causal claims from the confounded Experiment A baseline (§4.6.1), disclosing the pre-collection stratification revision (§4.5), and preserving unfavourable display-latency observations (§4.2, §6.3).
* **Thoughtful experimental-design hygiene on several dimensions:** Wave-based execution with balanced condition permutations, full-denominator six-state accounting to prevent survivorship bias, and explicit separation of design goals from implemented mechanisms and empirically demonstrated effects are strong methodological practices that will serve a redesigned study well.

