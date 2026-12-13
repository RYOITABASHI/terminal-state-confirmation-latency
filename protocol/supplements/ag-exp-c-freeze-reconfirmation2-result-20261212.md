# AG 独立確認（再確認・第2回）結果 — 実験C 事前登録の凍結前確認（2026-12-12）

実施：2026-12-12 18:37〜18:46（JST）。W8b-2（正常ターン2試行）の実施と §5.2 留保の解消を反映して版＋表＋正本を再固定（freeze-manifest refixation_3、18:36）した後に、同じブラインド手順で再確認を実施した記録。
確認者：AG（Antigravity／Gemini 系の独立レビュー席）。依頼は文書突合のみ（tasks (1)〜(4)）。他席の評価・推奨・過去の確認結果は渡していない（ブラインド）。
発注経路：VM `[MASKED]` → 常駐 agy ACP デーモン。cwd＝パケットディレクトリ `[MASKED]`（目録 MANIFEST.md を同梱）。
依頼文：`[MASKED]`。出力生データ：同 `review-output.txt`（40,397 バイト、SHA-256 `28f458ebcd1cee42f021ba7cd39ff9df2080f50b05e24d8d998abd48c1a9a2d0`）。

## 統括側の記録（判定と扱い）

- **AG の判定：freeze-ready with minor items（凍結可能、Minor 残件つき）。Critical 0件、Major 0件、Minor 6件。**
- 項目別判定：(1) 対応表＝**consistent**、(2) 算術＝**consistent**（全19セルの M8 導出を AG が検算し一致）、(3) 被検体版固定＝**consistent**（識別子・ハッシュ・P＝300秒は全資料で文字どおり一致。§5.1-2 の確認証跡は W8 追補＋W8b-2 の合算で十分と判定）、(4) 主張と範囲・定義の正本性＝**consistent**（時刻アンカー表により T1／T2／T3 は一意。M3／M4 依存セルで単一の意味を確認）。
- 前回の新規 Major 2件はいずれも解消した：Major #1（定義欠落と T2 の矛盾）は時刻アンカー表で、Major #2（§5.1-2 の確認範囲）は W8b-2 の正常ターン2試行で、それぞれ証跡をもって閉じた。
- Minor 6件はいずれも凍結を妨げない（AG 明言）。処置は凍結宣言文書（`protocol/experiment-c-freeze-declaration-20261212.md`）に集約する：#1・#2・#6 は凍結後の変更管理で扱う文書文言事項、#3 はマニフェスト履歴の簿記事項（現行の固定値そのものは intact と AG が確認）、#5 は宣言と同時に予約 cron の取り消しをもって解消、#4 は下記の統括確認で事実関係を確定した。
- **統括の扱い：凍結宣言を行う。** Minor #4 への統括確認：W8b-2 試行1の一次記録（`[MASKED]` の jobs 行）を直接確認したところ、照合で確定したジョブの `result_items` には全 item 列（userMessage／agentMessage／commandExecution）が含まれ、`FXA-SHELL-OUT` は commandExecution item の `aggregatedOutput` 内に存在した。すなわち W8b-2 §3 の記述はこのジョブについては正確であり、§1.1／W8 §3.2 の記述（live 通知経路で store に残るのは最終 agentMessage のみ）とは経路が異なる（照合確定は thread/read 経由で全 item を取り込む）ための見かけの緊張である。受信側ペイロードの `FXA-DONE` 一致は W8b-2 §3 のとおり確認済み。
- 本書の後段に AG の出力全文を無編集で収録する。

---

## AG 出力全文（無編集）

### (a) Overall Verdict

**Verdict: `freeze-ready with minor items`**

**Single strongest reason:** All substantive freeze prerequisites—the 22-incident population mapping, the 15-fault / 19-cell / 120-slot (cap 139) arithmetic and all 19 M8 derivations, the exact subject-version identifiers (`ca54e6c3b759beae1a8261c33b6a00d682a49fac`, all 7 ACL SHA-256s, `variant_periodic.py` SHA-256, `P = 300 s`), the separated-implementation framing, the canonical §2 metric/timestamp definitions with DD demotion, and the §5.1-2 real-stack confirmation across the W8 Addendum plus W8b-2—are mutually consistent; the remaining defects are six **Minor** items (internal rationale/bookkeeping/wording discrepancies) that do not alter any slot allocation, M8 limit, binary pass criterion, or fixed subject code hash.

---

### (b) Task-by-Task Verification

#### (1) Mapping completeness and classification validity — **consistent** (with 1 Minor reference note)
- **Population count & source-file discrepancy:**
  - [incident-list-initial-20261130.md]([MASKED]) enumerates **16** non-device IDs in its heading (`INC-20261115-01` through `INC-20261130-01`), whereas its table ([L15-L28]([MASKED])) contains only **14** rows, omitting `INC-20261125-04` and `INC-20261129-05`. The label "14件" does not appear in this source file; it originates in [experiment-c-design-DRAFT-20261211.md]([MASKED]) (and [L62]([MASKED]), [L183]([MASKED]), [L283]([MASKED])).
  - [incidents-20261130-device-recovery.md]([MASKED]) contains **6** device-recovery incidents (`INC-20261130-02` through `-07`).
  - [experiment-c-incident-mapping-20261212.md]([MASKED]) (and [§4 L67]([MASKED])) characterizes this exact discrepancy accurately and lists all **22** IDs (#1–#16 in [§1 L14-L33]([MASKED]), #17–#22 in [§2 L35-L44]([MASKED])) with no missing or fabricated IDs.
- **Classification validity & exclusion consistency:**
  - Every row's classification matches its cited DD text: 3 `fault 対応` (#4 → C-F5 per [DD §2.2 L104]([MASKED]); #20 → C-F13 per [L156]([MASKED]); #22 → C-F4 & C-F13 per [L96]([MASKED]), [L156]([MASKED])); 4 `構造のみ対応` (#17/#18 → C-F5, #19 → C-F12, #21 → simultaneous multi-fault perspective, matching [DD §2.4 L190-L191]([MASKED])); 2 `源泉（遅延指標）` (#1, #16, matching [DD §2.4 L193]([MASKED])); and 13 `除外` (#2, #3, #5–#15, matching [DD §2.4 L187-L189]([MASKED]), including `INC-20261125-04` and `INC-20261129-05`). All 13 exclusions fall outside ACL recovery mechanics (4 device/VD boundary, 6 human ops/procedure, 3 deployment/safety ops), consistent with [DD §2.1 L62-L67]([MASKED]).
  - For non-incident faults, [mapping §3 L59]([MASKED]) correctly distinguishes C-F1/F2/F3/F6–F11 (documented in DD §2.2) from C-F14/F15/F16 (absent from DD §2.2, pointing instead to the redesign plan and [FREEZE-READY §2]([MASKED])).
- **C-F13 handling:** `INC-20261130-05` (#20, [L42]([MASKED])) and `INC-20261130-07` (#22, [L44]([MASKED])) are handled consistently as mapped to an unexecuted fault (C-F13, declared in Limitations per J-C1), with the summary table ([L50]([MASKED])) accurately breaking down the 3 fault-mapped incidents into 2 executed-fault mappings (C-F5, C-F4) and 1 C-F13-only mapping (`INC-20261130-05`), matching [FREEZE-READY §2 L187]([MASKED]).

#### (2) Arithmetic consistency — **consistent**
- **Counts across documents:**
  - Population `16 + 6 = 22` agrees in the two source files, [mapping L6, L55]([MASKED]) (`3 + 4 + 2 + 13 = 22`; `1 + 2 + 13 = 16`, `2 + 4 = 6`), [FREEZE-READY §8 L323]([MASKED]), [W8 §5 L95]([MASKED]), and [freeze-manifest.json L29]([MASKED]).
  - `15` executed faults, `19` condition cells, `95` fault trials (`19 × 5`), `25` controls (`5 × 5`), `120` total slots (`24/wave × 5`), and retry-inclusive cap `139` (`120 + 19`, controls excluded from retry) agree across [FREEZE-READY §1.2 L99]([MASKED]), [§2 L153-L181]([MASKED]) (Group 1: 6 faults / 8 cells; Group 2: 7 faults / 8 cells; Group 3: 2 faults / 3 cells), [§3 L200-L219]([MASKED]) (`40 + 40 + 15 = 95`, `+ 25 = 120`), [§3.1 L223-L231]([MASKED]), [§4 L239]([MASKED]), [§8 L323]([MASKED]), and [mapping §3 L59, L61]([MASKED]). (`freeze-manifest.json` does not repeat slot counts; its `t_cap = 18 h` in [L171-L174]([MASKED]) matches `1.5 × 12 h = 18 h` in [FREEZE-READY §4.1 L245]([MASKED]).)
  - Exact 5/5 Clopper–Pearson bounds in [§3.1 L233]([MASKED]) also verify: $0.025^{1/5} \approx 47.8\%$ (two-sided 95%), $0.05^{1/5} \approx 54.9\%$ (one-sided 95%).
- **All 19 M8 derivations in [FREEZE-READY §2]([MASKED])** (using [§0.3 L39-L45]([MASKED]): D=60, D2=60, R=60, C=120, V=120; `sum × 2` rounded up to minutes unless a special formula/window applies):
  - C-F1-a / C-F1-b ([L153-L154]([MASKED])): `(60+60+120+120) × 2 = 720 s = 12 min` ✓
  - C-F2 ([L155]([MASKED])): `(60+120+120) × 2 = 600 s = 10 min` ✓
  - C-F3 ([L156]([MASKED])): `(60+60+120+120) × 2 = 720 s = 12 min` ✓
  - C-F4-i / C-F4-ii ([L157-L158]([MASKED])): `10 min` finite window; post-window diagnostic `5 min = 300 s = R60+C120+V120` ✓
  - C-F14 ([L159]([MASKED])): `(60+60+120) × 2 = 480 s = 8 min` ✓
  - C-F16 ([L160]([MASKED])): `(60+60+120+120) × 2 = 720 s = 12 min` ✓
  - C-F5 ([L166]([MASKED])): `2×300 + (120+120+60) = 900 s = 15 min` ✓
  - C-F6 ([L167]([MASKED])): `(30+15+120) × 2 = 330 s = 5.5 min → 6 min` ✓
  - C-F7-短 ([L168]([MASKED])): `(20+30+120) × 2 = 340 s = 5.67 min → 6 min` ✓
  - C-F7-長 ([L169]([MASKED])): `(180+150+120) × 2 = 900 s = 15 min` (conservatively retained per W8 §3.3) ✓
  - C-F8 / C-F9 ([L170-L171]([MASKED])): `~180 s × 2 = 360 s = 6 min` ✓
  - C-F12 ([L172]([MASKED])): `(120+300+300) × 2 = 1,440 s = 24 min` ✓
  - C-F15 ([L173]([MASKED])): `((30+120+600)+120) × 2 = 1,740 s = 29 min → 30 min` (explicitly rounded up conservatively) ✓
  - C-F10 ([L179]([MASKED])): `(48+120) × 2 = 336 s = 5.6 min → 6 min` ✓
  - C-F11-i / C-F11-ii ([L180-L181]([MASKED])): `~180 s × 2 = 360 s = 6 min` ✓

#### (3) Subject-version fixation consistency — **consistent** (with Minor bookkeeping/wording items)
- **Exact identifier match:** Character-by-character verification confirms exact agreement across [FREEZE-READY §5.2 L277-L279]([MASKED]), [freeze-manifest.json L136-L168]([MASKED]), and [subject-manifest-candidate.json L4-L33]([MASKED]) for: `agent_control_git_head` (`ca54e6c3b759beae1a8261c33b6a00d682a49fac`), all 7 `acl/*.py` SHA-256 values, `drills/exp-c/variant_periodic.py` (`8f3de85a...`), `variant_id` (`exp-c/periodic-reconcile/v1`), and `reconcile_period_sec` (`300`). (Note: Minor #3 below flags that two new W8b-2 driver scripts in `drills/exp-c/` were omitted from `harness_changes_since_candidate`, though subject files are unaffected.)
- **Separated-implementation consistency:** [§0.1 L28-L29]([MASKED]), [§2 C-F5 L166]([MASKED]), [§5 L257]([MASKED]), [§5.1-1 L265]([MASKED]), [§5.1-5 L269]([MASKED]), [§5.2 L277-L278]([MASKED]), [§6 L297]([MASKED]), and [§8 L322]([MASKED]) consistently state that no production ACL file is modified and that results of the periodic-reconcile added version will not be attributed to the deployed version as a whole or to Experiment B.
- **C-F5 M8 agreement with P:** [§2 L166]([MASKED]) derives `2 × 300 + 300 = 900 s = 15 min`, matching fixed `P = 300 s`.
- **§5.1-2 real-stack confirmation (Addendum + W8b-2 vs Reservation):**
  - [experiment-c-w8-verification-addendum-20261212.md]([MASKED]) evidences drop recovery at first 300 s cycle (`M3 = 299.77 s`, no duplicates) and non-interference on an already-finalized job, transparently noting both turns failed under `usageLimitExceeded`.
  - [experiment-c-w8b2-verification-20261212.md]([MASKED]) matches the pre-specified scope in [experiment-c-w8b2-reservation-20261212.md §3 L28-L31]([MASKED]) (executed earlier on 2026-12-12 after Step 0 quota probe `PROBE-OK-EXP-C` passed in ~21 s): (i) Trial 1 (`W8B2-C-F5-VARIANT`, [L27-L33]([MASKED])) recovers a dropped `turn/completed` on a normally completed FX-A turn (`M3 = 299.81 s`, `FXA-DONE` in `result_items`, receiver `saved=true`, `processed=1`, no duplicates); (ii) Trial 2 (`W8B2-RUNNING-NOINTERFERE`, [L35-L41]([MASKED])) spans a 300 s reconcile cycle while FX-B is `running` with zero false detection/interference, then completes via normal notification (`0.22 s` to ACK); (iii) Trial 2 simultaneously executes a clean end-to-end normal-turn shim pass-through run (66/66 events `forwarded`, post-H6/H7 fixes).
  - Neither [FREEZE-READY §5.1-2 L266]([MASKED]) nor [§5.2 L280]([MASKED]) exceeds what the Addendum and W8b-2 records actually show.

#### (4) Claim and scope consistency, canonical metrics, and freeze readiness — **consistent** (with Minor items; no Critical/Major blockers)
- **Scope agreement:** Single-VM boundary and C-F13 exclusion/Limitations ([FREEZE-READY §2 L187]([MASKED]), [mapping L42, L44, L60]([MASKED])), non-execution of compound faults ([FREEZE-READY §2 L189]([MASKED]), [mapping #21 L43]([MASKED])), T4b-onward exclusion ([FREEZE-READY §2 L190]([MASKED]), [mapping #16 L33]([MASKED])), and non-faulting of 3-Q / app-server SIGSTOP ([L191-L192]([MASKED])) all agree.
- **Canonical metric definitions & DD demotion:**
  - [DD L5]([MASKED]), [DD §3 L199]([MASKED]), [FREEZE-READY L13, §2 L113, §8 L325]([MASKED]), and [freeze-manifest.json L20-L24]([MASKED]) coherently demote DD to design history with no remaining definitional dependence on DD.
  - [FREEZE-READY §2 L115-L145]([MASKED]) self-consistently defines M1–M9, covers C-F14/F15/F16, fixes the T4a naming rule (J-C2: `inbox.received_at` only; [L124]([MASKED]), [L140]([MASKED])), incorporates §6's logical-duplication and M5 loss rules ([L141-L142]([MASKED])), and uses T1/T2/T3 univocally in every cell that depends on M3/M4 (with two Minor items noted in #1 and #2 below: C-F5/F8/F9 omitting M4 despite §0.5's shim-overhead rationale, and C-F5's T3 special note omitting an explicit field name).
- **W8 §7 items & §8 checklist vs header:** All six items in [W8 §7 L120-L125]([MASKED]) and [FREEZE-READY §7 L307-L312]([MASKED]) are resolved in FREEZE-READY. The [§8 checklist]([MASKED]) accurately leaves `AG 確認`, `時系列の開示`, `凍結宣言`, and `実行承認` unchecked, matching [L4]([MASKED]) and [freeze-manifest.json L177]([MASKED]).

---

### (c) Findings Ranked by Severity

**Critical:** None.  
**Major:** None.

**Minor (6 items — none blocks the freeze declaration; all can be fixed in a quick pre-declaration tidy-up or carried under post-freeze change management):**

1. **[Minor] M4 omitted from C-F5 / C-F8 / C-F9 metric columns despite §0.5 & C-F5 citing M4 shim-overhead subtraction**
   - **Location:** [FREEZE-READY §0.5 L65]([MASKED]) and [§2 C-F5 L166]([MASKED]) state that C-F5/F8/F9 use `(FX-A, シム pass-through)` controls so shim IPC overhead can be subtracted from **M4**. Yet **M4** does not appear in the `主指標／補助指標` column of C-F5 ([L166]([MASKED])), C-F8 ([L170]([MASKED])), or C-F9 ([L171]([MASKED])).
   - **Why Minor:** M4 is a descriptive disclosure metric with no pass/fail threshold ([L140]([MASKED])), the `(FX-A, シム pass-through)` control slots are already scheduled, and all underlying timestamps are logged regardless.
   - **Concrete fix:** Either add `M4` to the auxiliary metrics of C-F5/F8/F9 (if intended to be reported) or revise §0.5 L65 and §2 C-F5 L166 to state that the pass-through control matches apparatus configuration for M3/baseline comparison rather than M4 subtraction.

2. **[Minor] C-F5 `T3` special note conflicts with §2's "one meaning / one field" rule and leaves its recorded field unspecified**
   - **Location:** [FREEZE-READY §2 L117]([MASKED]) states that each timestamp symbol is uniquely fixed by its DB/log field and never given a second meaning, but [L132]([MASKED]) (and [L139]([MASKED]), [L166]([MASKED])) declares that C-F5's `T3` is "not the standard definition" ("標準定義（確定時刻）ではなく、「事後照合で照合が初めて成功した時刻」") without naming a recorded field—even though in practice periodic reconciliation commits finalization to `jobs.completed_at` (e.g., [Addendum L23]([MASKED]) shows `completed_at` at `17:35:10.80` vs the reconcile event log at `17:35:10.89`).
   - **Why Minor:** C-F5's M3 is `t_inject → acknowledged_at` (not using T3 as an endpoint), M4 is not listed in C-F5, and every cell that uses T1/T2/T3 for M3/M4 uses a single unambiguous meaning.
   - **Concrete fix:** Clarify in [L132]([MASKED]) and [L166]([MASKED]) that C-F5's `T3` uses the same recorded field (`jobs.completed_at`, committed when periodic reconciliation first succeeds) rather than saying it is not the standard definition.

3. **[Minor] `freeze-manifest.json` history conflation, stale top-level `refixation_2`, and missing W8b-2 driver scripts**
   - **Location:**
     - [freeze-manifest.json L79-L127]([MASKED]): `history[1]` carries `refixation_1`'s metadata (`event: "refixation_after_ag_confirmation"`, `fixed_at: "2026-12-12T17:46:50+09:00"`, first AG confirmation block) but contains `refixation_2`'s `documents` snapshot (including `ag_reconfirmation_fix_record`, `w8b2_reservation_record`, and `preregistration_canonical` SHA-256 `a22ef221...`, which did not exist at 17:46:50). Thus `refixation_1`'s document hashes were overwritten and `refixation_2` has no separate `history` entry or timestamp.
     - [L130-L134]([MASKED]): `refixation_2` remains at the top level stating in present tense that `"Major #2 ... remains OPEN"` and W8b-2 `"is reserved"`, directly contradicting top-level `refixation_3` ([L175-L185]([MASKED])).
     - [L146-L159, L169]([MASKED]): `subject.harness_changes_since_candidate` lists `drills/exp-c/w8b_driver.py` from W8b, but omits the two new scripts created for W8b-2 (`drills/exp-c/quota_probe.py` and `drills/exp-c/w8b2_driver.py`, per [W8b-2 L6]([MASKED])), and `subject.verification` ([L169]([MASKED])) was not updated for `refixation_3`.
   - **Why Minor:** Top-level `documents` (all 10 active SHA-256s), `subject` (git HEAD, 7 ACL hashes, `variant_periodic.py`, `P = 300`), `author_confirmations`, `t_cap`, and `refixation_3` are intact and consistent.
   - **Concrete fix:** Move `refixation_2` into `history` as its own entry (with its timestamp), note or restore `refixation_1`'s overwritten hashes in `history[1]`, and add `quota_probe.py` and `w8b2_driver.py` (with SHA-256s) to `harness_changes_since_candidate`.

4. **[Minor] Ambiguous `result_items` wording in W8b-2 §3 in tension with FREEZE-READY §1.1 / W8 §3.2**
   - **Location:** [experiment-c-w8b2-verification-20261212.md §3 L31]([MASKED]) states: `確定したジョブの result_items で FX-A の完了条件が成立（主：最終 agentMessage に FXA-DONE、副次：シェル出力 FXA-SHELL-OUT も記録）`, whereas [FREEZE-READY §1.1 L95]([MASKED]) and [W8 §3.2 L55]([MASKED]) state that `store.result_items` retains only the final `agentMessage` and never `commandExecution` shell output (which is checked in `rollout`).
   - **Why Minor:** Does not affect the core confirmation that the normal turn completed, recovered via periodic reconcile (`M3 = 299.81 s`), and persisted to the receiver.
   - **Concrete fix:** Clarify in W8b-2 L31 whether `FXA-SHELL-OUT` was observed in `rollout` (matching §1.1) or whether periodic reconciliation's `thread/read` path stores `commandExecution` items in `result_items` differently from live notifications, and explicitly note receiver-side payload equality for `FXA-DONE`.

5. **[Minor] Unscheduled cancellation tracking for obsolete cron job `expc-w8b2-recovery-run`**
   - **Location:** [W8b-2 §5 L47]([MASKED]) states that the one-shot cron job `expc-w8b2-recovery-run` (scheduled for `2026-12-13 09:30 JST` per [reservation §2 L19-L20]([MASKED])) will be cancelled on the freeze-procedure side (`凍結手続きの側で取り消す`), but neither [FREEZE-READY §8]([MASKED]) nor [freeze-manifest.json]([MASKED]) records or checklists its cancellation.
   - **Why Minor:** Operational housekeeping only; does not affect the frozen protocol.
   - **Concrete fix:** Cancel `expc-w8b2-recovery-run` before `2026-12-13 09:30 JST` and note the cancellation in the freeze declaration document.

6. **[Minor] Minor cross-reference & hygiene residues across documents**
   - **Locations:**
     - [FREEZE-READY L15]([MASKED]) (Inputs list) and [§8 L320]([MASKED]) (`実装の完了` checkbox) still cite only `W8 追補` for §5.1-2, omitting `experiment-c-w8b2-verification-20261212.md` (and L15 omits `experiment-c-w8b2-reservation-20261212.md`), even though §5.1-2 and §5.2 rely on W8b-2.
     - [mapping §1 L18, L33]([MASKED]) retain DD's section number (`§3 遅延指標の源泉（DD §2.4 末尾）`) without noting that canonical metric definitions now live in FREEZE-READY §2.
     - [FREEZE-READY §6 L297]([MASKED]) still says `原稿・DD への記載事項` despite DD being demoted and W9 dropped; [§5 L261]([MASKED]) says `改修前の版` instead of `追加前の版` (as in [§5.1-5 L269]([MASKED])).
     - Operational reminder: [FREEZE-READY §2 L133]([MASKED]) transparently documents that the frozen harness `drills/exp-c/metrics.py` labels `jobs.completed_at` as `"T2"` (canonical `T3`); downstream aggregation scripts must enforce this mapping without fail.
   - **Concrete fix:** Update L15, L261, L297, and L320 in FREEZE-READY (and optionally L18/L33 in the mapping table) if a pre-declaration sweep is done, or note them in the freeze declaration / change log.

---

### (d) Explicit List of What I Did NOT Check

1. **No code execution, hash recomputation, or git inspection:** Did not run any commands, recompute any file SHA-256 values on disk (neither the 10 fixed documents, nor the 7 `acl/` files, nor `variant_periodic.py`, nor the harness files), or inspect `git log` / `git diff` in `[MASKED]` (including the claim in [freeze-manifest.json L169]([MASKED]) that commit `95360b6b71b94279f8917b4691ce077cb4b740bb` touched only `MEMORY.md` and left `acl/` unchanged).
2. **Source code and tests not inspected:** Did not read any Python source in `acl/` or `drills/exp-c/` (including `variant_periodic.py`, `metrics.py`'s `"T2"` → `jobs.completed_at` implementation claimed in §2 L133, `injectors.py`, `shim_launcher.py`, `quota_probe.py`, `w8b2_driver.py`, or the 56 unit tests).
3. **Primary run artifacts not inspected:** Did not inspect `[MASKED]`, `w8b-20261212/`, `w8b2-20261212/`, or `quota-probe-20261212/` (raw `ledger.jsonl`, shim logs, rollout files, or receiver DB rows).
4. **Referenced documents outside the working directory not read:**
   - `protocol/decision-experiment-c-freeze-items-20261212.md`
   - `protocol/experiment-c-freeze-timeline-record-20261212.md` and `protocol/partial-output-viewing-record-20261212.md`
   - `protocol/experiment-c-redesign-plan-20261212.md` (cited for C-F14/F15/F16 addition rationales and the metric applicability matrix)
   - `protocol/experiment-protocol-v3-draft.md` (§3.1, §3.5, §5.9, §6.3, §6.4)
   - `protocol/experiment-c-decision-pack-20261212.md`, `protocol/gpt-audit-jc-result-20261212.md`, `protocol/experiment-c-preregistration-openpoints-20261212.md`, `protocol/experiment-c-preparation-20261211.md`
   - Prior AG confirmation/reconfirmation reports and fix records (`ag-exp-c-freeze-*.md`)
   - Upstream incident archive sources (`AGENTS.md`, `MEMORY.md`, `ALIGNMENT_SYNTHESIS`, `rule-cause-linkage.md`, `phaseb-owner-directive-20261130.md`, `step03-completion-report.md`).
5. **Live scheduler state not checked:** Did not verify whether the scheduled cron job `expc-w8b2-recovery-run` has been cancelled.
6. **No full design review:** Did not evaluate experimental power, fixture validity, or architectural design choices outside cross-document consistency.
