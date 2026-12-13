# 引用最終照合（第1論文 References 全件）

実施：2026-12-11（引用検証担当）。対象：`papers/manuscript-full-draft-20261211.md` の References 全31件、および `literature/prior-work-ledger-20261211.md`（台帳31件）との対応。
照合手段：arXiv export API（ID 指定一括取得、17件）、Crossref API（DOI 指定取得、14件）、OpenAlex（単一取得・検索）、Semantic Scholar（個別取得）。新規インストールなし。
方針：原稿ファイル自体は書き換えない。本書に「照合結果表＋反映差分案」を出し、反映は統括側が行う。検証できない項目は推測で埋めず「未検証」とする（本回は未検証 0件）。

## 集計

| 区分 | 件数 | 内訳 |
|---|---|---|
| OK | 26 | 書誌情報が検証源と一致（任意の補完提案があるものを含む） |
| 要修正 | 5 | 誤記訂正1件・ページ範囲誤り1件・著者補完3件（うち1件はイニシャル誤りを含む） |
| 未検証 | 0 | — |
| 合計 | 31 | 原稿 References 全件＝台帳31件と1対1で対応 |

## 照合結果表

判定欄の「検証源」は本回照合で実際に使った一次源。著者名は検証源の表記のまま転記する。

| # | 原稿の引用（短縮形） | 台帳 | 検証源 | 判定 | 照合内容 |
|---|---|---|---|---|---|
| 1 | Amershi, S., et al. (2019). Guidelines for Human-AI Interaction. CHI '19. DOI:10.1145/3290605.3300233 | D4 | Crossref | OK | 著者13名（先頭 Saleema Amershi）・2019・タイトル一致。ページ 1–13（原稿はページ省略、任意で追加可） |
| 2 | Anonymous. (2026). Measuring Session State Recovery for Crashed LLM Agents. arXiv:2612.00477 | H6 | arXiv API＋OpenAlex（二源一致） | **要修正（著者補完）** | 実在。著者は **Sahil Suneja, Evaline Ju, Maia Iyer, Malgorzata Steinder, Fabio Oliveira**（5名）。arXiv 投稿 2026-11-30。差分案 M-1 |
| 3 | Bainbridge, L. (1983). Ironies of Automation. *Automatica*, 19(6), 775–779 | D1 | Crossref | OK | 著者は Lisanne Bainbridge（イニシャル L. 正）。巻号・ページ一致 |
| 4 | Baltes, S., Angermeir, F., Arora, C., et al. (2026). *Empirical Software Engineering*, 32(2), Article 64. arXiv:2508.15503 | E2 | Crossref＋arXiv API | OK | 著者22名、先頭3名・誌名・巻号・年すべて一致。Article 64 は台帳の OpenAlex 照合記録と一致 |
| 5 | Bateman, K., et al. (2026). Agent Error Simulator. eScience 2026. DOI:10.1109/eScience70237.2026.00052 | F3 | Crossref | OK | 著者7名全員一致（Keith Bateman, Jaime Cernuda Garcia, Luke Logan, Bogdan Nicolae, Franck Cappello, Xian-He Sun, Anthony Kougkas）。ページ 375–383（原稿は省略、任意で追加可） |
| 6 | Cemri, M., et al. (2025). Why Do Multi-Agent LLM Systems Fail? arXiv:2503.13657 | G1 | arXiv API | OK | 著者13名全員・順序とも原稿と完全一致 |
| 7 | Froger, R., et al. (2026). Gaia2. arXiv:2602.11964 | H3 | arXiv API | OK | 実在。著者24名、先頭 Romain Froger（イニシャル R. 正）。et al. 形式のままで正確。全著者は補完資料 §A に転記 |
| 8 | Garcia-Molina, H., & Salem, K. (1987). Sagas. SIGMOD '87, 249–259 | C2 | Crossref | OK | 著者は Hector Garcia-Molina、Kenneth Salem。原稿はイニシャル未記載の注記つき → 補完案 M-6（任意） |
| 9 | Gonzalez-Pumariega, G., et al. (2025). Robotouille. arXiv:2502.05227 (ICLR 2025) | H4 | arXiv API＋Semantic Scholar | OK | 著者4名（Gonzalo Gonzalez-Pumariega, Leong Su Yean, Neha Sunkara, Sanjiban Choudhury）。掲載先 ICLR 2025 は S2 の venue（International Conference on Learning Representations, 2025）で確認。全著者は §A |
| 10 | Gregor, S., & Hevner, A. R. (2013). *MIS Quarterly*, 37(2), 337–355 | A3 | Crossref | OK | 著者 Shirley Gregor、Alan R. Hevner。巻号・ページ一致（Crossref のタイトル末尾の "1" は脚注マーカーの混入で、誌面タイトルは原稿どおり） |
| 11 | Gupta, A. (2026). ReliabilityBench. arXiv:2601.06112 | F2 | arXiv API | OK | 単著 Aayush Gupta。イニシャル A. 正 |
| 12 | Gupta, [initial not recorded]. (2026). Two-Path Status Verification… arXiv:2607.15529 | H7 | arXiv API（OpenAlex にもレコードあり） | **要修正（著者補完）** | 実在。著者は **Devam Gupta**（単著）。差分案 M-2 |
| 13 | Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). *MIS Quarterly*, 28(1), 75–105 | A2 | Crossref＋誌面 PDF | OK | 著者4名・イニシャル一致。ページは Crossref が 75–106 を返すが、誌面 PDF の欄外表記「pp. 75-105」と大学公式著者ページ（Pages 75–105）が一致するため**原稿の 75–105 が正**。Crossref 側のメタデータ差異として記録する |
| 14 | Hong, S., et al. (2023). MetaGPT. arXiv:2308.00352 | B4 | arXiv API | OK | 先頭著者 Sirui Hong（イニシャル S. 正）。著者15名 |
| 15 | KC, S., & Budathoki, [initial not recorded]. (2026). Handoff Debt. arXiv:2606.02875 | H2 | arXiv API＋OpenAlex（二源一致） | **要修正（イニシャル誤り＋補完）** | 著者は **Dipesh KC**（イニシャルは S. ではなく **D.**）、**Anjila Budathoki**。さらに査読付き版が存在する：EMNLP 2026、DOI:10.18653/2026.emnlp-main.738（OpenAlex で conference-paper として確認）。差分案 M-3 |
| 16 | LangChain. (2025). Durable Execution — LangGraph Documentation | F5 | 台帳の公式サイト確認記録（2026-12-11） | OK | グレーリテラチャー。学術 API の対象外であり、台帳 F5 のドキュメント確認記録をもって OK とする |
| 17 | Lee, J. D., & See, K. A. (2004). *Human Factors*, 46(1), 50–66 | D3 | Crossref＋誌面 PDF＋PubMed（三源一致） | **要修正（ページ誤り）** | ページ範囲は **50–80** が正。誌面 PDF の欄外表記「pp. 50–80」、PubMed（PMID 15151155）も 46(1):50-80。原稿の 50–66 は誤り。差分案 M-4 |
| 18 | Maldaner, M. K., …, Sweargnin, A., … (2026). SentinelBench. arXiv:2606.05342 | H1 | arXiv API＋Semantic Scholar（二源一致） | **要修正（著者名誤記）** | 第3著者の綴りは **Swearngin**（Amanda Swearngin）。原稿の "Sweargnin" は誤記。その他7名・順序は一致。差分案 M-5 |
| 19 | Microsoft. (2025a). GraphFlow (Workflows) — AutoGen Documentation | F4 | 台帳の公式サイト確認記録（2026-12-11） | OK | グレーリテラチャー。#16 と同じ扱い |
| 20 | Parasuraman, R., & Riley, V. (1997). *Human Factors*, 39(2), 230–253 | D2 | Crossref | OK | 著者 Raja Parasuraman、Victor Riley。巻号・ページ一致 |
| 21 | Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). *JMIS*, 24(3), 45–77 | A1 | Crossref | OK | 著者 Ken Peffers, Tuure Tuunanen, Marcus A. Rothenberger, Samir Chatterjee。イニシャル・巻号・ページ一致 |
| 22 | Runeson, P., & Höst, M. (2009). *Empirical Software Engineering*, 14(2), 131–164 | E3 | Crossref | OK | 著者2名・巻号・ページ一致（Crossref の発行年 2008 はオンライン先行分。誌面は 2009 で原稿どおり） |
| 23 | Shinn, N., et al. (2023). Reflexion. arXiv:2303.11366 | B3 | arXiv API | OK | 先頭著者 Noah Shinn（イニシャル N. 正）。著者6名 |
| 24 | Stickland, A. C., et al. (2025). Async Control. arXiv:2512.13526 | H5 | arXiv API | OK | 先頭著者 Asa Cooper Stickland（イニシャル A. C. 正、綴り Stickland も一致）。2025-12-15 投稿で年表記 2025 と一致 |
| 25 | van der Aalst, W. M. P., ter Hofstede, A. H. M., Kiepuszewski, B., & Barros, A. P. (2003). *Distributed and Parallel Databases*, 14(1), 5–51 | C1 | Crossref | OK | 著者4名のイニシャル・巻号・ページ一致 |
| 26 | Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B., & Wesslén, A. (2012). *Experimentation in Software Engineering*. Springer | E1 | Crossref | OK | 著者6名全員一致（書籍、DOI 解決確認） |
| 27 | Wu, Q., et al. (2023). AutoGen. arXiv:2308.08155 | B2 | arXiv API | OK | 先頭著者 Qingyun Wu（イニシャル Q. 正）。著者14名 |
| 28 | Yao, S., et al. (2023). ReAct. arXiv:2210.03629 | B1 | arXiv API | OK | 先頭著者 Shunyu Yao（イニシャル S. 正）。年表記は注記 N-1 参照（arXiv 初出 2022-10、ICLR 2023 版としての引用。台帳 B1 の「(2022/2023)」記録と整合） |
| 29 | Yu, J., Ding, Y., & Sato, H. (2025). DynTaskMAS. ICAPS 2025, 35. arXiv:2503.07675 | G3 | Crossref＋arXiv API | OK | 著者3名一致。巻 35・号 1・ページ 288–296（原稿は巻のみ、任意で追加可） |
| 30 | Zeng, D., Ou, G., Chen, N., Feng, Y., Wang, H., Yang, Q., Shao, J., & Zhang, Z. (2026). Async-RBench. arXiv:2610.32429 | G2 | arXiv API | OK | 著者8名全員・順序とも原稿と完全一致 |
| 31 | Zhuang, Y., Chen, K., Duan, Y., Zheng, S., Li, J., & Zhang, X.-Y. (2026). AgentRewind. arXiv:2608.14380 | F1 | arXiv API | OK | 著者6名全員・順序とも原稿と完全一致 |

### 注記

- **N-1（ReAct の年）**：arXiv 初出は 2022-10-06。原稿は ICLR 2023 採択版として (2023) としている。台帳 B1 は「(2022/2023)」と記録済みで、引用方針として一貫しているため OK とした。ジャーナル投稿時に誌面の書誌方針（arXiv 年で統一するか）を確認する残件として残す。
- **N-2（照合の限界）**：Semantic Scholar は本回、非常に新しい2件（arXiv:2612.00477、arXiv:2606.02875）の取得で 429（レート制限）となり第二源として使えなかったため、当該2件の第二源は OpenAlex で代替した（二源一致は確保）。グレーリテラチャー2件（#16・#19）は学術 API の対象外で、台帳の公式サイト確認記録に依拠する。
- **N-3（対象外文書の同誤記）**：SentinelBench の著者名誤記 "Sweargnin" は `literature/sentinelbench-close-reading-20261211.md` にも存在する（本回の反映対象外。統括側の判断で併せて直すことを推奨）。

## 原稿への反映差分案（manuscript-full-draft-20261211.md）

### 必須（要修正5件＋本文1件）

**M-1（#2 著者補完、References）**
- 現行：`Anonymous. (2026). Measuring Session State Recovery for Crashed LLM Agents. arXiv:2612.00477. *[Author names not recorded in the study's ledger; to be completed at final verification.]*`
- 提案：`Suneja, S., Ju, E., Iyer, M., Steinder, M., & Oliveira, F. (2026). Measuring Session State Recovery for Crashed LLM Agents. arXiv:2612.00477.`
- 併せて References 内の並び順が変わる（A 節冒頭の "Anonymous" から S へ移動）。

**M-1b（#2 の本文側）**
- 現行（Related Work、本文）：`measuring session-state recovery for crashed agents (Anonymous, 2026) prices recovery *inside* one session`
- 提案：`(Suneja et al., 2026)` に置換。

**M-2（#12 著者補完、References）**
- 現行：`Gupta, [initial not recorded in the study's ledger]. (2026). Two-Path Status Verification for Outbound Enterprise Messaging Pipelines: Webhook and Scheduled Polling Fallback Architecture. arXiv:2607.15529`
- 提案：`Gupta, D. (2026). Two-Path Status Verification for Outbound Enterprise Messaging Pipelines: Webhook and Scheduled Polling Fallback Architecture. arXiv:2607.15529`

**M-3（#15 イニシャル訂正＋補完、References）**
- 現行：`KC, S., & Budathoki, [initial not recorded in the study's ledger]. (2026). Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks. arXiv:2606.02875 *[First author's initial as in standard citations; to be re-verified at final bibliographic check.]`
- 提案（最小訂正）：`KC, D., & Budathoki, A. (2026). Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks. arXiv:2606.02875`
- 提案（任意の格上げ）：査読付き版が存在するため、引用先を出版版へ切り替える選択肢もある：`KC, D., & Budathoki, A. (2026). Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks. Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing (EMNLP 2026). https://doi.org/10.18653/2026.emnlp-main.738 (Preprint: arXiv:2606.02875)`。採用するかは統括側の判断（本文の記述はプレプリント／出版版いずれでも内容は同一のはずだが、ページ等の版固定は未確認）。

**M-4（#17 ページ訂正、References）**
- 現行：`Lee, J. D., & See, K. A. (2004). Trust in Automation: Designing for Appropriate Reliance. *Human Factors*, 46(1), 50–66.`
- 提案：`…, 46(1), 50–80.`（根拠：誌面 PDF・PubMed・Crossref の三源一致）

**M-5（#18 著者名訂正、References）**
- 現行：`Maldaner, M. K., Fourney, A., Sweargnin, A., Mozannar, H., Bansal, G., Murad, M., Hosn, R., & Amershi, S. (2026).`
- 提案：`Maldaner, M. K., Fourney, A., Swearngin, A., Mozannar, H., Bansal, G., Murad, M., Hosn, R., & Amershi, S. (2026).`

### 任意（正確性は現行でも保たれる補完）

- **M-6（#8 イニシャル補完）**：`Garcia-Molina, H., & Salem, K. (1987). Sagas. …`（注記ブラケットの除去を伴う）
- **M-7（ページ追加）**：#1 Amershi に pp. 1–13、#5 Bateman に pp. 375–383、#29 DynTaskMAS に 35(1), 288–296 を追加できる。
- **M-8（et al. 解除）**：#7 Gaia2 と #9 Robotouille の全著者表記は §A の検証済みリストで置換可能。原稿の他の et al. 件（#14・#23・#24・#27・#28）も同様に解除できるが、様式統一の観点で統括側の判断とする。

## §A 補完資料（検証済み全著者リスト、源表記のまま）

- **Gaia2（arXiv:2602.11964、全24名）**：Romain Froger; Pierre Andrews; Matteo Bettini; Amar Budhiraja; Ricardo Silveira Cabral; Virginie Do; Emilien Garreau; Jean-Baptiste Gaya; Hugo Laurençon; Maxime Lecanu; Kunal Malkan; Dheeraj Mekala; Pierre Ménard; Gerard Moreno-Torres Bertran; Ulyana Piterbarg; Mikhail Plekhanov; Mathieu Rita; Andrey Rusakov; Vladislav Vorotilov; Mengjue Wang; Ian Yu; Amine Benhalloum; Grégoire Mialon; Thomas Scialom
- **Robotouille（arXiv:2502.05227、全4名）**：Gonzalo Gonzalez-Pumariega; Leong Su Yean; Neha Sunkara; Sanjiban Choudhury（第2著者の姓名の区切りは源表記のまま。APA 形式へ倒置する場合は "Leong, S. Y." が候補だが、本照合では断定しない）
- **Session State Recovery（arXiv:2612.00477、全5名）**：Sahil Suneja; Evaline Ju; Maia Iyer; Malgorzata Steinder; Fabio Oliveira
- **Handoff Debt（arXiv:2606.02875、全2名）**：Dipesh KC; Anjila Budathoki
- **Two-Path Status Verification（arXiv:2607.15529、単著）**：Devam Gupta

## 台帳への訂正差分案（prior-work-ledger-20261211.md）

| 対象 | 内容 | 種別 |
|---|---|---|
| H1（SentinelBench）の著者列 | "Amanda Sweargnin" → **"Amanda Swearngin"**（台帳にも原稿と同じ誤記が1件ある） | 訂正（必須） |
| H2（Handoff Debt）の書誌行 | 著者のフルネーム追記：Dipesh KC、Anjila Budathoki。および査読付き版の存在を追記：EMNLP 2026、DOI:10.18653/2026.emnlp-main.738 | 補完 |
| H6（Session State Recovery）の書誌行 | 著者5名を追記：Sahil Suneja, Evaline Ju, Maia Iyer, Malgorzata Steinder, Fabio Oliveira | 補完 |
| H7（Two-Path）の書誌行 | 著者を Devam Gupta（単著）と追記 | 補完 |
| H3（Gaia2）の書誌行 | 第一著者のフルネーム Romain Froger の明記（全24名は本書 §A を参照） | 補完（任意） |
| D3（Lee & See） | 台帳側にページ範囲の記載はなく、訂正不要。ただし本照合で確定した 46(1), 50–80 を追記しておくと将来の引用で再誤記を防げる | 追記（任意） |
| A2（Hevner et al.） | 台帳の 75–105 は正しい（Crossref の 75–106 はメタデータ側の差異）。訂正不要 | 確認のみ |

## 残件

- 本書の差分案の原稿・台帳への反映は統括側の作業（本担当は反映しない）。
- M-3 の格上げ案（EMNLP 版への引用切替）を採る場合は、出版版のページ番号等の版固定情報を ACL Anthology で別途確認すること。
- N-1（ReAct の年表記方針）はジャーナル投稿時の書誌方針確認に残す。

---

## 追補（2026-12-13）：差分追加2件の一次ソース検証

2026-12-12 の差分点検で References へ追加された2件（台帳 I1・I2）は本書の 2026-12-11 照合の対象外だったため、GO ラウンド第1ラウンドの引用照合の残件として一次ソースで検証した。実施記録の正本は `protocol/paper1-biblio-verification-e-20261213.md`、一次資料は `hidden/biblio-verification-e-20261213/` に保全。本追補により References 全33件（本書31件＋本2件）が検証済みとなった。

| # | 原稿の引用（短縮形） | 台帳 | 検証源 | 判定 | 照合内容 |
|---|---|---|---|---|---|
| 32 | Park, J. (2026). PRISM: An Observation Layer for Agentic and Long-Running Computational Systems. Preprint, Zenodo. DOI:10.5281/zenodo.22682721 | I2 | Zenodo API（一次記録）＋寄託 CITATION.cff | OK（版 DOI の差分案 E-1 あり） | 実在。単著 **Junhu Park**・タイトル・publication_date 2026-09-10・Preprint すべて一致。原稿 DOI は概念 DOI（conceptdoi）であり、評価した v1.0.0（唯一の版、レコード 22682722）の版 DOI は **10.5281/zenodo.22682722** |
| 33 | Van de Vyvere, Colpaert, & Verborgh. (2020). Comparing a Polling and Push-Based Approach for Live Open Data Interfaces. ICWE 2020, LNCS 12128, 87–101. DOI:10.1007/978-3-030-50578-3_7 | I1 | Crossref（チャプタ＋書籍レコード）＋Springer 出版社ページ・公式引用エクスポート＋lobid（巻数） | OK | 著者3名（**Brecht Van de Vyvere, Pieter Colpaert, Ruben Verborgh**、順序一致）・タイトル・2020・ページ 87–101・会議名（20th ICWE 2020）・LNCS 12128 すべて一致。イニシャル補完は任意（差分案 E-2） |

### 追補の差分案（原稿への反映は改訂分隊の入力）

- **E-1（推奨）**：PRISM エントリの DOI を概念 DOI `10.5281/zenodo.22682721` から版 DOI `10.5281/zenodo.22682722` へ差し替える（英日両版。台帳 I2 も同様）。概念 DOI でも解決は成立し現行の唯一の版に到達するため事実誤りではないが、本文が特定版の全文評価を述べる以上、版固定が正確である。
- **E-2（任意・様式統一）**：Van de Vyvere et al. エントリへ著者イニシャルを補う："Van de Vyvere, B., Colpaert, P., & Verborgh, R."
