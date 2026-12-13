# 第1論文 公開前 GO ゲート 第1ラウンド — AG ブラインド独立査読（2026-12-13）

## 実施条件

- **実施日時**: 2026-12-13 09:13–09:21 JST（起動 09:13 JST／出力着地 09:21 JST）
- **実施経路**: VM の AG 席（agy ACP daemon 経由）。`python3 [MASKED] "<依頼文>" <パケット絶対パス>` を setsid で完全分離して起動し、プロセス存続と出力ファイルで実働・完了を確認した。
- **所要**: AG 応答 elapsed = 457.3 秒（stopReason=end_turn、exit=0）
- **レビュー対象（凍結パケット版）**:
  - `[MASKED]`（英語版、838行）
  - SHA-256: `23e7fa467c067a16bd76b4090a420bd1a0c4fca11062a78c93cf300f2b069e0a`（実施前に実測照合済み）
- **AG へ渡したもの（ブラインド規律）**:
  - AG パケット: `[MASKED]`（上記原稿のコピーのみ。コピーの SHA-256 も同一値であることを確認済み）
  - 依頼文: `[MASKED]` — 「未査読 Technical Paper として公開予定の原稿への独立査読」を求める新規の中立な依頼文。観点は一般的な査読観点（主張と証拠の対応、内部整合、分母・会計の完全性、限定の適切さ、再現可能性の記述）に限定した。
  - 過去のレビュー結果・事実確認文書・他席の評価・過去指摘への対応状況は一切渡していない。
- **AG 生出力の保全**: `[MASKED]`（43,425 bytes、無編集）
- **原稿の変更**: なし。sync_docs.py は実施していない（統括の集約時に実施）。

## AG の総合判定

**AG 明示の総合判定: "Major Revision Required Before Public Release."**（公開前に大幅改訂が必要）

AG の要旨（生出力の忠実な転記）:

- 原稿は現状では、未査読プレプリント／Technical Paper としても**公開準備ができていない（not ready for public release）**。主因は、未記入の author-account／publication プレースホルダと内部の drafting conventions が残っていること（Critical C1）、および複数の数値・会計・内部整合・再現可能性の問題が解消されるまで技術的主張が独立に立たないこと（Major M1–M7）。
- 同時に AG は方法論上の強みを明記している:
  - **Strong analytical integrity and transparency**: 測定前プロトコル改訂（v2→v3、確証的 H1 の撤回、denominator 欠如による H2 の格下げ）、pre-redesign baseline の T1→T3 conflation 訂正、Experiment B のインフラ再起動、Experiment C の attended downgrade と control 再実行の逸脱、daemon CPU 会計の非対称性が、異例な率直さで開示されている。
  - **Verified primary arithmetic**: AG の独立再計算で、Table B（baseline mean 18.60 min、median 10.45 min、IQR 9.72 min）、Table 2（paired mean difference −0.245 min、95% CI [−0.269, −0.220]、df=11、Walsh/Hodges–Lehmann 感度境界、stratum summaries）、Table 2a（component sums）、Table 4、Table 5、Table F（10 segments にわたる 180 records）、Table 6 の group/overall recovery counts（78/95 recovered、17 failed、M5=1、M7=7）が報告値と clean に一致した。
  - **Careful literature positioning**: §2 と Table 1 が、最も近い先行研究（AgentRewind、Async-RBench、SentinelBench、PRISM）との範囲の違いを、機構の新規性を過大主張せずに明確に区別している。
- AG の結論文: Critical のブロッカーと下記 7 件の Major を解消すれば、公開可能な Technical Paper の水準に達する。

**件数（AG 分類）: Critical 1件 / Major 7件 / Minor 7件（空のカテゴリなし）**

---

## 指摘一覧（AG 生出力からの忠実な転記）

### Critical

#### C1. 未記入プレースホルダ、drafting boilerplate、およびプレースホルダ指示内部の矛盾が公開を阻む
- **箇所**: L8、§1.1 L24、§1.3 L40、§9 L768。加えて working-draft 措辞（"this draft"、"provisional"）が §5 L382、§5.5 L534–L540、§5.9 L625、§6.7 L684–L698、§7 L728、§8 L754。
- **問題**: 文字通り未完成のプレースホルダが残る: `[AUTHOR'S ACCOUNT: …]` ブロック2件（L24、L40）、Data and Code Availability の `[PLACEHOLDER — at publication: …]` ブロック（L768）、内部 drafting-conventions banner（L8）。さらに L24 は著者に「primary materials（例: weekly reflections）」に基づく記述を求めるが、これは §4.2 L224 の「the intended vehicle of self-report (weekly reflections) has no records either」と直接矛盾する。
- **解消条件**: 著者執筆の2 passages を完成・挿入する（存在しない weekly reflections に言及しない）、L8 の banner を除去する、L768 を §7 L728 と整合した最終版の data/code availability 文に置換する、内部 working-draft 措辞（"this draft"、"provisional — will be regenerated"）を release-ready な措辞に置換する。

### Major

#### M1. §1.3 の因果的 framing と Experiment B の実際の設計の不一致。用語（"retrieval" vs "terminal-state confirmation"）と T3/T4a の逐次 vs 並行 framing の不整合が重なる
- **箇所**: §1.3 L34–L36、§2 L48、§2.6 L88、Table 1 L94–L96、§4.2 L222–L226、§4.6.2 L328–L338、§5.7 L548–L558。
- **問題**:
  1. §1.3 L34–L36 は、実行管理を AI (LLM) から決定論的プログラムへ移す研究として framing し「what changes under this separation」を問い、その completion-to-retrieval delay への効果は「primarily in a controlled comparison (Experiment B)」で検討されると述べる。しかし §4.6.2 が明確にする通り、主要な両アーム（B2b と B3）はともに LLM を含まない決定論的プログラムで、同一の Agent Controller 基盤上で動き、その event-driven delivery、persistent storage、ACK 機構は全アームで同一に実行される。したがって Experiment B は実行管理の LLM からの分離を評価しておらず、result delivery/retrieval も変化させていない（T2→T4a は全アームで約0.3秒、180件中146件で T3 に先行、§5.7 L550–L552）。§4.6.2 L338、§5.1 L401、§6.1 L658、§7 L718 は主張を external observation path に正しく限定している一方、§1.3 と "retrieval delay"／"missed retrievals"／"retrieval achievement" への反復的言及（例: L36、L48、L222、L374、L453、L516）は Experiment B が比較する内容を過大に述べる。
  2. §2.6 L88（"T3 to T4a"）、Table 1 L94（"From job completion (T2) to retrieval, presentation, and confirmed persistence (T3, T4a)"）、§4.2 L226（"T2→T3→T4a→T4b"）は T3→T4a を逐次的進行として描き、Table 1 は presentation を `(T3, T4a)` の下に置く（presentation は T4b であり Experiment B では out of scope）。これは §5.7 L552 と Figure 5 L558（T2→T3 と T2→T4a は並行経路であり T3→T4a 段階は存在しない）と矛盾する。
- **解消条件**: §1.3、§2、Table 1、§4.2 を §4.6.2 と §5.7 に合わせて改訂する: Experiment B が分離するのは実行管理の LLM からの分離の*後*の決定論的 external observation path のみであることを冒頭で述べる、Experiment B の T2→T3 endpoint には "terminal-state confirmation" を一貫して使う、Table 1 の `(T3, T4a)` から "presentation" を除く、評価対象基盤では T2→T3 と T2→T4a が並行に動作することを冒頭で明確化する。

#### M2. preliminary Δ=60 s poll counts の未説明の数値異常（Table D、§5.5、Figure 4）
- **箇所**: §4.6.2 L340、Table D L349、§4.6.2 L356、Table 4 L501–L512、§5.5 L534、Figure 4 L538–L540。
- **問題**: 述べられた polling schedule（`T1 + phase + kΔ`、`k = 0, 1, 2, …`、L356）の下では、duration `D` の job は期待値で `D/Δ + 1` 回の poll を受ける。6つの preliminary tasks（T-02、T-04、T-06、T-10、T-11、T-12、Table 4 の durations は平均約83秒、T-10 は平均約244秒）では、Δ=1 s（mean 85.6、max 271）、Δ=5 s（mean 16.4、max 52）、Δ=30 s（mean 3.6、max 9）の報告 poll counts とよく一致し、main run でも一致する（B2b: 3.28 vs 期待 3.29、B2R: 1.10 vs 期待 1.07）。しかし **Δ=60 s** では Table D は **maximum 2 polls/job**、§5.5 は **mean 1.3 polls/job** を報告する。4分の task（T-10）は Δ=60 s で 4–6 回の poll を受けなければならないはずであり、6-task 平均約83秒は約2.4 polls/job を含意する（mean 1.3 polls/job は平均 task duration 約18秒、18 slots のいずれも約120秒を超えないことを含意する）。Δ=60 s は E4 ではなく E5 で失格となったが、その load 値は Figure 4 にプロットされ、§5.5 で sensitivity curve の一部として引用されている。
- **解消条件**: Δ=60 s preliminary-evaluation logs を監査して `max = 2`／`mean = 1.3` の乖離の原因を特定し（例: T-10 が異常に短く走ったか、polling grid や task subset が異なったか、計算／転記エラーか）、Table D、§5.5、Figure 4 を訂正するか明示的に説明する。

#### M3. Experiment B の会計ギャップ: state 3-Q job の full-denominator 分子の一貫性の欠如、および task-verification（`check.py`）結果の欠落
- **箇所**: §4.3 L241、Table C L295–L313、§4.7 L372、§5.2 L449–L455、Table 3 L480–L491、§5.7 L550・L558。
- **問題**:
  1. *`EB-T-05-B3-R3`（state 3-Q）に対する incompatible な full-denominator 分子*: §5.2 L453 では B3 の 5分 retrieval achievement（full submitted denominator）は **59/60**（state 3-Q job を分子から除外）。2文後および Table 3 L491 では B3 の `Retrieved within τ (of all submitted)` は **60/60 (100.0%)**（state 3-Q job を分子に含む）。当該 job の実際の `T3−T2` は一度も述べられていない（§5.7 L550 の `T4a−T2 = 0.264 s` のみ）ため、`T3−T2` が5分から30分の間にあったのか、"retrieved within threshold" の incompatible な定義が2つ使われたのかが不明。さらに §4.7 L372 は within-τ full-denominator proportion を「eligible-only primary analysis の selection effect を露わにする」ために定義しているのに、除外された state 3-Q job を 100% として数えることは selection の差異を露わにするのではなく覆い隠す。同様に §5.7 L550 は n=59 の B3 `T2→T3` median（`0.384 s`、Table 2 と一致）を引用する一方、Figure 5 の caption L558 は "Population: all 180 submitted jobs (60 per condition)" と述べ、Figure 5 の B3 `T2→T3` median が n=59 か n=60 かを明確にしていない。
  2. *task-verification（`check.py`）結果の欠落*: §4.5 と Table C は12個の mechanical completion checkers（`check.py`、「the sole, mechanical arbiter of completion」）を規定し、§4.3 L241 は `turn_status = completed` が「the verification-failure path」を含むことを明記する。しかし Section 5 は、179件の State-1 jobs のうち各条件で何件が `check.py` に pass／fail したかを一度も報告しておらず、読者は tasks が実際に成功したか、verification-failure rates がアーム間で異なったかを判断できない。
- **解消条件**: `EB-T-05-B3-R3` の正確な `T3−T2` を報告する、5分および within-τ の両 full-denominator proportions に単一の明示的に定義された分子規約を適用する（または "State 1 confirmed within threshold" と "any terminal state confirmed within threshold" を区別して Table 3 が state 3-Q の除外を露わにするようにする）、Figure 5 の B3 `T2→T3` bar について n=59 か n=60 かを明確化する、mechanical checker（`check.py`）の pass/fail counts を条件別（望ましくは task 別）に §5.2 または §5.3 で報告する。

#### M4. Drill A3 と Experiment C cell C-F2 の未調整の矛盾、および C-F3-w3、C-F7-long、C-F11 の failure/timing 機構の未説明
- **箇所**: §3.4 L152、§3.8 Table A L182、§3.9 L204、§5.8 Table 6 L578–L579・L586–L587・L598–L599、§5.8 L615–L619。
- **問題**: Experiment C の4件の critical な所見に調整も機構的説明もない:
  1. *Drill A3 vs C-F2 の矛盾*: Table A L182 は Drill A3（"App-server process SIGKILLed mid-run" → "Job reaches `interrupted` with an ACK"）が **passed** と報告する。しかし §5.8 L615 では cell C-F2（"the executor's app-server was killed while the Controller survived"）が **0/5 で失敗**し、5件すべてが `"unknown"` に留まった（M7=5）。原稿はこの直接的矛盾を一度も認めず説明しない。
  2. *未説明の不可逆な result loss（`C-F3-w3`）と backoff 未満の recovery time*: §5.8 L615 は `C-F3-w3` で completion が sending side に記録されたのに result が receiver に届かず「the loss is irreversible (M5 = 1)」と報告する。§3.4 L152 の indefinite redelivery contract と backoff schedule `[30, 120, 600, 600]` s（§3.9 L204）を踏まえると、未 ACK の completed result が 10秒の receiver restart の後、12分の cap 内で不可逆に失われ得る理由の説明がない。また他の4件の C-F3 trials が median 11.88 秒で回復した理由（最初の backoff step 30秒よりはるかに短い）も説明がない。
  3. *未説明の C-F7-long timing*: §5.8 L617 は `C-F7-long`（600 s timeout level）が median 45.33 秒で回復し、`C-F7-short`（15 s level: 45.37 s）とほぼ同一だったことを「contrary to the assumption in the long level's cap derivation」と記すが、どの parameter が変化させられたのか、600 s timeout が実際に発動したのか固定の 15 s sender timeout に先行されたのかを検証・説明していない。
  4. *中断に40%失敗しながら C-F11 が 100% Recovered と採点*: §5.8 L619 では mid-execution interrupts が 10 trials 中4件で running turn の abort に失敗した（layer (i) の `sleep 120` 中に 1/5、layer (ii) の `sleep 60` 中に 3/5）が、それらの turns は completion まで走り切った。それでも Table 6 は 10/10 すべてを `Recovered`（`M2 = 1.00`）と採点する。`interrupt` が sleeping job を止められなかった理由も、中断が効かなかったのに "pass" を正当化する正確な M1 pass criterion も説明されていない。
- **解消条件**: Drill A3 と C-F2 を明示的に調整する、`C-F3-w3` の不可逆損失の root-cause 説明（および 30秒 backoff に対する 11.88秒 recovery time の説明）を提供する、`C-F7-long` が `C-F7-short` と同一に振る舞った理由を検証・説明する、C-F11 の正確な pass criterion を述べ、10件中4件の中断が実行の abort に失敗した理由を論じる。

#### M5. 14件の intervention incidents（Experiment A / H2）と 22件の baseline-period incident records（Experiment C）の未調整の乖離
- **箇所**: §4.2 L224、§4.4 L279、§4.6.1 L322、§4.6.3 L362、§5.10 L635–L650 と Table 7。
- **問題**: Experiment A と H2 は固定された **14 intervention incidents** の corpus（`incident-list-initial-20261130.md`、Table 7）を分析する一方、§4.6.3 L362 は Experiment C の fault-population mapping が **22 baseline-period incident records** を対象とすると述べる（"16 non-terminal and 6 terminal; of these, 3 map to implemented faults, 4 are retained as structural background, 2 serve as sources, and 13 stand on the reasoned exclusion list"）。原稿は、14 records と 22 records がどう関係するのか、追加の8 records がどこから来るのか、"non-terminal vs. terminal" と "structural background vs. sources" が何を指すのかを一度も説明しない。
- **解消条件**: Table 7 の 14-incident list と §4.6.3 の 22-record corpus を明示的に調整し、追加8 records の provenance を述べ、§4.6.3 で使われる taxonomy terms を定義する。

#### M6. Table 8（design-principle evaluation）の内部矛盾、および Table 6 の control-trial 報告の欠落
- **箇所**: §3.8 Table A L187・L189・L193、§5.8 Table 6 L572–L609、§5.8 L621、§6.7 L684 と Table 8 L693–L696。
- **問題**:
  1. *Table 8 が §3.8 Table A と矛盾*: §6.7 L684 は Table 8 が各 principle を「the results of Section 5 and the measurement design of Section 3.8」に対して評価すると明示する。しかし Principle 5（L694）は "No result in §5 or §3.8 addresses session-context preservation" と述べ、§3.8 Table A L189 の Drill A10（cross-restart thread context recall with `context_restore` event, passed）と直接矛盾する。同様に Principle 8（L696、final decision authority and power to stop）は "no evidence in this draft bears on the principle" と述べ、§3.8 Table A の Drills A8（approval gate declined by human）と A13（STOP-ALL flag）、および §5.8 L619 の C-F11 mid-execution interruption 結果を見落としている。さらに Principle 4 の "Supported" の根拠（L693）は、Experiment B segments を fresh job stores で再起動する *measurement driver* を引くが、これは Agent Controller 自体ではなく test harness の性質である。
  2. *L621 の主張に反して Table 6 が control trials を欠く*: §5.8 Disclosure (iv) L621 は as-executed control count 25/25 が「the count reported in the Results above ('all 25 control trials completed normally') and in Table 6」だと主張する。しかし Table 6 には control-trial の rows も counts も一切なく、control arms の baseline T2→T3 / T2→T4a 値もどこにも報告されていない（Table 6 Part B の M4 differences のみ）。加えて Table 6 Part B は行ごとの sample sizes を欠き（C-F3 の M4 が n=4 の recovered trials に依ることが不明瞭）、C-F3 の T2→T3 entries は説明なく `—` のままである。
- **解消条件**: Table 8 を §3.8 Table A と調整する（single-trial drills を formal evaluation ではなく demonstration-only として扱うなら、「§3.8 の結果は存在しない」と主張するのではなくその旨を明示し、Principle 4 は driver restart script ではなく Agent Controller の証拠に基づける）。Table 6 に簡潔な control-trial summary（as-executed 25/25 と registered-rule 24/25 の両 counts、および control baseline latencies）を追加し、Table 6 Part B に `n` を報告し、C-F3 の `—` entries を説明する。

#### M7. 独立した再現可能性のための記述と artefact availability の不足（Experiments B and C）
- **箇所**: §2.1 L52、§4.3 L241、§4.6.3 L362–L364、§5 Table E L384–L397、§5.7 L550–L552、§5.8 L562–L621 と Table 6、§7 L710・L728、Table G L730–L751。
- **問題**: 第三者による原稿からの再現を妨げる具体的なギャップが4件:
  1. *Experiments B・C 双方で未記録の model、inference、host specifications*: Table E と §4.6.3 L364 は、executor の underlying model ID、inference parameters（temperature、reasoning effort 等）、host OS / VM CPU & RAM が記録されず、`codex-cli 0.169.0` が main-run manifest 自体に stamped されていなかったことを開示する。これは §2.1 L52 で明示的に採用された Baltes et al. (2026) の empirical LLM reporting guidelines に及ばない。さらに §7 L710 はこのギャップを "Run-manifest disclosure gap in Experiment B" と題するが、同一のギャップが Experiment C にも適用されることを欠いている。
  2. *Experiment C fault-injection protocol の記述不足*: Table 6 は 19 fault IDs を列挙するが、各 cell を fixture（FX-A/B/C/D — 19 cells 中 11 の fixture は一度も述べられない）、apparatus（shim vs no-shim）、正確な injection mechanism/timing（例: C-F12 における "infrastructure window disruption" と proxy launcher が何をするのか、C-F3 と C-F8 を operationally 区別するものは何か）、正確な M3 start/end anchors（L568 は "fault-specific anchors; for most cells, injection to acknowledgement" と述べるのみ）に mapping する specification table がない。
  3. *B3 における T3 operationalization の曖昧さ*: §4.3 L241 は B3 の T3 を「the Controller's first successful reconciliation, taken from harness-side records」と定義する一方、§4.6.2 L333–L338 は B3 を "event subscription" と記述し、§5.7 L550–L552 は Receiver persistence（`inbox.received_at`、median 0.293 s）が約26件以上の B3 jobs で T3（median 0.384 s）に先行したことを示す。B3 の T3 を stamp する harness 内の正確な software event/message（およびそれが `jobs.completed_at` とどう異なるか）が一義的に述べられていない。
  4. *Unavailable artefacts と post-hoc の Protocol v3 hash*: 参照される code、fixtures、protocols、internal paths（`[MASKED]`、`agent-control/…`、`protocol/…`）はすべて現在 unreleased であり（§7 L728）、Table G L734・L750 の Protocol v3 の SHA-256 hash は pre-run ではなく post hoc に計算された。
- **解消条件**: 簡潔な Experiment C specification table（cell、fault description、fixture、shim mode、injection mechanism/timing、M3 anchor、pass criteria）を追加する、B3 の T3 を stamp する正確な harness event を特定する、§7 L710 を Experiment C の対応する environment-disclosure gap を含むよう拡張する（model/OS metadata が locked logs から復元不能ならその旨を明示する）、公開 reproducibility-package release の決定を最終化し、未公開の internal paths への opaque な参照を避ける。

### Minor

#### m1. baseline maximum の不整合（"about 95 minutes" vs 94.12 min / "up to 94 minutes"）
- **箇所**: §1.2 L30 vs Abstract L12、Table B L275、§5.10 L635、§8 L754。
- **問題**: §1.2 は stall を "about 95 minutes" と引くが、Table B の baseline maximum は 94.12 min（Abstract と Conclusion では "up to 94 minutes"）。9.5時間の stall（§5.10 で `INC-20261125-01` に明示的に結び付けられている）とは異なり、"about 95 minutes" の数値は 94.12 min と一貫した丸めでもなく、別の incident ID にも結び付けられていない。
- **解消条件**: baseline maximum を指すなら "94 minutes"（94.12 min）に訂正する、別の intervention record なら具体的な incident ID を引く。

#### m2. §1.4 における four-time-point framework と Section 5 roadmap の不正確な要約
- **箇所**: §1.4 L44 vs §4.3 L232–L237、§5.7–§5.10。
- **問題**: §1.4 は4つの time points を "completion, retrieval, persistent storage with acknowledgement, and display" と列挙し、T1（dispatch）を欠き、細分である T4a と T4b を4つのうちの2つとして数えている。また Section 5 を「Experiments B and C」の報告としてのみ要約し、staged latency（§5.7）、Experiment A（§5.9）、H2 exploratory material（§5.10）を欠いている。
- **解消条件**: §1.4 の記述を §4.3 の T1–T4 に整合させる（T4 の T4a/T4b/T4c への細分を注記する）、Section 5 roadmap を更新する。

#### m3. scoping-review 報告の slips（"three" vs 4件の close-read works、seed papers と search queries の未命名）
- **箇所**: §2 L48、§7 L726。
- **問題**: §7 L726 は "close reading of the **three** nearest works" と述べながら括弧内に **4** 作品（AgentRewind、SentinelBench、Async-RBench、PRISM）を列挙する — PRISM 追加時の明らかな残り。加えて §2 L48 は "the two nearest known works" からの citation-graph tracing に言及するがその2作品を命名せず、§2・§7 のいずれも OpenAlex/Semantic Scholar の完全な query strings を列挙していない。
- **解消条件**: §7 の "three" を "four" に変更する、§2 で citation-graph の seed 2作品を命名する、完全な query strings を記録する。

#### m4. sign-flip permutation test の結果が Methods（§4.7）に置かれ Results（§5.1）から欠落
- **箇所**: §4.7 L368–L370 vs §5.1 L403。
- **問題**: exact sign-flip randomization test の実証的結果（`p = 0.000488`、4,096 sign patterns 中2件）が Results（§5.1）ではなく Methods（§4.7 L370）の中で報告され、それが pre-registered か post-hoc かが述べられていない（L368 は pre-registered sensitivity alternatives として bootstrap と Hodges–Lehmann のみを挙げる）。
- **解消条件**: 実証的結果（`p = 0.000488`）を他の sensitivity analyses と並べて §5.1 へ移し、当該 test が pre-registered か post-hoc かを明示する。

#### m5. confirmatory decision rule の撤回後に残る "primary decision" 措辞
- **箇所**: §4.6.2 L334、§4.7 L370・L372・L376、§5.1 L403・L407・L434、§6.1 L660。
- **問題**: §4.2 と §4.7 は confirmatory decision rule が撤回され「no support / exclude / suspend decision is taken」（L368）と確立しているのに、複数の passages がなお "the primary decision" や "whether the Section 4.7 decision changes inside the bounds"（L372）に言及する。
- **解消条件**: これらの残存する言及を "primary estimate" / "primary estimand and interval" への言及に更新する。

#### m6. Table F、§5.7、§5.8（C-F4-ii M7）における minor な会計・診断詳細の欠落
- **箇所**: §5.2 L459 と Table F L467–L469、§5.7 L552、§5.8 L615。
- **問題**: (a) Table F の Segments 3–5 は scheduler reaping の前に 2–5.5 分続き 0 records を生んだが、slot 33 がそれら3 segments の間に開始され abort されたかどうか（および workspace が各回 clean されたか）が述べられていない。(b) §5.7 は T4a が全体で 146/180 jobs で T3 に先行したと報告するが、条件別（B2R、B2b、B3）の内訳を与えていない。(c) §5.8 L615 は `C-F4-ii-w4` について `M7 = 1` と報告するが、M7 のどの limb が発動したか、他の4件の C-F4-ii trials（および M7=0 だった C-F16。frozen Controller は自らの store を更新できなかったため）とどう異なったかが述べられていない。
- **解消条件**: Segments 3–5 の間に slot 33 が開始したかを明確化する、§5.7 で 146/180 の条件別 counts を提供する、`C-F4-ii-w4` で発動した M7 の limb を述べる。

#### m7. §9 author-approval record の不完全さと editorial/structural polish
- **箇所**: Abstract L12、§3.2 L127 vs §3.3 L141、§3.8 L174 vs Table A L180・L194、§4.3 L243 と Table 3 L489、Table 5 L520、§9 L762、References L802・L808・L824。
- **問題**:
  - §9 L762 は Experiment B の author approval points を列挙するが、Experiment C の freeze、attended-downgrade、execution approvals を欠く。
  - §3.8 L174 は15件の acceptance drills を "fifteen fault drills" と呼ぶが、A1（normal completions）と A14（A1 への metrics query）は fault を注入しない。
  - §3.3 L141 は `dispatched → running → completed → delivered → acknowledged` を単一の線形系列として描くが、§3.2 の3つの独立 axes にもかかわらず `queued`（§3.2 と Drill A13 で命名）を含まない。同様に §4.3 L243 は `duplicate execution` を "state 6" と列挙するが、Table 3 はそれを mutually exclusive な state partition ではなく orthogonal な event count として扱う。
  - Table numbering は2つの並行 system が交錯する（`Table 1`、`Tables A–E`、`Table 2`、`Table 2a`、`Table F`、`Tables 3–8`、`Table G`）うえ、番号なし table が3件ある（L232、L253、L330）。
  - Abstract L12 は内部 section reference（`§7`）を含み、導入なく "the superseded partial record" に言及する。Table 5 L520 は未公開の "companion panel (analysis outputs)" を指す。References は Van de Vyvere et al. (2020)（L824）で author initials を欠き、grey-literature documentation（L802、L808）で URL を欠く。
- **解消条件**: §9 に Experiment C の approval milestones を追加する、§3.8 では "acceptance drills" を一貫して使う、`queued`、axis orthogonality、State 6 の event-count としての性質を明確化する、table numbering を統一する（または Tables A–G を Appendix へ移す）、Abstract を self-contained にする、dangling な companion-panel 参照を除去する、reference formatting を標準化する。

---

## GO 判定

**判定: NO-GO（第1ラウンドでは GO 不成立）**

- GO 成立条件は「Critical／Major の未解消指摘が0件」（Minor は容認理由の記録を条件に GO 可）。
- 本ラウンドの AG 指摘は **Critical 1件（C1）・Major 7件（M1–M7）がすべて未解消** であり、条件を満たさない。Minor 7件（m1–m7）の存否は本判定に影響しない。
- AG 自身の総合判定も "Major Revision Required Before Public Release" であり、上記 NO-GO と一致する（本 GO 判定は統括側のゲート条件の適用であり、AG の総合判定と区別してここに明記する）。

## 証跡

- AG 生出力（無編集）: `[MASKED]`（43,425 bytes）
- AG 実行ログ: `[MASKED]`（`[stopReason=end_turn elapsed=457.3s]`、`exit=0`）
- AG パケット: `[MASKED]`（SHA-256 は対象版と同一）
- 依頼文: `[MASKED]`
