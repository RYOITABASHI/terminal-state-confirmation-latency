# 実験C 本番トポロジ隔離ハーネス

設計の正本：`protocol/experiment-c-redesign-plan-20261212.md`（W1〜W9）、
`protocol/experiment-c-preregistration-DRAFT-20261212.md`（事前登録表・凍結案）。
実装進捗と残作業：`protocol/experiment-c-harness-progress-20261212.md`。

## 隔離の契約

- ラン時の状態は全てラン専用ディレクトリ（既定 `[MASKED]<run_id>/`）に閉じる。本番 ACL の状態ディレクトリ（`~/.local/state/agent-control`）と実験B のランディレクトリには触れない（topology.py が配置自体を例外で禁止する）。
- ACL 本体（`acl.supervisor` / `acl.daemon` / `acl.receiver_daemon` / `acl.controller`）は無改造で使う。ハーネスが行うのはパス・ソケット・DB の向け先変更だけ。
- パラメータは本番既定のまま：`delivery_backoff = [30, 120, 600, 600]`、supervisor 照会15秒・鮮度閾値45秒。短縮はしない。
- 実 LLM 試行は J-C5 ゲートの対象（実験B の主解析完了後）。本ディレクトリの出荷物はコードとモック／スタブ単体テストまで。

## モジュール対応（W 系列）

| ファイル | 役割 |
|---|---|
| `cells.py` | 19条件セル＋対照5組（計120スロット）の定義。事前登録表 §2・§3 の転記 |
| `fixtures.py` | FX-A〜D の逐語文面・完了判定・C-F11 マーカー定義（W4） |
| `topology.py` | W1：RunLayout（全パスをラン専用に固定）、本番パラメータの config 生成、冪等 ensure スクリプト生成 |
| `controller_runner.py` | 実 `acl.daemon` の起動点。shim 差し替えと W6 変種の差し替えだけを自プロセス内で行う |
| `supervisor_runner.py` | 実 `acl.supervisor` を STATE／TARGETS だけラン専用に差し替えて実行 |
| `variant_periodic.py` | W6：C-F5 (b) 変種。本番 Controller のサブクラスで、追加は周期 P の reconcile 呼び出しのみ。照合サイクルを JSONL に記録 |
| `version.py` | 被検体版識別子（agent-control の git HEAD＋ACL ファイル群 SHA-256＋変種記述子）を version.json に記録 |
| `shim_process.py` / `shim_launcher.py` / `shim.py` | W2：通知中継シム（別プロセス）。drop／複製／保留→解放（C-F9 の確定1形）／pass-through。全イベントを独立ログに記録 |
| `proxy.py` | W5：C-F12 上流攪乱プロキシ（CONNECT トンネル、arm 窓内だけ上流接続を切断） |
| `injectors.py` | 19セル分の fault 注入器（W3 同期バリア含む）。注入の独立記録を返す |
| `teardown.py` | W4：試行間 teardown＋残存ゼロ検証（残存は計測故障として記録される） |
| `metrics.py` | M1〜M9 の機械判定（M6 は3層分離、C-F10 の人間への表面化は gap として分離） |
| `scheduler.py` | W7：固定シード wave ランダム化、試行台帳、§0.4 分類、集計 |
| `trial_runner.py` | 試行の実行統括。RealStack はゲート後の実走用（単体テストでは使わない） |

## テスト

```bash
cd drills/exp-c
python3 -m unittest discover -s tests -t .
```

全てモック／スタブ／フェイクのみで回る（実 LLM・実クォータ・本番プロセスは使わない）。
