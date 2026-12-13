# AG C 統合後レビューの新規指摘 N9〜N14 の事実確認

- 実施：2026-12-13。対象指摘：`protocol/ag-manuscript-postc-review-result-20261213.md` の新規指摘 N9〜N14（Major 4件／Minor 2件）。
- 対象原稿：現行版（英語版 SHA-256 `7878c27f79b87a99031af39f4029f25d4cf992da3d23da9abb939ce37dc84e8c`、827行／日本語版 `775476404716baf4c8e58123507f565aa1ac934c41ebabdf03a1c48754b22b27`、876行）。AG レビューのパケット（`10f09787…`）との差分は、統括の対照訂正 patch（§5.8 開示 (iv) 追加・§7 追加文・Table 6 Part B キャプションと群2本文の対照群帰属訂正。記録 `protocol/exp-c-control-retrial-addendum-20261213.md` §9）のみ。判定は現行版に対して行い、N9 では patch で解消した部分を切り分ける。
- 日本語版は英語版の鏡写し（訂正記録 §9 で patch の英日一致を確認済み。本確認でも Table F のプレースホルダと Table 7 の件数文が日版に同形で存在することを現物確認した）。以下の節・行番号は英語版のもの。修正仕様は英日両版に適用する。
- 原稿への編集は本確認では行っていない。
- 一次記録の所在：実験C 台帳 `[MASKED]`、ドライバログ 同 `driver.log`、証跡退避 同 `failed-attempts/`、実行記録 `protocol/experiment-c-main-run-log-20261212.md`、ポストラン突合 `[MASKED]`、採点 `[MASKED]`・`manual-review.md`、採点コード `drills/score_exp_c.py`、凍結正本 `protocol/experiment-c-preregistration-FREEZE-READY-20261212.md`、凍結宣言 `protocol/experiment-c-freeze-declaration-20261212.md`、対照訂正記録 `protocol/exp-c-control-retrial-addendum-20261213.md`。

## 判定サマリ

| 指摘 | 判定 |
|---|---|
| N9（Major）会計・分類根拠の未開示 | **部分的に正しい**（対照分は統括 patch で解消済み。試行総数・台帳行を持たない元試行4件・fault 側の登録規則会計は原稿に無い） |
| N10（Major）Table 6 の Excluded=0 と開示の矛盾 | **正しい** |
| N11（Major）C-F5 変種の無限定な合算＋§5.8 の自己矛盾 | **正しい** |
| N12（Major）C の仕様・証跡の欠落群 | **正しい**（ただし未報告セル数と無名対照群の数に AG の数え違いが各1件。C-F16 の M7 の含意部分は部分的に正しい） |
| N13（Minor）Figure 7 と 6 の順序逆転 | **正しい** |
| N14（Minor）横断的な不整合の束 | 項目別：§4.1 参照＝**正しい**／Table F プレースホルダ＝**正しい**／Table 7 件数＝**正しい**／Table 8 隣接行＋C 未接続＝**部分的に正しい**／§8 の17失敗要約＝**正しい** |

---

## N9（Major）：再計測5試行の登録規則での会計と元試行の分類根拠、および台帳行を残さない無効化試行4件

### 一次記録から再構成した会計の全体像

| 区分 | 件数 | 一次記録 |
|---|---|---|
| 試行の開始総数（attempts） | **125** | `driver.log` の `trial_start` は125件。再計測5試行はいずれも `trial_start` がちょうど2回（元試行＋再計測） |
| 台帳行 | **121** | `ledger.jsonl` 121行＝分類を持つ120件＋部分レコード1件 |
| 分類を持ち Table 6 に数えられる試行 | 120 | 採点 `scores.jsonl`（121行＝120＋部分レコード行） |
| 部分レコード（台帳行あり・分類なし） | 1 | C-F12-w1 元試行。`classification=None` の行が台帳に残る |
| 台帳行を残さない無効化された元試行 | **4** | C-F7-short-w1、C-F12-w2、CTRL-FXB-SHIM-w3、C-F11-ii-w5 |

- 再計測5件の台帳行は全て `is_retry: false` で、台帳上は再計測であることがフラグされていない（再計測の同定は driver.log と証跡退避ディレクトリによる）。
- 総消費125回は上限139枠の内側にあるが、139枠の登録上の構成は fault セルの再試行のみであり、対照の再実施の枠は含まれていない（訂正記録 §6）。

### 元試行ごとの無効化の分類根拠（一次記録）

| 元試行 | 無効化の原因 | 台帳行 | 証跡 | 再計測の分類 |
|---|---|---|---|---|
| C-F12-w1 | 装置故障：ドライバ側のプロキシ起動ラッパ欠落で注入が一度も成立せず例外終了（実行記録 §5.2 表#2・§5.3、突合 #10） | あり（部分レコード、分類なし） | `failed-attempts/C-F12-w1-seg2/` | recovered |
| C-F7-short-w1 | VM リプレースによる中断（セグメント3消滅、実行記録 §5・§8） | なし | `failed-attempts/C-F7-short-w1-seg3/` | recovered |
| C-F12-w2 | VM リプレースによる中断（セグメント4消滅、boot 2026-12-12 22:30:56、実行記録 §5・§8） | なし | `failed-attempts/C-F12-w2-seg4/` | recovered |
| CTRL-FXB-SHIM-w3 | VM リプレースによる中断（セグメント6消滅、元試行の開始は driver.log 2026-12-13 02:10:42、実行記録 §8.3、訂正記録 §4） | なし | `failed-attempts/CTRL-FXB-SHIM-w3-seg6/` | control_completed |
| C-F11-ii-w5 | VM リプレースによる中断（セグメント7消滅、実行記録 §5・§8） | なし | `failed-attempts/C-F11-ii-w5-seg7/` | recovered |

### 登録規則での会計（確定値）

- **fault セル**：元試行はいずれも凍結正本 §0.4 の計測故障（ハーネス側の記録欠落）に該当し分母に入らず、再試行（セルあたり1回まで）が当該スロットの実施として数えられる。したがって登録規則での件数は実施形と**同一**（全セル分母5、fault 95件＝回復78＋失敗17、Table 6 の数値は不変）。登録規則との相違は実施位置（最終 wave 末尾ではなく中断直後のセグメント再開時）のみで、これは突合 #11・原稿 §5.8 逸脱開示 (i) で開示済み。
- **対照**：登録規則では再実施の対象外で当該 wave は欠測。CTRL-FXB-SHIM 群＝完了4＋欠測1、対照全体＝完了24＋欠測1／計画25（訂正記録 §6 で確定済み）。
- **試行総数の会計**：初回投入120スロット＋再試行5回＝開始125回。その内訳は、分類を持つ実施120件（うち5件が再試行としての実施）＋部分レコード1件＋台帳行を持たない元試行4件。

### 現行原稿との切り分け（N9 のうち patch で解消した部分）

- **解消済み**：対照分の登録規則会計は、レビューパケットより後に着地した patch で原稿に入った。§5.8 逸脱開示 (iv) が元試行との紐づけ（開始時刻・VM リプレースによる無効化・台帳記録なし）・登録規則（§3.1 の欠測扱い）・運用 25/25 と登録規則 24＋欠測1 の併記・fault 結果と M4 への影響なしを明記し、§7 にも適格性の逸脱として併記がある。N9 が「登録規則での会計数値が原稿のどこにも報告されず」とした部分のうち対照分は現行版では成立しない。
- **残存（AG の指摘が現行版でも正しい部分）**：
  1. 試行総数125回と、その内訳（分類120＋部分1＋台帳行なし4）が原稿のどこにも無い。原稿 §5.8「Execution accounting」は台帳121行と上限139の対比のみで、開始総数に触れていない。
  2. fault 側4試行の元試行の無効化根拠が原稿に試行単位で書かれていない（C-F12-w1 の装置故障のみ「Execution accounting」が開示。残り4件は「Five virtual-machine replacements interrupted the run」という総括文のみで、どの試行がどの境界で無効化したかの対応が無い）。逸脱開示 (i) は "the interruption that had invalidated the original attempt" と述べるが原因の内訳は示さない。
  3. fault 側の登録規則会計（実施形と件数が同一であること）が原稿に明記されていない。§7 は「the post-run record, which preserves both the registered-rule accounting and the as-executed classifications」と未公表の内部記録への参照で済ませており、同一である旨の言明が無い。

### 判定：部分的に正しい

AG の算術（125試行に対し台帳121行、4件の元試行が台帳行を残していない）は一次記録と完全に一致する。分類根拠の未記載と登録規則会計の未報告も、fault 側については現行版でも正しい。ただし対照分は統括 patch (iv) により登録規則会計・分類根拠とも原稿に開示済みであり、その範囲では指摘は解消している。

### 修正仕様

- §5.8「Execution accounting」に会計段落を追加する：開始総数125回（初回投入120＋再試行5）、台帳121行の内訳（分類120＋部分レコード1）、台帳行を持たない元試行4件の存在と証跡の所在（failed-attempts/ に保全）。
- 同節に元試行5件の無効化根拠を試行単位で1文ずつ（または小表で）記載する：C-F12-w1＝装置故障（注入未成立）、他4件＝VM リプレースによる中断（対応するセグメント境界を明記）。
- 登録規則会計の言明を追加する：fault セルでは登録規則でも件数は Table 6 と同一（元試行は §0.4 の計測故障として分母外、再試行が実施分。相違は実施位置のみ）であり、対照のみ (iv) のとおり読みが異なる。
- §7 の "the post-run record, which preserves both the registered-rule accounting..." の参照は、上記の言明を §5.8 に入れたうえで、詳細の所在としての参照に格下げできる。

---

## N10（Major）：Table 6 の Excluded 列（全セル 0）とキャプション・本文の除外開示の矛盾

### 根拠（現行原稿）

- Table 6 の C-F12 行：`| C-F12 | 5 | 5 | 0 | 0 | 0 | 1.00 | …`（Denominator 5／Recovered 5／Recovery failed 0／Not-run 0／**Excluded 0**）。
- Table 6 キャプションは同一文内で両方を述べる：「not-run and excluded counts are 0 in every cell」と「The C-F12 denominator excludes one partial record (apparatus failure; see text): the cell has six ledger rows, of which five are scored trials.」
- §5.8「Execution accounting」も部分レコードについて "which is excluded from every denominator" と原稿自身の語で「除外」を使っている。

### 判定：正しい

除外の事実自体は本文とキャプションで開示されている（情報の欠落ではない）。欠陥は、原稿自身が "excluded" と呼ぶレコードが存在しながら、Excluded 列と「全セル 0」の包括文が 0 を印刷している内部不整合であり、AG の指摘どおりである。なお他の4件の無効化元試行は台帳行自体が無いため Excluded 列には現れようがない（N9 の領域）。

### 修正仕様

- Table 6 の C-F12 行の Excluded を **1** にし、キャプションの包括文を「not-run counts are 0 in every cell; the single excluded record is the C-F12-w1 partial record (Excluded = 1 in that row)」の形に改める。あわせて列の意味をキャプションで定義する（Excluded＝台帳行を持つが採点から除外されたレコード数）。
- Figure 7 キャプションの "Denominators and exclusions as in Table 6" は追随する（文面変更は不要）。

---

## N11（Major）：C-F5 変種の帰属の限定の不整合と §5.8 冒頭文の自己矛盾

### 根拠（現行原稿）

- §5.8 冒頭文（自己矛盾）： "The subject was the production topology of Section 3 with one registered variant: for C-F5, the subject was the periodic-reconciliation variant (`exp-c/periodic-reconcile/v1`; …); every other cell ran against the production configuration, **and all fault trials ran against this one subject version**." —— 2つの被検体版を述べた直後に "this one subject version" と単数で総括しており、文として矛盾する。
- Table 6：C-F5 行に変種であることの脚注・印が無い（他の行と同形）。
- Abstract："while every notification, delivery, and path fault and every non-success terminal state recovered" —— C-F5（完了通知の欠落）は notification fault であり、その回復は変種の性質だが、要旨では無限定に合算されている。§8 も同文を反復する（"recovered 78 of 95 injected-fault trials within their caps — every notification, delivery, and path fault, and every non-success terminal state —"）。
- §6.2："missed notifications, dropped acknowledgements, a receiver crash, a supervisor loss, and controller kills followed by restart were recovered" —— "missed notifications" の回復には C-F5（変種）が含まれ、限定が無い。
- 対照的に §5.8 群2本文は「This result is a property of the periodic-reconciliation variant under test, not of the production configuration without the variant」と正しく限定し、§7 も「The C-F5 results are properties of the periodic-reconciliation variant … not of the production configuration as deployed」と限定している。節間の不整合は実在する。

### 判定：正しい

### 修正仕様

- §5.8 冒頭文の末尾を改める："and all fault trials ran against this one subject version" → "all other fault trials ran against that production configuration"（単一版への言及を削除し、版が2つであることを文の形に一致させる）。
- Table 6 の C-F5 行に脚注印を付け、キャプション末尾に「C-F5's subject was the registered periodic-reconciliation variant, not the production configuration (§5.8 text)」を1文追加する。
- Abstract と §8 の該当文に限定を入れる：例 "every notification, delivery, and path fault — the missed-notification cell under its registered periodic-reconciliation variant — and every non-success terminal state recovered"。
- §6.2 の "missed notifications" を分ける：C-F9（本番構成の起動時照合による回収）と C-F5（変種による回収）を区別する1節に書き換える。

---

## N12（Major）：C の仕様・証跡の欠落群

### (1) M8（観測上限）の未報告セル

凍結正本 §2 で全19セルの M8 が固定されている（分）：

| セル | M8 | セル | M8 | セル | M8 |
|---|---|---|---|---|---|
| C-F1-a | 12 | C-F6 | 6 | C-F12 | 24 |
| C-F1-b | 12 | C-F7-short | 6 | C-F15 | 30 |
| C-F2 | 10 | C-F7-long | 15 | C-F10 | 6 |
| C-F3 | 12 | C-F8 | 6 | C-F11-i | 6 |
| C-F4-i | 10 | C-F9 | 6 | C-F11-ii | 6 |
| C-F4-ii | 10 | C-F14 | 8 | C-F16 | 12 |
| C-F5 | 15 | | | | |

現行原稿 §5.8 が数値で上限を述べているのは **6セル**（C-F2「10-minute cap」、C-F4-ii「10-minute window」、C-F16「12-minute cap」、C-F12「24-minute cap」、C-F11「6-minute cap」＝層 (i)・(ii) 両方に係る1文）。数値の言及が無いのは **13セル**。Figure 7 は全セルの上限を灰色ティックとして図示する（CSV 由来）が、数値の表は無い。
→ **判定：正しい（件数は AG の「14セル」を13セルに訂正。差は C-F11 の1文が両層を覆うかの数え方）**。
修正仕様：Table 6 に M8 列を追加する（上表の値。C-F4-i／C-F4-ii は有限窓10分）。または §5.8 に上限一覧の小表を置く。

### (2) 対照群・fixture・C-F11 層定義・実行環境

- **対照群**：台帳で実在を確認した5群×5件＝25件（CTRL-FXA、CTRL-FXA-SHIM、CTRL-FXB、CTRL-FXB-SHIM、CTRL-FXC）。原稿が名前を挙げるのは FX-A・FX-B・FX-B-SHIM の3群（いずれも Table 6 Part B キャプション内のみ）で、**FX-A-SHIM 群と FX-C 群は原稿のどこにも現れない**（AG は「3群が無名」としたが、正しくは2群）。さらに、どの群についても構成（fixture の種別×シム pass-through の有無）の説明が原稿に無い。
- **fixture**：凍結正本 §1.1 が FX-A／FX-B／FX-C／FX-D の逐語定義（プロンプト・完了条件・観測経路）を固定しているが、原稿 §4.6.3・§5.8 は C の試行課題（fixture）を一切記述していない。
- **C-F11 層定義**：凍結正本 §2 の定義は、層 (i)＝シェル実行中の中断（fixture が `sleep` 開始をファイルマーカーで信号し、ハーネスはマーカー検出後に turn/interrupt を送る）、層 (ii)＝第1の agentMessage 発生後の中断（第1メッセージ→第2の `sleep` の多段プロンプトで層を作り、第1メッセージの記録確認後に interrupt を送る）。原稿は §5.8・Table 6 で層 (i)／(ii) を定義なしに使う。
- **C の実行環境**：§4.6.3・§5.8 に、実験C の実行主体（executor のモデル／CLI）やホスト環境の記載が無い（B の Table E のような「not recorded」の明記も無い）。
→ **判定：正しい（無名対照群の数は2群に訂正）**。
修正仕様：§4.6.3 または §5.8 冒頭に C の実施仕様の小表・段落を追加する（対照5群の構成、fixture 4種の要約、C-F11 層 (i)／(ii) の定義、実行環境。実行環境のうち一次記録に無い要素は B と同様 "not recorded" と明記する）。

### (3) Table G の C ハッシュ欠落

Table G（§7）は「SHA-256 hashes of the locked protocol and dataset underlying **Experiment B's** results」と B のみを対象とし、C の凍結・ロック成果物のハッシュが無い。一方 §5.8 は被検体版の照合を「SHA-256 match」と主張している。一次記録に存在する C 側ハッシュ：
- 事前登録表 FREEZE-READY：`8f310f001124c5d544643a14e825f9a526ca96b7c4a1a1dd5feac5a1d5261d1c`（凍結宣言）
- fault 母集団対応表：`614c7363fd3073b282af66983ef66ef77ed08cab76637bb169602e6bbccdde5e`（同）
- 凍結マニフェストファイル：`6e5c7258b625fd6ffdfcfccf6ae5ba414062b853845adbb131a5f5071d37472f`（同）
- ポストランロック入力（`[MASKED]`）：ledger.jsonl `e774c83a531835ce82dde1bd6a0f06fcef7adbd5b65b660971340eb5a26ffcc2`、run-manifest.json `859ce24cc9651b33ddf2163b09eb0611bd8b8d2e6c5928505b62c9a5e20df432`、driver-status.json `a483008722d74c1180554c0562a7cb82eaad13630bbb98a1dbcbdc17a753a837`、quota-events.jsonl `8b43bd03b7b0a08c8ff388abd73a9610c7899034ab3cd9a25d2b86f24c9c287d`
→ **判定：正しい**。
修正仕様：Table G に C の行（事前登録表・対応表・凍結マニフェスト・台帳・マニフェスト）を追加し、表題の "Experiment B's results" を両実験に改める。

### (4) 重複実行の主張の留保落ち

§7 は留保を正しく書いている：「For ten of the 120 trials (all five C-F2 trials, three C-F16 trials, two C-F4-ii trials), and additionally for the superseded partial C-F12-w1 record, duplicate execution could not be re-derived because no executor rollout exists for those trials」。一次記録（採点 `manual-review.md` の MR-DYN-dup-exec 11件：C-F2 ×5、C-F16-w1/w4/w5、C-F4-ii-w3/w5、C-F12-w1 部分レコード）と一致する。
一方、Abstract は "no duplicate execution … occurred in any trial"、§8 は "no duplicate execution and no human intervention occurred"、§5.8「Results」も "no logical duplication occurred in any of the 120 trials (M6)" と、いずれも rollout 照合不能の留保なしに全称で述べている。
→ **判定：正しい**。
修正仕様：Abstract・§8・§5.8 Results の重複実行の文に §7 の留保の要約を付す（例："no duplicate execution occurred in any trial (for ten trials and the superseded partial record, the rollout-based check could not be performed and the store- and receiver-side indicators alone apply, §7)"）。

### (5) C-F16 の M7 採点と §7 の rollout 件数の関係

一次記録（採点 `scores.jsonl`）では、C-F16 の5試行は全て `real_terminal_unknown = true`（実終端が同定できていない）。rollout ファイル自体が無いのは w1・w4・w5 の3件（`duplicate_executions = null`、MR-DYN-dup-exec の対象）で、w2・w3 は rollout が存在し重複実行の再導出はできた（=0）が、当該ジョブの終端イベントを同定できず実終端は未知のままである。すなわち「rollout が存在する」ことと「実終端が同定できる」ことは別であり、§7 の件数と M7=0 の間に矛盾はない。
採点コード（凍結版 `drills/score_exp_c.py`）の M7 規則は2肢：(a) 実終端が既知で、記録された turn_status がそれと積極的に食い違う場合、または (b) 観測終了時点で記録状態が "unknown" の場合に M7=1。C-F2 は (b) に該当（記録状態 "unknown" ×5 → M7=5）。C-F16 は Controller の凍結により記録状態が "unknown" に遷移せず、実終端も未知のため両肢とも不発で M7=0。C-F4-ii-w4 は (a) に該当（記録 "dispatched"／turn_status なし 対 実終端 interrupted → M7=1）。
原稿 §5.8 は C-F16 について「the jobs' real terminal states remained unknown」と述べるのみで、M7=0 の理由（規則の2肢と本セルの当てはまり方）を説明していない。
→ **判定：部分的に正しい**（「未説明」は正しい。ただし rollout が2件存在するのに実終端が未知であること自体は矛盾ではなく、AG の含意する緊張は一次記録では成立しない）。
修正仕様：§5.8 の Indicators 段落または C-F16 の本文に、M7 の2肢の定義と、C-F16 が両肢とも不発である理由（記録状態は "unknown" に遷移せず、実終端は rollout からも同定不能）を1〜2文で追加する。あわせて C-F2 の M7=5 が (b) 肢によることを明記する。

### N12 総合判定：正しい（(1) の件数13、(2) の無名群2件への訂正と、(5) の含意部分の留保を含む）

---

## N13（Minor）：Figure 7 が Figure 6 より前に出現する順序逆転とファイル名のずれ

### 根拠（現行原稿）

出現順：Figure 1（§3.2、`arch-figure.svg`）→ Figure 2（`figure1-paired-diff.svg`）→ Figure 3（`figure2-distributions.svg`）→ Figure 4（`figure3-sensitivity.svg`）→ Figure 5（`figure4-parallel-paths.svg`）→ **Figure 7（§5.8、`figure6-exp-c-recovery.svg`、827行版の607行）→ Figure 6（§5.9、`figure5-baseline.svg`、623行）**。
- Figure 7 が Figure 6 より前に現れる逆転は実在する。
- ファイル名のずれも実在する：番号つき図は全て「キャプション番号＝ファイル名の番号＋1」（Figure 2↔figure1、…、Figure 7↔figure6）。

### 判定：正しい

### 修正仕様

- 順序どおりに付け替える：§5.8 の C 図を **Figure 6**、§5.9 のベースライン図を **Figure 7** とし、本文中の全参照（§5.8 の "Figure 7 plots…"、§5.9 の "Figure 6 plots…"、§4.6.1 等の前方参照）を追随させる。
- ファイル名も一致させる場合は `figure5-baseline.svg`↔`figure6-exp-c-recovery.svg` の改名と、生成スクリプト `drills/exp-c/make_figure6.py`・CSV 名・Figure 7 キャプション内のデータ参照の追随が必要（改名しない場合はキャプション番号とファイル名の対応表を図の出所として明記する手もある）。

---

## N14（Minor）：横断的な不整合の束

### (1) §4.1 の参照誤り

§4.1："identified by its version, `expb-v3-20261211-r2` **(Section 4.5, Table E)**"。実際は Table E のキャプションは §5（原稿384行、§5 冒頭の "Run environment, disclosed" 段落）であり、§4.5 にあるのは Table C（297行、12タスク表）。§3.9 と §4.6.2 は "(Section 5, Table E)" と正しく引いている。
→ **判定：正しい**。修正仕様：§4.1 の当該箇所を "(Section 5, Table E)" に改める。

### (2) Table F の "14:2x" プレースホルダ

Table F の Segment 9 行："VM restart (boot at **14:2x**)"（日版482行にも同形）。一次記録であるポストランの突合記録（`[MASKED]` のセグメント表）自体が「VM 再起動（14:2x boot）」と記しており、**boot の分単位の時刻は一次記録のどこにも記録されていない**（セグメント10の再開は 14:31:06）。つまりプレースホルダは原稿の転記漏れではなく、一次記録の欠落がそのまま表面化したもの。
→ **判定：正しい**。修正仕様："boot at 14:2x" を、記録の実態に即した表記に改める（例："VM restart (boot in the 14:2x window; the minute was not recorded — the following segment resumed at 14:31:06)"）。正確な分の値を一次記録から補うことはできない。

### (3) Table 7 の N/A 件数不一致

§5.10 本文："**Three** of the fourteen do not admit a Parasuraman–Riley mapping and are marked N/A"（続く例示は2件のみ）。Table 7 の N/A 行は2行（INC-20261115-02、n=1／INC-20261119-01、n=1）で、内訳は Misuse 5・Abuse 5・Disuse 2・N/A 2＝14 と表側が整合している。日版も「14件中3件」と同形の誤り。
→ **判定：正しい**。修正仕様：本文の "Three" を "Two" に改める（日版「3件」→「2件」）。

### (4) Table 8 の隣接行矛盾と C の結果への未接続

- Principle 4 行（訂正済み）："the measurement driver, which restarted each segment with a **fresh isolated daemon and job store** and **re-submitted the interrupted slots** (§5.2)"。
- Principle 5 行（直下）："this is distinct from **the job-state persistence exercised across restarts in §5.2**"。
§5.2 の実態は「セグメントごとに新しいジョブストアで中断スロットを最初から再実行」であり、再起動を跨いだジョブ状態の永続性が exercise されたのではない。P5 行の言い回しは P4 行・§5.2 と緊張関係にある。
- C への未接続：Table 8 の各行の根拠は B の証拠のみで、§6.7 冒頭の "no finding in this draft is inconsistent with a stated principle" を含め、C の結果（喪失1件 M5、状態不整合7件 M7、回復失敗17件、C-F10 の表面化指標 5/5 未充足）に言及する行が無い。ただし、C の喪失ゼロ要求は凍結登録の合格基準であって §3.1 の原則そのものではないため、C の結果が特定の原則と「矛盾する」ことまでは一次記録からは言えない。AG の指摘のうち「未接続」は事実、「矛盾」の含意は成立しない。
→ **判定：部分的に正しい**。
修正仕様：P5 行の根拠を "this is distinct from the driver's re-execution of interrupted slots on fresh job stores across restarts in §5.2, which did not exercise job-state persistence" の形に改める。あわせて §6.7 に C の証拠を原則評価へ接続する段落（または Principle 2・4 の根拠への C 分の追記）を追加し、"no finding … inconsistent" の文を C の否定的結果（M5・M7・失敗17件・表面化 gap）に触れた形に限定する。

### (5) §8 の17失敗の要約の不正確さ

§8："failed 17, **all where the fault removed part of the recovery machinery itself**"。17件の内訳（Table 6）：C-F2 5件・C-F16 5件・C-F4-ii 5件・C-F1-a 1件（w2）・C-F3 1件（w3）。後二者は、殺された構成要素（Controller／レシーバ）が再起動され回復機構が動作したセルでの単発失敗であり、同セルの他4件は回復している。「全て回復機構自体を除去した障害」とする総括は17件中2件について正確でない。
付随：§6.2 の並行箇所も、再起動を伴う kill の回復の例外を C-F3-w3 のみとしており（"the single exception being the one lost result inside the receiver-crash cell"）、C-F1-a-w2 を落としている。
→ **判定：正しい**。
修正仕様：§8 の文を内訳に即して改める（例："failed 17 — 15 in the three cells where the fault disabled part of the recovery machinery itself (C-F2, C-F16, C-F4-ii), and two single trials in cells whose killed component was restarted (C-F1-a-w2; C-F3-w3, the run's one lost result)"）。§6.2 の "the single exception" も2件に改める。

---

## 本確認の範囲と留保

- 判定は英語版現行原稿（`7878c27f…`）と上記の一次記録に基づく。日本語版は鏡写しであることを前提とし、個別には Table F プレースホルダと Table 7 件数文の同形存在のみ現物確認した。
- 数値の確定に使った一次記録：driver.log の `trial_start` 件数（125）、ledger.jsonl の行数と分類（121行／分類なし1行）、scores.jsonl の C-F16・C-F4-ii・C-F2 各行の M7 と実終端フィールド、manual-review.md の MR-DYN-dup-exec 11件、凍結正本 §2 の M8 表と C-F11 層定義、凍結宣言の C 側ハッシュ、ポストラン input-sha256.txt。
- 原稿への編集は行っていない。修正仕様の実施は別作業とする。
