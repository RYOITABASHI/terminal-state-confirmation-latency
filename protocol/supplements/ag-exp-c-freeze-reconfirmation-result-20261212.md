# AG 独立確認（再確認）結果 — 実験C 事前登録の凍結前確認（2026-12-12）

実施：2026-12-12 17:49〜17:55（JST）。統括が AG 独立確認の raised（Critical 1／Major 3／Minor 6）への修正を完了し、版＋表＋正本を再固定した後に、同じブラインド手順で再確認を実施した記録。
確認者：AG（Antigravity／Gemini 系の独立レビュー席）。依頼は文書突合のみ（tasks (1)〜(4)）。他席の評価・推奨・前回の確認結果は渡していない（ブラインド）。
発注経路：VM `[MASKED]` → 常駐 agy ACP デーモン。cwd＝再確認パケットディレクトリ。
依頼文：`[MASKED]`。出力生データ：同 `review-output.txt`（33,996 バイト、SHA-256 `7961364160219fabeebce30903fc8fba069b738246621ac04835ecf7af2683c6`、所要365.2秒）。

## 統括側の記録（判定と扱い）

- **AG の判定：not freeze-ready（凍結不可）。Critical は0件に解消したが、新規の Major が2件 raised され、Minor 6件が残った。**
- 項目別判定：(1) 対応表＝**consistent**、(2) 算術＝**consistent**（全19セルの M8 導出を AG が検算し一致）、(3) 被検体版固定＝**inconsistent**（識別子・ハッシュ・分離実装の記述は完全一致を確認。§5.1-2 の確認証跡の十分性のみ inconsistent）、(4) 主張と範囲＝**inconsistent**。
- **新規 Major #1**：正本化した §2 の定義節に T1／T2／標準の T3 の定義が無く、T2 が3通りに矛盾する（rollout のターン終端時刻／「確定時刻」／「配信開始」＝completed_at）。M3・M4 が10セルで機械的に曖昧になる。文書のみの修正で解消可能。
- **新規 Major #2**：§5.1-2 の実スタック確認（W8 追補）が利用上限で失敗したターンのみで成立しており、(i) 正常完了したジョブの result_items を照合が回収・保存する経路（C-F5 の本来のシナリオ）、(ii) 実行中ジョブへの周期発動の無干渉（誤検出なし）、(iii) H6／H7 修正後のシム経由の正常ターンの完走、のいずれも未検証のまま「機構はターンの成否に依存しない」と §5.1-2 が主張し §5.2 が留保を欠くのは過大主張である。AG の推奨する解消策は、クォータ回復後に正常ターンで W8b-2 を2試行実施すること（代替は、過大主張の文面撤回＋未検証事項の明示＋著者の明示的な waiver 受諾）。
- **統括の扱い：凍結宣言は行わない。** freeze-manifest は再固定時点（2026-12-12 17:46）の一組固定の記録として保全する。残件は Major #1（文書修正）と Major #2（クォータ回復後の W8b-2 実施、または著者 waiver の判断）であり、いずれも次の統括判断を要する。本書の後段に AG の出力全文を無編集で収録する。

---

## AG 出力全文（無編集）

### (a) Overall Verdict

**Verdict: `not freeze-ready`**

**Single strongest reason:** The canonical metric specification in [experiment-c-preregistration-FREEZE-READY-20261212.md]([MASKED]) (§2) never defines `T1`/`T2`/`T3` and assigns `T2` **three mutually incompatible meanings** across §2 and W8 §3.3—rollout turn-completion time (preceding `T3 = jobs.completed_at`), controller finalization time (`T2（確定時刻）`), and delivery start / `completed_at` (`T2（配信開始）` / `T2＝completed_at`)—leaving primary metrics M3 and M4 mechanically ambiguous across 10 condition cells. In addition, the §5.1-2 pre-fixation real-stack confirmation of the periodic-reconcile variant ([experiment-c-w8-verification-addendum-20261212.md]([MASKED])) ran exclusively under `usageLimitExceeded` failed turns, leaving completed-job `result_items` recovery and in-flight non-interference unverified while §5.1-2 overstates outcome-independence.

---

### (b) Task-by-Task Judgments

#### (1) Mapping completeness and classification validity — **consistent** *(with minor citation notes)*
- **Source counts and ID existence (verified independently):**
  - Source file 1 ([incident-list-initial-20261130.md]([MASKED])) enumerates **16** unique IDs in its heading (L6–L11) but contains only **14** table rows (L15–L28), omitting rows for `INC-20261125-04` and `INC-20261129-05`. The string `"14件"` does not appear in source file 1; it originates in DD ([experiment-c-design-DRAFT-20261211.md]([MASKED]), L62, L187–L189, L283). The mapping table ([experiment-c-incident-mapping-20261212.md]([MASKED]), L67) accurately diagnoses this heading-vs-table discrepancy and the origin of the `"14件"` label.
  - Source file 2 ([incidents-20261130-device-recovery.md]([MASKED])) contains **6** IDs (`INC-20261130-02` through `-07`).
  - All 22 IDs in [experiment-c-incident-mapping-20261212.md]([MASKED]) (#1–#16 from SF1, #17–#22 from SF2) exist verbatim in the two source files with no duplicates or omissions.
- **Classification support and exclusion validity:**
  - Every row's classification matches the cited text in [experiment-c-design-DRAFT-20261211.md]([MASKED]) (§2.2) and [L181–L193]([MASKED]) (§2.4): 3 `fault 対応` (`INC-20261125-01` → C-F5; `INC-20261130-05` → C-F13; `INC-20261130-07` → C-F4 + C-F13), 4 `構造のみ対応` (`INC-20261130-02/-03` → C-F5; `-04` → C-F12; `-06` → multi-fault observation perspective), 2 `源泉（遅延指標）` (`INC-20261115-01`, `INC-20261130-01`), and 13 `除外` (#2, #3, #5–#15, all human-process, deployment/safety-ops, or Android VD-boundary events outside ACL's recovery layer, consistent with the DD §2.1 selection rule).
  - For faults absent from DD (C-F14, C-F15, C-F16), [experiment-c-incident-mapping-20261212.md]([MASKED]) correctly distinguishes their source from DD §2.2, pointing to `experiment-c-redesign-plan-20261212.md` (not in this packet) and FREEZE-READY §2 (though FREEZE-READY §2 states their test mechanism rather than an explicit population-addition rationale; see Minor #6).
- **C-F13 handling:** Both `INC-20261130-05` (#20, L42) and `INC-20261130-07` (#22, L44) are consistently classified as mapped to C-F13 (`実施しない fault`), with §3 (L50, L60) accurately distinguishing #20 (mapped *only* to unexecuted C-F13) from #22 (mapped to executed C-F4 as well as unexecuted C-F13), matching FREEZE-READY §2 対象外 ([L167]([MASKED])).

#### (2) Arithmetic consistency — **consistent** *(with minor formula-rule notes)*
- **Population and slot counts:**
  - `16 + 6 = 22` agrees across [experiment-c-incident-mapping-20261212.md]([MASKED]) (L6, L14, L35, L55: `3+4+2+13=22`), [experiment-c-preregistration-FREEZE-READY-20261212.md]([MASKED]) (§8 L303), [experiment-c-w8-verification-20261212.md]([MASKED]) (§5 L95), and [freeze-manifest.json]([MASKED]) (`incident_mapping_22`).
  - Executed faults/cells/slots in FREEZE-READY §2 ([L133–L161]([MASKED])): Group 1 = 6 faults / 8 cells (40 slots), Group 2 = 7 faults / 8 cells (40 slots), Group 3 = 2 faults / 3 cells (15 slots) → **15 faults, 19 cells, 95 fault trials**. Controls (§1.2 [L99]([MASKED])): 5 pairs × 5 waves = **25 controls**. Total = **120 slots** (24 slots/wave × 5 waves, §4 [L219]([MASKED])). Retry cap (§3.1 [L211]([MASKED]), §4 L219): `120 + 19 = 139` (controls excluded from retry). Agrees with §3 ([L180–L199]([MASKED])), §8 (L303), and mapping §3 ([L59–L61]([MASKED])). `freeze-manifest.json` does not restate slot counts; `T_cap = 18 h` (`12 h × 1.5`) agrees between FREEZE-READY §4.1 ([L225]([MASKED])) and [freeze-manifest.json]([MASKED]). (Clopper–Pearson 5/5 lower bounds in §3.1 L213—47.8% two-sided, 54.9% one-sided—are also arithmetically exact.)
- **Per-fault M8 derivations (all 19 cells in FREEZE-READY §2, L133–L161):**
  - C-F1-a / C-F1-b (L133–134), C-F3 (L136), C-F16 (L140): `(60+60+120+120)×2 = 720 s = 12 min` ✓
  - C-F2 (L135): `(60+120+120)×2 = 600 s = 10 min` ✓
  - C-F4-i / C-F4-ii (L137–138): explicit `10 min` finite window; secondary diagnostic window `5 min = 300 s = 60+120+120` ✓
  - C-F14 (L139): `(60+60+120)×2 = 480 s = 8 min` ✓
  - C-F5 (L146): `2×300 + (120+120+60) = 900 s = 15 min` ✓
  - C-F6 (L147): `(30+15+120)×2 = 330 s → ceil = 6 min` ✓
  - C-F7-短 (L148): `(20+30+120)×2 = 340 s → ceil = 6 min` ✓
  - C-F7-長 (L149): `(180+150+120)×2 = 900 s = 15 min` ✓
  - C-F8 (L150), C-F9 (L151), C-F11-i / C-F11-ii (L160–161): `(~60+120)×2 = 360 s = 6 min` ✓ *(minor: 60 s finalization budget not listed in §0.3)*
  - C-F12 (L152): `(120+300+300)×2 = 1,440 s = 24 min` ✓
  - C-F15 (L153): `(30+120+600+120)×2 = 1,740 s = 29 min`, explicitly rounded conservatively to `30 min (1,800 s)` *(minor deviation of +1 min from literal §0.3 ceiling-to-minute rule; see Minor #5)*
  - C-F10 (L159): `(48+120)×2 = 336 s → ceil = 6 min` ✓

#### (3) Subject-version fixation consistency — **inconsistent** *(hashes and framing consistent; §5.1-2 verification evidence inadequate)*
- **Identifiers and hashes (exact character-by-character match):**
  - `agent_control_git_head` = `ca54e6c3b759beae1a8261c33b6a00d682a49fac`, `variant_id` = `exp-c/periodic-reconcile/v1`, `reconcile_period_sec` = `300`, all 7 ACL file SHA-256 digests (`acl/appserver.py`, `controller.py`, `daemon.py`, `receiver.py`, `receiver_daemon.py`, `store.py`, `supervisor.py`), and `drills/exp-c/variant_periodic.py` SHA-256 (`8f3de85a...9c87b`) match identically across [FREEZE-READY §5.2]([MASKED]), [freeze-manifest.json]([MASKED]), and [subject-manifest-candidate.json]([MASKED]).
  - Post-candidate harness changes (`injectors.py` H6 fix, `shim_launcher.py` H7 `+x` with identical SHA-256, new `w8b_driver.py`) are coherently tracked in [freeze-manifest.json]([MASKED]) and match [W8 addendum §4]([MASKED]).
- **Separated-implementation framing and P agreement:**
  - [FREEZE-READY §0.1]([MASKED]), [§5]([MASKED]), [§6]([MASKED]), and [§8]([MASKED]) consistently describe the subject as a separated-implementation subclass (`variant_periodic.py`, no production file modified) and explicitly prohibit attributing added-version results to the deployed B3 version as a whole.
  - §2 C-F5 ([L146]([MASKED])) uses `P = 300 s` → `2×300 + 300 = 900 s = 15 min`, matching §5.1-2, §5.2, and `freeze-manifest.json`.
- **§5.1-2 pre-fixation confirmation (inconsistent / inadequate):**
  - Both W8b trials ([W8 addendum §1–§3]([MASKED])) failed immediately with `usageLimitExceeded` (`turn_status=failed`, `usage_limited`). Consequently, W8b did **not** verify (i) periodic `reconcile()` recovering and persisting a *completed* job's `result_items` payload (C-F5's actual scenario, FREEZE-READY §2 L146: `ジョブ自体は正常に完了させる`, and M5), (ii) non-interference / absence of false detection when a periodic tick fires on an *in-flight* job (Trial B only checked a finalized job), or (iii) end-to-end normal-turn shim operation after the H6/H7 fixes (required by §8 [L300]([MASKED])). Both addendum §1 (L18) and FREEZE-READY §5.1-2 ([L246]([MASKED])) overstate that the mechanism is independent of turn success/failure, and §5.2 ([L260]([MASKED])) omits the caveat altogether. (See Major #2.)

#### (4) Claim and scope consistency, and freeze readiness — **inconsistent**
- **Scope vs. mapping (consistent):** Single-VM confinement, C-F13 non-execution + Limitations, compound-fault exclusion, post-T4b exclusion, 3-Q non-injection, and C-F16 Controller-only scope all agree between [experiment-c-incident-mapping-20261212.md]([MASKED]) and [FREEZE-READY §2 対象外]([MASKED]).
- **DD demotion & canonical metric definitions (inconsistent):**
  - DD demotion itself is coherent across [DD L5, L199]([MASKED]), [FREEZE-READY L13, L113, §8 L305]([MASKED]), and [freeze-manifest.json L16–L20]([MASKED]). T4a naming (L120) is followed consistently across FREEZE-READY, and §6's 3-layer duplication rule is integrated into §0.2 and §2 M6 (with one minor terminology slip in C-F8 L150).
  - **However**, FREEZE-READY §2 is **not** self-consistent or complete: `T1`, `T2`, and standard `T3` are omitted from the canonical definitions table ([L115–L126]([MASKED])), and `T2` is given three conflicting definitions across §2 and W8 §3.3 (Major #1). Furthermore, §0.5 ([L65]([MASKED])) and C-F5's control column ([L146]([MASKED])) state that pass-through controls are used to subtract shim overhead from M4 for C-F5/F8/F9, yet M4 is completely absent from the metric columns of C-F5, C-F8, and C-F9 (Minor #3).
- **W8 §7 / §8 checklist vs. header:** All W8 §7 document items (FX-C observation paths, C-F7-long mechanism note, C-F12 mechanism note, DD demotion/T4a, incident count diagnosis) have been incorporated into FREEZE-READY and the mapping table, and §8's checked vs. unchecked items (`[ ] AG 確認`, `[ ] 時系列の開示`, `[ ] 凍結宣言`, `[ ] 実行承認`) align with the header's "not yet frozen" state—except that `[x] 実装の完了` (§8 [L300]([MASKED])) overclaims satisfaction of post-change re-verification after W8b's H6/H7 shim fixes (see Major #2), and several pre-W8 future-tense statements remain unedited (Minor #6).

---

### (c) Findings Ranked by Severity

#### Critical
None.

#### Major *(block the freeze declaration; must be resolved before freezing)*

1. **[Major #1 — Blocks Freeze] Undefined `T1`/`T2`/`T3` in canonical §2 definitions and three-way contradiction in the meaning of `T2`**
   - **Locations:**
     - [FREEZE-READY §2 指標の定義 (L115–L126)]([MASKED]): defines `T4a` and C-F5's `T3`, but omits definitions of `T1`, `T2`, and standard `T3`.
     - [FREEZE-READY §2 C-F1-a (L133)]([MASKED]), [C-F3 (L136)]([MASKED]), [C-F11-i (L160)]([MASKED]): treat `T2` as execution-side rollout turn termination (unidentifiable for interrupted turns) and `T3` as `jobs.completed_at` (matching [DD §1.2 L39]([MASKED])).
     - [FREEZE-READY §2 M4 (L120)]([MASKED]) and [§2 C-F12 (L152)]([MASKED]): call `T2` **`T2（確定時刻）`** (colliding with `T3 = jobs.completed_at`, which would collapse `T2→T3` to zero).
     - [FREEZE-READY §2 C-F6 (L147)]([MASKED]) (and C-F7-短/長 L148–L149, C-F15 L153): call `T2` **`T2（配信開始）`**, and [W8 §3.3 (L60)]([MASKED]) literally computes C-F7 using **`T2＝completed_at`** (= `T3`).
   - **Concrete fix:** Add a canonical timestamp-anchor table (`T1`, `T2`, `T3`, `T4a`, `acknowledged_at`, `t_inject`) to FREEZE-READY §2; replace `T2（確定時刻）` in M4 (L120) and C-F12 (L152) with the exact execution-side rollout terminal timestamp (`T2（実行側終端時刻）`, specifying the rollout field for failed turns); and unambiguously align C-F6/C-F7/C-F15's M3 start anchor (either `T3 = jobs.completed_at` / delivery start—updating L119 and L147–L149, L153—or `T2` = rollout termination, removing `T2（配信開始）` and noting the W8 §3.3 difference).

2. **[Major #2 — Blocks Freeze] §5.1-2 pre-fixation real-stack confirmation relies exclusively on `usageLimitExceeded` failed turns and overstates outcome-independence**
   - **Locations:** [W8 addendum §1 (L18), §2 (L24), §3 (L29–L31), §4 (L40–L43)]([MASKED]); [FREEZE-READY §5.1-2 (L246)]([MASKED]), [§5.2 (L260)]([MASKED]), [§8 (L300)]([MASKED]).
   - **Why it blocks:** Both W8b runs terminated in ~1 s as `usage_limited / turn_status=failed`. This never exercised (a) periodic `reconcile()` extracting and persisting a *completed* turn's `result_items` payload after a dropped `turn/completed` (the actual C-F5/M5 path), (b) non-interference / zero false detection when a periodic tick fires while a job is *in-flight* (Trial B only observed a tick after finalization), or (c) normal-turn end-to-end shim operation after the H6 (`injectors.py`, shared across C-F5/F8/F9) and H7 (`shim_launcher.py`) fixes, despite §8 L300 checking off post-change re-verification. Saying `機構はターンの成否に依存しない` in §5.1-2 (and omitting the caveat in §5.2) overstates what was actually verified.
   - **Concrete fix:** *(Preferred)* Once quota resets, run a 2-trial W8b-2 confirmation on normal turns: (1) FX-A C-F5 drop verifying completed `FXA-DONE` payload persistence via periodic reconcile, and (2) an active-job / post-completion control verifying non-interference across a reconcile tick (or at minimum normal FX-A pass-through + C-F8/F9 shim verification after H6/H7), then update the addendum and §5.1-2/§5.2. *(Alternative, only with explicit author sign-off)* Withdraw the overclaimed "outcome-independent" sentence in addendum §1 and FREEZE-READY §5.1-2, surface the caveat in §5.2, explicitly note that completed-payload periodic recovery, in-flight non-interference, and post-H6/H7 normal shim completion remain unverified pre-freeze, and record explicit author acceptance of that waiver.

#### Minor *(can be fixed alongside Major items or carried under post-freeze change management)*

3. **[Minor] M4 omission in C-F5, C-F8, and C-F9 metric columns contradicts §0.5 and C-F5's control column**
   - **Locations:** [FREEZE-READY §0.5 (L65)]([MASKED]) and [§2 C-F5 (L146)]([MASKED]) state that pass-through controls are used to subtract shim IPC overhead from M4 for C-F5/F8/F9, yet M4 is omitted from the 主指標／補助指標 column of [C-F5 (L146)]([MASKED]), [C-F8 (L150)]([MASKED]), and [C-F9 (L151)]([MASKED]).
   - **Concrete fix:** Either add `M4` to 補助指標 (or 主指標 for C-F5) in §2 for C-F5/F8/F9, or revise §0.5 L65 and C-F5 L146 to specify the exact metric (e.g., M3) from which shim overhead is subtracted.

4. **[Minor] C-F8 pass criterion re-introduces `二重配信` inside `論理的重複`, conflicting with §6's 3-layer separation**
   - **Locations:** [FREEZE-READY §2 C-F8 (L150)]([MASKED]) (`結果の二重処理・二重配信・二重保存（論理的重複）が無く`) vs. [§6 (L267–L273)]([MASKED]) and [§2 M6 (L122)]([MASKED]).
   - **Concrete fix:** Replace `結果の二重処理・二重配信・二重保存（論理的重複）` with `論理的重複（§6 の定義：受信側の二重処理・jobs 行の複数化・同一ジョブの重複実行）`.

5. **[Minor] Minor M8 derivation-rule deviations in C-F15 (+1 min rounding) and C-F8/F9/F11 (unlisted 60 s finalization budget)**
   - **Locations:** [FREEZE-READY §0.3 (L37)]([MASKED]), [§2 C-F15 (L153)]([MASKED]) (`1,740秒（29分）` rounded up to `30分`, plus 3×15 s send timeouts omitted unlike C-F6), and [§2 C-F8/F9/F11 (L150–151, L160–161)]([MASKED]) (`秒オーダー＋V120＝約180秒` implies an unlisted 60 s finalization budget).
   - **Concrete fix:** Note C-F15's conservative 30-min rounding as an explicit exception in §0.3/C-F15 and state the 60 s conservative finalization budget explicitly in §0.3 or C-F8/F9/F11.

6. **[Minor] Stale pre-W8 / pre-demotion text and ambiguous internal section pointers**
   - **Locations:**
     - [FREEZE-READY §1 (L73)]([MASKED]) (`実験B 完了後の W4 動作確認に属する`), [§1.1 (L93)]([MASKED]) (`W4 の実装事項であり`), [§2 C-F5 (L146)]([MASKED]) (`(a) 純粋形へ切り替わる場合も`), [§2 C-F7-短 (L148)]([MASKED]) (`W8 の動作確認ランで機構を事前確認する`), [§6 (L277)]([MASKED]) (`原稿・DD への記載事項`), [§7 (L283)]([MASKED]) (`次は残作業として明示し、いずれも実験B 完了後に置く` despite all 6 rows being `解消済み`).
     - [incident-mapping L18, L33]([MASKED]) (`§3 遅延指標` refers to demoted DD §3, whereas metrics are FREEZE-READY §2), [L67]([MASKED]) (references non-existent `§0`), and [L59]([MASKED]) (cites FREEZE-READY §2 for C-F14/F15/F16 addition rationales, though FREEZE-READY §2 only states their test mechanism/goal).
     - [W8 verification §5 (iv) (L97)]([MASKED]) still says W9 DD rewrite is `未実施` / freeze prerequisite without cross-referencing the 2026-12-12 resolution note added in [§7-4 (L123)]([MASKED]).
   - **Concrete fix:** Clean up the stale future-tense clauses in FREEZE-READY, update `§3` → `FREEZE-READY §2（旧 DD §3）` and `§0` → `冒頭` in the mapping table, and add a brief `→ §7-4 参照` note to W8 §5 (iv).

7. **[Minor] Unexplained 90 ms timestamp inversion in W8 addendum §2 prose**
   - **Location:** [W8 addendum §2 (L23)]([MASKED]): `定期照合の第1周期が 17:35:10.89 に発動し、同一秒内に確定（completed_at 17:35:10.80）・配信・ACK（17:35:10.95）まで完結`.
   - **Concrete fix:** Clarify that `17:35:10.89` is the post-call event-log timestamp of the periodic reconcile tick (after `reconcile()` set `completed_at = 17:35:10.80`), so the ordering does not appear inverted.

8. **[Minor] Normatively referenced external documents (`protocol v3`, `redesign-plan`) and `agent-control` HEAD advancement note**
   - **Locations:** [freeze-manifest.json]([MASKED]) does not pin SHA-256 digests for `experiment-protocol-v3-draft.md` (§3.1, §5.9, §6.4 normatively incorporated by FREEZE-READY) or `experiment-c-redesign-plan-20261212.md` (§1.5 metric matrix and C-F14/F15/F16 addition rationales); [freeze-manifest.json L108]([MASKED]) notes the live `agent-control` HEAD moved to `95360b6b...` (`MEMORY.md` only), which is not mentioned in FREEZE-READY §5.2.
   - **Concrete fix:** Record the SHA-256 (or independent freeze commit) of `experiment-protocol-v3-draft.md` and `experiment-c-redesign-plan-20261212.md` in `freeze-manifest.json`, and optionally note the non-ACL `MEMORY.md` commit in §5.2.

---

### (d) What Was NOT Checked

- **On-disk cryptographic hash verification:** No code or shell commands were executed; I did **not** recompute SHA-256 digests of any markdown, JSON, ACL, or harness files against disk.
- **Subject and harness source code / git repository state:** I did **not** inspect `[MASKED]`, `drills/exp-c/*.py` (including `variant_periodic.py`, `injectors.py`, `cells.py`, `metrics.py`, `shim_launcher.py`), unit tests (56 tests claimed passing), or git commit history (`ca54e6c3...` vs. `95360b6b...` touching only `MEMORY.md`).
- **Primary run artifacts:** I did **not** inspect `[MASKED]` or `[MASKED]` (`ledger.jsonl`, `w8-analysis.jsonl`, `w8b-analysis.jsonl`, shim/driver logs, or rollout files).
- **Documents outside the working directory:** I did **not** read any of the following referenced documents:
  - `protocol/decision-experiment-c-freeze-items-20261212.md`
  - `protocol/ag-exp-c-freeze-confirmation-result-20261212.md`
  - `protocol/ag-exp-c-freeze-fix-record-20261212.md`
  - `protocol/experiment-c-freeze-timeline-record-20261212.md`
  - `protocol/partial-output-viewing-record-20261212.md`
  - `protocol/experiment-c-redesign-plan-20261212.md`
  - `protocol/experiment-c-decision-pack-20261212.md`
  - `protocol/gpt-audit-jc-result-20261212.md`
  - `protocol/experiment-c-preregistration-openpoints-20261212.md`
  - `protocol/experiment-c-preparation-20261211.md`
  - `protocol/experiment-protocol-v3-draft.md`
  - `protocol/experiment-protocol-v2-draft.md`
  - `protocol/repo-audit-20261211.md`, `[MASKED]`, and Experiment B documents/records.
- **Upstream claims:** Consequently, I did **not** independently verify the exact wording of the author decisions, the freeze-timeline diff relative to 2026-12-12 03:15 JST, the absence of `"0/5"` or retracted `H1` outside the 9 working-directory files, or the C-F14/F15/F16 addition rationales in `experiment-c-redesign-plan-20261212.md`.
