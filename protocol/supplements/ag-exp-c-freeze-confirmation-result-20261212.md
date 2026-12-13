# AG 独立確認結果：実験C 事前登録の凍結前確認（版・表・正本の整合）（2026-12-12）

実施：2026-12-12（統括実行担当が発注・回収）。実験C の凍結宣言に先立ち、著者確認2点（2026-12-12 17:04、決定記録 `protocol/decision-experiment-c-freeze-items-20261212.md`）を反映した事前登録表（FREEZE-READY）と、被検体版＋対応表の一組固定（`[MASKED]`）について、AG が版・表・正本の整合を独立に確認したもの。AG には他席の評価・推奨を見せていない（ブラインド）。

- 発注経路：VM `agy_call.py` → 常駐 agy ACP デーモン、cwd＝確認パケットディレクトリ。認証エラーなし（elapsed 362.2秒、stopReason=end_turn）
- パケット：`[MASKED]`（FREEZE-READY、対応表、freeze-manifest、被検体マニフェスト候補、W8 検証記録、DD、源泉ファイル2件。MANIFEST.md にハッシュ記録）
- 依頼文：`[MASKED]`、出力の生データ：`[MASKED]`（44,168 バイト、SHA-256 `90889a8084308460f224fb9daa1778b46f1101303eb0237b0ccec4de54ded501`）
- 本書の後段に AG 出力の全文を無編集で収録する。前段は統括側の要約であり、判定と指摘の正本は全文側である

## 判定

**not freeze-ready**（凍結不可）

AG の挙げた最強の理由（要約）：凍結マニフェストにハッシュ済みの正本（FREEZE-READY）が、未書き直しの v2 設計草案（DD）§3 を指標 M1〜M9 の定義の正本と指定しているが、DD §3 は FREEZE-READY と直接矛盾する（M6 の合格規則、M1 の回復規則への参照、C-F14／F15／F16 の欠落、J-C2 の T4a 別名の未了）。DD は freeze-manifest に含まれておらず、FREEZE-READY §8 自身が DD の書き直しを凍結前の前提としている。あわせて、W8 の検証所見（§1.1・§2 の観測可能性と機構記述に関わるもの）が FREEZE-READY に未反映であり、§5.1-2 が固定の前提とする W6 変種の実スタック確認が未実施である。

## 項目別の確認判定（AG の判定）

| 項目 | 判定 | 備考 |
|---|---|---|
| (1) 対応表の網羅性と対応づけの妥当性 | **inconsistent** | 22件の ID は源泉と1対1で一致し、各行の分類は DD §2.2／§2.4 の引用と一致。C-F13 への対応づけ（INC-20261130-05／-07）も実質的に整合。ただし対応表 §3 が「C-F14／F15／F16 の追加理由は DD §2.2 の各 fault 項に明記」と虚偽の記述をしている（DD §2.2 は C-F13 までしかない）ことが Major。また源泉ファイル1の「14件」ラベルの所在の診断が正確でない（ラベルは源泉ではなく DD 側にあり、源泉側の実 discrepancy は見出し16 ID に対し表が14行で INC-20261125-04／INC-20261129-05 を欠くこと） |
| (2) 算術の整合 | **inconsistent** | 母集団 16＋6＝22、15 fault・19セル、95＋25＝120枠、上限139 は FREEZE-READY と対応表で一致。ただし Minor の不整合4件：C-F15 の M8 算術誤り（1,740秒＝29分ちょうどを30分と記載）、(FX-B, シム pass-through) 対照5枠に対応する fault セルが存在しない孤児対照、対照スロットの再試行上限の帰属が未規定、未書き直し DD の旧数値（20件・13 fault・65〜75枠）の残存 |
| (3) 被検体版の固定の整合 | **inconsistent** | 版識別子・全ハッシュ・P＝300秒・§2 C-F5 の M8 導出は全資料で文字どおり一致し、既配備版への帰属ガードも適切に記載されている。ただし Major：§5.1-2 が固定の前提とする「通知欠落時の照合動作と副作用の確認」が実スタックで未実施（W8 記録が明示）。Minor：決定前の残存文言（「改訂版／改修版」の呼称、P の将来形記述、§5 の旧 §5.1-1 引用） |
| (4) 主張と範囲の整合・凍結の可否 | **inconsistent** | 範囲（同一 VM 内、C-F13 不実施と Limitations 明記、複合障害の不実施等）は対応表と一致。ただし Critical 1件（DD の正本指定と未書き直し）と Major 2件（W8 所見の未反映、§5.1-2 の未実施）により凍結不可。§8 チェックリストも「実装の完了」「v3 整合の確認」が実質未完 |

## 指摘の一覧（AG の severity 分類）

- **Critical（凍結ブロッカー）1件**：#1 未書き直しの v2 DD を M1〜M9 の正本と指定し、DD が FREEZE-READY と矛盾する。DD は freeze-manifest に未収録で、その書き直しは §8 の凍結前提。修正案は (a) W9 の DD 書き直し（v3・R7 準拠、T4a 別名、M1〜M9 の整合）を完了して DD を freeze-manifest に加える、または (b) M1〜M9 の完全な定義を FREEZE-READY 本体へ取り込み、DD を非正本の歴史的入力へ降格する、のいずれか
- **Major（凍結ブロッカー）3件**：#2 W8 所見（§7 項目1〜3：FX-C／FX-A／FX-B の完了条件の観測経路、C-F7-長 の機構根拠の誤り、C-F12 の前提と窓内ターン失敗の採点規則）が FREEZE-READY に未反映で、§7 の項目3〜6も解消済みとされていない。#3 §5.1-2 の W6 変種の実スタック確認（通知 drop の照合回復と副作用なしの確認）が未実施。#4 対応表 §3 の C-F14／F15／F16 に関する虚偽記述
- **Minor 6件**：#5 C-F15 の M8 算術（29分）。#6 孤児対照 (FX-B, シム pass-through) と C-F11-ii のシム文言の不整合。#7 源泉ファイル1の discrepancy の記述の訂正。#8 対応表の C-F13 提示（行 #22 への注記、§3 集計の内訳）。#9 決定前文言の残存と T_cap の §4.1 への固定記録。#10 編集・相互参照・範囲文言の小誤り（§1 の群3記述、§6 の B2B／B2 表記、§8 の「次の2点」が3項目、§3.1 の対照再試行の明確化、W8 §5 の §6→§8 引用誤り）

## 統括側の扱い

- **凍結宣言は行わない**（本タスクの規定：AG が Critical／Major を raised した場合は宣言しない）。FREEZE-READY §8 の「AG 確認」「凍結宣言」のチェックは未完のまま残す。
- freeze-manifest（`[MASKED]`）は確認時点の一組固定の記録として保全する。指摘の修正は文書側の変更を伴うため、修正後に再ハッシュして固定し直し、AG の再確認を経ることが次の手続きとなる（本タスクの範囲外）。
- 実験C の実行は開始していない。実行承認は引き続き著者専管の次段ゲートである。

---

## AG 出力全文（無編集）

### (a) Overall Verdict

**Verdict: `not freeze-ready`**

**Single strongest reason:** The canonical pre-registration text already hashed into [freeze-manifest.json]([MASKED]) ([experiment-c-preregistration-FREEZE-READY-20261212.md]([MASKED]), [§2 L104]([MASKED])) designates the unrewritten v2 design draft ([experiment-c-design-DRAFT-20261211.md]([MASKED]) §3) as the canonical (`正本`) definition of metrics M1–M9 even though DD §3 directly contradicts `FREEZE-READY` (M6 redelivery pass rule, M1→DD §2.2 recovery rules, missing C-F14/F15/F16, unresolved J-C2 `T4a` alias), DD is omitted from `freeze-manifest.json`, and `FREEZE-READY` [§8 L279]([MASKED]) explicitly makes rewriting DD a prerequisite **before** freeze. In addition, W8 verification findings that invalidate or render unobservable parts of §1.1 and §2 have not yet been incorporated into `FREEZE-READY`, and §5.1-2's pre-fixation verification of the W6 periodic-reconcile variant has not been executed on the real stack.

---

### (b) Task-by-Task Assessment

#### (1) Mapping completeness and classification validity — **inconsistent**

- **ID completeness (16 + 6 = 22):** All 22 IDs in [experiment-c-incident-mapping-20261212.md]([MASKED]) match 1-to-1 with the IDs present in the two source files:
  - Source 1 ([incident-list-initial-20261130.md]([MASKED])) lists **16** non-device IDs (`INC-20261115-01/02`, `20261119-01`, `20261125-01..05`, `20261128-01`, `20261129-01..06`, `20261130-01`). However, the source file does **not** actually contain a literal `"14件"` count label anywhere in L1–L32; the real internal discrepancy is that its ID header ([L6–L11]([MASKED])) lists 16 IDs whereas its markdown table ([L15–L28]([MASKED])) has only **14 rows** (omitting `INC-20261125-04` and `INC-20261129-05`). The `"14件"` label is in DD ([L13]([MASKED]), [L61]([MASKED]), [L186–L188]([MASKED]), [L280]([MASKED])), not in Source 1. Thus [mapping L6]([MASKED]), [L67]([MASKED]) and [W8 §7-5 L124]([MASKED]) slightly misdiagnose the source-file defect.
  - Source 2 ([incidents-20261130-device-recovery.md]([MASKED])) lists **6** device-recovery IDs (`INC-20261130-02` to `-07`).
- **Row-level classification vs DD §2.2 / §2.4:** Every row's classification (3 `fault 対応`, 4 `構造のみ対応`, 2 `源泉（遅延指標）`, 13 `除外`) matches the exact DD §2.2 / §2.4 text it cites ([DD §2.2 L95, L103, L155]([MASKED]); [DD §2.4 L186–L192]([MASKED])), and the 13 exclusion reasons align with the DD §2.1 selection rule (out-of-scope device UI boundaries, human operations/procedure, deployment/safety operations). Note that `INC-20261125-04` and `INC-20261129-05` lack full table rows in Source 1, so their exclusion relies on their 1-line ID summaries in Source 1 ([L8]([MASKED]), [L10]([MASKED])) and DD §2.4 ([L187–L188]([MASKED])).
- **C-F13 handling (`INC-20261130-05` and `-07`):** Substantively consistent with `FREEZE-READY` [§2 L144]([MASKED]) (C-F13 not executed, declared in Limitations). Minor presentation inconsistency: [row #20 L42]([MASKED]) (`-05`, mapped *only* to C-F13) explicitly marks C-F13 as an unexecuted fault, whereas [row #22 L44]([MASKED]) (`-07`, mapped to executed C-F4 + unexecuted C-F13) omits that inline note (relying on [§3 L60]([MASKED])), and the §3 tally ([L50]([MASKED])) lumps `-05` (mapped exclusively to an unexecuted fault) into the same `fault 対応: 3` bucket as executed-fault incidents.
- **Why inconsistent (Major):** [Mapping §3 L59]([MASKED]) falsely asserts that for all 12 non-incident faults `C-F1/F2/F3/F6/F7/F8/F9/F10/F11/F14/F15/F16`, *"その追加理由は DD §2.2 の各 fault 項に明記されている"*. In reality, **DD §2.2 only contains C-F1 through C-F13** ([DD §2.2 L68–L159]([MASKED])); `C-F14`, `C-F15`, and `C-F16` do not exist in DD §2.2 at all.

#### (2) Arithmetic consistency — **inconsistent**

- **Core design counts agree across `FREEZE-READY` and the mapping table:**
  - Population: `16 + 6 = 22` ([mapping L6, L48–L55]([MASKED]): `3 + 4 + 2 + 13 = 22`; non-device `1 + 2 + 13 = 16`, device `2 + 4 = 6`; [FREEZE-READY §8 L277]([MASKED]); [W8 §5 L95]([MASKED])).
  - Executed faults and cells: Group 1 has 6 faults / 8 cells ([§2 L110–L117]([MASKED])), Group 2 has 7 faults / 8 cells ([§2 L123–L130]([MASKED])), Group 3 has 2 faults / 3 cells ([§2 L136–L138]([MASKED])) → **15 faults, 19 condition cells**.
  - Slots: `19 × 5 = 95` fault trials + `5 × 5 = 25` controls = **120 slots** (`24 × 5 waves`), retry-inclusive cap `120 + 19 = 139` ([§1.2 L95]([MASKED]), [§3 L157–L176]([MASKED]), [§3.1 L180–L188]([MASKED]), [§4 L196]([MASKED]), [§8 L277]([MASKED]), [mapping §3 L61]([MASKED])). [freeze-manifest.json]([MASKED]) does not store the 15/19/95/25/120/139 counts (only key name `incident_mapping_22` and `t_cap: 18`), so it introduces no contradiction on those counts.
- **Why inconsistent (Minor arithmetic & allocation mismatches):**
  1. **C-F15 M8 arithmetic error:** [FREEZE-READY §2 L130]([MASKED]) derives `backoff 進行分（30＋120＋600＝750）＋V120＝870秒、×2＝1,740秒を切り上げ` as **30分**, but `1,740 / 60 = 29.0` minutes exactly (ceiling to minutes is **29分**, not 30分). All other 18 M8 arithmetic derivations check out.
  2. **Orphan control pair in the 25 control slots:** [FREEZE-READY §1.2 L95]([MASKED]) allocates 5 slots (1/wave × 5 waves) to `(FX-B, シム pass-through)`, yet **zero** of the 19 cells in [§2 L110–L138]([MASKED]) use `(FX-B, シム pass-through)` (every FX-B cell specifies `(FX-B, シムなし)`; all three shim pass-through cells—C-F5/F8/F9—use `FX-A`). This contradicts [§0.5 L63]([MASKED])'s rule of one control per distinct `(fixture, apparatus)` pair used.
  3. **Retry-cap ambiguity for controls:** [§3.1 L188]([MASKED]) computes `+19 → 139` from the 19 fault cells only, leaving unspecified whether `計測故障` retries ([§0.4 L55]([MASKED])) can also occur on the 25 control slots.
  4. Unrewritten [DD §2.4 L182]([MASKED]) and [§4.1 L220–L231]([MASKED]) still carry legacy numbers (20 incidents, 13 faults, 65–75 max / 55 realistic slots).

#### (3) Subject-version fixation consistency — **inconsistent**

- **Identifiers and hashes match character-for-character:**
  - `agent_control_git_head` = `ca54e6c3b759beae1a8261c33b6a00d682a49fac` matches across [FREEZE-READY §5.2 L232]([MASKED]), [freeze-manifest.json]([MASKED]), [subject-manifest-candidate.json L13 & L45]([MASKED]), and [W8 §5 L94]([MASKED]).
  - `variant_id` = `exp-c/periodic-reconcile/v1` and `reconcile_period_sec` = `300` match across [FREEZE-READY §5 L214, §5.2 L232/L234]([MASKED]), [freeze-manifest.json]([MASKED]), [subject-manifest-candidate.json L30 & L33]([MASKED]), and [W8 §5 L93–L94]([MASKED]).
  - All 7 ACL file SHA-256 values (`acl/appserver.py`, `acl/controller.py`, `acl/daemon.py`, `acl/receiver.py`, `acl/receiver_daemon.py`, `acl/store.py`, `acl/supervisor.py`) and the variant file SHA-256 (`drills/exp-c/variant_periodic.py` = `8f3de85a...89c87b`) match identically across [FREEZE-READY §5.2 L233]([MASKED]), [freeze-manifest.json]([MASKED]), and both `periodic-reconcile` ([L4–L12, L28]([MASKED])) and `production` ([L36–L44, L60]([MASKED])) blocks of `subject-manifest-candidate.json`, confirming zero ACL file changes.
  - [§2 C-F5 L123]([MASKED]) M8 arithmetic (`2×300 + 300 = 900s = 15分`) matches `P = 300 s`.
  - Attribution guardrails against attributing periodic-reconcile results to the unmodified deployed version are properly stated in [§5 L214]([MASKED]), [§5.1-5 L224]([MASKED]), [§6 L251]([MASKED]), and [§8 L276]([MASKED]).
- **Why inconsistent (Major + Minor):**
  1. **Unmet §5.1-2 pre-fixation condition (Major):** [FREEZE-READY §5.1-2 L221]([MASKED]) mandates (as a J-C5 audit condition) that fixing `P` occur *after* confirming reconciliation behavior under notification drop and absence of side effects (false positives / interference with other mechanisms), and [§8 L276]([MASKED]) requires §5's procedure to be completed before freeze. Yet [W8 §5 L94]([MASKED]) explicitly records that **real-stack execution of the W6 periodic-reconcile variant was NOT performed in W8**, and W8 records no test evidence for W6 side-effect freedom. Because all 19 cells run on `exp-c/periodic-reconcile/v1` ([§0.1 L27]([MASKED]), [§5.1-3 L222]([MASKED])), this prerequisite is unsatisfied.
  2. **Residual pre-decision wording (Minor):** While §5 L214, §5.1-1 L220, and §5.2 L232 explicitly state production ACL files are unmodified, carryover phrasing still calls the subject `改訂版` / `改修版` / `W6 の改修` in [§0.1 L27]([MASKED]), [§2 L123]([MASKED]), [§5.1 L220–L224]([MASKED]), [§5.2 L228]([MASKED]), and [§6 L251]([MASKED]). In addition, [§2 L123]([MASKED]) and [§5.1-2 L221]([MASKED]) still describe `P=300秒` in future tense as an unverified design value subject to pre-freeze recalculation or `(a)` fallback, and [§5 L214]([MASKED]) quotes an obsolete version of §5.1-1 that was already rewritten in [L220]([MASKED]).

#### (4) Claim and scope consistency, and freeze readiness — **inconsistent**

- **Scope alignment:** Single-VM fault confinement, non-execution of C-F13 with Limitations disclosure, non-execution of compound cascades, exclusion of T4b+ human notification from pass criteria, exclusion of simulated 3-Q faults, and exclusion of app-server SIGSTOP are consistent between [FREEZE-READY §2 L136, L144–L149]([MASKED]) and [mapping L33, L42–L44, L60]([MASKED]).
- **Why inconsistent / not freeze-ready (Critical + Major):**
  1. **Unrewritten DD named canonical for M1–M9 and required before freeze (Critical):** See Finding #1 below ([FREEZE-READY L13, L104, §8 L279]([MASKED]); [DD §3 L200–L211]([MASKED]); [W8 §5 L97, §7-4 L123]([MASKED])).
  2. **W8 §7 freeze-procedure items #1–#3 not reflected in `FREEZE-READY` despite `FREEZE-READY` already being hashed in `freeze-manifest.json` (Major):**
     - **§1.1 FX-C / FX-A / FX-B completion criteria unobservable in `store.result_items`:** [W8 §3.2 L53–L56]([MASKED]) proved `store.result_items` keeps only the final single `agentMessage` (no intermediate `agentMessage`, no `commandExecution` shell output), making FX-C's primary completion condition ([§1.1 L88]([MASKED])) undecidable in `result_items` and FX-A/FX-B's secondary shell-output conditions ([§1.1 L86–L87]([MASKED])) unobservable there. [W8 §7-1 L120]([MASKED]) flags this for freeze, yet §1.1 is unchanged.
     - **§2 C-F7-長 rationale falsified by W8:** [§2 L126]([MASKED]) still claims `delay_ack=180s` exceeds backoff stage 1+2 (150s), which [W8 §3.3 L67–L72]([MASKED]) disproved (`receiver.py` immediately ACKs duplicate redeliveries, so short and long levels behave identically at ~45.3s, 2 deliveries). [W8 §7-2 L121]([MASKED]) flags this for freeze, yet §2 L125–L126 is unchanged.
     - **§2 C-F12 premise stale and in-window turn-failure pass rule unclarified:** [§2 L129]([MASKED]) still says the 300s reconnection budget is unverified and assumes post-window reconnection. [W8 §3.4 L82–L84]([MASKED]) showed API-active disruption fails the turn inside the window (15.7s) yet scored it `recovered` under the mechanical definition without updating §2 L129 (flagged in [W8 §7-3 L122]([MASKED])).
     - **§7 items #3–#6 ([L263–L266]([MASKED]))** are still listed as unresolved pre-freeze tasks despite W8 completing them, conflicting with [§8 L274]([MASKED]).
  3. **§8 checklist vs header/manifest state:** Only 1 of 9 items (`前提形の確定`, [L275]([MASKED])) is checked `[x]`. While `AG 確認`, `凍結宣言`, and `実行承認` are naturally unchecked prior to declaration, `実装の完了` ([L274]([MASKED])) and `v3 整合の確認` ([L279]([MASKED])) are substantively incomplete. Additionally, [L4]([MASKED]) still writes `凍結は B のデータロック後に` (future tense after B's data lock already passed per [W8 L4]([MASKED])), [L18]([MASKED]) lacks a caveat pointing to the timeline disclosure record for the post-viewing 17:04/17:06 edits, and `T_cap = 18h` is fixed in [freeze-manifest.json]([MASKED]) while [§4.1 L202]([MASKED]) still calls it an unfixed recommendation.

---

### (c) Findings Ranked by Severity

*Freeze-blocking policy: Findings **#1 (Critical)** and **#2–#4 (Major)** should **block** the freeze declaration until fixed and re-hashed in `freeze-manifest.json`. Findings **#5–#10 (Minor)** could be carried under post-freeze change management if isolated, though since the manifest must already be re-hashed for #1–#4, fixing them in the same pre-freeze pass is cleaner.*

#### Critical (Freeze-Blocking)

1. **Unrewritten v2 DD is named canonical (`正本`) for M1–M9 while contradicting `FREEZE-READY`, is omitted from `freeze-manifest.json`, and its rewrite is an unmet §8 prerequisite.**
   - *Locations:* [FREEZE-READY L13, §2 L104, §8 L279]([MASKED]); [DD §1.2 L34–L40, §2.2 L98/L138/L148, §3 L200–L211]([MASKED]); [W8 §5 L97, §7-4 L123]([MASKED]); [freeze-manifest.json]([MASKED]).
   - *Details:* DD §3 M6 (`配信の重複回数: 0件が合格`) contradicts `FREEZE-READY` §6 (logical duplication only); DD §3 M1 references DD §2.2 (where C-F10 requires human notification, C-F4 leaves pass criteria open, C-F12 is a different fault, and C-F14/F15/F16 do not exist); DD §3 M5/M7 omit §6 L249 rules; DD retains v2 citations, withdrawn H1, `B1/B2/B3` arm names, and `14+6=20`; J-C2's `T4a` alias is undone; DD is not hashed in `freeze-manifest.json`.
   - *Concrete fix:* Either (a) complete the W9 DD rewrite to v3 (R7) including the J-C2 `T4a` alias and aligned M1–M9 definitions, then add DD's path and SHA-256 to `freeze-manifest.json`; or (b) inline the complete canonical M1–M9 definitions (including J-C2 `T4a` alias and §6 rules) directly into `FREEZE-READY`, explicitly demote DD to non-canonical historical input (removing `DD §3 を正本とする`), and update §8 L279 accordingly before freezing.

#### Major (Freeze-Blocking)

2. **`FREEZE-READY` §1.1, §2, and §7 do not incorporate W8 verification results (W8 §7 items #1–#3), freezing an unobservable completion condition and falsified mechanism claims.**
   - *Locations:* [FREEZE-READY §1.1 L86–L88]([MASKED]), [§2 L125–L126 & L129]([MASKED]), [§7 L263–L266]([MASKED]); [W8 §3.2 L53–L56, §3.3 L67–L72, §3.4 L82–L85, §7 L120–L122]([MASKED]).
   - *Details:* (i) FX-C's 2-message criterion and FX-A/FX-B's shell-output secondary criteria cannot be evaluated in `store.result_items`; (ii) C-F7-長's rationale ("exceeds backoff stage 1+2 = 150s") and `backoff 進行分150` derivation are empirically false under `receiver.py`; (iii) C-F12 still claims its 300s reconnection budget is unverified and leaves unstated whether an in-window turn failure (`W8-C-F12-probe2`) passes M1 and how M4 is scored when `failed`; (iv) §7 #3–#6 still appear as unresolved pre-freeze tasks.
   - *Concrete fix:* Update `FREEZE-READY` before freezing to: (i) specify the exact canonical observation path in §1.1 (e.g., rollout primary record or shim tap for FX-C's 2 messages and FX-A/FX-B shell outputs, and clarify C-F11-ii partial-artifact storage verification in §2 L138); (ii) replace C-F7-長's falsified mechanism rationale/derivation note in §2 L126 with the W8 §3.3 finding (and explicitly state why the two levels are retained or whether C-F7-長 is merged/retained as a parameter check); (iii) update C-F12 in §2 L129 with the W8 §3.4 premise and an explicit binary scoring rule for in-window turn failures (and M4 N/A handling if failed); (iv) mark §7 #3–#6 resolved with W8 citations; and (v) re-hash `FREEZE-READY` in `freeze-manifest.json`.

3. **J-C5 pre-fixation check for the W6 periodic-reconcile variant (§5.1-2) is unexecuted on the real stack.**
   - *Locations:* [FREEZE-READY §5.1-2 L221, §8 L276]([MASKED]); [W8 §5 L94]([MASKED]).
   - *Details:* §5.1-2 requires verifying notification-drop reconciliation behavior and absence of side effects (false positives / interference with other mechanisms) *before* fixing `P`. W8 §5 L94 explicitly states W6 was not run on the real stack. Because all 19 cells run on `exp-c/periodic-reconcile/v1`, freezing without this check violates §5.1-2 and risks discovering a harness/variant defect during the main run.
   - *Concrete fix:* Run a bounded out-of-denominator W8 smoke verification on the real stack using `exp-c/periodic-reconcile/v1` (confirming periodic reconcile recovers a dropped completion notification and causes no spurious reconciliation/interference on a normal control), record the result in a W8 addendum, and cite it in §5.2/§7-2 before freezing (or obtain explicit documented team/author waiver amending §5.1-2 if relying strictly on unit tests—and cite those exact unit tests).

4. **Factual misrepresentation in the incident mapping table claiming C-F14, C-F15, and C-F16 addition reasons are documented in DD §2.2.**
   - *Locations:* [experiment-c-incident-mapping-20261212.md §3 L59]([MASKED]); [DD §2.2 L68–L159]([MASKED]).
   - *Details:* Mapping §3 L59 states that the addition reasons for `C-F1/F2/F3/F6/F7/F8/F9/F10/F11/F14/F15/F16` are explicitly written in each fault entry of DD §2.2. DD §2.2 stops at C-F13 and does not contain C-F14, C-F15, or C-F16.
   - *Concrete fix:* Correct [mapping §3 L59]([MASKED]) to distinguish C-F1..F11 (reasons in DD §2.2) from C-F14/F15/F16 (reasons in `experiment-c-redesign-plan-20261212.md` and `FREEZE-READY` §2)—or include C-F14/F15/F16 in the rewritten DD §2.2—and re-hash the mapping table in `freeze-manifest.json`.

#### Minor (Can Be Carried Under Post-Freeze Change Management, Better Fixed in the Same Pass)

5. **C-F15 M8 arithmetic error (`1,740s` ≠ 30 min).**
   - *Location:* [FREEZE-READY §2 L130]([MASKED]).
   - *Fix:* Change `30分` to `29分` (`1,740 / 60 = 29.0` exact), or state explicit rounding to a 30-minute boundary (or include 3×15s sync timeouts = 45s → `915×2 = 1,830s` → `31分`).

6. **Orphan control pair `(FX-B, シム pass-through)` (5 of 25 control slots) and C-F11-ii shim wording mismatch.**
   - *Locations:* [FREEZE-READY §0.5 L63, §1.2 L95 & L98, §2 L110–L138]([MASKED]); [W8 §3.2 L56]([MASKED]).
   - *Fix:* Either document why `(FX-B, シム pass-through)` is retained despite no FX-B fault cell using the notification shim, or remove it (updating controls to 4×5 = 20 and total slots to 115 across §1.2/§3/§3.1/§4/§8 and mapping §3 L61). Reconcile §1.2 L98 ("C-F11 層 (ii) はシム経由の fault ではなく") with W8 §3.2 L56 (`cells.py` uses shim tap for C-F11-ii).

7. **Source File 1 discrepancy misdescribed as a `"14件"` label.**
   - *Locations:* [incident-list-initial-20261130.md L6–L28]([MASKED]); [mapping L6, L67]([MASKED]); [W8 §7-5 L124]([MASKED]).
   - *Fix:* Clarify that Source File 1 lists 16 IDs in L6–L11 but has only 14 table rows in L15–L28 (missing `INC-20261125-04` and `INC-20261129-05`), while the literal `"14件"` count label resides in DD/v3.

8. **C-F13 presentation in mapping summary and row #22.**
   - *Locations:* [mapping L44, L50]([MASKED]).
   - *Fix:* Add `(C-F13 は実施しない fault)` inline to row #22 (`INC-20261130-07`) and split §3 L50's `fault 対応` tally (or add a footnote) to show that 1 of the 3 (`INC-20261130-05`) maps exclusively to an unexecuted fault.

9. **Carryover wording predating Author Decisions (i) and (ii) and `T_cap` fixation.**
   - *Locations:* [FREEZE-READY L4, L18, §0.1 L27, §2 L123, §4.1 L202, §5 L214, §5.1 L220–L224, §5.2 L228, §6 L251]([MASKED]); [freeze-manifest.json]([MASKED]).
   - *Fix:* Standardize `改訂版`/`改修版`/`W6 の改修` to `配備構成に基づく定期照合追加版（分離実装）`; remove stale future-tense P-recalculation and `(a)`-fallback phrasing in §2 L123 and §5.1-2 L221; remove the obsolete §5.1-1 verbatim quote in §5 L214; cross-reference `experiment-c-freeze-timeline-record-20261212.md` in L4/L18 to align with Author Decision (ii); and record `T_cap = 18時間（固定）` in §4.1 L202 at freeze declaration.

10. **Small editorial, cross-reference, and scope-wording errors.**
    - [FREEZE-READY §1 L75]([MASKED]): `群3 の F10 以外の基準形` is factually wrong (Group 3's non-F10 faults are C-F11-i [FX-B] and C-F11-ii [FX-C]; change to `群3 の F10 のプロンプト基準形・対照`).
    - [FREEZE-READY §6 L251]([MASKED]): typo `B2B` and legacy `B2` → align to v3 `B2b／B2R`.
    - [FREEZE-READY §8 L279]([MASKED]): says `次の2点を含む` then lists 3 items `(i)`–`(iii)`; also move the Issue #19 J-C3 reconciliation note (`(ii)`) into §2 L123 / §5 (currently it exists only inside the §8 checklist, despite [W8 §5 L97]([MASKED]) claiming it is incorporated).
    - [FREEZE-READY §3.1 L188]([MASKED]): clarify whether control slots are excluded from `計測故障` retries (preserving the 139 cap) or can also be retried.
    - [W8 §5 L94]([MASKED]): `§6 の著者確認 (i)` should cite **§8**.

---

### (d) What Was NOT Checked

1. **No code execution or live cryptographic verification:** Per instructions, I ran no commands and executed no code. I did **not** recompute SHA-256 hashes of any working-directory document, ACL source file, or harness file, nor verify `agent-control` `git HEAD` (`ca54e6c3b759beae1a8261c33b6a00d682a49fac`) on disk. All hash checks were string cross-checks across the provided documents.
2. **Referenced documents outside the working directory (not read):**
   - `protocol/decision-experiment-c-freeze-items-20261212.md` (author confirmations of 2026-12-12 17:04)
   - `protocol/experiment-c-freeze-timeline-record-20261212.md` and `protocol/partial-output-viewing-record-20261212.md` (and GitHub commit `1826e0ee`)
   - `protocol/experiment-c-redesign-plan-20261212.md`, `protocol/experiment-c-decision-pack-20261212.md`, `protocol/gpt-audit-jc-result-20261212.md`, `protocol/experiment-c-preregistration-openpoints-20261212.md`, `protocol/experiment-c-preregistration-DRAFT-20261212.md`, `protocol/experiment-c-preparation-20261211.md`
   - `protocol/experiment-protocol-v3-draft.md` and `protocol/experiment-protocol-v2-draft.md` (including v3 §3.1, §3.5, §5.9, §6.3, §6.4 imported by reference)
   - `protocol/preliminary-verification-results-20261211.md`, `protocol/preliminary-verification-results-stage2-20261211.md`, `protocol/repo-audit-20261211.md`, `step03-completion-report.md`
   - GitHub Issues #19 and #21
3. **Implementation, unit tests, and raw W8 logs (not read):**
   - ACL source files (`acl/*.py`), harness files (`drills/exp-c/*.py`, including `variant_periodic.py`, `cells.py`, `receiver.py`, `proxy.py`), and the 56 unit tests cited in W8 L37 (so I did not verify what `variant_periodic.py` tests cover or whether ACL constants match FREEZE-READY L16).
   - W8 primary logs (`[MASKED]`, `w8-analysis.jsonl`, per-trial directories).
4. **Upstream primary incident archives (not read):** `AGENTS.md`, `MEMORY.md`, `ALIGNMENT_SYNTHESIS`, `05_rule-change-history/rule-cause-linkage.md`, and `phaseb-owner-directive-20261130.md` (so I did not verify whether the two source incident files omitted any real incidents or whether the 1-line summaries of `INC-20261125-04` and `INC-20261129-05` fully reflect the original records).
