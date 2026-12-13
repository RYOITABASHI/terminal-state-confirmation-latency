# AG 確認レビュー結果：プロトコル v3 改訂 R6（NC-1／NC-4／NM-3）（2026-12-12）

実施：2026-12-12（統括実行担当が発注・回収）。AG 再レビュー（判定 Major revision still required）で設計判断を要した NC-1／NC-4／NM-3 について、著者決定（Issue #17 の GPT 票採用）に基づく改訂 R6 が当該指摘を解消したかを確認するレビュー（確認レビュー。全面レビューではない）。

- 発注経路：前回と同じ。VM `agy_call.py` → 常駐 agy ACP デーモン、cwd＝確認パケットディレクトリ。認証エラーなし（elapsed 277.9秒、stopReason=end_turn）
- パケット：`[MASKED]`（改訂 R6 反映後の v3 本文、著者決定記録、GPT 票全文、AG 再レビュー結果、事実確認、突合文書。MANIFEST.md にハッシュ記録）
- 依頼文：`[MASKED]`、出力の生データ：`[MASKED]`（38,456 バイト、SHA-256 `4f39d91f07f88a4d77c4469dd038c29c5754896ef57c76d4d17ddf7152c0d738`）
- 本書の後段に AG 出力の全文を無編集で収録する。前段は統括側の要約であり、判定と指摘の正本は全文側である
- **著者への実行承認の提示は本書では行わない**（統括側の後段手続き）

## 判定

**Sufficient with minor fixes**（3択のうち中間の判定。前回の Major revision still required から前進）

AG の挙げた最強の理由（要約）：R6 は設計レベルのブロッカーである NC-1（推定中心への再定式化による逆向きトートロジーの解消、撤回した H1 と −δ 規則の付録への逐語保存、δ=1分の位置づけ直し、§7.3 の予備評価分散に基づく精度射影）と NM-3（§3.5 と §7.4 の計測欠測の感度境界の統一）をきれいに解消し、NC-4 についても §5.9（案iii）の正しい構造的枠組みを確立した。ただし実行前に小規模で局所的な本文修正が残る：(1) §5.9 に180スロット実行での具体的なクォータ失敗モードの未規定・実施者裁量の余地がある（最重要はプローブ通過直後の実スロットが再試行不可の状態3-Q として恒久的に失われ、1回あたり24時間の上限がリセットされ続ける「プローブ–スロット・フラッピング」、未定義のプローブと否定的な合格条件、「均衡した wave 単位での休止を原則とする」の未操作化）。(2) R6 が触れなかった行に直接的な内部矛盾が残った（§5.6 L421 の失効済み ±2分目標、冒頭 L5 の「H1 を置き換えない」、末尾 L762 の §7.3 精度確認の未了扱い）。(3) 採用した GPT 票の条件2件（A9 の合成ケース追加、E5 の理論中央値との一致の開示）が取り込まれていない。

## 対象3件への確認判定（AG の判定）

| ID | 判定 | 備考 |
|---|---|---|
| NC-1 E5 と δ=1分／H1 の逆向きトートロジー | **Resolved** | 確認的 H1 と −δ 境界判定規則の撤回で、事実確認が決定的に示した数学的不可能性は解消。§1.1・§1.2・§5.6・§5.8・§7.1・§9.6 が推定と95%区間の提示に一貫して置き換わり、§7.3 は予備評価分散に基づく精度射影（SD 4.8813秒、射影区間 [−0.28, −0.17] 分、事後の反復追加禁止）を完了。付録の履歴保存は十分（時系列、予備評価結果を用いた再定式化であることの開示、旧文面の逐語保存）。δ の位置づけ直しは δ 自への全言及で整合（残存する軽微な不整合は R6-3 として別掲）。再定式化後の主推定対象は明確で回答可能な研究問いとして成立 |
| NC-4 クォータ枯渇への無対策 | **Partially resolved** | §5.9＋§3.1＋§3.5 で分類と実行制御の骨格（状態3-Q の分離と全投入分母への保持、未投入の待機、後続スロット投入の即時停止、30分間隔プローブ、打ち切り時の未投入スロットの報告、割付順の厳密保持）は確定。J-V3 の予算更新が実行計画側の残件であることも §5.9 が明示。ただし実行可能性の欠落が残る：プローブ–スロット・フラッピングと累積待機の無上限（R6-1）、プローブ未定義と否定的合格条件（R6-1）、wave 単位休止の原則の未操作化と投入レベル（turn 生成前）の429の未分類（R6-2）、§3.1／§3.5 の機械的判定規則と §12 A9 への統合不足（R6-4／R6-5） |
| NM-3 §3.5 と §7.4 の計測欠測の矛盾 | **Resolved** | 統一は完全。§3.5 と §7.4 が矛盾なく一致：計測欠測（T2 同定不能な完了ジョブ）は状態2から外し、下限 0・上限 τ で感度境界に含める。途中打切り（T2 既知）は下限＝観測済み時間・上限 τ。状態3 を純粋遅延の代入から外し、全投入分母の τ 以内回収率と失敗内訳で追う扱いも統計的に妥当で GPT 票の根拠と一致。軽微な文言整理3点は R6-5 に別掲 |

## 新規指摘の一覧（R6 で生じた／露出したもの。AG の新規 findings）

### Major
- **R6-1**：§5.9 のプローブ–スロット・フラッピング、累積待機の無上限、否定的に定義されたプローブ。ローリングウィンドウ型クォータでは最小プローブが僅かな空きで通過し、直後の実スロットが usage_limited で再試行不可の状態3-Q として恒久的に失われ、1回あたり24時間の上限がその都度リセットされるため、打ち切り条件に触れないままスロットが毀損され続ける。プローブ自体（プロンプト・モデル・経路・タイムアウト）も未定義で、合格条件「usage_limited が返らないこと」は非クォータのエラー・タイムアウトでも文字どおり満たされてしまう。修正案：プローブ仕様の固定と合格条件の肯定的定義（turn_status == completed かつ有効な出力。非クォータのエラーは基盤診断のため停止）、実行全体の累積待機上限（例：合計48時間）の追加、フラッピングのサーキットブレーカ（再開直後の最初のスロットが usage_limited なら冷却をエスカレーションし、k=2〜3回連続で打ち切り）

### Moderate
- **R6-2**：§5.9 の「均衡した wave 単位での休止を原則とする」が未操作化。wave 間の能動的な冷却・プローブの規則がなく、休止はほぼ常に wave／ブロックの途中で発生する。Slot 1 前・wave 境界での事前信号がなく、turn 生成前の投入レベル429（HTTP 429 等）が §3.5 の無効ラン再試行と §5.9 の休止のどちらに入るか未分類。§5.9 の記録項目に、取得可能な残クォータの記録（GPT 票の案iii の一部）が欠落。修正案：決定的な wave 間規則の追加か原則文言の削除と裁量休止の禁止明記、投入レベル拒否は未投入の待機として §5.9 に入れることの明記、残クォータの記録追加
- **R6-3**：R6 が触れなかった行に残った直接的な内部矛盾3点。(1) §5.6 L421 が失効済みの ±2分精度目標と「判定を保留」の文言を現在形で保持し §7.3・R6 と矛盾（変更履歴 #9 への失効注記も欠落）。(2) 冒頭 L5 が「既存の研究設計（H1／H2…）を置き換えない」とし §1.1・R6 と矛盾。§1.1 見出し L82 も 2026-12-12 の憲章改訂に触れていない。(3) 末尾 L762 が §7.3 の精度確認を R6 後の残手順として列挙し、§7.3 が射影を完了したことと矛盾。修正案はいずれも該当行の書き換え・注記追加
- **R6-4**：憲章・原稿の整合主張が本パケットでは検証不能（両文書と §8 のハッシュが未収録）。R6 記録は憲章変更履歴への追記を「J-V1 の改訂」のみとしており、H1 撤回自体が憲章に記録されていない場合、L5 の優先規則と能動的に衝突する。A10 の範囲表明も、実施計画とタスクセット定義（§8・§12 A10 の必須同期対象）の §5.9／状態3-Q への同期を含んでいない。あわせて、採用した GPT 票の条件2件が未取り込み：A9 への合成ケース（計測欠測、状態3-Q、全失敗、逆順、重複等）の追加がなく、E5 の中央値閾値15秒が Uniform(0, 30秒) の理論中央値と一致したことの開示が §5.3・付録のいずれにもない。修正案：A10 で憲章の H1 撤回記録と原稿の残存文言なしをハッシュ付きで確認し、実施計画・タスクセット定義の同期まで A10 を開いたままにする。A9 への合成ケース追加。§5.3 か付録への E5 開示の1文追加

### Minor
- **R6-5**：統計的前提と文言・機械分類の整理5点。(1) §7.3 の射影が B3 の遅延・分散 ≈ 0 を仮定していることの注記なし（事実確認で明示済みの前提）。(2) −δ 境界を外した後の感度確認の基準「区間の位置づけが変わらないか」が未定義。§5.6 L419 は途中打切りのみを挙げ計測欠測（下限 0）を欠落、§3.5 L300 の文の主語の入れ子も要整理。(3) §3.1 手順 (3) と §3.5 の状態3 の番号付きトリガに `turn_status == usage_limited → 状態3-Q` が明示されず優先順位が暗黙。(4) §5.9 L449 で、打ち切りが wave／ブロックを分断した場合の主解析の扱い（投入済み適格スロット全件の使用＋完全 wave での感度確認）の明示。(5) §7.1 の「主検定」、§7.4 の「主判定」の検定用語の残存。修正案はいずれも局所的な文言追加・置換

## Sound とされた点（AG の評価）

1. NC-1 への推定中心の再定式化の規律（§1.1・§1.2・§5.6・§5.8・§7.1・§9.6）。事後の δ 縮小（案A）を退け、推定値と区間に負荷・失敗率を併記する形は方法論的に正直で、逆向きトートロジーをきれいに解消した
2. 撤回した仮説と判定規則の逐語保存（付録、著者決定記録）。J-V1 の主判定への適用の正式な取り消し、予備評価結果を用いた再定式化の開示、旧文面のアーカイブは研究ガバナンスの高い水準
3. NM-3 の統一と競合リスクの分離の統計的妥当性（§3.5・§7.4）
4. §5.9 の中核的なバイアス防止策（状態3-Q と未投入の待機の区別、成功への置換禁止、選択的再試行の禁止、全投入分母への保持、打ち切りスロットの埋め戻し禁止、割付順の厳密保持、J-V3 予算更新の未了の明示）
5. レジストリ r2 の A10 での保全の正しさ（Δ_main と180スロットの割当構造に変更がないため再生成不要。J-V3 の予算再検討が180スロットを維持することが条件）

## 残る手続き（統括側の整理）

- 本判定は「minor fixes を条件に十分」であり、実行承認そのものではない。R6-1〜R6-5 はいずれも本文の局所修正と A9／A10 の実施範囲の話であり、設計の再審議を要する新規の Critical は出なかった
- 実行前条件の残件は、突合文書（`protocol/execution-conditions-reconciliation-20261211.md`）と実行準備の記録（`protocol/execution-prep-completion-20261212.md`）で追跡中の検証系項目（§12 受け入れ確認、R-1 の v3 形での消化済み確認、B3 常駐費用の計測境界の確定、6,225ms 停滞の機構未特定の扱い等）と、今回の R6-1〜R6-5 の修正である
- 著者への実行承認の提示は統括側の後段手続きで行う

---

## AG 出力全文（無編集）

### (a) Verdict

**Sufficient with minor fixes.**

**Single strongest reason:** Revision R6 cleanly resolves the design-level blockers **NC-1** (eliminating the reverse tautology via estimation-centered restatement, preserving the withdrawn `H1` and $-\delta$ rule verbatim in the Appendix, repositioning $\delta = 1\text{ min}$, and projecting precision from preliminary variance in §7.3) and **NM-3** (unifying `計測欠測` sensitivity bounds between §3.5 and §7.4), and establishes the right structural framework for **NC-4** (§5.9 Plan iii); however, a small, localized text pass is still required before execution because (1) §5.9 leaves concrete 180-slot quota failure modes under-specified or exposed to operator discretion—most critically, rolling-window **probe–slot flapping** (where a minimal probe passes and permanently burns the next real slot as non-retriable State 3-Q while resetting the 24-hour per-pause timer indefinitely), an undefined probe with a negative pass criterion, and an unoperationalized *"balanced wave-unit pause as a principle"*—and (2) R6 left direct internal contradictions in untouched protocol lines (§5.6 L421 on the retired `±2分` target, L5 on not replacing `H1`, and L762 listing §7.3 precision confirmation as still pending) and omitted two conditions from the GPT vote adopted verbatim (A9 synthetic quota/edge-case tests and disclosure of E5’s theoretical-median coincidence).

---

### (b) Finding-by-Finding Confirmation (NC-1, NC-4, NM-3)

All protocol citations refer to [experiment-protocol-v3-draft.md]([MASKED]) (`v3`), checked against [decision-nc1-nc4-adoption-20261212.md]([MASKED]), [issue17-gpt-vote.txt]([MASKED]), [ag-rereview-result-20261211.md]([MASKED]), [ag-rereview-factcheck-20261211.md]([MASKED]), and [execution-conditions-reconciliation-20261211.md]([MASKED]).

#### 1. NC-1 — **Resolved** *(with minor R6 residual inconsistencies tracked in §(c))*
- **Sections relied on:** Header ([L4]([MASKED])), Change Log #8 ([L40]([MASKED])), Revision Log R6 ([L76]([MASKED])), §1.1 ([L84]([MASKED])), §1.2 ([L94]([MASKED])), §5.6 ([L419–L420]([MASKED])), §5.8 ([L436]([MASKED])), §7.1 ([L496]([MASKED])), §7.3 ([L506–L510]([MASKED])), §9.6 ([L592]([MASKED])), §13 ([L695, L707]([MASKED])), Appendix ([L715–L735]([MASKED])), J-V2–J-V7 intro ([L741]([MASKED])).
- **Elimination of the impossibility:** Yes. Withdrawing confirmatory `H1` and the $-\delta$ boundary decision rule removes the mathematical impossibility identified in NC-1 and proven deterministically in [ag-rereview-factcheck-20261211.md]([MASKED]) (`B3 - B2b ≥ -Δ = -0.5 min` under fault-free polling). §1.1, §1.2, §5.6, §5.8, §7.1, and §9.6 consistently replace support/exclude/inconclusive verdicts with estimation and 95% paired-$t$ interval reporting, paired with operational cost and failure metrics, and §7.3 completes the preliminary-variance precision projection (`SD = 4.8813 s`, projected 95% CI `[-0.28, -0.17] min`, forbidding post-hoc repetition increases).
- **Sufficiency of Appendix revision history:** Yes. The Appendix ([L715–L735]([MASKED])) preserves the chronology (J-V1 $\to$ v3 short-$\Delta$ switch $\to$ AG NC-1 & fact-check $\to$ GPT Issue #17 vote rejecting Plan A as post-prelim threshold picking $\to$ 2026-12-12 author adoption), explicitly discloses that the restatement used preliminary-evaluation results prior to main measurement ([L84]([MASKED]), [L725]([MASKED])), and quotes the withdrawn `H1` and $-\delta$ decision rule verbatim as `撤回済み`.
- **Internal consistency of $\delta = 1\text{ min}$ repositioning:** Yes across all occurrences of $\delta$ itself (`L4, L22, L40, L76, L84, L419–L420, L496, L695, L707, L715–L735, L741`): every active mention restricts $\delta = 1\text{ min}$ to a practical reference scale for the legacy 15-minute operating regime (`B2R`) and forbids using it to render a primary benefit verdict (even if a descriptive discussion notes where the CI falls relative to $\delta$, [L420]([MASKED])). *(By contrast, R6 missed updating three adjacent non-$\delta$ lines—§5.6 L421 on `±2分`, L5 on `H1`, and L762 on §7.3—reported under Finding R6-3 below.)*
- **Well-defined, answerable research question:** Yes. The equal-weighted 12-task mean of within-task differences `(B3 - B2b)` in `min(T3 - T2, τ)` at $\Delta_{\text{main}} = 30\text{ s}$ on shared ACL, accompanied by its 95% paired-$t$ CI, polling load, and failure rates, is mathematically well-defined and directly estimable on the 180-slot design without requiring catastrophic misses. Its substantive contribution rests on measuring real-world departure from the ideal $\Delta/2$ reference plus operational cost, alongside the separate pre-specified contributions (`T2→T4b` in §2.7 and Experiment C in §6).

#### 2. NC-4 — **Partially resolved**
- **Sections relied on:** §2.3 ([L190]([MASKED])), §3.1 ([L257, L261]([MASKED])), §3.5 ([L291–L296, L301]([MASKED])), §5.9 ([L438–L453]([MASKED])), §7.4 ([L514, L518]([MASKED])), §12 A9 ([L682]([MASKED])).
- **What is cleanly resolved:** §5.9 + §3.1 + §3.5 fix the core classification and run-control skeleton of GPT Plan iii: post-submission `usage_limited` is isolated as `状態3-Q` (retained in the all-submitted denominator, excluded from the primary eligible denominator, no substitution by successes, no selective retries, and explicitly excluded from §3.5 invalid-slot retry); pre-submission shortage is recorded as `未投入の待機` (excluded from all denominators); detection immediately halts dispatch of subsequent slots; probe polling runs at 30-minute intervals and is excluded from all denominators; cutoff leaves unsubmitted slots unfilled and requires reporting their count, `slot_id` list, and any broken block-order balance; and `execution_index` order is strictly preserved without reordering or skipping. §5.9 ([L453]([MASKED])) also transparently notes that the 180-slot token/time/quota budget update (`J-V3`) remains a pre-execution task in the execution plan rather than pretending §5.9 replaces it.
- **Why only partially resolved (remaining executability gaps & operator-discretion scenarios in a 180-slot run):**
  1. **Probe–slot flapping under rolling quotas and unbounded cumulative pauses** ([L447–L448]([MASKED]), Finding R6-1): A minimal probe can pass on trickle capacity in a rolling window while the next full-sized experimental slot immediately fails with `usage_limited`—permanently burning that slot as non-retriable State 3-Q and starting a *fresh* 24-hour pause timer with no cumulative wait cap or flapping circuit breaker.
  2. **Undefined probe specification and negative pass criterion** ([L447]([MASKED]), Finding R6-1): "最小の試験ジョブ（プローブ）" is unspecified, and "`usage_limited` が返らないこと" literally treats a non-quota error, timeout, or daemon failure on the probe as passing.
  3. **Unoperationalized "balanced wave-unit pause" principle and pre-wave/submission-level quota handling** ([L444–L446]([MASKED]), Finding R6-2): §5.9 asserts `均衡した wave 単位での休止を原則とする` yet provides no proactive inter-wave cooldown or pre-wave probe, leaving to operator discretion whether inter-wave pauses are allowed—and leaves submission-level HTTP 429 / rate-limit rejections (prior to turn creation) unclassified between invalid-run retry (§3.5) and quota pause (§5.9).
  4. **Incomplete integration into §3.1/§3.5 mechanical decision rules and §12 A9** ([L257, L291–L294, L682]([MASKED]), Findings R6-4 and R6-5).

#### 3. NM-3 — **Resolved** *(with minor wording cleanups tracked in §(c))*
- **Sections relied on:** §3.1 ([L259]([MASKED])), §3.5 ([L299–L300]([MASKED])), §5.6 ([L415, L419]([MASKED])), §7.4 ([L518–L519]([MASKED])).
- **Completeness of §3.5 / §7.4 unification:** Complete. Both §3.5 ([L300]([MASKED])) and §7.4 ([L519]([MASKED])) now agree without contradiction: `計測欠測` (completed jobs whose `T2` is unidentifiable) are excluded from State 2 (`右打ち切り候補`) and **included** in the Manski–Lee sensitivity bounds with lower bound **`0`** and upper bound **`τ`**, while mid-observation truncations (`途中打切り`, where `T2` is known) enter the sensitivity bounds with lower bound **`観測済み時間`** and upper bound **`τ`**.
- **Treatment of State 3:** Keeping State 3 (including `状態3-Q`) out of pure-latency `[0, τ]` imputation while requiring the all-submitted within-$\tau$ recovery rate and full failure/interrupt breakdown (§7.4 [L518–L519]([MASKED])) is statistically sound and matches GPT’s Issue #17 rationale ([issue17-gpt-vote.txt]([MASKED]): post-completion delay is undefined on execution failures, so imputing $\tau$ should not be labeled as pure delay). *(Three small phrasing cleanups—§5.6 L419 mentioning only `途中打切り`, §3.5 L300’s sentence subject, and clarifying what `区間の位置づけが変わらないか` checks after removing the $-\delta$ decision boundary—are listed under Finding R6-5.)*

---

### (c) New Findings Introduced (or Exposed) by R6, Ranked by Severity

#### R6-1 (Major) — Probe–Slot Flapping, Unbounded Cumulative Waits, and Negatively Defined Probe in §5.9
- **Location:** [experiment-protocol-v3-draft.md]([MASKED]) §5.9 (`再開条件`, `最大待機期間`).
- **Problem:**
  1. **Flapping / "drip-feeding State 3-Q":** Under a rolling-window API/CLI quota, a tiny probe (`最小の試験ジョブ`) can succeed as soon as minimal capacity frees up, resuming the run into a full-sized experimental slot that immediately hits `usage_limited` and is **permanently destroyed as non-retriable State 3-Q** ([L451]([MASKED])). Because the 24-hour cap applies only *per single pause* (`1回の停止あたり24時間`, [L448]([MASKED])), every `probe pass → slot 3-Q` cycle resets the 24-hour clock, silently destroying slots across Waves 2–5 without ever triggering cutoff.
  2. **Unbounded multi-day cumulative drift:** Even without flapping, 180 slots may hit the quota wall 2–4 times (given the preliminary wall at slot 64). Allowing up to 24 hours *per pause* permits 48–96+ hours of cumulative drift across waves, directly undermining §5.9 [L448]([MASKED])’s own rationale for capping drift at 24 hours.
  3. **Undefined probe & negative pass criterion:** "最小の試験ジョブ（プローブ）" has no fixed definition (prompt, model, timeout, ACL path), and the resume trigger "`usage_limited` が返らないこと" ([L447]([MASKED])) is negatively specified: a non-quota error, crash, or timeout does not return `usage_limited` yet would literally satisfy the resume wording.
- **Concrete fix:**
  1. Fix the probe specification (exact fixed prompt, same model/CLI/ACL submission path, explicit timeout, referenced in the execution plan) and tighten the pass criterion to a **positive** condition (`turn_status == completed` with valid non-empty output; non-quota probe errors halt for infrastructure diagnosis rather than resuming).
  2. Add a **cumulative total wait cap** across the entire run (e.g., 48 h total pause time or fixed calendar-time ceiling) in addition to the 24 h per-pause cap.
  3. Add a **flapping circuit breaker** (e.g., if the very first experimental slot submitted after a probe-passed resume terminates with `usage_limited`, impose an escalated fixed cooldown—such as 2 h or double-backoff—before the next probe, and cut off the run if `probe pass → immediate slot 3-Q` occurs $k = 2$ or $3$ times consecutively).

#### R6-2 (Moderate) — Unoperationalized "Balanced Wave-Unit Pause" Principle and Pre-Submission / Submission-Level Quota Blind Spots in §5.9
- **Location:** [experiment-protocol-v3-draft.md]([MASKED]) §5.9 (`クォータ信号`, `投入前のクォータ不足`, `停止条件`, `記録` [L452]([MASKED])).
- **Problem:**
  1. [L446]([MASKED]) states `均衡した wave 単位での休止を原則とする` ("balanced wave-unit pausing as a principle"), yet §5.9 defines **no proactive inter-wave cooldown, no inter-wave probe, and no rule permitting or forbidding operator-initiated pauses between waves**. Because the sole quota signal ([L444]([MASKED])) is reactive (`turn_status == usage_limited` on a completed slot), pauses will almost always happen mid-wave and mid-block (splitting paired `{B2B, B2R, B3}` slots across hours of drift), unless operators exercise undocumented discretion between waves.
  2. There is no pre-submission signal before Slot 1 or at wave boundaries without burning a live slot first, and no rule for **submission-level** quota/rate-limit errors (e.g., HTTP 429 before turn creation—currently ambiguous between §3.5 invalid-slot retry and §5.9 pause).
  3. [L452]([MASKED]) omits logging remaining quota where obtainable, which was part of GPT’s Plan iii ([issue17-gpt-vote.txt]([MASKED])).
- **Concrete fix:** Either add a deterministic inter-wave rule (e.g., mandatory fixed inter-wave cooldown or pre-wave probe at every wave boundary, where a `usage_limited` probe cleanly enters `未投入の待機` before starting the wave) **or** delete the non-operational *"balanced wave-unit pause as a principle"* wording and explicitly prohibit discretionary inter-wave pauses; specify that submission-level rate-limit/quota rejections before turn execution enter `未投入の待機` and trigger the §5.9 pause rule (not §3.5 invalid-slot retry); and add obtainable quota-remaining telemetry to [L452]([MASKED]).

#### R6-3 (Moderate) — Direct Internal Contradictions Left by R6 in Untouched Lines of `v3`
- **Location:** [experiment-protocol-v3-draft.md]([MASKED]) (Header `位置づけ`), [L41]([MASKED]) (Change Log #9), [L82]([MASKED]) (§1.1 heading), [L421]([MASKED]) (§5.6), [L762]([MASKED]) (Closing status paragraph).
- **Problem:**
  1. **§5.6 [L421]([MASKED]) directly contradicts §7.3 [L506, L509]([MASKED]) and R6 [L76]([MASKED]):** R6 retired the `±2分` precision target for the main comparison (`±2分の精度目標は主比較について失効`), yet §5.6 L421 still states in the present tense `半幅 ±2分は設計時の精度目標としてのみ使う（§7.3）。実測の区間がこの目標より広くても、それ自体は判定を保留させない`—retaining both the retired target and obsolete `判定を保留` language. Change Log #9 ([L41]([MASKED])) also lacks an R6 retirement parenthetical (unlike #8 at [L40]([MASKED])).
  2. **Header [L5]([MASKED]) directly contradicts §1.1 [L84]([MASKED]) and R6 [L76]([MASKED]):** L5 still asserts `既存の研究設計（DSR、H1／H2、ベースライン凍結）を置き換えない。矛盾する場合は憲章と原定義が優先し、本ドラフト側を改訂する`, even though R6 withdrew `H1` and replaced it with an estimation-centered question. §1.1’s heading ([L82]([MASKED])) likewise still says `憲章変更履歴 2026-12-11 の確定事項`, omitting the 2026-12-12 R6 amendment.
  3. **Closing paragraph [L762]([MASKED]) contradicts §7.3 [L508]([MASKED]):** L762 lists `受け入れ確認（§12）→ 精度確認（§7.3）→ 正式GO の再判定（§9）` as remaining steps *after* R6, even though §7.3 already completed the preliminary-variance precision projection and fixed `12 × 5` reps.
- **Concrete fix:** Rewrite §5.6 L421 (and annotate Change Log #9 L41) to match §7.3 (retired for the main comparison, retained only as history / reference scale for `B2R`); update L5 and §1.1 heading L82 to reflect the 2026-12-12 charter amendment withdrawing `H1`; and reconcile L762 with §7.3 (either mark §7.3 projection as completed in R6, or explicitly specify if an additional post-A6 B3-variance check is planned).

#### R6-4 (Moderate) — Unverifiable Charter/Manuscript Alignment Claims, Incomplete A10 Scope Statement, and Omitted GPT-Vote Stipulations (A9 & E5 Disclosure)
- **Location:** [experiment-protocol-v3-draft.md]([MASKED]) (R6 log), §5.3 ([L385]([MASKED])), §12 A9 ([L682]([MASKED])); [execution-conditions-reconciliation-20261211.md]([MASKED]) (A10 addendum); [issue17-gpt-vote.txt]([MASKED]).
- **Problem:**
  1. **Unverifiable charter/manuscript alignment & potential charter scope gap:** R6 [L76]([MASKED]) and [execution-conditions-reconciliation-20261211.md]([MASKED]) claim that the charter change log and manuscript were aligned to R6, but neither document (nor their SHA-256 hashes per §8 [L547]([MASKED])) is in this packet, so alignment cannot be verified here. Notably, R6 [L76]([MASKED]) reports adding only *"J-V1 の改訂"* to the charter change log—if the charter did not also record the **withdrawal of H1**, then L5’s hierarchy rule (`矛盾する場合は憲章と原定義が優先`) creates an active conflict.
  2. **A10 scope overstatement for companion specs:** While [execution-conditions-reconciliation-20261211.md]([MASKED]) is **correct** that Registry `r2` (`expb-v3-20261211-r2`) requires no regeneration because R6 changed neither $\Delta_{\text{main}}$ nor the 180-slot design (subject to the pending `J-V3` budget review not reducing reps), stating that post-R6 alignment is maintained by synchronizing protocol, charter, and manuscript overlooks that **the execution plan and task-set definition** (mandatory A10 targets under §8 [L548]([MASKED]) and §12 A10 [L683]([MASKED])) must also be synchronized with §5.9’s probe/quota rules and State 3-Q.
  3. **Two omitted stipulations from the adopted GPT vote ([decision-nc1-nc4-adoption-20261212.md]([MASKED]) adopted it verbatim):**
     - **A9 synthetic cases:** GPT ([issue17-gpt-vote.txt]([MASKED])) required A9 to test synthetic cases for missing data, quota (`usage_limited` / State 3-Q), all-failed tasks, reverse order, and duplicates; R6 edited §12 A9 ([L682]([MASKED])) only to remove the old 3-branch $-\delta$ wording without adding those synthetic test cases (or cutoff unsubmitted slots).
     - **E5 theoretical-median disclosure:** GPT ([issue17-gpt-vote.txt]([MASKED])) required disclosing that E5’s 15 s median cutoff coincided with the theoretical median of $\text{Uniform}(0, 30\text{ s})$ (50/50 sampling-noise boundary); neither §5.3 ([L385]([MASKED])) nor the Appendix ([L719–L725]([MASKED])) discloses this.
- **Concrete fix:** Confirm during A10 (with recorded SHA-256 hashes) that the charter explicitly records the **withdrawal of H1** alongside J-V1 and that the manuscript has no residual H1 / $-\delta$ / `±2分` text; keep A10 open until the execution plan and task-set definition are synchronized with R6; add the required synthetic test cases (`計測欠測`, `状態3-Q`, `未投入の待機`/cutoff, all-failed tasks, reverse order, duplicates) to §12 A9 ([L682]([MASKED])); and add one sentence to §5.3 ([L385]([MASKED])) or the Appendix disclosing E5’s coincidence with the theoretical median of $\text{Uniform}(0, 30\text{ s})$.

#### R6-5 (Minor) — Statistical Assumptions, Sensitivity-Bound Wording, and Mechanical Classification Cleanups
- **Location:** §3.1 ([L257]([MASKED])), §3.5 ([L291–L294, L300]([MASKED])), §5.6 ([L419]([MASKED])), §5.9 ([L449]([MASKED])), §7.1 ([L496]([MASKED])), §7.3 ([L508]([MASKED])), §7.4 ([L517, L519]([MASKED])).
- **Problem:**
  1. **Unstated zero-variance B3 assumption in §7.3 ([L508]([MASKED])):** The cited `[-0.28, -0.17] min` projection uses 6-task `B2b`-only variance (`SD = 4.8813 s`) assuming `B3` delay and variance $\approx 0$ (explicitly flagged in [ag-rereview-factcheck-20261211.md]([MASKED])), without noting that assumption in §7.3.
  2. **Vague sensitivity-check criterion after removing $-\delta$ ([L419]([MASKED]), [L519]([MASKED])):** `主推定対象の区間の位置づけが変わらないか` is undefined without a threshold. Additionally, §5.6 [L419]([MASKED]) cites only `途中打切り` (`下限＝観測済み時間`), omitting `計測欠測` (`下限＝0`), and §3.5 [L300]([MASKED]) syntactically nests known-`T2` mid-observation truncation under `計測欠測のジョブは`.
  3. **Mechanical State 3-Q precedence & partial-block cutoff analysis:** §3.1 step (3) ([L257]([MASKED])) and §3.5’s numbered State 3 triggers ([L291–L294]([MASKED])) do not list `turn_status == usage_limited → 状態3-Q` inline (leaving precedence over partial/empty output implicit); and §5.9 [L449]([MASKED]) should confirm explicitly that if cutoff splits a wave/block, primary per-task means use all submitted eligible slots (paired with a complete-wave sensitivity check).
  4. **Residual hypothesis-testing phrasing:** §7.1 [L496]([MASKED]) still reads `主検定の構成要素4点` and §7.4 [L517]([MASKED]) reads `主判定には使わない`.
- **Concrete fix:** Add the `B3 ≈ 0` variance caveat in §7.3 L508; specify in §5.6 L419 and §7.4 L519 that sensitivity bounds report the worst/best-case estimand point estimates and 95% CIs and check whether the sign or inclusion of `0` changes (and include `計測欠測` with lower bound `0` in §5.6 L419 while separating the two subjects in §3.5 L300); add `usage_limited → 状態3-Q` explicitly into §3.1 step (3) and §3.5’s numbered list; clarify partial-wave cutoff handling in §5.9 L449; and replace `主検定`/`主判定` with `主解析`/`主推定` at L496 and L517.

---

### (d) Points Judged Sound

1. **Disciplined estimation-centered reframing for NC-1 (§1.1, §1.2, §5.6, §5.8, §7.1, §9.6):** Rejecting post-preliminary $\delta$-shrinking (Plan A) in favor of estimation with 95% CIs alongside polling load and failure rates—and explicitly barring small or zero-straddling estimates from being treated as protocol failure—is methodologically honest and eliminates the reverse tautology cleanly.
2. **Verbatim preservation of withdrawn hypotheses and decision rules (Appendix [L715–L735]([MASKED]), [decision-nc1-nc4-adoption-20261212.md]([MASKED])):** Recording the author’s formal revocation of `J-V1`’s primary-decision role, disclosing that preliminary-evaluation results informed the restatement prior to main measurement, and archiving the exact withdrawn `H1` and $-\delta$ texts in the Appendix set a high standard of research governance.
3. **Clean NM-3 unification and statistically sound competing-risks separation (§3.5 [L300]([MASKED]), §7.4 [L518–L519]([MASKED])):** Setting `[0, τ]` for unidentifiable-`T2` `計測欠測` and `[observed_time, τ]` for mid-observation truncations removes the §3.5/§7.4 contradiction, while keeping State 3 out of pure-latency imputation and tracking it via the all-submitted within-$\tau$ recovery rate avoids misrepresenting execution failures as retrieval latency.
4. **Core anti-bias safeguards in §5.9 (`状態3-Q` vs `未投入の待機`, [L445, L449–L451]([MASKED])):** Prohibiting substitution by successes, prohibiting selective retries (and excluding `usage_limited` from §3.5 invalid-slot retry), keeping `状態3-Q` in the all-submitted denominator, refusing to backfill cutoff slots, preserving `execution_index` strictly, and honestly keeping the 180-slot quota/wall-clock budget update (`J-V3`) open for the execution plan ([L453]([MASKED])) are all scientifically sound.
5. **Correct A10 preservation of Registry `r2` ([execution-conditions-reconciliation-20261211.md]([MASKED])):** Because R6 altered neither $\Delta_{\text{main}} = 30\text{ s}$ nor the 180-slot assignment structure, avoiding unnecessary regeneration of `expb-v3-20261211-r2` is justified (contingent on the pending `J-V3` budget review retaining 180 slots).
