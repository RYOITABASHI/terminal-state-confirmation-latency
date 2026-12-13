# 実験B 感度ラン実施準備記録（Figure 3 用）

作成：2026-12-12（研究チーム 統括ライン）。
位置づけ：設計正本 `protocol/sensitivity-run-design-20261212.md` に基づく実施準備の記録。**本準備は感度ランの実行ではない。** 実施は実験C の完了後（直列化の原則、設計 §4.1。GPT 節目レビュー第2回でも感度ランを C の後に置く順序が是認された）。本記録により、統括は C 完了後に実行承認なしでそのまま発射できる。

## 1. 成果物

| 対象 | 所在 |
|---|---|
| レジストリ生成スクリプト | `drills/sensitivity_registry_gen.py` |
| レジストリ | `[MASKED]` |
| レジストリ検証記録 | `[MASKED]` |
| ドライバ | `drills/sensitivity_run_driver.py` |
| 単体テスト | `drills/test_sensitivity_run.py`（12件） |

固定版ハーネス（`drills/common_harness.py`、`drills/quota_driver.py`、`drills/exp-c/`）への変更はない。実験B のロック済みデータ・実験C 凍結文書群への変更もない。

## 2. レジストリ

- registry_id：`expb-sens-20261212`、seed：20261214（本計測 r2 の 20261213 とは別系列）
- 構成：B2B のみ 24 スロット（12タスク × 反復2回）、Δ_base＝5秒、wave 1＝R1・wave 2＝R2（wave 内は seed 付き無作為化、execution_index 1..24）
- 位相：タスクごとに2反復が [0, 2.5秒) と [2.5秒, 5秒) の異なる半区間に落ちる。グリッド原点規則は本計測と同じ `submission_t1`
- タスク定義は本計測レジストリ r2 から逐語複写（fixture は本計測と同一ハッシュ）
- **正規形 SHA-256：`3112a45cde46fc9c683a029a2a315833661351f8d2f417fb4fc6613231757612`**
- **ファイル SHA-256：`[MASKED]d84ee23b0aca6133875bb10fdd648d4f3b06472f7c8f38ab46cd50`**
- 入力（r2）の正規形 SHA-256 は既知値 `6aab7368…f5133a4a04f8a` と一致（突合済み）
- 機械検証 S1〜S6 は全合格（`all_passed: true`）：構成（24件・全 B2B／Δ=5・12タスク×2反復）、位相の範囲と半区間分布、slot_id／workdir 一意性と execution_index・wave 構造、fixture／instruction ハッシュ整合、同一 seed での再生成バイト一致、実行属性（timeout 20分・観測上限60分・原点規則・計画中断なし）

## 3. ドライバ

`drills/sensitivity_run_driver.py`（本体版数 `sensitivity_run_driver-20261212-1`）。本計測ドライバの構成を踏襲し、設計 §2.6 の差分4点のみ：

- (i) 対象レジストリは感度ラン専用（§2）
- (ii) `SensitivityB2Runner`：検知後も照会を続け、**尾部規則**（T2＋900秒を超えた最初の基礎グリッド点の照会を記録した時点で打ち切り、ハード上限は T1＋60分）で止める。T2 アンカーは終端の初回観測時に取得（ACL では rollout 照合 `extract_t2`）。アンカーが得られない場合は観測上限まで継続する（基礎ログの素の挙動に帰着）
- (iii) B3 常駐費用モニタなし
- (iv) 出力先は `[MASKED]`（`records.jsonl`／`poll-log.jsonl`／`quota-events.jsonl`／`run-manifest.json`／`driver-status.json`。スキーマは本計測と同一）

§5.9 クォータ手続きは `QuotaDriver` をそのまま適用（固定プローブプロンプト `PROBE-OK-EXP-B`、30分間隔、1停止24時間／累積48時間、フラッピング・サーキットブレーカ、wave 境界の事前プローブを含む）。

再開はドライバ内蔵：`records.jsonl` の確定スロットを完了集合とし、未実施分だけを次セグメントとして駆動する。グリッド原点・位相はレジストリ固定のスロット固有値であり、再開時刻に依存する量は設計に無い。多重起動はロックファイルで防止。再開時の前セグメント manifest は `run-manifest-before-segment<N>.json` に保全し、統合 manifest に segments として記録する。

## 4. 検証結果（スタブ／フェイクのみ、実 LLM 試行なし）

単体テスト12件全合格（`python3 -m unittest test_sensitivity_run`、既存の `test_common_harness`／`test_quota_driver` 計40件も無傷で合格）：

- **グリッド照会時刻の正確さ**：FakeClock 下で全照会の `scheduled` が T1＋位相＋k・5秒 と完全一致（手計算の既知値で照合）
- **尾部規則の打ち切り**：T2＝T1＋100秒・位相2秒の脚本で、検知（T3＝T1＋102秒）後も照会が続き、T2＋900秒を超えた最初のグリッド点（T1＋1002秒、k=200）で打ち切り（全201件）。尾部規則なし（観測上限まで）の720件との対比も確認
- **終端なしの上限**：終端に到達しないジョブは観測上限（T1＋3600秒）まで照会し T3＝None で終わる（721件）
- **間引き導出の疎通**：合成した6ジョブの基礎ログを `make_report_assets.py` の `_thinned_latencies` に渡し、Δ′ {10, 30, 60, 120, 300, 600, 900} の全点で n=6 が維持されることを確認（設計 §3 手順5 の合成版）
- **再開後の継続性**：6スロット目で例外を起こす脚本で駆動を中断（確定5件）→ 再起動で残り19スロットだけを駆動し、records は24件・重複なし・欠落なし、統合 manifest は status=completed・segments=2件。3回目の起動は無作業で既存 manifest を返す
- **§5.9 統合**：3番目のスロットが usage_limited で終端する脚本で、停止→プローブ（quota_exhausted→recovered）→再開が成立し、待機 3600秒（プローブ間隔1800秒×2、FakeClock）が manifest に記録される

## 5. 発射手順（実験C 完了後に統括が実行する）

前提（設計 §3 手順1）：本計測のデータロック済み（完了）、**実験C の実行が完了し並行していないこと**。

1. 文書整合（設計 §3 手順2）：ランブック `protocol/postrun-pipeline-runbook-20261212.md` §4.1 へ尾部規則の追記を行う（本準備では未実施。発射時に行う残件 §6-1）
2. 状態確認：`python3 drills/sensitivity_run_driver.py --check-only` で `completed=0 remaining=24` を確認する
3. 発射（持続するセッションから。cron の使い捨てセッションからは起動しない）：
   ```
   cd [MASKED]
   mkdir -p [MASKED]
   setsid nohup python3 drills/sensitivity_run_driver.py \
     > [MASKED] 2>&1 &
   ```
4. 中断時（VM 再起動等）は同じコマンドを再実行するだけでよい（セグメントとして自動再開する。デーモンはセグメントごとに新しいラン専用ディレクトリで起動する）
5. 完了確認：`driver-status.json` の state と `run-manifest.json` の status が completed、完了スロット数と quota-events を確認する。完備条件・部分実施の下限は設計 §4.3
6. 解析統合：設計 §3 手順8〜9（`make_report_assets.py` に `--thin-records`／`--thin-poll-log` を追加して再実行し、重なる Δ′ {30, 60, 900} で間引き推定と実測値を突き合わせる）

所要の見積りは設計 §5 のとおり（全24スロット典型 約7〜8.5時間、実行ジョブ24件、人間の関与 約15分）。

## 6. 残件

1. **ランブック §4.1 への尾部規則の追記**（設計 §2.4・§3 手順2）：実施決定時に行う文書整合。本準備の範囲外として残置（発射手順 §5-1 に組み込み済み）
2. 設計書 §8（実施記録欄）へのレジストリ SHA-256 等の記入は実施時に行う（本記録 §2 に値は固定済み）
3. 縮小変種（12スロット）は設計で固定しない。実施判断の時点で明示的に選んだ場合のみ（設計 §5）
