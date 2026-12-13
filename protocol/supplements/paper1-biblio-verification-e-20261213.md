# 書誌検証（第1論文 未検証2件の一次ソース検証）

実施：2026-12-13（引用照合担当）。位置づけ：GO ラウンド第1ラウンドの引用照合（`protocol/paper1-go-round1-priorwork-20261213.md`）の残件処理。対象は、2026-12-12 の差分点検で References へ追加されたため 2026-12-11 の引用最終照合（`protocol/citation-verification-20261211.md`、全31件）の対象外だった2件。
検証源：Zenodo API（一次記録そのもの）、Crossref API（チャプタ／書籍レコード）、Springer 出版社ページおよび公式引用エクスポート、lobid（ドイツ国立図書館系書誌、シリーズ巻数の確認用）。
方針：原稿ファイル自体は書き換えない。訂正が必要な場合は仕様を本書に明記し、改訂分隊の入力とする。
一次資料の保全：`[MASKED]`（Zenodo レコード JSON・版一覧・寄託 CITATION.cff・Crossref レコード2件）。

## 1. Park (2026) — PRISM（台帳 I2）

原稿エントリ（英 `papers/manuscript-full-draft-20261211.md` line 810／日 `papers/manuscript-full-draft-ja-20261212.md` line 821、両版同一）：

> Park, J. (2026). PRISM: An Observation Layer for Agentic and Long-Running Computational Systems. Preprint, Zenodo. https://doi.org/10.5281/zenodo.22682721

Zenodo 一次記録（`GET /api/records/22682721` は版レコードへリダイレクト）：

- 概念レコード 22682721／版レコード **22682722**（版一覧で確認した唯一の版、version **1.0.0**）
- creators：**Park, Junhu**（単著。所属はレコードに未記載）
- publication_date：**2026-09-10**（created 2026-09-10T02:23:55Z、updated 同日＝改版なし）
- resource_type：**Preprint**（publication / preprint）、access_right：open
- 寄託ファイル中の CITATION.cff でも著者（Park, Junhu）・タイトル・version 1.0.0 が一致

| フィールド | 原稿 | 一次記録 | 判定 |
|---|---|---|---|
| 著者 | Park, J. | Park, Junhu（単著） | 正確 |
| タイトル | PRISM: An Observation Layer for Agentic and Long-Running Computational Systems | 完全一致 | 正確 |
| 年 | 2026 | publication_date 2026-09-10 | 正確 |
| 種別 | Preprint, Zenodo | resource_type = Preprint | 正確 |
| DOI | 10.5281/zenodo.22682721 | これは**概念 DOI**（conceptdoi）。評価対象版 v1.0.0 の**版 DOI は 10.5281/zenodo.22682722** | 解決は成立するが版を固定しない（差分案 E-1） |

**DOI についての所見**：原稿の DOI は概念 DOI であり、解決すると現行の唯一の版（v1.0.0）に到達するため、事実誤りではない。ただし原稿本文（§2.6）は「Zenodo レコードから全文を取得し全文水準で評価した」と特定の版への評価を述べており、版固定の引用としては版 DOI が正確である。

**差分案 E-1（推奨、改訂分隊への入力）**：英日両版 References の PRISM エントリの DOI を `10.5281/zenodo.22682721` → **`10.5281/zenodo.22682722`** へ差し替える。台帳 I2 の書誌行についても同差し替え（または概念 DOI である旨の注記）を推奨する。

**付記**：台帳 I2 の所属（Seoul National University）は Zenodo 一次記録には記載がなく、著者ポータル由来の情報である。原稿エントリに所属は含まれないため、原稿への影響はない。

## 2. Van de Vyvere et al. (2020)（台帳 I1）

原稿エントリ（英 line 824／日 line 835、両版同一）：

> Van de Vyvere, Colpaert, & Verborgh. (2020). Comparing a Polling and Push-Based Approach for Live Open Data Interfaces. *Proceedings of the 20th International Conference on Web Engineering (ICWE 2020)*, Lecture Notes in Computer Science 12128, 87–101. https://doi.org/10.1007/978-3-030-50578-3_7

一次ソースの内容：

- Crossref チャプタレコード（DOI 指定取得）：著者 **Brecht Van de Vyvere／Pieter Colpaert／Ruben Verborgh**（順序一致）、タイトル完全一致、2020、ページ **87–101**、publisher Springer International Publishing、type book-chapter、DOI 一致
- Crossref 書籍レコード＋Springer 書籍ページ：書名 *Web Engineering*、副題 "20th International Conference, ICWE 2020, Helsinki, Finland, June 9–12, 2020, Proceedings"、シリーズ **Lecture Notes in Computer Science**、ISBN 978-3-030-50577-6／978-3-030-50578-3
- シリーズ巻数 **12128**：当該 ISBN の lobid 書誌レコードのシリーズ番号（numbering: 12128）で確認（Crossref・Springer ページのメタデータには巻数の明示がなかったため、この点のみ書誌カタログで補った）

| フィールド | 原稿 | 一次ソース | 判定 |
|---|---|---|---|
| 著者 | Van de Vyvere, Colpaert, & Verborgh | Brecht Van de Vyvere, Pieter Colpaert, Ruben Verborgh（順序一致） | 正確 |
| タイトル | Comparing a Polling and Push-Based Approach for Live Open Data Interfaces | 完全一致 | 正確 |
| 年 | 2020 | 2020 | 正確 |
| 掲載誌・会議 | Proceedings of the 20th International Conference on Web Engineering (ICWE 2020) | 書籍副題と一致 | 正確 |
| シリーズ・巻 | Lecture Notes in Computer Science 12128 | LNCS、巻数 12128 | 正確 |
| ページ | 87–101 | 87–101 | 正確 |
| DOI | 10.1007/978-3-030-50578-3_7 | 一致 | 正確 |

**差分案 E-2（任意・様式統一）**：原稿エントリは著者イニシャルを欠く（他エントリは原則イニシャル付き）。Crossref の given name から "Van de Vyvere, B., Colpaert, P., & Verborgh, R." とする補完が可能。事実誤りではないため、採否は改訂分隊・統括の判断に委ねる。

## 集計

| 区分 | 件数 | 内訳 |
|---|---|---|
| 実在を確認し正確 | 2 | Park (2026)／Van de Vyvere et al. (2020) |
| 必須訂正 | 0 | — |
| 推奨差し替え | 1 | E-1（PRISM の版 DOI 化） |
| 任意補完 | 1 | E-2（Van de Vyvere et al. のイニシャル） |
| 実在が確認できない | 0 | — |

これにより References 全33件（31件は 2026-12-11 照合済み＋本2件）が一次ソース検証済みとなった。両版 References 冒頭注記の「台帳において検証された通り」との記述は、本2件についても一次記録による裏付けが取れた。

## 台帳への追加

`protocol/citation-verification-20261211.md` の末尾に追補（#32・#33、同形式の照合結果表と差分案 E-1／E-2）を追加した。
