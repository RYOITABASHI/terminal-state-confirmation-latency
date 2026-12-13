# Figure 4（段階別遅延）別抽出の記録（2026-12-12）

ポストラン残件2（`protocol/postrun-analysis-result-20261212.md`）への対応。実験B本計測（`expb-main-20261212`、データロック済み）のロック済みレコードとセグメント別 ACL データベースから T4a を別抽出し、固定版ジェネレータで Figure 4 を生成した記録。原稿本文は変更していない（Figure 4 の参照確定と §5.7 の記述は原稿反映工程の扱い）。

## 1. 抽出仕様（一次資料からの固定）

| 項目 | 仕様 | 根拠 |
|---|---|---|
| 母集団 | ロック済みレコード全180件（全件が ACL を経由） | ランブック §0.2／§4.2、プロトコル v3 §2.6（T2→T4a は全ジョブ） |
| t2／t3 | ロック済み `records.jsonl` の値 | ランブック §4.2 の JSON 形式 |
| t4a | 担当セグメントの receiver.db `inbox.received_at`（ジョブごとにちょうど1行） | プロトコル v3 §2.5（チーム決定 2026-12-11：「受信側で永続保存が初めて確認できる時刻」）。下記 §2 の R10 実証を経て採用 |
| ACK 時刻 | `jobs.acknowledged_at` は ACK 確認時刻として別列に保ち、T4a に混ぜない（抽出表に併記） | プロトコル v3 §2.5 |
| t4b | 全件 `null`、`displayed=false` | 下記 §3（会話スコープの判定） |

## 2. R10 の実証（`received_at` の付与箇所とコミット／ACK の順序）

実施計画の残件 R10（B-6 の定義は決定済み、付与箇所と順序の実証が残件）に対し、コード実証と実測の両方を行った。

- **コード実証**：本計測のデーモンは `acl/daemon.py` の `--with-receiver` で `acl/receiver.py` の `Receiver` クラスを起動しており（`receiver_daemon.py` も同クラスを使用）、実測対象はこの実装である。`Receiver.handle_deliver` では、`received_at` は inbox への INSERT のパラメータとして `time.time()` で生成され、processed_log への INSERT とともに同一ロック・同一トランザクションで実行され、直後に `commit()` される。ACK はコミットの後にのみ返送される。ソケット受信時や JSON パース時に先行して時刻を取る箇所は存在しない。
- **実測順序**：180件全件で `completed_at ≤ delivered_at ≤ received_at ≤ acknowledged_at` が成立（違反0件）。`acknowledged_at − received_at` は中央値 0.026秒（最小 0.013秒／最大 0.277秒）。
- **判定**：`received_at` は到着時刻ではなく保存書き込み時点のスタンプであり、プロトコル §2.5 の留保（「コミットより前に付く場合は候補から外す」）が懸念する先行付与には当たらないため、T4a として採用する。留保として、`received_at` の値そのものはコミット完了より最大でコミット所要（ミリ秒未満のオーダ）だけ先行し得ることを明記する。この差は本抽出の報告分解能（0.01秒）より小さい。

## 3. T4b の範囲判定（会話スコープ）

本計測のジョブは会話スコープではない。根拠：(1) 全ジョブの `submitted_by` は `drill`（計測ドライバ）である。(2) deliveries の channel は全件 `receiver` のみで、会話投稿の経路はランに含まれない。(3) relay.db（`posted_at` の記録先）は本計測のいずれのセグメントにも存在せず、投稿記録は存在しない。

したがって T4b は欠測ではなく**対象外**（プロトコル v3 §2.5／§2.7：「表示しないジョブは欠測ではなく対象外」）であり、全件 `t4b=null` とした。ランブック §4.2 の「報告範囲は会話スコープのジョブのみ」は、§2.6（通し計測の範囲は T2→T4a が全ジョブ、T4a→T4b が会話スコープのみ）と整合するよう、T4b の報告範囲を指すものとして解釈した。Figure 4 に会話層の区間は現れない。先行観測（会話表示遅延 約106／393／1266秒）は別文脈の値であり、本抽出には混ぜていない（ランブック §4.2）。

## 4. 抽出手順（再現手順）

```bash
cd [MASKED]
python3 drills/extract_staged_latency.py \
  --records [MASKED] \
  --run-root [MASKED] \
  --workdir [MASKED] \
  --out [MASKED] \
  --table [MASKED]
python3 drills/make_report_assets.py \
  --analysis [MASKED] \
  --records  [MASKED] \
  --poll-log [MASKED] \
  --prelim-summary [MASKED] \
  --baseline 07_quantitative-comparisons/recalculated-baseline-4timepoints-20261130.json \
  --registry [MASKED] \
  --staged [MASKED] \
  --outdir [MASKED]
```

- 抽出スクリプト（`drills/extract_staged_latency.py`、本作業で追加）はセグメント DB を作業ディレクトリへコピーしてから開く。原本 DB とロック済み入力には一切書き込んでいない。
- ジェネレータは固定版（SHA-256 `8c22b28d…`、ポストラン記録の照合値と一致）を使用。

## 5. 検証

- ロック済みレコード180件全件が acl.db の jobs と receiver.db の inbox に対応し、inbox は各ジョブちょうど1行（重複配信・複数 seq なし）。
- 順序検証（§2）は全件合格。
- DB 側にのみ存在する23件は母集団に含めていない。内訳：プローブ15件（`PROBE-OK-EXP-B`、wave 事前プローブとセグメント再開時プローブ）＋タスクジョブ8件（完了5件＝セグメント境界でデーモン側完了後に再実行されたスロットの元ジョブ、実行中のまま終了3件）。突合記録（`reconciliation-record.md`、スロット14の扱い等）の記述と整合する。
- 再生成により既存生成物（Table 2〜5、Figure 1／2／3／5、results-summary）はデータ・表・PNG がバイト単位で同一に再現された（SVG／PDF は埋め込みメタデータ `dc:date` 等のみ差分）。`assets-manifest.json` の skipped は `figure3-thinned-points` のみとなり、Figure 4 の SKIPPED マーカーは除去した。

## 6. 結果サマリ

条件別の中央値（秒、正本は `assets/data/figure4-staged.csv` と `staged-extraction-table.csv`）：

| 条件 | n | T3−T2 中央値 | T4a−T2 中央値 | T4a−T2 範囲 |
|---|---|---|---|---|
| B2R | 60 | 489.83 | 0.281 | 0.091 – 2.251 |
| B2B | 60 | 14.56 | 0.301 | 0.137 – 1.339 |
| B3 | 60 | 0.384 | 0.293 | 0.127 – 1.080 |

- T4a−T2 は条件によらず約0.3秒で、受信側の保存は検知条件と独立に速い。
- **図の読みに関する注意**：個別ジョブでも 146/180 件で T4a が T3 より前に来ており、全条件で中央値 T4a は中央値 T3 より前にある。保存経路（Controller→Receiver）と検知経路（ドライバの照会／監視）は並行して走り、保存が先に完了するのが通常である。固定版ジェネレータは中央値の境界をそのまま描くため、Figure 4 では「T3→T4a」の区間は実質描画されず、バーの長さは T2→T3 が支配する。§5.7 の記述では T3→T4a を逐次段の遅延として読まないこと（解釈は原稿反映工程の扱い）。
- 状態3-Q の1件（EB-T-05-B3-R3）も結果の配信・保存は行われており T4a を持つ（T4a−T2 = 0.264秒）。主解析での適格除外とは別に、段階別遅延の母集団（全投入）には含めた。
- T4b は §3 のとおり対象外の母集団が空であり、Figure 4 に会話層（T4a→T4b）の区間はない。副次問い（制御層の改善が表示まで伝播するか）は本計測のデータでは判定材料がなく、先行観測のみが存在する。
