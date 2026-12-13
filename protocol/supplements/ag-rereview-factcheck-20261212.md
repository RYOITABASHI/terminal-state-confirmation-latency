# AG ブラインド再レビュー（第1論文改訂稿）N1・C4・M3・M6・N2 の事実確認（2026-12-12）

実施：2026-12-13（再現性・事実確認担当）。対象は `protocol/ag-manuscript-rereview-result-20261212.md`（AG 総合所見：前回の Reject の根拠は残存）のうち、実験B 本計測の実行時の事実関係に踏み込む新規・係争指摘 N1・C4・M3・M6（§5.3）・N2。設計判断・主張範囲の評価には踏み込まず、各主張を一次記録と照合して「正確／部分的に正しい／誤り」を判定する。

一次資料：現行原稿（`papers/manuscript-full-draft-20261211.md`、747行、SHA-256 `0d90a62d07ae5d953bcf7a20cb7031981f4fc79d97209cdc18c98276707ec2c5`——再レビューの対象版と一致）、本計測のロック済みデータと突合記録（`[MASKED]` のセグメント表を含む）、ポストラン解析（`protocol/postrun-analysis-result-20261212.md`）、実行記録（`protocol/experiment-b-main-run-log-20261212.md`、特に §6.2・§7(b)）、前回事実確認（`protocol/ag-prereview-factcheck-20261212.md`、特に §2・§3.2 の孤児ジョブ表）。**一次記録・原稿への変更はしていない（読み取りのみ）。**

結論を先に置く：判定は N1＝部分的に正しい、C4＝部分的に正しい、M3＝部分的に正しい、M6（§5.3）＝正確、N2＝正確。内訳の要点は3つ。(1) §5.2 の新記述（再起動はスロット実行中に到達し、中断スロットは記録を残さず再実行された）は、改訂で混入した事実誤認**ではない**——実行記録 §6.2 とセグメント別デーモン DB の孤児ジョブが裏付ける実在の事象であり、旧文面 "all six restarts fell between slots" の方が不正確だった。(2) 一方で Table 8 の Principle 4「Reconciler が6回の再起動から回復した」という帰属は一次記録と一致しない。回復の実体はドライバ側の再開（新規セグメント＋新規隔離デーモン／DB）であり、中断ジョブは Reconciler に回収されず破棄・再投入された。(3) §5.3 の符号は現行原稿でも未訂正である（英日照合裁定の1語修正は現行版に残っていない）。

## 判定一覧

| 主張 | 判定 | 要点 |
|---|---|---|
| N1 §5.2 の新記述と会計・Table 8 の矛盾 | **部分的に正しい** | 新記述が述べる事象は実在し一次記録と一致（事実誤認の混入ではない）。Table 3 の Interrupted = 0 との「矛盾」は、分類がレコード単位の事前登録規則である以上、数値・規則の水準では成立しない。他方、Table 8 の Reconciler 帰属は一次記録で支持されない（AG どおり） |
| C4 EB-T-05-B3-R3 の会計（残存点） | **部分的に正しい** | 数値（Table 2 n=4／Table 3 の 59 と 60 (100%)／Table 4 n=5）は全て正確で母集団差は規則どおり（前回確認を現行版で再検証）。ただし §6.5 が §7 と直接矛盾する旧文面のままである点と、"retrieved" の二義性の残存は AG どおり |
| M3 セグメント内訳・B2R 集中が未説明 | **部分的に正しい** | 原稿に監査表と B2R 集中の説明が無いという観測は正確。しかし「説明が付かない」という含意は一次記録に対して誤り：突合記録のセグメント表で10セグメント全てが説明済みで、B2R 集中の機構も記録済み。表追加の材料は揃っている |
| M6 §5.3 の符号 | **正確** | 現行原稿（474行目）に "the slower-executing arm" が B2b の帰属で残存し、AG の引用と逐語一致する。1語修正（slower→faster）は現行版に存在しない。一次データ（差が正の9/12タスク＝遅いのは B3 側）と現行文面は矛盾する |
| N2 §4.6.2 グリッド式の自己矛盾 | **正確** | 現行 §4.6.2 の文面は phase を二重に加算する読みになり、自身の "the grid origin is T1" と §5.2 の原点記述とも矛盾する。実装と §5.2 の照会時刻の記述（T1＋位相＋kΔ）は正しい |

---

## 1. N1：§5.2 の再起動記述、全分母会計、Table 8 の Reconciler 主張

### 1.1 §5.2 の新記述が述べる事象は実在する — 改訂による事実誤認の混入ではない

現行原稿 §5.2（453行目、逐語）：

> "No record straddles a restart boundary: each restart in fact arrived while a slot was in progress, but the interrupted slot left no record and was re-executed from the start when the driver resumed, so no recorded measurement was interrupted mid-interval."

この記述の各要素は一次記録と一致する。

- **再起動時点で実行中スロットが存在したこと**：第1回再起動の事例が実行記録 §6.2 に同時期記録されている。スロット14（EB-T-12-B2R-R1）のジョブは 02:14:46.550 に隔離デーモンへ生成され、デーモンレベルでは 02:16:01.902 に completed し配信・ACK まで完了していたが、B2R の最初のグリッド検知点（T1＋位相 8.746分 ≈ 02:23:33）の前に VM 再起動（boot 02:18:34）でドライバがプロセスを喪失したため、ハーネスのレコードは書かれなかった。
- **6回全ての再起動について同型であること**：前回事実確認 §3.2 が、再起動で終了した6セグメント（1・2・6・7・8・9）の隔離デーモン DB を全て読み、各 DB にレコード化されなかった孤児ジョブがちょうど1件ずつ残り、その全てが「再開後最初のレコードになったスロット」そのものであることを確認している（セグメント1＝EB-T-12-B2R-R1／2＝EB-T-01-B2R-R1／6＝EB-T-10-B2R-R2／7＝EB-T-04-B2R-R3／8＝EB-T-03-B2R-R4／9＝EB-T-10-B2R-R5）。すなわち6回とも、投入済み・未記録のスロットが中断され、再開時に最初から再実行された。
- **記録された計測区間は境界をまたがないこと**：突合記録の項目別実測で、T1〜T3 区間がセグメント境界をまたぐレコードは 0件（突合記録「セグメントと再起動境界」節、ポストラン記録 §「データロック前の突合」）。最終データは全180スロットについてレコードちょうど1件・exec_count 全件 1（突合項目1・2）。

なお突合記録には「再起動はいずれもスロットとスロットの間で発生し」という表現もあるが、同節が直後に固定する実測量は「区間が境界をまたぐレコード 0件」であり、これは「投入済みスロットが存在しなかった」という意味ではない。旧原稿の "all six restarts fell between slots" はこの点で不正確であり（前回事実確認 §3.2 末尾の判定どおり）、改訂後の新記述の方が一次記録に忠実である。**この部分の AG の含意（改訂が事実と異なる新記述を持ち込んだ）は支持されない。**

### 1.2 Table 3 の Interrupted = 0 との「矛盾」— 数値・規則の水準では成立しない

- 現行 Table 3（457行目以降）の実在値：State 1 — completed and retrieved は B3 = 59 (98.3%)、State 3 — execution failed は B3 = 1 (1.7%)、Interrupted (reported separately) は全条件 0、Retrieved within τ (of all submitted) は全条件 60 (100.0%)。§5.2 本文（447行目）も "no interrupted trials in any condition" と述べる。
- この分類の単位はハーネスのレコードである。計測前に固定された分類手順（プロトコル v3 §3.1・§3.5）と、実行記録 §6.2 の同時期の扱い（「本計測の記録単位はハーネスのレコードであるため、スロット14 は未実施として扱い、再開時に新たな投入で計測する」）により、レコードを残さなかった試行は分類の母集団（投入分母＝レコード 180件）に入らない。最終データの全レコードが exec_count = 1 であり、中断試行が二重に数えられた形跡も、欠落した形跡もない（突合項目1・2で確認済み）。
- したがって「Interrupted = 0 は全分母会計に反する」という主張は、レコード単位の事前登録会計に対しては数値の誤りとして成立しない。残るのは文面水準の緊張——同じ §5.2 内に「中断試行なし」（447行目、分類の記述）と「中断され記録を残さず再実行されたスロット」（453行目、運用の記述）が併存し、単位の違いが文面だけでは読み取りにくい——であり、AG の指摘が実質的に突いているのはこの点である。**判定：この部分は部分的に正しい（データの矛盾ではない）。**

### 1.3 Table 8 の Principle 4「Reconciler が回復した」— 一次記録で支持されない（AG どおり）

現行原稿の該当文：

> Table 8, Principle 4（613行目）："the substrate recovered through six infrastructure restarts via the Reconciler without LLM involvement (§5.2)"
> §6.2（584行目）："supported here by the machinery's operation under the main run — including its recovery behaviour across six infrastructure restarts (§5.2)"

一次記録が示す回復の実体は次のとおりであり、Reconciler による中断ジョブの回収ではない。

- 再開は再開専用ドライバ `drills/main_run_resume.py` が担った（実行記録 §7(b)・§8）。records.jsonl の完了集合から残りスロットだけを抽出して駆動する、被検体（ACL）の外側の仕組みである。
- 再開側の隔離デーモンは**新しいラン専用ディレクトリ**（expb-main-20261212-r1 以降）で起動され、前セグメントのデーモン DB とは分離された（実行記録 §7(b)）。中断ジョブについて実行記録 §6.2 は「当該ジョブは死んだデーモンの DB 内に残るのみで、再開側の新しい隔離デーモンには持ち込まれない」と明記する。
- 原稿自身もこの構成を開示している：§3.9（200行目）"opens one such socket, and one job store, per run or run segment"、Table C（395行目）"Dedicated ACL daemon, database, and control socket per run segment"。
- 原稿 §3.5 の Reconciler の定義は、自ストア内の未 ACK ジョブを起動時に照合し、実行基盤の永続履歴と突き合わせて回収する機構である。新セグメントのデーモンは空のストアから始まるため、前セグメントの中断ジョブはその照合の対象になりようがない。実際にも、中断スロットは照合・回収されたのではなく、レコードなしに破棄され、ドライバが新たな投入として再実行した（§6.2）。

よって「6回の再起動からの回復が Reconciler の働きである」という Table 8 の根拠文は、本計測の回復の実体（ドライバ主導の再開＋セグメントごとの新規ストア）と一致しない。**判定：この部分は AG どおり正確。** なお "without LLM involvement" の部分は一次記録と矛盾しない（再開は決定論的なドライバと統括セッションの運用で行われた）。

**N1 総合：部分的に正しい**（§5.2 の新記述の事実性＝一次記録と一致し AG の含意は誤り／会計矛盾＝数値水準では成立せず文面の緊張のみ／Reconciler 帰属＝AG どおり）。

---

## 2. C4：EB-T-05-B3-R3 の会計（再レビューの残存点）

### 2.1 数値の再検証（現行版）— 全て正確、母集団差は規則どおり

現行原稿の実在値（いずれも再レビュー対象版 `0d90a62d…` で確認）：

- **Table 2 の T-05 行（413行目）**：B3 の n = 4。§5.1 本文（403行目）は理由を明示する："For T-05, the B3 mean rests on four eligible trials: the fifth B3 trial of that task terminated with a usage limit and is classified state 3-Q (§5.2)."
- **Table 3（457行目以降）**：State 1 — completed and retrieved は B3 = 59 (98.3%)、State 3 は 1 (1.7%)（うち state 3-Q が 1）、Retrieved within τ (of all submitted) は B3 = 60 (100.0%)。§5.2 本文（449行目）も "The within-τ retrieval proportion over the full submitted denominator was 100% in all three conditions." と一致する。
- **Table 4 の T-05 行（484行目）**：全条件 n = 5（B3 も 5）。
- 当該ジョブの一次記録は前回事実確認 §2.1 のとおり：T1・T2・T3 の全てが記録され（T3 − T2 = 0.316 秒）、T4a も存在する。Table 2（主解析の適格母集団、状態 3-Q を事前登録規則で除外）と Table 4（実行時間 T1→T2 の記述統計、T2 を持つ全ジョブが対象）で母集団が異なるのは規則どおりであり、数値の矛盾はない（前回事実確認 §2.2 の判定を現行版で再検証し維持）。Table 3 の 59 と 60 の併存も、State 1（成功結果の回収）と Retrieved within τ（終端状態の照合、§4.3 の T3 の操作化）の定義差であり、全ての数が一次記録から再現可能である（前回 §2.3）。
- 留意点として、Table 2 側の分母の説明は §5.1 本文に実在するが、Table 4 側（なぜこちらは n=5 なのか）の明示的な対置は §5.3 本文（474行目）に無い。AG の "no explanation of the differing denominators" は、Table 4 側に限れば文面として当たる。

### 2.2 §6.5 と §7 の直接矛盾 — AG どおり

現行原稿の対置（逐語）：

> §6.5（596行目）："the eligible-population restriction excluded exactly one job (the state 3-Q termination, §5.2), and the pre-specified sensitivity bounds collapse onto the estimate, **so selection within the observed data is nil**"

> §7（634行目）："within their pre-registered scope, they bound the selection due to jobs truncated mid-observation or with measurement missing — the main run contained no such jobs — **and they do not bound any selection arising from differential failure rates**; that part of the risk is exposed, not bounded, by the full-denominator reporting."

§7 は前回 C4 への対応で訂正された文面であり、感度境界の事前登録範囲（途中打切り・計測欠測のみ。プロトコル v3 §7.4。状態 3-Q の除外は §3.5・§5.9 の別規則）を正しく述べる。§6.5 は訂正前の文面のままで、「境界が推定値に collapse した」ことから「観測データ内の選択は nil」と結論しており、これは §7 と直接矛盾し、かつ境界の範囲を超えた主張である（前回事実確認 §2.4：§5.2 の境界計算自体は事前登録どおりで誤りはない。誤りは §6.5 のこの文面に残っている）。**判定：AG どおり正確。**

### 2.3 "not retrieved" 系表現の残存 — 文面の二義性として AG どおり

現行原稿の実在箇所：§6.2（584行目）"could be represented as "terminated, not retrieved, retained in the denominator""、Table 8 Principle 2（611行目）"represented as terminated-but-unretrieved"。一方で Table 3 は当該ジョブを Retrieved within τ の 60 件に数える。数値の水準では矛盾しない（前回 §2.3：前者は結果の回収、後者は終端状態の照合の意味）が、同一原稿内で "retrieved" が二義のまま併存しているという AG の観測は現行版でもそのまま当たる。

**C4 総合：部分的に正しい**（数値と母集団は全て正確で規則どおり——「会計の矛盾」は支持されない。§6.5 の旧文面と §7 の矛盾、"retrieved" の二義性、Table 4 側の分母説明の欠落は AG どおり）。

---

## 3. M3：セグメント10件の内訳と B2R 集中

### 3.1 セグメント算術 — 一次記録で全て説明済み

突合記録（`reconciliation-record.md`「セグメントと再起動境界」節）のセグメント表が、10セグメント全ての開始時刻・担当 execution_index・レコード数・終了要因を記録している：

| セグメント | レコード数 | 終了要因 |
|---|---|---|
| 1 | 13 | VM 再起動（02:18:34 boot） |
| 2 | 19 | VM 再起動（04:49:16 boot） |
| 3 | 0 | cron セッション回収で短命死 |
| 4 | 0 | 同上 |
| 5 | 0 | 同上 |
| 6 | 16 | VM 再起動（06:26:41 boot） |
| 7 | 53 | VM 再起動（10:12:45 boot） |
| 8 | 20 | VM 再起動（12:03:03 boot）。内部で §5.9 停止1回（10:32〜11:02、待機 1806.8秒） |
| 9 | 36 | VM 再起動（14:2x boot） |
| 10 | 23 | 正常完了（15:58:03） |

9つの境界 = VM 再起動 6 + cron セッション回収死 3 で、未説明の境界は無い。§5.9 のクォータ停止はセグメント8の**内部**事象であり（ドライバは待機中も生存）、境界を作らない（実行記録の追記（05:15）・§9 の設計とも一致）。回収死3件は実行記録の 2026-12-12 05:15 追記で同時期に記録されている。AG の「6回＋クォータ停止では8セグメントのはず」という算術は前回も誤りと判定されており（前回 §3.1）、今回も一次記録に対して成立しない。

### 3.2 B2R 集中の説明 — 機構は記録済み

再開直後レコード6件と §5.9 再開直後1件が全て B2R であることは事実だが、その機構は一次記録で確定している（前回事実確認 §3.2）：「再開直後のレコード」は無作為な次スロットではなく中断時点で実行中だったスロットの再実行であり（孤児ジョブ表）、中断が実行中スロットに当たる確率は壁時計占有に比例する（Σ(T3 − T1) の条件別占率は B2R 78.3%、(0.783)⁶ ≈ 0.23 で異常性はない）。クォータ再開の1件はレジストリ順で決定的に定まっていた。

### 3.3 原稿側の状態と材料の有無

- 原稿にセグメント監査表が無く、B2R 集中の説明も無い、という AG の観測は正確である（現行 §5.2（453行目）は「ten execution segments」と述べるのみで内訳を示さない。感度分析の限定文は §5.2 に追加済みで、この点は前回 M3 のうち AG 自身も着地を認めている）。
- 表追加に必要な材料は揃っている：突合記録のセグメント表は同節の見出し自体が「原稿 Methods・逸脱表の材料」と明示する目的で保全されており、開始時刻・担当範囲・レコード数・終了要因が全セグメント分そろっている。B2R 集中の説明材料（孤児ジョブ対応表と条件別壁時計占率）も前回事実確認 §3.2 に記録済みである。

**M3 総合：部分的に正しい**（原稿への未掲載という観測は正確。「未説明」という含意は一次記録に対して誤りで、材料は完備している）。

---

## 4. M6：§5.3 の符号（現行原稿の実在文面で判定）

現行英語版 §5.3（474行目、逐語）：

> "The within-task differences of means (B3 − B2b) ranged from −0.28 to +0.10 min — nine of twelve positive, three negative — so there is no systematic execution-side difference that could be misread as a retrieval difference: the execution differences do not consistently favour either arm (**they favour B2b, the slower-executing arm in nine of twelve tasks, if anything**), and they are small relative to the tasks' own durations."

AG 再レビューの引用はこの文面と逐語一致する。判定の根拠：

- 差（B3 − B2b）が正のタスクでは B3 の実行区間が長い、すなわち遅く実行した側は B3 である。差が正なのは 12タスク中9件（本文自身の記述および Table 4 の一次データと一致。前回の確定事実：table4_execution_interval で正が 9/12）。したがって "the slower-executing arm" の帰属は B2b ではなく B3 でなければならず、現行文面は符号が反転したままである。
- 英日照合裁定で適用されたはずの1語修正（slower→faster）は、現行原稿に存在しない。現行版の SHA-256 は `0d90a62d…`（747行、再レビュー対象版と一致）であり、"faster-executing" は原稿内に出現せず、"slower-executing" の出現は474行目の1件のみである。修正が入った版（当時の英 SHA `9d514d13…`）の後に行われた改訂着地が、修正前の文面を土台にしたため上書きされた、という経緯と整合する（監査時点の照合が修正前ハッシュだった可能性についての統括側の懸念は、この実在文面をもって確定した）。

**M6（§5.3 部分）：正確**（AG の指摘は現行原稿に対してそのまま当たる。§4.7 部分の着地は AG 自身も認めており、本確認の対象外）。

---

## 5. N2：§4.6.2 のグリッド式

現行原稿 §4.6.2（356行目、逐語）：

> "The grid origin is per-slot: submission (T1) is placed at t0 + phase offset from the slot's start t0, the grid origin is T1, and polls run at T1 + phase + kΔ (k = 0, 1, 2, …). The realised completion phase ((T2 − t0) mod Δ) and the actual time of every poll are recorded."

対置する §5.2（453行目）："origin = the slot's T1 plus its assigned phase"。

- 文面どおりに読むと、T1 = t0 + phase であるから照会点は T1 + phase + kΔ = t0 + 2·phase + kΔ となり、phase が二重に加算される。同時に同文は "the grid origin is T1" と言いながら照会列を T1 + phase から始めており、自己矛盾する。§5.2 の "origin = T1 plus its assigned phase" とも原点の定義が食い違う。(T2 − t0) mod Δ がスロット開始 t0 に錨を持つ点も AG の指摘どおりである。
- 実装と一次記録は §5.2 の照会時刻の側である：計測コード（common_harness.py）は `grid_origin = t1`、`sched = grid_origin + phase_offset_sec + k * poll_interval_sec` で照会時刻を生成し、実測でも最初の照会は T1＋位相そのものに来る（前回事実確認 §1.1。スロット1は T1 + 11.351分＝レジストリ位相どおり、実行記録 §4）。突合でも全照会が「原点＝自身の T1＋位相＋kΔ」に最大残差 約1.2e-07 秒で一致している（ポストラン記録）。
- 改訂の経緯：旧 §4.6.2 は「照会点は t0 + kΔ、T1 は t0 + phase」という式で、符号の誤りはそちらにあった（前回 §1.1）。改訂は照会式を実装どおりの T1 + phase + kΔ に直したが、「T1 は t0 + phase に置かれる」という旧文の節を残したため、二重加算の自己矛盾が新たに生じた。AG の N2 の記述（改訂で自己矛盾化した）はこの経緯と一致する。

**N2：正確**（文面の自己矛盾は実在する。実装・計測データ・§5.2 の照会時刻の記述に誤りはない）。

---

## まとめ

- 判定：N1＝部分的に正しい、C4＝部分的に正しい、M3＝部分的に正しい、M6（§5.3）＝正確、N2＝正確。
- 一次記録が AG の含意を退けるのは2点：(1) §5.2 の再起動記述は事実誤認の混入ではなく、旧文面より正確な記述への置換であり、その事象（投入済み・未記録スロットの中断と再実行）は実行記録 §6.2 と孤児ジョブで裏付けられる。(2) セグメント算術と B2R 集中は一次記録で完全に説明が付いており、「未説明」は原稿への未掲載を指す限りでのみ当たる。
- 一次記録が AG を支持するのは3点：(1) Table 8 の Principle 4（および §6.2）の Reconciler 帰属は、本計測の回復の実体（ドライバ主導の再開、セグメントごとの新規デーモン／DB、中断ジョブは持ち込まれず再投入）と一致しない。(2) §6.5 の "selection within the observed data is nil" は訂正済みの §7 と直接矛盾する旧文面の残存である。(3) §5.3 の符号反転と §4.6.2 のグリッド式の自己矛盾は、現行原稿の文面として実在する。
- C4 の数値群（n=4／59／60 (100%)／n=5）は今回も全て一次記録と事前登録規則に照らして正確であり、「会計の矛盾」という characterization は数値の水準では支持されない。残る実体は §6.5 の文面、"retrieved" の二義性、Table 4 側の分母説明の欠落である。
- 本書は事実の確定までを行い、各指摘への対応方針（原稿の修正範囲・表現の採否）は扱わない。
