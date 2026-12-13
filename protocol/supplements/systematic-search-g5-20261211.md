# 系統的探索（G5 留保解消のため）実施記録

作成：2026-12-11（文献探索担当）。位置づけ：プロトコル v2 §9.7 条件2・精読記録 `literature/async-rbench-close-reading-20261211.md` §5.2-1 が残件とした「キーワード＋引用グラフによる網羅的探索」の実施記録。既存台帳 `literature/prior-work-ledger-20261211.md`（検証済み24件）との重複を避け、新規に確認した候補のみを分類した。
規律：本書に書くのは実際に取得した結果だけである。取得できなかったものは「未取得」と明記する。判定（G5 の確定・正式GO）は著者が行うものであり、本書はその材料である。

## 1. 探索方法

### 1.1 使用した経路

- OpenAlex API（キー付き、`custom.openalex` ヘルパー）：キーワード検索（search-works）8クエリ、個別取得（get-work）2件
- Semantic Scholar Graph API（キー付き、`custom.semantic-scholar` ヘルパー）：キーワード検索4クエリ（取得できたもの）、個別取得（paper）3件、被引用（citations）1件、引用（references）2件
- 抄録の確認：OpenAlex の get-work は抄録を返さないため、近接候補の抄録は arXiv 抄録ページ（OpenAlex が返した DOI 経由）および S2 の paper レコードで確認した
- S2 の生結果は `hidden/s2-g5/` に保存した（paper_agentrewind.json／cites_agentrewind.json／refs_agentrewind.json／refs_asyncrbench.json／paper_session_recovery.json／search_longrunning.json）

### 1.2 レート制限の実測（制約として記録）

- S2 はキー付きでも 429 が頻発した。成功した呼び出しはいずれも直前に40〜90秒の待機を置いたものであり、検索系の一部クエリは複数回再試行しても取得できなかった（§1.4）
- OpenAlex は全クエリ正常に応答した

### 1.3 キーワード探索の記録（実施日はいずれも 2026-12-11）

OpenAlex（search-works、各クエリ関連度順の上位10件をタイトルでスクリーニング）：

| # | クエリ | ヒット総数 |
|---|---|---|
| OA-1 | asynchronous LLM agents | 18,391 |
| OA-2 | agent completion notification latency polling | 982 |
| OA-3 | polling versus event-driven orchestration overhead | 2,772 |
| OA-4 | long-running LLM agent task monitoring | 23,764 |
| OA-5 | task completion detection delay notification agent | 10,637 |
| OA-6 | human oversight monitoring burden LLM agents measurement | 5,277 |
| OA-7 | agent result retrieval delay job completion | 13,800 |
| OA-8 | human-agent handoff delay | 7,182 |

Semantic Scholar（search）：

| # | クエリ | ヒット総数 | 状態 |
|---|---|---|---|
| S2-1 | asynchronous LLM agents result retrieval | 2,484 | 取得 |
| S2-2 | polling versus event-driven agent orchestration | 681 | 取得 |
| S2-3 | long-running agent tasks monitoring orchestration overhead | 203 | 取得 |
| S2-4 | completion notification latency background tasks | ― | **未取得**（429、3回再試行とも失敗） |
| S2-5 | human-agent handoff delay task completion | ― | **未取得**（429、再試行とも失敗） |

注：S2-4／S2-5 の観点は OpenAlex 側の OA-2／OA-5／OA-8 で同じ角度を探索済みであり、そちらでは近接候補は上位に現れなかった。ただし S2 のコーパスで未確認である点は限界として残る（§4）。

### 1.4 スクリーニング基準

各候補について「ジョブ完了時刻 T2 から、制御側が結果を回収・提示する T3 までの区間そのものを定量測定しているか」を判定し、直接競合（回収区間を定量測定）／隣接（非同期エージェント評価だが対象区間が違う）／無関係 の3分類とした。タイトルのみで判定がつかない候補は抄録まで確認した。

## 2. 引用グラフの追跡

### 2.1 Async-RBench（arXiv:2610.32429、S2 paperId 17494591815ac9cec7d225ef2aa13484be573fd5）

- 被引用：S2 の paper レコードで citationCount=0、OpenAlex でも cited_by_count=0。**二経路で被引用ゼロを確認**（citations エンドポイントの明示呼び出し自体は 429 で未取得）
- 引用：S2 references で 56 件中 50 件を取得。内訳はベンチマーク群（Terminal-Bench／OSWorld／SWE-bench／GAIA／AppWorld 等）とエージェントフレームワーク（AutoGen／MetaGPT／CAMEL 等）が中心で、回収区間を測る研究は含まれなかった。近接候補として §3 の Handoff Debt／SentinelBench／ContinuityBench がこの引用リストから見つかった（Async-RBench 自身が引用する近接研究である点が重要）

### 2.2 AgentRewind（arXiv:2608.14380、S2 paperId a6c6d02eb805bd1d071df21d84ee2d9605985f9a）

- 被引用：S2 citationCount=18（citations で18件全件を取得）、OpenAlex cited_by_count=22。両コーパスの差（18 vs 22）は収録範囲・更新時点の違いとみられる
- 被引用18件は全て 2026 年の研究で、主題はタスク内の回復・ロールバック・セッション状態に集中した（例：Rollback-Induced Reflection、REVISE、Safe to Resume?、DeltaBox 系）。**ジョブ間の結果回収や回収遅延を扱うものは無かった**
- 引用：S2 references で 46 件を取得。ベンチマークとロールバック／チェックポイント系（DeltaBox、Generator-Assistant Stepwise Rollback 等）、安全ガードレール系が中心で、回収区間の測定研究は含まれなかった。なお references の一部エントリには S2 側の解析ノイズ（プロンプト断片がタイトルとして混入したもの）が含まれていた。件数と主要タイトルの読み取りには影響しない
- OpenAlex の get-work は被引用・引用の内訳リストを返さないため、OpenAlex 側のグラフ追跡は件数の確認に留まる

## 3. 候補の分類と根拠

### 3.1 直接競合（回収区間 T2→T3 を定量測定）

**新規の直接競合は見つからなかった（0件）。** 既知の2件（AgentRewind＝タスク内回復、Async-RBench＝提示後の応答品質）についても、精読記録の従来判定どおり回収区間の測定は含まれないことを本探索でも再確認した。

### 3.2 隣接（新規に確認したもの）

#### N1. SentinelBench（Maldaner et al., 2026）
- 書誌：SentinelBench: A Benchmark for Long-Running Monitoring Agents. arXiv:2606.05342（Microsoft Research、AI Frontiers ほか。S2 の Async-RBench 引用リスト経由で同定し、抄録・公式ページで確認）
- 内容：時間とともに変化する Web 環境をエージェントが監視し、条件が成立したら報告するタスクのベンチマーク。**反応時間（外部イベントの発生からエージェントの報告までの秒数）と待機コストを測定**し、待機手段として sleep（ポーリング的確認に相当）と専用ツール wait_for を比較する。40分タスクでは sleep のコストが wait_for の9.7倍になると報告
- 分類理由（隣接）：「待機の仕方が時間とコストに効く」ことを時間指標で測る点では本研究に最も近い新規研究。しかし対象区間が違う。(1) 起点はジョブの完了ではなく環境イベントの発生、(2) 検知の責任はエージェント自身（LLM）にあり、制御層への責任分離・永続化・ACK は無い、(3) 測るのは単一エージェントの監視行動であり、複数ジョブの結果回収ではない
- 新規性への影響：「時間を測る監視ベンチマークは存在しない」という言い方は SentinelBench により成立しなくなる。本研究の主張は従来の限定（**ジョブ結果の回収責任の分離と、完了→回収区間の遅延の定量測定**）の範囲では影響を受けないが、原稿では SentinelBench との区別（起点がジョブ完了であること、検知主体が制御層であること）を明示すべきである

#### N2. Handoff Debt（KC & Budathoki, 2026）
- 書誌：Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks. arXiv:2606.02875（S2 の Async-RBench 引用リスト経由で同定し、抄録を確認）
- 内容：コーディングエージェントが中断されたタスクを後任が引き継ぐ際の「再発見コスト」を、エージェントのイベント数と累積プロンプトトークンで定量化する
- 分類理由（隣接）：「区間のコストを測る」という発想は近いが、対象はタスク内の引き継ぎ（中断→再開）であり、指標は労力（イベント数・トークン）であって壁時計の回収遅延ではない。完了したジョブの結果回収は扱わない

#### N3. Gaia2（Froger et al., 2026）
- 書誌：Gaia2: Benchmarking LLM Agents on Dynamic and Asynchronous Environments. arXiv:2602.11964（OA-1 および S2 の引用リストで確認、抄録を確認）
- 内容：環境がエージェントの行動と独立に変化する非同期環境でのベンチマーク。指標は pass@1 等の課題達成であり、回収遅延は測らない
- 分類理由（隣接）：非同期性は環境側の時間変化への適応が対象で、本研究の回収区間とは別。Async-RBench のタスク源の一つでもある

#### N4. Robotouille（Gonzalez-Pumariega et al., 2025）
- 書誌：Robotouille: An Asynchronous Planning Benchmark for LLM Agents. arXiv:2502.05227（ICLR 2025。OA-1／S2-1 で確認、抄録を確認）
- 内容：タスク内の非同期計画（並行する手順・時間遅れのある動作の計画）を測るベンチマーク。指標はタスク成功率
- 分類理由（隣接）：非同期性は単一タスク内の計画能力であり、ジョブ間の回収区間ではない

#### N5. Async Control（Stickland et al., 2025）
- 書誌：Async Control: Stress-testing Asynchronous Control Measures for LLM Agents. arXiv:2512.13526（OA-1 で確認、抄録を確認）
- 内容：エージェントの行動を事後的にレビューする非同期「監視」（サボタージュ検知）の敵対的評価。非同期監視は実行時レイテンシを課さないと述べるが、測るのは監視の検知性能であり回収遅延ではない
- 分類理由（隣接）：監視レイヤーの研究だが、対象は安全監視であり、結果回収の機構・遅延は扱わない

#### N6. Measuring Session State Recovery for Crashed LLM Agents（2026）
- 書誌：arXiv:2612.00477（S2 の AgentRewind 被引用リスト経由で同定し、S2 レコードで抄録を確認）
- 内容：エージェントのセッションがクラッシュした際の状態復元を、クラッシュ注入実験で測定する（会話スナップショットの有無で復元の完全性とトークンコストを比較）
- 分類理由（隣接）：「回復を測定する」点は近いが、対象は単一セッション内の状態復元であり、完了ジョブの結果回収ではない

#### N7. Two-Path Status Verification（Gupta, 2026）
- 書誌：Two-Path Status Verification for Outbound Enterprise Messaging Pipelines: Webhook and Scheduled Polling Fallback Architecture. arXiv:2607.15529（OA-2 で確認、抄録を確認）
- 内容：企業メッセージング基盤で、webhook（イベント駆動）を主経路、定期ポーリングをフォールバックとして配信状態を照合するアーキテクチャの記述
- 分類理由（隣接）：機構の構造（イベント駆動＋ポーリングのフォールバック）は本研究の B2／B3 の対比と似るが、対象は LLM エージェントではなくメッセージング基盤であり、遅延の定量測定や方式比較の実験は無い。「機構の組合せ自体は他領域でも既知」という従来の限定（台帳 C 群・F 群）を補強する材料

#### N8. ContinuityBench（2026、タイトルレベルのみ）
- 書誌：ContinuityBench: A framework and taxonomy for evaluating agent recovery from interrupted state（S2 の Async-RBench 引用リストで同定。抄録は**未取得**のためタイトルレベルの分類）
- 分類理由（隣接・暫定）：中断状態からの回復の評価枠組みであり、主題はタスク内回復とみられる。断定はしない

#### N9. AgentRewind 被引用群（18件、一括）
- Rollback-Induced Reflection／REVISE／Safe to Resume?／Guardrailed Meta-Agent Loops／Back Up Before You Regret 等はいずれもタスク内の巻き戻し・再開・バックアップが主題（タイトルレベル＋N6 は抄録確認）。回収区間を扱うものは無かった

### 3.3 無関係（主なもの）

- LLMs are General Asynchronous Agents（arXiv:2609.35427）：単一エージェント内部の非同期推論コルーチン（ストリーミング入力への対応）であり、ジョブ間の回収ではない（抄録確認）
- キーワード探索の上位ヒットの大半：古典的情報検索（"retrieval" の原義）、無線ネットワークのハンドオフ、サービスオーケストレーション、エージェントの安全・監視（SHADE-Arena 等）、記憶システム等は、本研究の回収区間と無関係だった
- Time to Transfer（AAAI 2021、OA-8 で確認）：チャットボットの人間への引き継ぎタイミング予測であり、エージェントジョブの結果回収ではない（タイトルレベル）

## 4. 結論（G5 留保への判定材料）

### 4.1 探索の結果

- 本探索（OpenAlex 8クエリ＋S2 3クエリのキーワード探索、両競合の引用グラフ双方向追跡）の範囲では、**完了→回収/提示の区間そのものを定量測定する研究は、既知の2競合を含めて見つからなかった**
- 新規に同定した近接研究は8件（N1〜N8、うち N1 SentinelBench が最も近い）。いずれも対象区間・検知主体・指標のいずれかで本研究と異なり、限定された新規性主張（回収責任の分離と遅延の定量測定）を否定するものは無かった

### 4.2 留保への見立て

精読記録 §5.2-1 の留保は「より近い未知の競合が存在しないことは言えない」という点にあった。本探索により、その留保は**次の限界を明記した上で解消可能**と判断する材料がそろった：

1. S2 のキーワード探索は6クエリ中2クエリ（S2-4／S2-5）が 429 で未取得。同じ観点は OpenAlex で探索済みだが、S2 コーパスでの未確認は残る
2. OpenAlex のヒット総数は最大2万件超であり、スクリーニングは関連度順の上位10件＋引用グラフ経由の候補に限る。全件スクリーニングではない
3. 判定はタイトル＋抄録レベルであり、近接候補の本文精読はしていない（N1 SentinelBench は原稿で差分を明示する際に抄録レベルの区別で足りるが、査読対応の精度を上げるなら本文確認が望ましい）
4. 対象データベースは OpenAlex と Semantic Scholar の2件。両者は arXiv を広く収録するが、ワークショップ予稿や産業界の技術報告の収録には時間差があり得る

### 4.3 原稿への反映事項（推奨）

- 新規性の限定文言は変更不要（「新規性は機構そのものではなく、回収責任の分離と、その遅延の定量測定に置く」）
- ただし関連研究には SentinelBench（N1）を追加し、「監視の反応時間を測る研究はあるが、起点は環境イベントであり検知主体はエージェント自身である」旨の区別を一文入れること。Handoff Debt（N2）も「区間のコスト測定」の近接例として併記できる
- 本探索の実施事実（2026-12-11、OpenAlex＋Semantic Scholar、クエリと引用グラフ）は Methods または Limitations で探索の範囲として開示できる

### 4.4 判定

G5 の条件文（直接競合研究との差分が存在すること）については、既知2競合の本文レベルの差分確認（精読記録）に加え、本系統的探索で「より近い未知の競合」が見つからなかったことにより、**§4.2 の限界を付した上で充足と判断できる**。正式な確定宣言と正式GO の判定は著者が行う（プロトコル v2 §9.7）。

## 5. 台帳追記案（台帳本体は直接編集しない。反映は台帳担当の工程で）

新規群「H. 系統的探索で同定した近接研究（2026-12-11）」として以下を提案する：

- H1. SentinelBench（Maldaner et al., 2026、arXiv:2606.05342）：監視エージェントの反応時間と待機コストを測るベンチマーク。sleep 対 wait_for の比較を含む。対象区間は環境イベント→エージェントの反応であり、ジョブ結果の回収ではない。本文確認レベル：抄録レベル。本書 N1 が根拠
- H2. Handoff Debt（KC & Budathoki, 2026、arXiv:2606.02875）：中断タスクの引き継ぎコスト（イベント数・トークン）の定量化。回収遅延ではない。本文確認レベル：抄録レベル。本書 N2
- H3. Gaia2（Froger et al., 2026、arXiv:2602.11964）：非同期環境ベンチマーク。本文確認レベル：抄録レベル。本書 N3
- H4. Robotouille（Gonzalez-Pumariega et al., 2025、arXiv:2502.05227）：タスク内の非同期計画ベンチマーク。本文確認レベル：抄録レベル。本書 N4
- H5. Async Control（Stickland et al., 2025、arXiv:2512.13526）：非同期安全監視の敵対的評価。本文確認レベル：抄録レベル。本書 N5
- H6. Measuring Session State Recovery for Crashed LLM Agents（2026、arXiv:2612.00477）：セッション状態復元の測定。本文確認レベル：抄録レベル。本書 N6
- H7. Two-Path Status Verification（Gupta, 2026、arXiv:2607.15529）：メッセージング基盤の webhook＋ポーリング照合アーキテクチャ（グレーリテラチャーに近いプレプリント）。本文確認レベル：抄録レベル。本書 N7
- あわせて台帳 §I-5（引用グラフによる洗い出し）の実施済み記録として、本書への参照を追記することを提案する
