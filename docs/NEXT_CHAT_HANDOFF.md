# Petehub 新對話交接

## 2026-12-16 Ballpark 三維化與 In game 重構分案

新對話先讀 **[新對話交接與後續排程](handoffs/BALLPARK_3D_2026-12-16.md)**，內含工作邊界、操作和程式位置。I–K 接續進度與檢查網址見[三維化主文件](BALLPARK_3D_REBUILD.md)開頭。

Per aspera ad astra 的 `/admin/updates` 專案追蹤表已分列兩案。[Ballpark 三維化與園區重構](BALLPARK_3D_REBUILD.md) 已完成 61／97。Ballpark 三維化 A2 三維引擎與物理系統選型採 Three.js 0.187.0 及按需使用的 Rapier compat 0.12.0，已列直接依賴。Ballpark 三維化 A3 三維場景與座標規格在 `world3d.ts`，9 房間、16 個換房入口、5 個功能別名及 35 個物件位置通過資料檢查。

Ballpark 三維化 A 階段完成。使用者於 2026-12-14 回報 A4 測試廣場與基本光影、A5 場景載入、卸載與品質設定驗收通過。由靜態地圖或像素園區的「3D 廣場」進入 `/ballpark/play-3d`。未單獨回報故障回退，實機效能未量測。

2026-12-16 Ballpark 三維化 A–K（含 H0）已完成。使用者回報 G1、H1–H5「功能大致通過」。使用者確認室內擺臂與 08 PRACTICE 圍網滑門兩項通過。I1–I2、J1–J3、K1 六項使用者回報「都通過」。目前進度 61／97。2026-12-17 使用者回報第一階段「上面的驗收大致通過」。Ballpark 三維化 L1–L2、In game 重構 A1–A3、B1–B3、C1–C2、E1–E2 共 12 項結案。In game 重構 D1 觀察功能一併收到回報，實機數值待補。J2 保留官方連結及每月授權快照讀取，商業榜單展示及錄音播放仍待授權。

歷史編號對照。原 F1–F5 依序改列 L1、L2、G1、N1、N2，原 G1–G4 改列 R1–R4，原 H1–H9 改列 K1、Q1–Q8。H0.3–H0.6 保留使用者「基本上都通過」的驗收紀錄。完整對照見三維化主文件。

[In game 共用介面與投打場景重構](INGAME_SHARED_REBUILD.md) 已建立四階段 Section 索引。第一階段 A–E 的 D1 待實機數據。第二階段 G–L 通用投打，第三階段 M–O 個人化，第四階段 P–R 歷史擊球飛行。第四階段 In game 重構 P1–P2 歷史擊球資料、Q1–Q2 擊球後飛行已實作，與 L1–L2 一併待使用者驗收。官方圖點和估計空中初段分開顯示。R1–R2 未啟動。J–K 使用者回報「基本沒問題」，G–I 保留待微調，D1 待實機數據。熱圖以 11 月 15 日整季逐球平滑版為準。原 Ballpark 40／66 與 Game Center 6／18 及人工驗收紀錄保留。

## 2026-12-13 捕手榜配球回顧分頁

依使用者要求把 D3 可預測性診斷接到 `/fielders/catchers/leaderboard?year=2026&view=calling`。111 位捕手、713,496 球，87 位達門檻。實值排序為球種 Log Loss、命中率和同溫度移除投捕搭配後的誤差差。舊 Slice 8 策略診斷另保留原版本。資料見 `data/sample/petehub_catcher_pitch_choice_v1.json`，畫面待人工確認。

## 2026-12-13 情蒐 D3 完成

使用者授權進 D3。模型選擇使用 2025 下半年，凍結「投手＋情境＋投捕搭配＋投打對戰」，再跑 2026 已曝露回顧的 713,496 球。2026 家族／個別 log loss 0.841334／1.342899。捕手單獨項與上季揮空／追打兩項標籤未達保留門檻。`data/sample/petehub_pitch_choice_d3_v1.json` 保存比較與冷啟動診斷，機率 Parquet 在 `data/derived/pitch-choice-v2-d3-v1/` 的同版本目錄。D4 待授權。

## 2026-12-13 情蒐 D1–D2 交付，待抽驗

D1 凍結開發 2021–2024、2025 前半校準與後半驗證、2026 已曝露回顧。D2 重建投前時序，與投後標籤分檔。從未篩選同打席相鄰事件取前球，排除賽程已知續賽與時鐘不明場次。證據及檔案雜湊見 `data/sample/petehub_pitch_choice_d1_d2_v1.json`，可依主文件抽驗 Garcia、Senzatela、自動壞球與候選外球種。D3 待驗收及授權。

## 2026-12-13 情蒐 C1–C5 完成

C1–C3 投手來源／PR、六面向中文標籤及近期同角色比較已交付。C4 範例為 Brandyn Garcia 805299、Antonio Senzatela 622608 的 2026 RP，另核 Senzatela 2025 SP。入口 `/pitcher-personal?year=2026&role=RP&pitcher_id=805299&tab=scouting`，逐球證據可帶同一場 `game_pk` 開 Outing Report。使用者確認結案，投打入口和頁面標題統一命名為 Scout。C5 勝出方法與區間已輸出，屬回顧研究。D1–D7 規格見 `PLAYER_ARCHETYPES_PITCH_STRATEGY.md`，等待授權開始 D1。

## 2026-12-13 打者週／月報 B1–B9 驗收完成

使用者確認至 B9 均通過。最終版包含摘要雙點圖、同條件賽季配球比例虛線、左右投逐球 Movement 與進壘圖、選週／選月、逐球影片、同範圍快照與匯出。下方待驗收紀錄為歷程。情蒐 C1–C5 已規劃，等待開始 C1 盤點投手來源、角色與 PR 口徑。

## 2026-12-13 週／月報 B6–B9 依回饋改版，待重驗

使用者要求用圖表取代大段文字，參考投手 Outing Report 並修正點球晃動。主畫面改計分帶、配對條圖、左右投鏡像來球分布與進壘圖。自動觀察及 48 項指標採條圖，文字、分母、覆蓋率與來源可展開。指標本期粗體，明確好壞採紅優綠差，對照組藍字。重疊球選單放進共用影片彈窗，固定圖下資訊區高度，保留開關前的捲動及焦點。使用者透過對話框選擇「白字＋操作按鈕」，已設全站普通連結白字，獨立操作用共用按鈕，另修正打者 GMM 的藍色選手連結。Vue 型別、條圖數值與色彩規則、模板及 237 個連結來源檢查通過。人工重驗沿同一 Nolan 連結，B6–B9 繼續 active。

## 2026-12-13 情蒐 B6–B9 已實作，待人工驗收

使用者確認前面驗收完畢並授權 B6–B9。新增打者個人頁「打者週／月報」頁籤、六項可選摘要、左右投兩圖、逐球選擇及共用影片。月報沿用週報口徑與基準，可看三段摘要和可追溯整季標籤對照。分享連結還原期間與篩選，JSON 保存完整報告及來源版本。更新失敗保留同條件上次成功報告，避免切人時串資料。

驗收網址 `/batter-personal?year=2026&batter_id=571448&tab=period-report&report_anchor=2026-06-14`。Nolan 115 球，右投 92、左投 23、三球缺座標。右投圖 Rhett Lowder／Ryan Gusto 伸卡球有重疊。缺影片例為打者 683748 的 2026-09-27 PA 58 第 4 球。Vue 型別與讀取、回退、晚回應、影片鍵及分享範圍的程式檢查通過。B6–B9 狀態為 active，使用者驗收後再改 done。情蒐 C1 尚未開工。

## 2026-12-12 週／月報指標更新為 48 項

使用者要求十項整季指標先不放週報，並補足 45–50 項。週／月報 API v2 保留原 39 項可計算候選，增加全壘打率、長打占打席比、BABIP、CSW%、SwStr%、兩好球界外延續率、揮棒形成場內擊球率、軟弱擊球比例、擊球 xwOBA，共 48 項。2026 有 18 項可計算與 30 項視覆蓋率可計算。Squared-up% 與擊球點／時機九項保留為季報候選。以 Henry、Nolan 的實際週、月資料核對新增九項，16 項 pytest 通過。現有自動觀察上限維持六則。B6 未開始。

## 2026-12-12 情蒐 B1–B5 完成

B1–B5 已交付週月來源盤點、逐球及終結打席聚合、追蹤揮棒口徑、自動觀察與版本化報告 API。文件 `docs/BATTER_PERIOD_REPORTS.md` 包含完整驗證案例。2026 的 49 項候選有 12 項可計算、27 項視來源和樣本可計算、10 項缺來源。缺項為 Squared-up% 與九項日期級擊球點／時機比例。2026-06-08 至 06-14 的 Henry 有 6 PA、0 則觀察，Nolan 有 27 PA、6 則觀察。Henry 期末季基準為 1,121 球、298 PA、198 BBE。

API 為 `/api/batters/personal/period-report` 和 `/api/batters/personal/period-report/options`。週／月、日期錨點、基準、左右投、球種家族及球數進快取，同一來源版本可重讀。回傳左右投球種分布、逐球身分、觀察的證據球次及每項的分母、覆蓋率和缺值原因。前端 `useApi.ts` 已有具型別且可取消的查詢。16 項 pytest、Vue 型別與 ASGI 路由資料檢查通過。B6–B9 尚在排程，下一個是 B6 中文週報與左右投圖表。人工頁面驗收安排在 B6–B7。

## 2026-12-12：情蒐 A1–A3 驗收通過

使用者回報「目前內容看起來沒啥問題 審核通過」。已將 A3 記為 done。使用者接著詢問 B 區交付和驗收重點，B1 目前為 planned。

首次驗收遇到 API 404，原因是 8000 埠的後端尚未載入新路由。重啟並開啟 `app` 目錄自動重載後，後端健康檢查與 3000 埠 API 轉送正常，情蒐路由可讀出 662 位名單及 Henry／Nolan 各 14 個情境。使用者重試後回報審核通過。

使用者授權 A1–A3 並要求不要耗在代理視覺驗證。已完成六面向28詞彙、相關指標合併／證據、每位14情境三段文字與網站瀏覽。新服務 `batter_scout_service.py`、離線 `build_batter_scout.py`；沿凍結 PR run，不重算PR、不訓練、不改原快照。新 run `8992cc91588acc9ea9d8c90ec7eca2d4715027fe9d8a994496860c78bd4a1485` 位於 `data/research/batter_scout_v1/2026/runs/`，662位個別JSON＋index／manifest／current；小型證據 `data/sample/petehub_batter_scout_a1_a3_v1.json`。

API `/api/batters/lab/scouting?year=2026[&batter_id=ID]`，網站 `/batters/lab/scouting?batter_id=680779`，入口位於 Batter Lab 卡片與 2026 個人頁「中文情蒐」。可搜尋球員、切換 14 種情境，查看標籤與文字依據、原值、PR、樣本、覆蓋率及來源截止日。情境切換沿用已載入的快照。初版離線比較檔另列 PR3。

7 項 pytest 與 vue-tsc 通過，網站人工驗收依使用者回報記錄。下一個 Slice 為情蒐 B1，預計先交付週／月報欄位可用性與比較口徑表。

## 必讀：使用者的 Slice 編號習慣（2026-12-12）

排程一律先用 A／B／C 分階段，再用 A1／A2／B1／B2 列工作，搭配清楚中文名稱。不能再把自創領域縮寫作主要編號。此規則亦已寫入根目錄 `AGENTS.md`。本次情蒐排程已同步修正文件與 tracker；舊代碼僅留在 `legacy_id` 作追溯，已完成／凍結研究編號和驗收狀態不改。

| 情蒐階段 | Slice | 內容 |
| --- | --- | --- |
| A：打者標籤與文字 | A1–A3 | 核心詞彙、三段情蒐、網站證據瀏覽 |
| B：打者週／月報 | B1–B9 | 來源盤點、資料聚合、洞見、報告、逐球影片、月報與匯出 |
| C：投手標籤與預報 | C1–C5 | 中文標籤、近況、報告、下一次登板預報 |
| D：配球研究 | D1–D7 | 時間序特徵、信念更新、配球解釋、結果與賽局研究 |
| E：情蒐對話 | E1–E4 | 事實查詢、報告生成、雙視角、網站對話 |
| F：Ballpark 對話入口 | F1 | 後續選配，尚未啟動 |

最新進度為情蒐 A1–A3 驗收通過，B1 待啟動。本表編號屬於情蒐專案。

## 2026-12-12：週／月報、投手標籤、配球研究與對話後續排程

本輪使用者要求先排程，未要求立即實作整批功能。新增 `docs/BATTER_PERIOD_REPORTS.md`（專案 `batter-period-reports`，B1–B9）與 `docs/SCOUTING_REPORT_ASSISTANT.md`（`scouting-report-assistant`，E1–E4 與 F1），擴充既有 `BATTER_PR_TAGS.md` A1–A3、`PLAYER_ARCHETYPES_PITCH_STRATEGY.md` C1–C5／D1–D7。新 slices 均 planned，Ballpark F1 deferred；PR3 仍待內容檢視。沒有新 UI/API／模型／資料／自動化／場景，也沒有人工驗收聲明。

順序：A1–A2 核心詞彙與證據三段 → B1–B7 週報資料、洞見、中文左右投圖與逐球影片 → B8–B9 月報／匯出／收尾（A3 可後接）→ C1–C4 投手中文標籤與近況 → C5 下一次登板預報獨立驗證、D1–D4 配球預測與解釋，D5–D7 依結果進策略研究 → E1–E4 共用事實查詢與雙視角網站對話。F1 Ballpark 只保留未來入口，既有 gate／另行啟動規則仍適用。

週報規劃 40 種 insight 規則候選，每份挑 3～6 條；九種擊球點／時機需日期來源才可增至 49 種。B1 必須盤點可用程度，不能宣稱 40 種都已有週資料。72→74 mph 為 +2 mph／+2.78%；30%→25% 追打為 −5 百分點／相對 −16.67%。本期與本季截至期末同口徑（含本期，揭露重疊），可另選期前基準；官方全季 Timing 不得拆造週資料。打者版不放 Movement，改左右投兩圖，hover／選球／影片沿共用元件；不刪現有投手 Movement。

舊配球 Slice 0–6D／3B 維持完成及 immutable。舊層級更新 log loss 0.846456、pitcher-only 0.847472，捕手單獨權重縮至 0；不能宣稱更多 tag 已證明捕手意圖。`fielder_2` 非叫球者證據，沒有 intended target 不稱真 command，entropy／可預測性非理性判斷。新模型須重建 point-in-time tags；2026 已看過結果，不再叫全新未見 holdout。先驗／posterior 是研究者估計，不是已知球隊心中信念。新功能尚未開工；下一個可啟動交付為 A1–A2，再 B1 支持矩陣。

## 2026-12-12：中文PR標籤離線試作；「伸展」改「外側」

使用者要求新一版以聯盟PR描述棒速／擊球初速／觸球／擊球角度，對位改稱擊球點，細分左右投×速球系／變化球系／變速系，區內外改好球帶內外，擊球高低改擊球型態；每項盡量用PR判斷型態。模板可參考，但腳程／防守／投手應戰策略先不做。中途明確改「伸展→外側」，目前報表與標籤均用水平擊球點外側比例／偏外側，非帶外位置。

新增獨立`batter-pr-tags`專案，主文件`docs/BATTER_PR_TAGS.md`；PR1/PR2 done、PR3原型待使用者內容檢視。純規則`backend/app/services/batter_pr_tag_service.py`，build/export scripts `build_batter_pr_tags.py`／`export_batter_pr_tags.py --run ID`。現行run `5cada92a1a3404b1d690e5008ee42c4ac70225de2174fca2e21f88368640bb25`位於`data/research/batter_pr_tags_v1/2026/runs/`；中文報告`comparison_zh.md`，680779/571448的`_pr_zh.csv`，摘要`data/sample/petehub_batter_pr_tags_2026_v1.json`。舊f4e056...用詞版本原樣保留；沒有動GMM/Tag Lab/UI/API／母資料。

662打者、716544球、14情境、46指標、418324 cells；同條件支持>=20作固定聯盟母體，低N仍觀察PR不進母體、缺值不補0。表現PR對K/Whiff反轉；風格／方向／型態／出棒傾向PR高表示較多，不上好壞色階。五段分位與未round80/20候選標籤分開，與共用tie endpoint公式一致。家族及兩好球的AVG/OPS是終結球情境，不代表全打席球種效果；擊球點是官方摘要，不能展成逐球或任意2strike。官方棒速無拆分則空，部分wOBA缺完整貢獻也留空，改看可完整OPS等。

Henry：棒速PR82、EV90 72、觸球51、甜蜜角度15、好球帶內出棒94、首球84、拉打96／空中拉打96；對右OPS40／左OPS8。Nolan：棒速42、EV90 28、觸球60、甜蜜角度45、拉打91／空中拉打96；對右OPS75／左OPS89。完整左右投×三家族擊球點九分類及原值/n/母體人數在CSV/JSON。不從模板硬補「高觸球、難三振」、空間位置、刻意破壞或投手策略。

3精準pytest已通過；274782參考列用獨立pandas rank及CSV round_trip讀取重建（預設CSV浮點解析會微改tie，export已明確round_trip）。兩位全季PA/BBE/觸球/Timing/帶內外比與舊快照核對。大DB只size/mtime/WAL+事件/日期守衛，小檔SHA，勿宣稱大DB全內容hash；產物manifest另核對。沒有瀏覽器／DOM／截圖／新增網站頁面／UI驗收。

## 2026-12-11：依論文方法重跑v3，19組完成

使用者已明確授權「參考她的方法重跑」。已新增`build_batter_pca_gmm.py`及`export_batter_pca_gmm.py`，原四面向內標準化→PCA→GMM，主70%、對照85/95%及各面向PA100；型態另未平滑ILR、平滑ILR、BBE100，共19組。不是NPB115指標／WAR選樣／R設定的精確復現。先freeze後fit，主run `39d6b4c4843655a8c18dfa8acf3f797af42156d73c1fb8d8abc457c9ac60b294`於`data/research/batter_pca_gmm_v3/2026/runs/`；摘要`data/sample/petehub_batter_pca_gmm_2026_v3.json`。未改v1／v2／Tag Lab／API／網站／pointer；A3仍待本人驗收。

主設定力量／觸球／決策／型態PC數1/3/1/3，保留85.7/87.3/71.9/74.3%，群數1/1/1/2。觸球前2PC69.54%故依最低達70%規則取3；PC1Contact/Timing，PC2SweetSpot+.938，並非全部同質。力量PC1共同輸出載荷棒速+.904/EV90+.957/MaxEV+.915；決策PC1是一般積極度（Chase亦正），不能叫選球能力；85%保留區內外對比後仍1群。

型態主2群123/452人，PA中位105/347.5、BBE68/231.5，bootstrap ARI中位 .747/p10 .540，silhouette .279。型態PA100／BBE100／平滑ILR都k1；與85/95%分法ARI .706/.508，未平滑ILR同k2但ARI .431。力量／觸球95%才k2且bootstrap中位 .604/.627、樣本背景差異大；不發布固定類型，先保留連續可讀PC。不要把出現群數或PC正交當自然類型／獨立能力。

3項pytest通過（參考限定、PCA達標／符號／載荷、保存投影、六格秩／真0、缺值與低N）；19組各662唯一球員及候選最低BIC／支持量／機率核對；保存參數獨立重建12482完整觀測×設定，max機率誤差1.78e-15。科學PNG非網站截圖；manifest與各來源hash核對。原值、scaler、PCA係數／相關載荷分開、全部模型與bootstrap、19份逐人CSV、主成分圖及比較報告均保存。tracker新增PCA3 done，沒有自動開始下一模型／Slice。

## 2026-12-11：三方向GMM v2九組完成；使用者提供PCA論文

使用者授權跑EDA三方向，已完成離線v2：`backend/scripts/build_batter_profile_gmm.py`先freeze，再recipe behavior/overall/style各main/pa100，另overall/ev90及style/bbe100/unshrunk；`export_batter_profile_gmm.py`彙整。主run `4631624779289c44df5bc8ff1c3dcca4d1a7648d0b5f8e40cf291bc7d0b168a9`，位於`data/research/batter_profile_gmm_v2/2026/runs/`；摘要`data/sample/petehub_batter_profile_gmm_2026_v2.json`。主模型參考575/574/575均k1，所有PA100與EV90／BBE100對照仍k1；只有六格未平滑count+.5控制k2、silhouette .2719、20bootstrap ARI中位 .811／p10 .341，樣本及轉換敏感，不命名固定類型。alpha20平滑是先凍結探索值，不是經驗證的完整誤差校正。

保留662人，低N完整觀測投影、缺值未指派；每組k1–5×full/tied/diag，不能跨配方比較BIC。3個pytest通過、9組身份／支持／機率及最低BIC核對；保存參數獨立重建5908球員×設定機率，max誤差3.22e-15；來源／v1 current及產物manifest hash核對。第一次ba91ad...在PA100唯讀遮罩錯誤，原程式及attempt_note保留；修正以新hash完整重跑，沒混用。無UI／HTTP／Tag Lab／舊模型pointer變動；A3仍待本人驗收。

途中使用者提供Frontiers Oda/Hirotsu2026 DOI1612463全文，已讀方法／結果及DOI1823801勘誤；主文件追加對照。其方法為面向內標準化→PCA約70%→GMM，與v2少量原值不同；值得另立對照，但本輪未執行PCA分群。不能照搬WAR篩選／預設多群，不能將正交等同獨立能力；保留k1、載荷、重要行為差異與樣本原值。文章的Plate discipline亦一群，勘誤僅書籍出版地。使用者最新訊息是「參考一下這篇」，不要自行當成授權修改已凍結v2或開始新PCA模型。

## 2026-12-11：打者EDA完成，未重訓分群

使用者不滿力量×觸球圖效果，要求先EDA再給方向。`backend/scripts/explore_batter_core.py`唯讀凍結GMM inputs/result，最終證據`data/research/batter_core_gmm_v1/2026/eda_v1/682b72d7b94516b3/`（eda.json、4個CSV、3科學PNG），非網站截圖。662人全留，PA100且成對n20子集465人，主要Pearson：BatSpeed/EV90 .882、BatSpeed/MaxEV .777、BatSpeed/Contact -.573、Contact/SweetSpot -.041、Centered/SweetSpot -.011、ZSwing/FirstSwing .800。MaxEV和支持量Spearman .587，EV90 .348，棒速 .141；不能當因果／穩定性證明。舊型態群均值近、SD／BBE背景差很大，不宜命名為固定球風。

主文件追加EDA。建議先五欄Contact/ZSwing/Chase/AIR/Pull−Oppo研究打法；再七欄加BatSpeed/SweetSpot，EV90只作棒速替代試驗；或專注六格composition但先處理樣本分散。描述性PCA不是群別證據，無新GMM／群數／能力分數，未改網站或來源pointer。tracker追加EDA1 done，原A3仍待人工驗收；不得自行認定圖通過或開始新模型。

## 2026-12-11：觸球橫軸／力量縱軸，待本人驗收

使用者質疑同質特徵各自分群的意義，已確認原四套是探索原型，不能把共同高低／樣本差異直接稱為球員類型。依本次要求，`/batters/lab/gmm` 頁首先加跨面向散點：X＝Contact%，Y＝平均Bat Speed，可切Max EV；`BatterPowerContactScatter.vue`以player_id串接既有快照，不重訓／不覆寫產物／不套用舊群色。雙分母>=20圓點，任一1–19菱形，缺值不補0；圖點及選單可選人，顯示兩軸分母及Personal連結。平均棒速660人可繪（小樣本36、缺2），MaxEV656人可繪（小樣本84、缺6）。vue-tsc及UTF8／實際ID配對核對通過，無瀏覽器驗證；人工驗收仍待使用者。後續跨面向GMM尚未實作，勿自行啟動。

## 2026-12-07：四面向打者GMM已完成，研究頁待本人驗收

使用者明確要求先做力量／輸出潛力、觸球與對位、出棒決策、方向型態四項GMM，允許小樣本如實呈現。已另建`batter-core-gmm-research`專案（A1來源、A2模型done；A3頁面active）；唯一主文件`docs/BATTER_CORE_GMM_RESEARCH.md`。不是Similarity E/F，也沒有覆寫任何舊Tag Lab。前面「未授權訓練」是歷史，被此授權覆蓋。

2026共662觀測球員，不設PA展示門檻。各欄至少20筆參考擬合，完整但1–19筆仍小樣本投影，缺欄仍列原值不虛構群別。四套full/diag、k1–5最低BIC分別選2/2/1/2群；fit572/628/602/575，投影84/29/57/83，缺欄6/5/3/4。決策一群不是故障，型態兩群均值接近、分散與樣本背景不同；樣本中位數與觀測照樣公開，沒有能力等級或事後美化命名。三seed ARI1只是同資料重現，非跨年／預測證明。

腳本`backend/scripts/build_batter_core_gmm.py --year 2026`，另存run `16f859e83d360a79d9500c2d8aaf59a0acd9aef55b0bfea730c20a7cd9ef4fe8`於`data/research/batter_core_gmm_v1/2026/runs/`，有protocol/inputs/result/UTF8-BOM assignments.csv及數值參數；current原子發布，來源／程式／套件版本入identity。證據`data/sample/petehub_batter_core_gmm_2026_v1.json`。不下載新資料、不訓練新Stuff，不做六情境／雷達。

入口`http://127.0.0.1:3000/batters/lab/gmm`（Batter Lab新卡），API `GET /api/similarity/batters/core-gmm?year=2026`只讀已發布JSON與hash，約2.18MB未壓縮，不傳完整重複模型；GET不fit。四面向／群／搜尋／樣本／分頁純前端，DataTable及頭像／Personal身份共用。點圖或列選人，原值／n／coverage與型態all-BBE明細可查，JSON可匯出。EChart補nextTick容器及卸載保護。

4精準pytest、四套實際N/概率/支持量核對、12實際球員以保存Gaussian參數獨立重建membership及vue-tsc通過。無瀏覽器／DOM／截圖或代驗。五組人工清單見主文件。原8000受控重啟launcher48920／worker17596，8000與3000代理health200、未登入新API401；前端45340未重啟。logs `backend/uvicorn-batter-core-gmm-20261207.stdout.log`／`.stderr.log`。所有18個既有project物件保留，新專案另外追加；沒有commit/push。

## 2026-12-06：打者四核心＋六情境GMM／量化可行性，尚未建模

使用者提出力量、技巧、選球、型態及同／異側×三球種家族，共十面向，詢問初步能力值／雷達及GMM；中斷後已續完唯讀盤點。不是先固定十群。主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`第12節、腳本`backend/scripts/audit_batter_profile_feasibility.py --year 2026`、證據`data/sample/petehub_batter_profile_feasibility_2026_v1.json`。465位PA>=100、685935球，683296可接Stuff；按每球stand/p_throws分同異側。以50非觸擊揮棒＋20非觸擊BBE作未驗證的樣本篩查，六格344/278/30/428/275/280人，完整六格僅25；57位觀測左右開弓中僅1位六格皆達。不得缺格補0或把先驗均值當觀測能力。

Timing與Swing Path2023–26已有左右投×打擊側×球種摘要，能聚合六格但不能按逐球Stuff再切；母表X/Y不是完整逐球九分類／Z。2026未校正cached Pearson MaxEV/BatSpeed .778、BatSpeed/FastSwing .939；SweetSpot/Centered −.010，不能把SweetSpot直接當Timing。型態非單一能力、K−BB非純選球、六格表現與整體力量技巧必然重疊。建議先核心GMM、再試情境校正增量；GMM與顯示尺度分離、稀疏格部分池化且保留不確定性、開發期選尺度與群數，不能把已曝光2026稱新盲測。未訓練／下載／改UI／重啟／動舊Tag artifact，未開始E/F。source鍵／PA／六格總數／artifact code hash已核對。

2026-12-06後續方向：使用者取消雷達圖，改討論以K-means／分群利用現有投打資料，並要求回顧Tag Lab。已唯讀核對slice2／slice3與slice5成果：既有為規則＋GMM多面向、k2–5/BIC、player bootstrap30次；SP arsenal失敗、batter swing-shape coverage不足監看。分群是完整球季描述，retention非準確率或未來盲測。尚未授權重訓、建立新Slice、覆寫舊模型或實作介面；雷達規劃留歷史、不執行。

## 2026-12-06：修復後D3本人通過，下一步僅雷達圖盤點

使用者明確回報「驗收通過」，D3已done，相似度A1–B4及D1–D3共10/18；C1–C3仍保留待另行明確驗收。使用者接著要求盤點投打可用雷達面向，尚未授權實作。候選／尺度／來源限制見`docs/PLAYER_SIMILARITY_ROADMAP.md`第11節：表現圖固定同年同角色合格PR，風格圖中性比例或標準化；缺值不補0、不用面積當分數、不更改相似排序。現有EChart尚未註冊Radar，可共用圖層及role/facet adapter；無須新套件。未做UI修改、未重啟、未開始E/F或其他專案。

## 2026-12-06：修復D3摘要失效與球場來源更新失敗，待本人重驗

使用者截圖回報Similarity409及spray stale。2026方向檔在建置後更新，而每日流程缺Similarity重建；球場與補充來源另有DNS失敗。透過既有daily CLI定向重試`ballpark_sources`／`batter_supplement_sources`均completed；未重跑全站或全部球員下載。新增`batter_similarity_artifacts`離線stage（含來源指定／retry時追加），僅刷新已發布年份，未變不重建、GET仍拒絕過期並不建置。optional來源失敗仍能刷新本地變更；只有scope／rawSHA256／CSV與JSON一致的last-good補充來源可用，stale與fetch時間保留。六年已重建，72實際案例及23故障修復測試、前端來源檢查通過。

2026七模式465／465／465／465／465／465／455名；Henry Davis Similarity available，spray venues及points均available（184/198官方相符點）。檢查網址仍`/batters/lab/similarity?year=2026&batter_id=680779`與`/batter-personal?year=2026&batter_id=680779`。未代驗瀏覽器，D3維持active；無E／F或push。

原8000已重啟為launcher14128／worker17608，前端3000仍45340。8000與3000代理health200、未登入options401；無登入fixture。logs `backend/uvicorn-similarity-cache-repair-20261206.stdout.log`及`.stderr.log`。daily恢復紀錄在`data/admin_job_logs/daily_update_20261206T071645_554009Z.stdout.log`（來源重試）及`daily_update_20261206T072009_064486Z.stdout.log`（摘要重建）。下方runtime為歷史。

## 2026-12-06：Similarity D1–D3已實作，D3待本人驗收

使用者授權「那開始繼續D1-3」。本次是Player Similarity，不是Ballpark。D1／D2 source/numeric done，A1–B4及D1–D2共9/18；C1–C3、D3 active待明確人工通過。主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`第10節、tracker已同步。未開始Similarity E/F或其他專案，沒有下載／訓練／Git push。

打者入口`http://127.0.0.1:3000/batters/lab/similarity?year=2026&batter_id=680779`，Batter Lab及全域Lab有按鈕。七種分開輪廓：discipline、contact、trajectory、direction、bat_tracking、timing、performance。33唯一距離欄（含unknown bucket及模式重用）不是117目錄全部開放；Direction/Bat Tracking本地只2026、Timing2023–26。Performance採AVG/ISO/K/BB，避免本地不完整wOBA權重假補。官方摘要不當逐球或split，fetch不當資料截止。歷史缺來源模式顯示原因。

六年離線摘要`data/research/player_similarity_v1/batters/YEAR.json`；GET options/search/comparison只讀JSON與有界LRU，source/code/content失效409，不掃母表或建置。預設100PA，可50–700；各欄固定支持與80%覆蓋，缺任一維不准入。scalar沿共用家族數值核心；distribution用Hellinger保留未知mass。相似分數不是PR／預測且不可跨模式比較。新共用排行wrapper也接投手；打者獨立state、abort/generation／URL／Personal身份；展示隊伍／打擊側／姓名／TopN純本地，Minimum PA才改母體。

67 pytest、72六年實際案例（60可用／12明確來源不足）、打者及原投手Node reactivity/race/本地展示／SFC來源檢查、vue-tsc與UTF-8檢查通過。證據`data/sample/petehub_batter_similarity_d1_d3_v1.json`；direct-service搜尋8.41–56.13ms不是HTTP或畫面承諾。沒有瀏覽器／DOM／截圖或自行宣稱人工通過。五組驗收見主文件第10節末。

已核對並重啟同一8000後端載入D API，launcher14008／worker19040；logs `backend/uvicorn-similarity-d1-d3-20261206.stdout.log`／`.stderr.log`。8000及3000代理health200，未登入打者options401（沿既有auth、未繞過）。前端3000仍45340、未另開server。以下「D未開始」及舊runtime段落為歷史，以上述新交付為準。

2026-12-06: Similarity HB/IVB display rounded to two decimals in manual input (on blur), editor/comparison tooltips and profile/subtype tables; input step .01. Preserve underlying numerical precision and unit roundtrips. C1-C3 still await explicit user acceptance; next planned D1-D3 are batter similarity, not started. Missing C3 conversion models do not block D1.

## 2026-12-06：B1–B4本人通過，C1–C3已實作待驗收

使用者明確「B1-B4感覺還行 通過 開始C1-3」，Similarity B3／B4已done；A1–B4共7/18，C1–C3 active待人工。唯一主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`第9節。未開始Similarity D／其他專案，沒有本批commit／push。

新增`/pitcher-similarity-manual?year=2026`，真實工作台有按鈕。1–8種假想球路、in/cm、mph/kmh、ft/cm、Savant或原始spin_axis方向格式、等權／explicit100%比例、四完整特徵模式，沿同年reference與B2配對。synthetic無假MLBAM ID／支持球數，不加入reference；A支持null、B支持實測。圖／數字雙向、鍵盤、拖曳放開才請求、350ms debounce、等待期即失效、候選／幾何晚到防護、URL分享／JSON、展示篩選不請求。共用DataTable／頭像／pitchColors／PairPlot；原B工作台保留。

C3只AST／檔案盤點，舊專案0保存模型，本專案870模型檔中無對應換算模型；舊工具操作時用2021–25 fit ExtraTrees，沒有已准入產物／適用域／驗證與區間。spin↔movement與ML Active Spin disabled、原因可展開，不訓練或冒用官方Active Spin／Plus。幾何API可算atan2與最短方向差，零向量null；明確點套用才寫假想方向差，不等於整季逐球平均。證據`petehub_similarity_conversion_audit_v1.json`。

57項pytest、24組六年真實母體手動比對、Node純數值／reactivity／race／分享／SFC編譯與原B檢查、vue-tsc通過；`petehub_similarity_c1_c3_v1.json`。direct-service99.34–553.05ms非HTTP／UI秒數。已重啟同一8000後端launcher37156／worker27224，8000／3000代理health200；未登入新options401，未繞過登入。logs `backend/uvicorn-similarity-c1-c3-final-20261206.stdout.log`及`.stderr.log`，前端仍45340。

人工網址`http://127.0.0.1:3000/pitcher-similarity-manual?year=2026`，五組驗收見主文件末。沒有瀏覽器／截圖／DOM或自行宣稱畫面通過；C3交付來源不足保留不可用的邊界，不能說ML模型已恢復可用。以下B待驗收／舊runtime段落為歷史，被本段覆蓋。

## 2026-12-06：使用者授權重啟原後端，runtime待辦已完成

依使用者「那你能自己重啟吧」授權，核對8000程序身份後停止原launcher35556／worker48844，重啟同一backend環境與8000端口，沒有另開UI server。新launcher15136／worker36788，啟動完成；8000 `/api/health`與3000代理均200。未登入Similarity options為401，沿既有身份驗證，未建立登入fixture或繞過。logs：`backend/uvicorn-similarity-20261206.stdout.log`／`.stderr.log`。前端仍PID45340。下方「runtime仍待重啟」為本次以前的記錄，已由本段覆蓋；B3／B4人工驗收仍pending，不開始下一Slice。

## 2026-12-05：Similarity B1–B4已實作，B3／B4待本人驗收

本批只做Player Similarity B1–B4；主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`第8節。B1／B2 source/numeric done，B3／B4已接線、人工pending，進度5/18。下方A1–A3時期的「search仍空殼」為歷史，不覆蓋本段。canonical `/pitcher-similarity`已接工作台、Pitcher Lab有入口。沒有開始手動C／打者D／Personal摘要E或Ballpark，沒有本批commit／push。

GET options／search／comparison／subtypes只讀A2預建摘要，來源或內容hash不合409，不掃逐球／下載／訓練。B2分named與shape、Hungarian＋dummy、完整雙側usage與未追蹤剩餘mass成本，GAP2.75與至少80%保留mass明示。四特徵模式core／spin／pose／spin_pose；完整特徵及joint支持，不缺項折扣。ML Active Spin缺可重現既有模型而disabled，無官方彙總代替。細分類為版本化物理規則；Hard／Depth不是Gyro認證，不判Gyro／Traditional。

共用DataTable／MlbPlayerHeadshot與pitchColors；新工作台／雙套平均位移及方向圖保留ID／source／分數拆解／支持量／未配對球路。展示篩選純前端，不重請求；query／candidate／Explorer request abort+generation、URL ownership與離頁guard，未接全域AnalysisFilters。照片沿已接受來源，未改投打既有頁；無逐球平均圖假影片。可匯出URL條件／rank／detail JSON。

32精準pytest、192組六年實際搜尋（含2021代表投手pose不足明示unavailable）、Node來源狀態／race／query／編譯檢查及vue-tsc通過；證據`petehub_similarity_b1_b4_v1.json`。direct service首次1.67–437.32ms、warm0.77–9.45ms，非HTTP／UI秒數。UI本人驗收網址：`http://127.0.0.1:3000/pitcher-similarity?year=2026&pitcher_id=694973`。驗收最多五組列於主文件末；不得代驗或自行續C。

重要runtime待辦：既有8000無autoreload；本批停止／重啟原後端遭自動核准檢查拒絕（`blocked by policy`），整條指令未執行。原launcher35556／worker48844及前端3000 PID45340仍在。已告知使用者在原後端終端Ctrl+C後於backend執行`.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`。新API尚需該重載才能生效，不能宣稱已測runtime／HTTP新端點。未改前端server、沒有另開服務或登入fixture。

## 2026-12-05：先push檢查點，再完成Similarity A1–A3（3/18）

使用者明確要求「先把目前更新git push，然後開始a1-a3」。已先commit/push `cfff505`至origin/main，後開始本批；A1–A3新檔仍在工作樹，沒有自動再push。主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`第7節，專案`player-similarity-migration` A1/A2/A3 done，其餘planned，下一項B1未開始。下方18項未開始為歷史規劃，不覆蓋本段。

A1只AST解析並凍結15份舊來源，11純數值函式保留在`similarity_legacy_v1.py`，不import舊Streamlit loader，不下載／訓練。8組case在新A2輸入＋68代表候選上重跑舊函式，非原全聯盟／完整舊loader parity；舊缺RPM折扣／未配對形狀無成本作明示缺陷保留。A2 `similarity_data.py`建六年read-only本地摘要，regular/date/identity去重／衝突隔離、轉隊合併、手別／單位／分母／支持量與來源盤點；2026 868投手、706達球員core門檻、3033可用投手×球種。官方Active Spin只盤點未join，ML Active Spin留B3。

A3 `similarity_core.py`固定特徵／家族／參考尺度與版本，缺項拒算，保留真0、環形角度、L/R標準化、joint tracking及完整query mass。六年×五scope共30 reference實際profile數值檢查；21精準pytest通過。資料為事後修訂快照、門檻及score未校準，無預測／因果／排名品質認證。證據`data/sample/petehub_similarity_a1_v1.json`、`petehub_similarity_contract_v2.json`、`petehub_similarity_a1_a3_v1.json`；四支freeze/audit/check/export scripts可重跑。完整快取在`data/research/player_similarity_v1/`。

本批無UI／API搜尋接線、無瀏覽器、無服務重載、無其他Slice。GET `/api/similarity/search`仍空殼，POST manual-shape尚無handler，不能叫使用者開stub驗收。Research Workbench及Ballpark狀態不改，3D互動仍留目前規劃完成後另排。

## 2026-12-05：球員相似度搬遷規劃，18個Slice未開始

使用者要求先規劃舊站相似度功能搬運；新獨立專案`player-similarity-migration`，唯一主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`，A1–A3契約／資料、B1–B4投手、C1–C3手動球路、D1–D3打者、E1–E2個人頁／Comparison、F1–F3覆核／快取／人工交接，共18個planned。下一個可執行為此專案A1，本輪只規劃，沒有搬程式、下載、訓練、啟動服務或驗收。保留`/pitcher-similarity`舊入口；打者候選`/batters/lab/similarity`於A1凍結。POST manual-shape目前仍未實作，不因歷史API文件而說已可用。

相似度與Research Workbench／Ballpark的同字母編號分開，既有Research E3–E6內容細修及未結驗收保留。使用者明確將網站內3D互動園區留到目前規劃完成後，不恢復暫停角色／動作或換引擎。相似度不能因候選缺欄悄悄少算距離；先固定特徵資格、尺度、手別／單位與未配對球路規則，再做UI。Active Spin／位移反推是模型估計，API不可自動訓練；原Streamlit loader空資料會更新，不直接import執行。

投手Regression選球跳轉：使用者後續「看起來沒啥問題」接受該修正；下方仍寫待重驗為歷史，不擴張到整批E2/F/G或Ballpark驗收。

## 2026-12-05：投手Regression點球員跳錯頁修正，待本人重驗

使用者指出投手Regression／散點圖開球員不準確。查明FiltersPanel沿用共享team／role後會把不在目前清單的指定ID換成首位投手；兩角色Regression也缺少route.path離頁保護，可能在Personal導航時改寫目的query。本次Personal傳入requestedPitcherId，FiltersPanel依實際SP/RP選單成員找人、以目標球員隊伍對齊；缺人／失敗保留指定ID並提示，加入request version與卸載失效，舊回應不得覆蓋新選擇。未將Regression的50%研究角色門檻當成Personal既有30%角色定義。兩個Regression的query讀寫只在自身path執行，replace亦指定自身path。既有手動隊伍選取保留。

`node scripts/check-player-navigation.mjs`於frontend執行通過：指定ID／舊隊伍、SP/RP解析、手動隊伍切換、缺球員、晚到回應、兩區離頁query保護；只以Vue記憶體reactivity及SFC來源編譯檢查，未使用瀏覽器。檢查網址`/lab/pitcher-metrics?year=2026`，重驗選球後開報告、跨隊／後援、返回再選另一人。E2仍待使用者驗收，不宣稱互動通過；這次只有前端修正，未重載後端或開其他Slice。

## 2026-12-05：核心E1–G3已實作，新增E3–E6規劃，畫面待本人驗收

最終證據索引：`data/sample/petehub_research_eg_core_v1.json`。36項精準pytest、兩角色各七種實際fit、兩角色v2真實worker、Vue型別與Node來源檢查通過，人工尚待本人。最終正常後端launcher35556／worker48844，無autoreload；logs `backend/uvicorn-research-eg-20261205-022521.stdout.log`及`.stderr.log`。8000直連與3000代理health均200；無cookie研究API401符合既有私有站限制，未建登入fixture。Python改動需重載這個既有後端，3000未重啟。101是目錄項目，含樣本量／同概念來源變體／未准入候選，不是101個獨立進階量測。

使用者明確授權一次完成核心E1–E2／F1–F3／G1–G3，並想後續像打者般雕琢投手內容。主文件最新第34–35節，tracker增加E3–E6（planned）而保留原F/G編號。E1、G1、G2來源工作done；E2、F1–F3、G3已實作但active待人工，既有A1–D4通過不重開，H1未開始。不把「實作到G3」寫成使用者已驗收G3。

投手新增`GET /api/pitchers/lab/regression`及101概念／所有raw欄目錄，2021–26 coverage另存`data/research/research_workbench_eg_v1/pitcher_inventory_YEAR.json`；2026為868投手、95概念至少一人可用。舊Explorer API與35欄保留，新adapter IP改outs/3、來源／紀錄支持量分清；`/lab/pitcher-metrics`接同一RegressionWorkbench。打者／投手整季頁新增可展開多X模型面板：OLS HC3、Ridge、Elastic Net、四結點cubic spline+Ridge、合法count/trials的Binomial／Poisson／固定alpha1 NB；非完整GAM、不支援把任意xwOBA當機率或把條件adapter當整季。source-only模型測試與兩角色實際資料fit已做，來源與輸入可匯出。

ML入口`/batters/lab/ml`、`/lab/pitcher-ml`，共用工作台／owner隔離SQLite佇列／隱藏受監督worker。固定次季local wOBA任務：2021→22 train、2022→23 validation、2023→24 exploratory test，2025/26不供此ML；historical snapshots有事後修訂／已曝光限制。v1平均值baseline的smoke保留為attempt0，v2補前季本人wOBA persistence baseline、所有候選同cohort，選取先於test診斷落盤。10候選含mean/persistence、Ridge三alpha、Elastic Net三alpha、RF、HGB；train-only scaler，無新盲測或模型發布宣稱。因完整wOBA缺值而縮小樣本有明確排除，不能外推全聯盟。

每job存code/protocol副本及hash、split／實際features／target、selection、預測與manifest；global1running＋2queued、每人2live、55秒硬deadline、8features、每split2000列、20可見歷史、200保留目錄。Windows進度檔原子replace曾有WinError5，失敗job保留，新增unique tmp及有界重試；新的真實worker已驗證。取消、重啟／逾時、version／identity／GLM、owner不可互讀有精準測試。未建登入fixture或開瀏覽器／新frontend；畫面、照片、操作與瀏覽器速度仍交使用者。

下一步是本批最多五組人工檢查，見主文件34.4；之後依使用者要求才開始E3（Overview/Standard）、E4（被打品質/擊球圖）、E5（Zone/Discipline）、E6（榜單與跨頁一致性）。不要自行進H1、改正式Plus/Decision或推進Ballpark遊戲的其他Slice。

## 2026-12-05：A1–D4全數驗收通過，E以後尚未開始

使用者對前次截至D4的未結案盤點明確回報「全數通過」，並要求說明E之後規劃。`research-workbench-expansion`的C3、D2、D3改done，A1–D4共15/24 Slice完成；最新Overview 1:1:1／WPA與Standard／近三年、Zone Treemap四分類與35欄最多六項自訂、RHP/LHP、A/B、寬度與三角篩選收合均在本次人工通過範圍。既有共用影片／方向／Regression通過保留，不重開驗收。

接受的是目前交付及已揭露限制：20個主場通過來源三錨點門檻、10個官方未精準校準示意，特殊／歷史缺輪廓仍generic；歷史未全補、缺點／分類保留，沒有逐球Timing／精確守備量測來源。不得把本次回報寫成30場精準對位、歷史資料完整或新增瀏覽器效能數字。未使用瀏覽器／自動化或另開server。

下一階段依既有主文件：E1投手欄位／被打擊表現盤點→E2共用Pitcher Regression；F1多元OLS→F2正則化→F3相容GLM／非線性；G1 ML任務協定→G2受控訓練→G3獨立實驗入口；H1整合交接。E1–H1全部仍planned，此次僅記錄驗收與說明，不視為開工授權。主文件最新第33節。

## 2026-12-02：A4 xBA／xSLG大量空值修正（最新）

使用者指出Contact榜Yordan等人不應缺xBA/xSLG。已確認上一輪A4的complete-local gate把少量逐球expected缺值升級成整季缺值；官方季摘要其實可得，舊2026 Batter CSV停季初不能用。新增`batter_expected_stats_service.py`讀已驗證的官方整季摘要，以year＋player_id配對；同接Leaderboard／Personal，覆蓋xBA/xSLG/xwOBA並保留expected_stats_source metadata（官方PA／BBE、本地PA差異、URL／hash／fetch時間；source-through未知）。不接日期／對手／球種split，不補造原始事件。

已執行既有daily_update的2026 `batter_expected_stats`單一步驟，completed；manifest `data/Batter/expected_stats/2026.json`、原CSV按hash存檔。新stage可獨立retry，freshness與快取失效已接，不另建排程、不GET下載。465個100PA打者xBA/xSLG從各265缺值、xwOBA從8缺值變成三者0缺值。Davis官方.199/.342/.290，Yordan .318/.636/.442，Soto .295/.574/.411，Ohtani .286/.552/.397。Yordan官方691 PA、本地692 PA保留差異。46個針對來源／pipeline／freshness／快取的測試與vue-tsc通過；證據 `data/sample/petehub_batter_expected_stats_repair_v1.json`，主文件14.1為目前規則。下方A4仍缺xBA/xSLG的文字是修正前歷史。A2人工驗收仍pending，B1與C1完整收集未開始。

Runtime補充：原8000 reloader印出Reloading後數分鐘未換worker，仍回健康檢查；依已確認的本專案PID樹重啟後端，現在8000為無autoreload的正常Uvicorn、3000原Nuxt不動。最新後端logs為`backend/uvicorn-expected-stats.stdout.log`與`.stderr.log`。以後改Python程式需明確重啟此後端；只更新expected snapshot會依mtime自動使資料／Overview快取失效，不需重啟。未開瀏覽器、未動其他8797專案。

## 2026-12-02：本機前後端停機診斷與恢復

使用者回報網站前後端掛掉。確認3000／8000無監聽、無本專案Nuxt／Uvicorn程序；系統另有8797其他專案Uvicorn，未動。原uvicorn-start與nuxt-dev logs皆10月舊檔，舊C:\components錯誤不能當本次原因。backend app import通過，依使用者診斷／恢復要求以隱藏程序啟動正常服務：Uvicorn 8000（reload只監看backend/app）、Nuxt dev 3000，輸出backend/uvicorn-recovery.*.log與frontend/nuxt-recovery.*.log，保留舊logs。health直連、proxy health、首頁均HTTP200；無登入cookie的資料API 401符合限制，未造帳號或登入fixture。不能確認程序原先被關閉的原因，無本次crash堆疊。未開瀏覽器，A2人工驗收仍pending，B1未開始；下方服務未啟動描述是恢復前歷史狀態。

## 2026-12-02：Research Workbench A2–A4實作完成／A2待使用者驗收

使用者授權完成A2–A4，人工驗收由本人看。A2排行榜改共用density設定、260/220px名字欄、92px數字欄、44px頭像、60px列高，保留PR母體／排序／連結；DataTable僅新增opt-in density。A2 tracker為active，未宣稱畫面通過。主文件第12節有最多五項人工清單；3000／8000目前無監聽，未為驗證另開server或瀏覽器，可由使用者啟動既有start-petehub.cmd。

A3產出`data/research/batter_metric_inventory_v1/catalog.json`、2021–2026 coverage、`parity_2026.json`與`data/sample/petehub_batter_metric_inventory_v1.json`。116個canonical概念＝89已有binding、7待收集、20可算未實作；包含metadata／樣本量／空間cell，不等於116進階軸。Stuff仍20軸、Timing45選項。2021–22棒速量測0，2023部分年度；全季local-axis coverage不冒充Stuff score/bin支持量，summary fetch時間不冒充source-through。

A4新增`batter_metric_contract.py`，統一打者Whiff／Contact、完整短打辨識、全季competitive cutoff、EV／BBE／tracking與缺值規則；修nullable分類造成Timing Barrel分母漏BBE、對手tracking cutoff cache指紋；Period／打者zone／discipline接同契約，投手panel預設不變。API schema補回avg_bat_speed、local RE24、sweet_spot_rate、chase_rate。76個範圍pytest、vue-tsc、UTF-8通過；實際Davis／Ohtani／左右開弓Cal Raleigh共同條件對帳通過。Davis74.2／90.3／25.6%／HH40.9%／Barrel8.6%可對截圖；xBA／xSLG因缺必要BBE估計回null，local xwOBA約.291與tracked-LA sweet29.4%仍保留與官方.290／27.8%的來源差異，不硬調公式。官方BRV、Squared-Up等補來源仍留C1。

目前3 done＋1 active／24（A1/A3/A4 done，A2 active等人工回報），B1之後未開始。主文件第13–14節記錄來源、數值與限制；不改其他16專案狀態，不commit/push。下方A1/1-of-24為歷史紀錄。

## 2026-12-02：Research Workbench A1契約與後段規劃

使用者要求稍調E區之後規劃並開始A1。主文件`docs/RESEARCH_WORKBENCH_ROADMAP.md`，tracker project=`research-workbench-expansion`。現為24個Slice：A1契約完成、其餘planned；下一項A2表格密度尚未開始。A–E既有順序保留，F1–F3多元OLS／正則化／適用GLM與非線性，G1–G3 ML任務協定／受控執行／實驗入口，原收尾移H1。先完成任務與來源邊界，再分階段開模型；不自動重訓或取代Plus。

已核對：Stuff Attack、Timing與Pitcher Metric Explorer共用`linearRegression.ts`，UI與載入尚未通用。A1新增`backend/app/api/schemas/research_workbench.py`、`frontend/types/researchWorkbench.ts`及`data/sample/petehub_research_workbench_contract_v1.json`，凍結`research_workbench_v1`與未來props/events／API設計。四例都是合成契約資料，不是官方或真實球員結果；17個精準pytest、獨立嚴格TS編譯、UTF-8／JSON／diff檢查通過，其他16專案物件hash不變。每種角色只兩列，因此不執行fit。來源／grain／條件錯配必須null+reason；轉隊唯一身份、0與null、百分比、IP=outs/3已納入。全部候選欄位與年份coverage留A3/E1盤點，B1/B2才接元件／API。`/api/batters/lab/regression`尚未發布；投手保留原`/api/pitchers/metric-explorer`response，E2再用adapter接共用型別。本輪未改既有計算或頁面、下載資料、訓練、啟動排程或執行瀏覽器驗收；其他研究封存／發布規則不變。

## 2026-11-25：21.1–21.6及父項完成（最新，113/134）

使用者授權「把21跑完」。已完成來源／代數重複／失敗漏斗與時點稽核、凍結有限協定、共同案例表示比較、固定表示政策／風險、學習診斷及分層採用裁決。下方「僅規劃／106/134／未開始21」為歷史狀態。0–20.7和22+ slice物件不改，其他專案不改；22+尚未開始，2025封存，沒有commit／push。

新研究`data/research/pitcher_feature_study_v1/`；sample `data/sample/petehub_pitcher_feature_study_v1.json`，頁面快照`featureStudy`。原442檔hash不變，2021–24共546,880列身份／標籤／原始量測時點稽核通過；本輪准入域未發現需要回修上游的阻斷錯誤。正式與研究Plus不同、in-sample歷史重測、代數重複及同源燈相關均保留限制；不能把相關直接判作洩漏或原失敗原因。

發布覆核補充：21.1 `funnel.json`兩角色來源皆為原S2 replay，RP歷史漏斗不是本輪採用S0的REG_P0；不可把其captured直接接成本輪S0提前捕捉。凍結檔不改寫，來源範圍在此補明。21.4／21.5實際政策比較為SP S2／RP S0，2024原政策與舊基準全stream逐列一致已測，不受此歷史拆帳範圍影響。

共同基準13數值＋5類別；A摘要21數值、B固定十項原始量測的當下／開場／個人過去基準43、C混合51。原ARCH為SP87／RP75數值＋9類別。同原20.5窗口、案例、目標、時間切分、HGB容量與校準。A排除觀測／預期／偏離代數重複；B不輸入學得分數數值，但標籤／血緣仍依研究量測。2022／23先選擇並凍結，再跑2024新診斷；2024歷史已暴露，不能稱獨立holdout。

**兩角色都保留ARCH（原SP S2／RP S0）及原19 R0，沒有新預警採用。** A對ARCH的RMSE相對差：SP2022 −0.205%、2023 +0.280%；RP −0.938%、+0.468%，點估接近但未全過預定非劣／區間／校準。98.75%固定模型比賽×投手Poisson1000次相對MSE上界須≤1.0025%，RMSE點估≤+0.5%，校準斜率0.8–1.2。B這組量測較差、C無穩定增益，不推論物理特徵無用。2024 ARCH/A RMSE：SP2.4161/2.4219；RP4.8638/4.8511，不用來救援開發失敗。

固定表示後P0原連續兩次／單次提醒；P1只增加「有效解除後再提醒」；P2只改三次取二。另固定同表示跑單一L2 logistic C=0.1，train-only預處理、過去cal機率校準。每政策過去cal以原P0提醒率為預算，有限分位選閾值，不用評估標籤。全部新政策／分類未過兩開發折提前捕捉及提醒／誤報／未知負擔門檻。2024診斷SP原P0/P1/P2/分類提前捕捉均3/160；RP7/144、7/144、7/144、1/144。分類部分Brier較好，不代表提前提醒有效或能贏實際WPA。

18表示回歸＋6風險分類＋8學習診斷擬合，機率校準另12。學習曲線在選擇後、固定容量與較晚cal作描述，不參與選模；部分SP隨樣本增加改善，不能把失敗全部歸因過擬合或特徵太多。目標仍為實際續投可觀測的研究球質代理量，不是生理體力、失分或換投反事實。Quality／Physical僅觀測、Command灰燈，警示與推薦關閉，正式Plus不改。

協定及其fit前學習診斷增補、表示選擇guard、analysis開發guard、逐PA ledger、模型、adoption、handoff22、audit、manifest均保留。研究已封存，builder/evaluator遇manifest會拒絕覆寫；後續修正須另版或明留失敗嘗試，不直接改凍結核心程式。下一可授權**22.1完整模型血緣／推論與標籤依賴拆分**；此輪不開始22。22.5推論套件、23.2同入口validation、23.3合資格一次test或明示未執行，收益25另線。

來源驗證：15項研究測試通過（含模型重現、2024原政策ledger一致、時間／身份／未知／解除規則、guard/hash及診斷不參與選模），vue-tsc source-only型別檢查通過，tracker／頁面快照與封存hash另核對。頁面`/lab/decision-support#feature-study`新增年份／角色切換、表示／政策／風險與開發學習診斷表；畫面由使用者驗收，未用瀏覽器或server代驗收。

## 2026-11-25：從未執行21.1修訂特徵血緣與精簡表示（最新，僅規劃）

使用者詢問Stuff／Location與物理量重複後，要求檢查從哪個Slice重規劃或退版。本輪決定**只修訂尚未執行21與必要22／23交接**，不全面改編號、不增加項數；維持106/134、所有status原樣，0–20.7與正式Plus／研究模型／舊規劃artifact全留版。沒有執行21.1、fit、改特徵值／提醒閾值、回測或開封2025，未commit／push。以下2026-11-23版21.3規則／21.4同特徵風險的順序由此覆蓋。

| Slice | 本輪修訂後 |
| --- | --- |
| 21.1 | 原始量測→Plus→個人基準／預期→偏離／燈號的血緣；檢查代數重複、非線性摘要與原始量、同源燈號及原失敗漏斗，僅診斷 |
| 21.2 | 上游訓練截止／尺度／reference／時間前推與年度暴露稽核，凍結共同基準及A摘要／B原始／C混合三組表示與有限後續方案 |
| 21.3 | 固定任務、同案例、同模型容量／時間折／校準，只比較三組表示與原完整模型參照，依預定非劣／增益／覆蓋與依賴成本裁決 |
| 21.4 | 先封存表示，再分別比較固定回歸分數最多三種規則，以及固定表示／原政策只新增一種正則化風險分類；不跑全組合 |
| 21.5 | 表示、規則、目標的共同案例裁決與同源燈號去重解讀；群聚區間、校準、負擔／未知保留 |
| 21.6 | 分層保留／精簡／觀測／停止，另版交22；沒有增益可留原SP S2／RP S0及原19 R0 |

適度退回的是研究順序。若21.2證實上游時點洩漏、量測定義／尺度錯誤，才停止受影響21.3，另立有界修復，定位最早受影響的Slice7量測或20.2／20.3個人基準／prefix，重建另版並重驗下游。這次不授權重訓正式Plus或直接重做7／20；原研究done保留，但若證據受影響應另標限制，不能默默當通過。

須釐清：正式Stuff訓練含落點／情境，計分採共同情境；正式Location不含球速／轉速／位移。研究Stuff為Location殘差的物理預測，與正式算法不同。摘要與原始特徵可能資訊重複，不自動等於洩漏；同列in-sample歷史重測不能當獨立驗證，也不能不看用途就判定下游洩漏。當前Q／觀測／預期常有代數關係，必須核對共同窗口／有效球與歷史參考支持。相關、VIF與樹分裂次數不直接決定刪欄；多個同源燈不當獨立共識。

22.1補完整特徵血緣與推論／僅標籤評分依賴的分離，22.3補衍生分數時間／逐球一致性；23.1凍結特徵選擇與上游版本，23.2分清代理分數預測與實際結果證據。22.5研究推論套件、23.2validation、23.3合資格一次test或明示未執行的里程碑不變；24展示、25收益、26歷史、27前瞻、28其他仍原規劃。

權威`PROJECT_TRACKER.json.workflow_replan.version=pitcher_feature_review_plan_v1`，previous_version=`pitcher_next_route_plan_v1`，date=2026-11-25，planning_only=true、execution_started=false、next=21.1。新規劃器`backend/scripts/plan_pitcher_feature_review.py`，產物`data/research/pitcher_feature_review_plan_v1/`保存before／after／plan／frozen_inputs／audit。原134版規劃器及凍結資料保留，新版未開跑重跑只讀，已開新項拒絕覆寫；舊finish不可回寫進度。

所有完成與未修訂slice、其他專案、全部status、依賴順序與凍結hash經source契約檢查；JSON／UTF-8與生成快照另外核對。研究頁`/lab/decision-support#next-roadmap`同步這次修訂，只有規劃文字／資料更新，沒有browser／DOM／截圖／server／build或替使用者驗收。

## 2026-11-23：後續重排21–28，先拆問題／封裝／驗證（最新，僅規劃）

使用者要求重新安排或適度退版。本輪只改規劃與相應展示，沒有執行21、fit、回測、改提醒門檻或讀2025。完成至20.7的106項slice物件全部原樣保留，警示／推薦繼續關閉；原19 R0、SP S2／RP S0有限球質研究候選及20.7通道用途維持，不退回過去低SMD版本，也不將已完成研究改成未完成。這次是把下一步從產品整合退回問題拆解，保留可用成果。

**106/134**：完成數不變，新增拆分17項，使總數117→134。21–27與子項全planned，28deferred；下方106/117／21為UI／22為收益等均為歷史快照。權威`PROJECT_TRACKER.json.workflow_replan`，version=`pitcher_next_route_plan_v1`，下一可執行21.1，未開跑。

| 新主項 | 子項與目的 |
| --- | --- |
| 21 問題拆解與有限預警修訂 | 21.1分數／持續／一次提醒／冷卻與量測未知漏斗；21.2年度使用稽核＋有限協定；21.3固定模型規則消融；21.4同特徵低球質機率模型；21.5共同案例與成本裁決；21.6封存／停止與交接 |
| 22 統一推論封裝 | 22.1完整上游到最後模型鏈；22.2單一截點入口；22.3歷史批次／逐球一致性；22.4新投手、角色、未知與年度更新；22.5可重現研究套件 |
| 23 預測validation／test | 23.1用途／時間／指標凍結；23.2同推論流程validation；23.3合資格一次test或明示未執行；23.4發布範圍與監測契約 |
| 24 研究畫面 | 原21／21.1／21.2移24／24.1／24.2，接22套件與23.2，不把展示當驗證 |
| 25 換投收益另線 | 原22與三子項移25／25.1–3，go才一次限定實驗，no-go可直接停止；不阻塞22／23球質模型 |
| 26 歷史影子 | 原24，2026回溯不稱獨立test |
| 27 真正前瞻與晉升 | 原25，凍結後經稽核確認未用的2027+新資料append-only，分預測／警示／收益資格 |
| 28 其他決策 | 原26，deferred |

21.3規則最多P0原版＋兩個各改一項的對照，不搜尋全組合；21.4只新增一種預先凍結正則化機率分類、同特徵／角色／SP20-RP5窗口，原球質回歸與排序基準保留，不同時堆特徵／架構。21.2先凍結負擔／可觀測誤提醒／未知／校準／群聚區間及主要比較；2024只當已暴露診斷，不按它挑窗口。21.6無增益可停，仍讓現有研究候選進22。

里程碑：**22.5即有能套用新資料的研究推論套件；23.2同入口validation；23.3只在年度使用與訓練截止合格時一次test**，不合格明示未執行，不假裝通過。2025目前仍封存，此輪不授權開封；跨專案稽核在21.2先做，不需等UI或收益研究。被換下後的續投結果仍未知；加權／ML不能自動補成真值，推論入口不要求未來結果、退場總球數或整場結束欄位。

規劃器`backend/scripts/plan_pitcher_next_route.py`，產物`data/research/pitcher_next_route_plan_v1/`有before／after／plan／frozen_research_inputs／audit。429個舊研究及來源檔驗hash保留；所有完成slice、其他專案與依賴順序經契約檢查。只在未開新項時可唯讀重跑，已開新項會拒絕覆寫；舊規劃器／finish含舊總數，不可重跑覆蓋134版。前端`/lab/decision-support#next-roadmap`新增最新路線；人工驗收pending_user，沒有browser／DOM／截圖／server／build，未commit／push。

## 2026-11-23：20.6–20.7完成；保留球質研究預測，提前警示未過（最新）

本輪完成使用者授權20.6／20.7及20父項，106/117；21+仍planned，未自動開始。原20.1–5全部121個manifest檔及其來源共334個凍結檔案不變，原19 R0／正式Stamina／2025封存旗標留版；沒有新fit、網路抓取或開封2025。中途使用者問問題，已說明「球質預測改善≠提前警示」，接續完成已授權範圍。未commit／push；以下103/117與20.6待做是歷史快照。

另版`pitcher_stamina_bridge_review_v1`，`review_pitcher_stamina_bridge.py`／`pitcher_stamina_review.py`：每年用原20.5晚校準全部合格PA、包含未知未來者，凍結各模型最低10%預測閾值。O現況、Q／P／C狀態只對已知觀測取分位，不能聲稱相同全部PA提醒預算。兩次相鄰同半局高訊號才啟動，兩次有效非高訊號解除；未知／超出domain／跨局與身份斷點重置，不當恢復；每登板最多一次，隊伍冷卻>2PA。先完整角色stream回放，再計SP全體／RP short_profile全phase主要母體與早局／短prefix等診斷，不刪早局。

事件是與20.5相同未來SP20／RP5窗球質水準≤−5，非後窗減前窗、非實際換投正解。主要AP／捕捉用原不重疊監測；提前子集要求當下觀測水準已知且>−5，捕捉再要求啟動時亦未低球質，在同一monitor anchor評估active及同一未來端點。發出提醒的PPV另重建該anchor完整未來窗，沒有結果仍未知。啟動到第一顆未來球的時間只是窗口提前量；到窗口完成另列量測延遲，兩者單獨都不能證明疲勞起點或提前價值。

| 年度／角色 | 當下尚未低球質、後續事件 | S0→S2提前捕捉 | S0→S2提醒數 | 可觀測PPV |
| --- | --- | --- | --- | --- |
| 2022 SP | 137 | 6→7 | 531→487 | 21.9%→23.9% |
| 2023 SP | 176 | 8→9 | 908→826 | 22.0%→24.6% |
| 2024 SP診斷 | 160 | 6→3 | 601→487 | 22.3%→26.5% |
| 2022 短RP | 126 | 4→8 | 208→261 | 43.8%→36.4% |
| 2023 短RP | 124 | 4→10 | 313→396 | 29.5%→25.8% |
| 2024 短RP診斷 | 144 | 7→8 | 336→357 | 21.1%→20.8% |

先發2022／23提前子集AP相對提高24.8%／35.4%，但98.75%群聚區間均跨0（約−23.0%至75.0%、−3.8%至93.6%）；提前捕捉率僅增加.73／.57百分點，未達≥2pp及區間下界>0。後援AP／捕捉亦不穩定，且提醒PPV下降；2023提醒負擔門檻也未過。兩角色early_warning_supported=false、產品警示均關閉。這只能否定本輪固定模型／窗口／預算與持續規則的提前證據，不能宣稱所有可能警示設計永遠無效。

20.7裁決：SP保留預定S2作有限未來球質研究候選，RP保留S0（不取2024較好結果救開發失敗）。SP trait／預期曲線是組合證據，沒有單獨識別trait貢獻。Quality對S1獨立增益未過，兩角色Q／Physical僅觀測監測；Command重複性與增益弱，預設實驗灰燈。任何通道不足仍灰燈，三者不平均成體力條。原19失分模型繼續R0，生理／因果／獨立保留測試／推薦資格不晉升。

`data/sample/petehub_pitcher_stamina_bridge_review_v1.json`／研究目錄內有protocol、code_at_freeze、thresholds、all-PA labels、60份完整角色replay、results、warning_development_guard、adoption、handoff_contract、audit與manifest。所有新警示2022–23結果先於新2024警示診斷凍結，但20.5的2024結果已知，整輪是回溯探索，不能稱新保留測試。四主要AP／捕捉指標用98.75%固定模型比賽×投手Poisson500次，未含重擬合／因果不確定性。

14項新kernel／實際結果測試通過，含未來不變、持續／解除／未知／冷卻、全部校準分母、PPV／同端點捕捉獨立重算、版本hash與採用限制。完成發布器`export_pitcher_stamina_review.py`只改20／20.6／20.7三個slice，原其他slice與專案保持不變。舊`export_pitcher_stamina_bridge.py finish`只能發布20.1–5舊快照，禁止重跑覆蓋新進度。

研究頁`/lab/decision-support#stamina-review`加AP區間、提醒／未知／捕捉／解除及各通道用途；原球質表留版。無browser／DOM／截圖／server／build，人工驗收pending_user。下一可授權21.1只做有版本的研究狀態／單場時間軸展示，依handoff_contract共用decision/game/team/appearance/pitcher/anchor與嚴格source時間，實驗警示／推薦關閉。22收益另查可用性／行動與人選overlap／因果支持，23先年度使用稽核再談保留測試，不自動開21+。

## 2026-11-23：20.1–20.5完成，先發球質預測出現增益（最新）

本輪授權止於20.5，103/117完成；20父項in_progress，20.6／20.7及21+仍planned。20.1來源與模型時間稽核、20.2過去個人trait／預期曲線、20.3逐PA三通道、20.4量測可靠度與任務凍結、20.5六版有限比較均交付。原19採用R0、所有凍結舊結果及正式Stamina／Plus服務不改，2025封存結果沒有讀取，未commit／push。下方「只規劃／98」是歷史快照。

新研究`pitcher_stamina_bridge_v1`：只讀2021–24當時原始資料與凍結研究Plus模型，不回填2025訓練的正式成品。2021 H2起、各年開季前最多兩季已結束歷史重測同版量測，再fit EB開局同球種基準、Ridge spline及收縮個人斜率。沒有2021以前來源，2021–22斜率暫定，兩過去季支持另標。沿用Stamina部分方法而非數值重現；固定精確球種mix、RP前5／每5球窗是研究改編，正式Game Quality／Physical原SP範圍不能據此宣稱已發布RP。

主要目標為未來SP20／短RP5顆實投的調整後球質水準（扣開季前同人同球種平均，歷史至少20有效球），不扣當下窗口。SP至少35球、RP至少10球後依過去球數取非重疊監測，限制SP目前≤80／RP≤55球與開場8h內。未來窗口至少80%量測、嚴格晚於anchor、8h與game close前完成；被換下／短登板／未知量測不補負例。模型訓練用全部該角色，RP主要評估固定short_profile全phase，extended／完整RP另列描述。這不是原19失分任務，也不是xWPA／xRE24或決策效益。

20.4開發相鄰球質窗口相關SP .711（16,681對）、短RP .545（18,681對）；同投手年內置中 .546／.350，通過預定≥.20與支持門檻。登板內置中診斷為負，且有限少窗置中有結構性影響，不能從整體相關宣稱每場疲勞軌跡可靠。三通道完整非重疊窗2024 Quality相關SP .531／全RP .519，Physical .641／.704，Command .065／.050，控球代理仍很吵。近似SE未包含曲線／trait／開局估計不確定性，可靠度是研究權重，不是生理或正確率校準。

20.5固定六版：S0完整原負荷＋觀測，S1加trait／預期曲線，S2再加Quality偏離，S2P／S2C各加Physical／Command，S2PC僅診斷。36個相同容量HGB回歸，嚴格過去整場fit／晚校準、無搜尋；主要角色×三比較採99.1667%比賽×投手Poisson固定模型500次區間，尾端蒙地卡羅精度有限，非重擬合或因果區間。開發結果與hash先於2024；2024僅已暴露診斷。

| 年度／角色 | 未來可觀測／合格監測 | S0 RMSE | S2 RMSE | 相對RMSE差 |
| --- | --- | --- | --- | --- |
| 2022 SP | 6,530／11,197 | 2.8210 | 2.7309 | −3.193% |
| 2023 SP | 6,746／11,114 | 2.6183 | 2.5303 | −3.361% |
| 2024 SP（診斷） | 6,748／11,224 | 2.4937 | 2.4161 | −3.109% |
| 2022 短RP | 3,913／11,304 | 5.3293 | 5.2803 | −0.919% |
| 2023 短RP | 4,196／10,900 | 4.8031 | 4.7732 | −0.624% |
| 2024 短RP（診斷） | 3,893／10,774 | 4.8639 | 4.7982 | −1.350% |

SP S2對S0通過兩開發折「RMSE改善≥1%、區間上界<0、校準斜率.8–1.2與支持」；RP未過，2024較好不能回頭救開發失敗。SP增益大多已由S1取得，不能歸功當下Quality下滑偵測；Physical／Command額外增益兩角色均未過。**20.7採用裁決未執行，不能因SP有預測增益就說換投有效或贏歷史WPA。** 2024合格截點SP未來可觀測60.1%、短RP36.1%；主要通道已知SP Q8243/P4621/C8240、短RP Q2973/P1415/C2972，短後援量測與存活選擇仍是限制。

產物：`data/sample/petehub_pitcher_stamina_bridge_v1.json`、`data/research/pitcher_stamina_bridge_v1/`內protocol／measurement／reference／prefix／features／split／models／results／guard／audit／manifest。builder `backend/scripts/build_pitcher_stamina_bridge.py`、kernel `backend/app/services/pitcher_stamina_bridge.py`、完成發布器 `backend/scripts/export_pitcher_stamina_bridge.py`。兩次訓練前修正（Physical固定mix標準化、SQL q_sum/q_n與歷史統計同名、無效物理來源遮罩與同時點排序）留attempt0／attempt1，皆未用於預測擬合；獨立重算攔截後才開正式六版。14項測試與213個舊／來源artifact hash、全部原546,880個ID／原失分標籤、嚴格時點與獨立未來窗重算通過。Joblib／NumPy有shape棄用警告，非擬合收斂失敗。

研究頁新增`/lab/decision-support#stamina-bridge`年度／角色比較、分母及區間，原19留版；僅source檢查，畫面pending_user，沒有browser／DOM／截圖／server／build。下一可授權20.6：在凍結比較基礎檢查持續狀態、真正提前量及相同預算提醒負擔；之後20.7分通道採用。21產品與22收益未開，不自動延伸。

## 2026-11-23：後續路線重排，新20 Stamina+橋接（最新，僅規劃）

使用者要求調整後續slices，已新增20主項＋20.1–20.7七子項，全部planned，原20–25及子項整體順延21–26並更新依賴／映射。進度98/117（原98/109；完成數不變）。原P0至19.9每個slice物件、原19 R0採用與失敗證據、Stamina與Performance State其他專案完全保留；沒有補資料、重建、fit、回測或讀Decision Support2025封存結果，沒有browser／DOM／截圖／server／build，未commit/push。既有UI仍pending_user。

新20：20.1舊Stamina成果／來源時點及歷年覆蓋盤點→20.2時間安全個人保留特性與預期曲線→20.3逐PA Quality／Physical／Command分別對接→20.4量測可靠度／角色窗口／任務凍結→20.5有限同案例增益比較→20.6持續狀態／提前價值及提醒負擔→20.7分通道採用裁決與交接。下一執行項20.1，本輪未開跑。

舊成果核對依既有2026 metadata／程式：Stamina trait保留斜率驗證SP排序rho.586、RMSE改善15.82%，RP rho.491／12.29%，並不代表開場餘裕、未來下一PA或換投有效；SP校準斜率.70未作當時發布硬門檻。Observed Game Quality分窗rho.423，Physical .553，Command僅.085。Stamina自己的多訊號增量：RMSE baseline3.6387、velocity3.6347、Physical+Command challenger3.6395，合成未發布。這些是其他專案既有成功範圍與限制，不用它們改寫19結果。原13–19用過重建Quality／Physical／Command與相關原始／平滑訊號，但目前19完整模型並未把正式Stamina trait／期待曲線及三成品分數整套作獨立特徵對照。

20.1須區分原始量測、重建近似及正式方法是否已用。底層Plus／Stamina模型訓練截止、個人參考、尺度、缺年份與前置季履歷一併稽核；不能把2026／本季完整排行、整場最後分數或未來20球回填早期截點。20.2只用過去合格季／閉合登板，缺個人履歷明示群體回退／未知。20.3保留精確球種、固定mix、可靠度／區間／source age與各通道灰燈，三項不平均成綜合體力；Location價值代理不是實測意圖控球。20.4先可靠度與角色窗口再模型，分開水準、持續偏離與變化速率，不能按2024最好看的窗口挑目標；無可靠標籤可以停止增益路線。20.5只有限預定同容量對照，20.6提前價值不能以未來量測完成延遲冒充，20.7允許僅部分通道採用或描述用途，不自動開始21／22。

新21（原20）研究狀態／Personal／In game整合，子項21.1／21.2；新22（原21）收益可行性／一次實驗／停止裁決，子項22.1–22.3；新23（原22）凍結／年度使用稽核與保留測試；新24（原23）2026歷史影子；新25（原24）2027+前瞻；新26（原25）其他決策deferred。21與22需20.7採用裁決，收益不依賴畫面通過。修正舊整合交付「17/18收益」的過期語意：研究狀態可展示，替代xWPA／xRE24與決策提示仍須22收益／實際可用性資格，沒有就未知。

2025仍封存；23先查Stamina／Performance State與本研究已用年度、模型來源與假說選擇史，不得用含2025訓練的成品回填2025開季，或宣稱別專案已用資料全網站未觸及。必要降級已暴露診斷，或保留真正未用2027+新資料驗證；不能為拿到新測試任意重跑2025。

新增`backend/scripts/plan_pitcher_stamina_bridge.py`，唯規劃，保存前版`data/research/pitcher_stamina_bridge_plan_v1/project_before_plan.json`及plan.json，來源以PROJECT_TRACKER.json為準。`stamina_bridge_plan`保存本次映射；`roadmap_migration.old_to_new`已連鎖更新，歷史舊17收益資格現對應23，原false不改。canonical doc頁首新增最新路線與七子項詳述，網站snapshot進度／Slice清單同步；歷史研究快照及凍結artifact仍保留當時編號，勿全域取代其文字。舊19／18planning及finish publisher有舊總數與編號斷言，不能直接重跑。先執行此新planner（已註冊時無變更且禁止覆寫active20）再export_pitcher_decision_plan→sync_project_tracker；未開始任何新研究項。

## 2026-11-23：19.7–19.9三疑點釐清交付（歷史快照，當時止於19.9）

使用者要求實作釐清，期間中斷後明確說繼續；完成19.7–19.9與原19父項，98/109（原95/106，新增三項）。舊19.1–19.6模型／採用／未過資格全留版，SP與RP仍R0；20／21planned且新增依賴19.9，2025封存。沒有browser／DOM／截圖／server／build、沒有commit/push。48個相關Python tests、資料時鐘／舊證據hash／選擇guard／窗口非重疊檢查及direct vue-tsc通過，UI仍pending_user。

新增`app/services/pitcher_battery_clarification.py`、`scripts/build_pitcher_battery_clarification.py`、`scripts/export_pitcher_battery_clarification.py`、`tests/test_pitcher_battery_clarification.py`。資料`data/research/pitcher_battery_clarification_v1/`、摘要`data/sample/petehub_pitcher_battery_clarification_v1.json`。先凍結有限protocol與原19／18全manifest，沒有看新任務結果後換目標、群組或規則，沒有調容量／年齡／恢復常數。42次固定HGB；兩開發年guard在2024模型前保存。

19.7把546880個原PA截點拆為entry opening、inherited carry及本場新增fast/chronic，每一步使用原18衰減／消耗；加總符合原19，最大正規化誤差1.78e−15。原19不是沒接入開場負荷；本輪顯式表達再加DECOMP仍不能解釋整體失敗。對原19 R2的相對Brier差：SP2022 +.00578%、2023 −.00503%、2024 +.00377%；RP +.03885%、+.03166%、+.02704%，2024區間皆跨0，未達1%且不穩定。未知整組null，不能用exit／本場final pitches回填。

19.8新任務：每PA錨點前後各10實際球的研究Stuff／Location個人同球種／同量測版參考殘差，後均值−前均值<=−5，兩窗各至少8有效、entry之前至少20有效參考，未來窗口在8h及game_closed_at前完成。用過去已投球數首>=10及每增加>=10再選首PA，未來窗不重疊，沒有用未來結果挑monitor。B負荷／體力及基本局面、O既有觀測＋前窗、OB再加體力分解；quality涵蓋全部原角色監測，不限19原失分的short RP。run RD仍沿原失分主要母體／共同fit cal IDs。2021研究版上半年缺分數，2022 RP品質訓練僅817單位，是重要限制，不補正式跨2025 Plus。

2024品質可觀測SP24158/32823≈73.6%、RP4128/16848≈24.5%，短／已換下及量測不足未知，不可當負例。OB對O相對Brier差（98.75%固定模型群聚區間）：SP Stuff +.03233% [−.11648,+.18222]；SP Location −.01010% [−.07794,+.06309]；RP Stuff −.00267% [−.94346,+.88496]；RP Location +.04658% [−.52789,+.55151]。2022/23兩角色兩目標沒有穩定開發增益，全部development_support=false，未證明體力更早且更準。prior偏離>-5的尚未同通道下滑子群也未有清楚增量；研究訊號用過去cal90分位，相同10%截點預算不是相同提醒數。預測到未來窗口完成約數分鐘的latency只是量測延遲，不能宣稱成功提前預警。

目標可靠度事後描述檢查`measurement_coupling.json`：2024相鄰窗口Stuff相關SP .441／RP .512，Location SP .0238／RP .0143；前窗與Location變化相關−.731／−.739。變化量與前窗共用量測會混入回歸均值，O可預測這種下降不等於可辨識疲勞，不能由低短窗相關直接斷言全是量測誤差或真實控球無持續性。未更改標籤重跑或挑新目標救回失敗。

19.9固定角色／用法／長先發／容量來源／年齡／開場分層。原18 entry-first10 Stuff的同投手年內置中描述：2024 RP每低10模型刻度點，首十球Stuff約低.225點，描述95% [−.386,−.051]；SP約−.609 [−1.620,+.402]。開發期方向同負，但不是調整全部情境後的獨立因果效果或獨立新驗證，未消除月別／排班／健康／教練選擇等混雜。先發開場IQR92.73–96.18，低於80只有3筆，不能由這些資料校準85%之類個人低起始狀態；RP有較大變異與小幅水準關聯，但沒有穩定增量預測，不足反推容量／恢復半衰期。

裁決：不是整段漏接，單純顯式開場分解也沒救回；原有觀測訊息重疊、短窗目標／回歸均值及後援可觀測性，比直接換更大模型更值得先處理。負荷可能對表現水準有弱關聯，但不等於預測下一窗口下降的速率。原R0風險與描述體力保留；若要繼續，優先另定量測可靠度／個人預期表現水準與狀態偏離研究，未自動開啟或重調恢復率。

執行修正：初版monitor在寬表逐群組itertuples停滯，依60秒規則停止自身worker，保留完整2021 checkpoint，改四欄單次掃描；實際2021 monitor IDs/flags完全一致，unit test亦核對舊／新選取。初次checkpoint比較碰到label writer正在寫Parquet footer，等writer完成重讀通過。稽核非重疊也改四欄向量化，規則／數值未改。沒有覆寫其他工作樹修改或凍結舊證據。

snapshot新增batteryClarification，既有`PitcherBatteryIntegration.vue`加可展開19.7–9比較與窗口／限制說明，沿年份／角色切換；`/lab/decision-support#battery-clarification`。UI使用者驗收。重現freeze→features→labels→train2022/23→development→train2024→roles→finish→audit→export_pitcher_battery_clarification finish→export_pitcher_decision_plan→sync_project_tracker；僅此study新產物，勿重跑舊19／18planning publisher覆寫進度。止於19.9，20／21未開始。

## 2026-11-23：19.1–19.6研究交付完成（歷史快照，當時止於19.6）

使用者授權執行19.1–6，已完成六子項與19父項，95/106。兩角色預測採用仍R0原15.5完整風險模型；predictive_battery_passed=false、independent_holdout_passed=false、causal_efficacy_passed=false、recommendation_allowed=false。20／21均planned未執行，2025封存。18及舊15.5／16凍結分數、策略資格與失敗門檻留版。UI待使用者驗收，沒有操作browser／DOM／截圖／server／build，未commit/push。

新程式`app/services/pitcher_battery_integration.py`、`scripts/build_pitcher_battery_integration.py`、`scripts/export_pitcher_battery_integration.py`、`tests/test_pitcher_battery_integration.py`。完整資料`data/research/pitcher_battery_integration_v1/`，摘要`data/sample/petehub_pitcher_battery_integration_v1.json`。19.1先凍結protocol：主任務為原15.5實際續投可觀測的下一PA失分風險；SP全部原主要PA，RP局中short_profile。18首十球球質與13下滑不是本輪主要成功指標，九分類PA僅原凍結預測重現，沒有新增其他目標搜尋。兩開發折R2對R1須相對Brier<=−1%、Bonferroni角色家族97.5%群聚區間上界<0、ECE<=.03及>=500PA／50場／30投手／30正例；未通過則R1對R0同規則，仍不過保留R0。固定HGB、無超參搜尋；2021→22、21–22→23開發，整場fit／late-cal分離，開發選擇與hash先於2024保存；2024僅既有方向診斷。

19.2重建546,880個原PA截點：2021 131918、2022 137323、2023 139565、2024 138074，原身分／標籤與原特徵保留。每個probe先於同時刻pitch／closure，只消耗available_at<anchor的實際球，容量沿18 entry-frozen，opening暖機／來源遮罩保留並遇不可靠負荷後未知28日；本場最終球數／exit不作特徵。原current_pitches已知時與前綴實體計數完全相符。新增RAW前場／近三場／近期／季內／連投／年齡／休息，CAP容量證據，STATE負荷記憶／餘裕等。候補當日球質、熱身與醫療可用性未虛造。

19.3保留R0原15.5 hgb_full_run、R1加完整原始負荷、Rcap再加容量、R2再加恢復／慢性／餘裕。18次新HGB擬合，同原fit/cal IDs與natural60000 cap、同HGB60／7leaf／minleaf200／L2=10等，晚cal temperature固定範圍；沒有增強演算法容量。原base/full PA及run共24組預測誤差<1e−12、6個R0警示回放完全重現。初輪2022出現Pandas fragmentation performance warning，design末尾copy僅整併記憶體，未改欄位／數值／參數／選擇；後續無此warning。

19.4結果：SP 2022／23 R2對R1相對Brier差−0.00098%／−0.00331%；RP +0.01060%／+0.00847%，均未達1%或穩定區間支持，兩角色開發選R0。2024共同主要可觀測SP92010、RP10534；Brier R0／R1／Rcap／R2：SP .06854244／.06855970／.06857266／.06856731；RP .10556421／.10558194／.10559533／.10558281。R2對R1相對差SP+0.01111%（97.5% −0.02985～+0.05249%）、RP+0.00083%（−0.05336～+0.05812%）；R2對R0約+0.03628%／+0.01762%，不能稱顯著惡化，但沒有增益支持。2024數值體力覆蓋SP92734/96627、RP39054/41447；主要且觀測已知體力SP88327/92010、RP10396/10534。新增狀態在2024 R2樹節點分裂SP6、RP10次，僅結構描述，不是重要性／因果證據。

19.5在全部角色stream重播後才計主要母體，沿兩相鄰同半局同登板、一次／登板、team2PA冷卻。每版過去late-cal全截點風險90分位，無label選閾值，相同10%高風險截點預算但不強迫相同持續警示數；早局不刪。2024 SP R0／R1／R2警示1939／1927／1975，早局1152／1152／1161，未知結果102／94／98；RP主要警示375／382／382、早局3／3／3、未知78／78／79。PPV只看可觀測下一PA失分，未知不是負例；實際換投匹配僅事後參考。逐PA警示ledger及first-alert時點保留，未改善早局負擔，不稱疲勞不存在。

19.6：保留原風險預測；體力條仍作負荷描述，不能把此版提高負荷燈或決策權重。`slice20_21_handoff.json`列白名單／主鍵／灰燈／分流。20可另授權整合既有風險＋描述體力，21仍須可比性／ESS／SMD及效益可行性；沒有xWPA／xRE24或換投收益通過。負面研究結論算交付完成，沒有重調參到過關。

snapshot新增batteryIntegration，頁面新`PitcherBatteryIntegration.vue`在體力原型上方呈現年份／角色、四版誤差及配對區間、覆蓋、警示負擔與採用裁決；入口`/lab/decision-support#battery-integration`。來源／共同標籤／舊版本hash／開發選擇hash檢查、42個相關Python tests及direct vue-tsc均通過；UI仍pending_user。重現：freeze→features→train2022/23各角色→development→train2024各角色→warnings→finish→audit→export_pitcher_battery_integration finish→export_pitcher_decision_plan→sync_project_tracker。不要重跑舊planning publisher覆寫現在進度；未自動開始20／21或開2025。

## 2026-11-23：19.1–19.6規劃完成（歷史快照，當時未執行19）

使用者僅要求先切分19，已新增六項planned，19父項仍planned。進度88/106（原88/100；新增規劃使分母增加，已完成數未變）。18及所有更早交付／失敗資格維持，18 UI仍pending_user；「看起來合理」沒有記成完整人工驗收。沒有fit、逐PA重建、回測、2024重新評分或讀2025，沒有操作browser／DOM／截圖／server／build，未commit/push。

順序：19.1任務、覆蓋與增益驗收契約→19.2逐打席體力前綴與舊特徵對接→19.3舊模型重現與有限消融→19.4凍結候選與2024共同樣本診斷→19.5持續預警與早局提醒負擔回放→19.6分角色採用裁決與20／21交接。19.1依賴18.8，後續逐項依賴前項；20與21都新增19.6依賴，未自動開始任何執行項。

19主任務擬沿15.5實際續投、原投手結果可觀測的下一PA失分風險；18前十球Stuff+偏離、13下滑、PA九分類各自是不同任務，不能互換成功標準或把被換下者補成反事實標籤。規劃建議Brier相對完整負荷改善>=1%，開發年度方向、校準、角色群聚區間／多重比較等正式條件須於19.1訓練前確認；尚未正式凍結或通過。2021–23開發、2024已暴露固定診斷，2025封存。

對接13近期球質／控球、14.2.4負荷燈、15.5 hgb_base／hgb_full、16持續／冷卻回放；以R0原特徵、R1完整原始負荷、Rcap加容量證據、R2再加短期／慢性／餘裕，使用同等容量HGB、同案例同任務，區分補齊資料與體力特徵的增益。19.2需先逐PA prefix replay，容量也只讀當時閉合歷史，不能用退場／本場最終球數／未來球種回填；候補採自己的歷史，熱身／醫療不假設可用。19.3開發選擇先封存hash，19.4才作2024診斷，19.5提醒預算／閾值只用開發資料固定，不能把所有早局警示當雜訊刪掉。19.6可裁決只補負荷或僅展示，負面結果也能交付；不等於SMD／ESS／換投收益過關，16.8–16.10收益接口留待21，xWPA／xRE24需另訂任務。

新增planning-only `backend/scripts/plan_pitcher_battery_integration.py`；權威仍是PROJECT_TRACKER.json，規劃前專案快照留`data/research/pitcher_battery_integration_plan_v1/project_before_planning.json`，沒有改18凍結產物。同步export_pitcher_decision_plan→sync_project_tracker，canonical doc及網站規劃快照已含19.1–19.6。舊17／18發布器含歷史79/100、84/100、88/100等斷言，不可直接重跑覆寫新規劃。下一個可授權執行項為19.1，本輪止於規劃。

## 2026-11-23：18.6–18.8交付（歷史快照，當時止於18.8）

使用者授權18.6–8；18父項及八個子項研究交付完成，88/100，19仍planned，UI pending_user。未開瀏覽器／DOM／截圖／server／build、未commit/push。2025結果／球質未讀；初版回放漏year條件，僅載入未篩年度的physical工作量欄位，於非共同身分lookup失敗、未存任何結果，已加明確2021–24來源條件及身分防護；詳audit.json。沒有使用任何範圍外結果選參，原v0及18.1–5凍結manifest所有檔案hash保持不變。

新增`build_pitcher_battery_revision.py`、`export_pitcher_battery_revision.py`、`test_pitcher_battery_revision.py`，完整`data/research/pitcher_battery_revision_v1/`，摘要`data/sample/petehub_pitcher_battery_revision_v1.json`。先凍結protocol／目標／三候選／門檻，再逐球同案例回放、標籤與擬合；恢復倍率.8／1／1.25，成本／容量／慢性／年齡參數固定。2021→2022、2021–22→2023內部開發，整場關閉／標籤可用早於訓練截止；2021–23→2024僅已暴露診斷。前十球Stuff+相對進場前同球種同量測模型版本至少20球的個人參考偏離，需完整10球、至少8球有效，短登板／不足參考未知。量測模型train_cutoff必須在entry之前，沒有用正式跨2025訓練Plus。

各角色的原始開場負荷／加三種狀態共24次固定Ridge(alpha10)，中位補值＋缺值旗標／標準化只fit過去。兩替代倍率相對scale1的開發MSE差：.8為+0.02827%，1.25為−0.01941%，Bonferroni97.5%群聚區間皆跨0，也未達預定至少0.5%改善；保留1，`calibrated=false`指生理恢復率未識別。比賽×投手獨立Poisson重加權500次、固定已擬合投影，沒有涵蓋重新擬合／生理或因果不確定性。2024加狀態相對原始負荷MSE差SP−0.05779%（描述95%區間−0.30754～+0.14395%）、RP−0.00972%（−0.15472～+0.12452%）；2022–23 SP反而差。不能宣稱穩定預測增益或擊敗實際換投。

18.7完整三候選2021–24共83,836個相同身分，數值與未知遮罩和v0完全一致。2024例行RP15,837登板／15,201可用：開場中位51.76→94.14，退場0→49.75，退場觸底9,030→590（59.40%→3.88%）；SP4,858／4,644：開場95.82→94.39，退場16.31→20.88，觸底221→3。v1開場無0，這不是生理充分恢復證據。RP用法分層：晚九局1375→38、setup3773→95、長中繼989→238、短中繼2773→144、歷史不足120→75；皆以同一組可用案例比較。具過去長先發證據的RP2109可用退場，0為1003→168，較高容量不保證不觸底。diagnostics.json保留逐年、月份、用法、連投、休息、年齡、容量來源、長先發證據和三倍率；不可按2024觸底率挑參。

18.8沿用`PitcherBatteryPrototype.vue`，另版snapshot `batteryRevision`；`pitcher-battery-v2/2024/{pid}.json`855人，沿用v0相同6位ID固定示例（摘要隨repo，其餘完整產物ignored須重建）。v0/v1可切換同投手／登板，未知斷線，開場／退場／恢復上限、容量來源／支持／用法／長SP證據與單位說明；v0仍用舊點數，v1負荷單位不混稱正常最大球數。非同步版本身分驗證及request ticket保留；使用者檢查/lab/decision-support#battery-prototype。Python36 tests、資料／hash／時序檢查、direct vue-tsc均通過；不等於人工畫面通過。

19交接`slice19_handoff.json`為提案，未執行。白名單FIELDS加opening_fast_debt／opening_slow_debt／opening_readiness，不能加exit／本場最終球數／未來球種或標籤。先凍結同任務同樣本的最小球數休息基線、完整原始負荷、加入體力、容量及恢復／慢性消融；狀態只是歷史負荷的確定性壓縮，須公平對照原始負荷的非線性模型。若轉成PA中途下滑或xWPA/xRE24，需另訂目標與錨點並逐PA前綴回放，不能用退場join冒充。存續／資訊性退場、年度量測版差、未觀測熱身／傷病、容量／年齡假設仍限制結論；21收益／22封存測試另立，舊失敗資格保留。

重現順序：build_pitcher_battery_revision.py freeze→replay→labels→calibrate→publish→audit；export_pitcher_battery_revision→export_pitcher_decision_plan→sync_project_tracker。不要重跑舊foundation planning publisher覆寫18或未來規劃。止於18.8，下一步由使用者決定。

## 2026-11-23：18.1–18.5基礎交付完成（歷史快照，當時止於18.5）

使用者授權執行18.1–5。五項研究交付done，84/100，18父項in_progress；18.6／18.7／18.8／19仍planned，未fit／校準／完整v1體力重播／更新圖表，也沒有開封2025或讀2026案例調參。17的UI仍pending_user、v0參數／分數／所有凍結檔未變；未操作browser／截圖／DOM／server／build，未commit/push。

新增`backend/app/services/pitcher_battery_foundation.py`、`build_pitcher_battery_foundation.py`、`export_pitcher_battery_foundation.py`、`test_pitcher_battery_foundation.py`。完整資料`data/research/pitcher_battery_foundation_v1/`，摘要`data/sample/petehub_pitcher_battery_foundation_v1.json`，snapshot新增batteryFoundation（資料契約，未新增圖表消費元件）。18.1先凍結v0全部manifest檔、規則／尺度與負荷欄位白名單。開場feature只讀身分、entry clock與既有前場／近三場／近期／季內／年齡，不讀v0 opening／exit／本場final pitches當輸入；過去歷史已閉合用量／BF／outs可作容量證據。field_audit與field_lineage核對15.5／16.9直接輸入缺少哪些負荷欄位，v0倉庫本身不缺這些欄位。

18.1有界較早履歷：先查官方2017–20投手年度工作量，僅依那四季GS>=5及ID MD5排名取24人、最新最多兩個合格年，39個逐季請求取得792筆角色與球數可用登板。不是全體完整career，未選／缺資料不是never-SP。來源選取初版曾要求2021–23 RP參與，時點稽核在容量特徵前移除，初版留attempt0_source_selection，參數沒變。較早gameLog採保守次年Jan1可用界線，但時效／排序採實際投球日期，當前來源採appearance entry；初版混用可用日期的容量特徵留attempt0_history_clock，四年重建後未按輸出選參。

18.2產生嚴格過去last10 RP的bulk／晚九局／setup等連續用法share及樣本量；缺進場局數不補0，晚局分類需10筆已知局數。長先發證據需>=60球且>=12出局且>=15BF、重複5次；opener-like需至少5次SP、60%短開場<=6出局且<=40球、recent10少於3次長先發、觀測歷史未滿5次長先發。一次早退不抹除過去證據，標籤都是代理而非正式角色／真實耐力。

18.3固定模型刻度：每顆記錄球=1負荷單位，SP容量先驗110、RP35，不以慣常一局中位數壓低。過去730日長先發／多局RP證據採365日半衰權重、80分位工作量、n_eff/(n_eff+5)收縮與上下界；SP→RP候選為該長先發工作量×.60，bulk RP候選×1.25，SP候選×1.20。最終取有支持的較高證據候選，不相加重複增益、不按姓名給45球，過久證據不永久加成。所有係數為假設、18.6未校準。

四年83836筆開場容量features（含All-Star），與v0登板IDs完全相同。2024例行賽20695筆：RP有觀測長先發證據2109次，中位49.27144單位，其中1880次高於角色先驗；尚未建立證據13728次中位35（不代表從未先發），其中5194次因多局RP等證據高於先驗。SP有長先發證據4339次中位115.42，無該證據519次中位110；opener-like合計687次（含RP歷史帶有此用法），其中目前SP25次。這是固定規則容量，不是真實最大球數或電量，更不是新版完整真實觸底率。

18.4–5 RecoveryState：fast_units與chronic_units承接逐球負荷、超額債務不截掉；短期基準半衰SP24h／RP18h，以已知當次負荷/C比例增加恢復時間，年齡只修速率（沿用clip(1−.012*(age−28),.8,1.1)）。慢性半衰45日，slow_fraction=min(.25,.00006*chronic_units)，ceiling=100*(1−slow_fraction)，ready=max(0,1−fast/C)，battery=ceiling*ready。角色或零球進場不清空負荷，沒有月份硬扣、重複近三／五日扣除或All-Star統一補滿；季外／熱身／訓練／傷病仍未知。連續時鐘是明示候選假設，年齡與容量／慢性扣分不另加重複懲罰。

scenario_review是已知初始條件的合成情境，不是真實比賽重播：RP每48小時15球反覆30場，短債務收斂約17.5–18.7單位（24／38歲），沒有v0的無界線性累債；連投仍保留較高負荷，大用量可延長恢復。長休5日中間另投20球的回復較少。candidate_catalog為18.6事先限定3個fast時間倍率.8／1／1.25，容量／每球成本／慢性／年齡係數先固定，當前主規則仍1，沒有按2024／低觸底率挑候選。

18.1也先定18.6可觀測代理目標：進場後首10實際球Stuff+相對進場前同精確球種／相同時間一致模型版本的個人參考偏離；至少8/10有效及20球過去參考，否則unknown。Location+與raw球速只次要診斷，不可看結果換主目標。沒有生理標籤，短登板仍資訊性設限；需2021–23整場時間fit/cal分離、2024已暴露診斷、2025封存。若容量／耗損／恢復無法識別，不硬fit；19才另驗增益，21才收益。

28項foundation＋v0相關tests通過，覆蓋嚴格past cutoff、等時未閉合、舊年度可用時點與投球時效分離、單場短投不當低容量、先發承接與過期、opener、未知局數、角色切換／零球、固定單位、有限負荷平衡、超額債務、年齡／長休及敏感度。來源audit核對83836 IDs／容量界線／開場欄位無exit、v0所有凍結hash未變；publication UTF-8／strict JSON、規則／完整manifest、純pre2021固定補取名單與84/100同步均通過；diff僅既有CRLF警告。無fit、無v1完整重播／UI驗收，不能宣稱真實觸底率或預測改善。

重現：build_pitcher_battery_foundation freeze→older_sources→features→scenarios→publish；已有source_selection_amendment時直接用目前協定與快取，amend_selection是一次性歷史修訂，不對完成版再跑。export_pitcher_battery_foundation start／finish更新狀態，再export_pitcher_decision_plan→sync_project_tracker。初版規則／選取與時鐘修正留版，改參數須另版。下一步18.6先做支持與可識別性裁決，18.7才真正完整回放、18.8才v0/v1畫面；本輪沒有自動續跑。

## 2026-11-23：Slice18拆分18.1–18.8（規劃時快照）

使用者要求重新安排Slice18、回報分配，調整後告知；本輪只改計畫，沒有執行18、fit、校準、重跑17或改動分數。新增八項planned，完成數仍79、總數100（79/100）；18主項亦planned，19新增18.8依賴。其他既有Slice／完成結果與其他專案保留，2025封存，17人工畫面驗收仍pending_user。發布器`backend/scripts/plan_pitcher_battery_calibration.py`只做計畫更新，之後export_pitcher_decision_plan→sync_project_tracker。

順序：18.1資料範圍、刻度與校準契約；18.2動態牛棚用法與真正長先發證據；18.3個人容量與跨角色承接；18.4短期消耗／恢復與連投；18.5賽季累積、年齡與長假；18.6有限參數校準／可識別性裁決；18.7v0/v1共同回放與分層敏感度；18.8新版研究展示與19交接。18.1–3先定資料／角色／容量，18.4–6才校準，18.7–8交付診斷與人工畫面；本輪未開始18.1。

核心要求：不能把慣常一局用球當最大耐力，不能把退場或v0的0當生理真值；長先發要重複長局數／BF／用球與時效證據，避免opener／單場打爆造成誤判，不按姓名給45球。容量、當日恢復、慢性負荷與角色用法分開，連續數值／混合型態及缺失保留；2021以前career缺漏表示未知。固定尺度／負荷單位，不能同時自由估容量、每球耗損與恢復。以規則v1作主候選，僅可識別且有支持才加一種受限GAM／階層收縮；無法識別保留先驗／敏感度範圍，不無限fit或只追最低觸底率。2021–23內層fit/cal整場時間分離，2024已暴露診斷，2025／2026公開案例不回流選參。

進度、父子依賴、UTF-8／strict JSON與產生文件一致性以source檢查；沒有瀏覽器／DOM／截圖／server／build／模型驗證。頁面既有完整Slice清單由snapshot呈現新子項，沒有改圖表或UI程式。舊17發布器及role diagnostic的update_plan可覆寫新18規劃，不可直接重跑其planning stage；研究資料／v0仍留版。

## 2026-11-23：17後援觸底月份／用法／歷史先發診斷（診斷時快照，非18執行）

使用者詢問RP觸底集中月份、是否因長中繼／終結者／setup，以及真正長先發轉後援應有較高負荷容量，舉Senzatela2026。新增唯讀`audit_pitcher_battery_roles.py`與`data/sample/petehub_pitcher_battery_role_diagnostic_v1.json`，完整過去用法特徵存`data/research/pitcher_battery_role_diagnostic_v1/`。沒有改v0參數／分數／UI、沒有fit或開始18，進度維持79/92，17人工UI仍pending。2026 Senzatela官方報導只作使用者指定案例核實，不進2024分析或調參；2025研究測試未開。

2024有效RP登板15201，9030次退場0中4871次（53.9%）開場已0。月別觸底：3月72/370=19.46%、4月1165/2368=49.20%、5月1397/2492=56.06%、6月1588/2530=62.77%、7月1465/2342=62.55%、8月1708/2605=65.57%、9月1635/2494=65.56%。這是v0固定公式輸出，不是真實疲勞季節曲線。

用法代理只讀每個開場之前已閉合的最近10次RP：長中繼>=30%登板投>=35球或>=6出局、或medianBF>=7；其餘若10次中>=50%在9局+且medianBF<=6為closer型，>=60%在7–8局且medianBF<=6為setup型。非正式認證、無save／hold／當時LI保證。觸底分別長中繼992/2908=34.11%、closer1375/2111=65.14%、setup3772/5559=67.85%、其他短／中段2771/4386=63.18%、RP歷史不足120/237=50.63%。用法與v0預算同依過去球數，不能當獨立疲勞證據。

連投情境：前一天未出賽56.55%，前一天有出賽73.38%，先前連兩天85.45%（110筆），連三天100%僅4筆。當次<=15球仍52.02%觸底，故不是只被單場大量投球壓到0。具2021起觀測窗內至少5次過去>=60球、>=12出局、>=15BF長先發證據者2063次RP、觸底47.50%；其餘13138次61.27%。有長先發證據但RP過去不足5次的96次轉任登板，觸底75%；這些數量是登板，不是人數。沒有證據不等於生涯從未先發，完整career資料仍需另補。

重要結構缺口：RP預算只看同角色最近10次用球中位數，未把SP長局數歷史移轉；策略一局用量不是最大耐力。RP正常一次60點／每日恢復24點，每兩天正常出賽也會淨累積約12點短債務（忽略少量場中信用），形成機械性往0漂移。應於18先分開底層容量與當日恢復比例：容量由重複長先發、多局RP及近期資料部分池化，角色／長局能力／連投恢復分開，不因曾先發永久加成，也不只把整條補滿。Senzatela45球到10%與其他人25球可作情境參數例，但不是已驗證真值。

已把18 planned工作重點改為角色與歷史長局數、跨角色容量、恢復／累積債務校準，再於19同案例驗增益；未新增執行項或開跑。診斷逐點past cutoff與分組／月份總量守恆有assert，沒有跑模型或瀏覽器驗收。原17參數、產物及其manifest未變。

## 2026-11-23：重排17–25並交付17.1–17.5體力prototype（完成時快照）

使用者授權依提案重排後完成17.1–17.5。已保留73個既有完成項目原樣，僅重排未執行項；本輪新17主項與五子項為原型研究交付done，79/92，畫面人工驗收pending_user、模型效度未驗證，沒有開始18。原16.11.2／3／4→21.1／2／3；舊17保留測試→22、18歷史部署→23、19／20產品→20.1／20.2、21前瞻→24、22擴充→25 deferred。完整舊planned條目存`pitcher_battery_prototype_v1/legacy_future_slices.json`，project.roadmap_migration與權威文件／頁面同步；歷史研究JSON的slice17_entry_allowed=false仍是舊收益資格，不能當新17原型未做或改成收益通過。

新來源`backend/app/services/pitcher_battery_prototype.py`、`build_pitcher_battery_prototype.py`、`export_pitcher_battery_prototype.py`、`test_pitcher_battery_prototype.py`；完整研究`data/research/pitcher_battery_prototype_v1/`，摘要`data/sample/petehub_pitcher_battery_prototype_v1.json`，頁面`/lab/decision-support#battery-prototype`。全部2024的855位投手分片於`frontend/public/research/pitcher-battery-v1/2024/`按需載入，完整分片是.gitignore中可重生資料；六個按ID MD5固定、各至少10次角色登板及10筆可顯示刻度的SP／RP示例內嵌摘要，無全量分片的部署仍能展示示例。沒有新HTTP backend路由或request-time模型計算。

17.1：先凍結protocol／參數／兩個來源Parquet SHA及28份D來源SHA；只讀2021–24實際投球與登板時鐘，沒有讀WPA／RE24或2025／26資料／結果。分32批官方People API取得1569位出生日期，以歷史日計算年齡，不用currentAge；DOB為2026-11-23取得的描述資料，非當時發布時點證明。官方四場All-Star逐球另計入負荷，2021／22／23／24各278／299／300／247球，逐投手球數核對官方boxscore。首次用final-matchup對位造成2023打席中換投的兩球歸錯，對帳抓到；整批原產物存`attempt0_allstar_identity/`，改逐事件追蹤pitching_substitution後重建四年，所有體力參數未變。

17.2–4：固定雙債務存量模型，battery=clip(100−slow−fast,0,100)，ceiling=clip(100−slow,0,100)，超出0的債務不丟棄。基準28歲SP每日恢復20點／RP24點、慢性45日半衰期；年齡恢復係數clip(1−.012*(age−28),.8,1.1)，缺DOB則明示中性情境。SP正常一次短期80點／RP60點，逐球除以正常用量；SP90／RP20球角色先驗，同角色至少5次過去正球數閉合登板後採最近10次中位數（SP60–110／RP12–40限制）。每次首顆實際球另加.1慢性點、每球慢性SP.006／RP.012。角色切換承接同一債務，恢復用當時已知的角色；零球不臆測熱身。連續時鐘恢復包含少量場中信用，是v0假設而非生理定律，將於18校準。

開場只用嚴格過去事件及已閉合正常用量，不看自己本場最終球數。退場才計本場實際球。季內用球／出賽、近三場／三五日、連投與休息都從同一事件流衍生，摘要不重複扣負荷；明星賽依事件與實際間隔恢復，不統一補滿。初始零債務是內部邊界假設，最初未滿28日且3次過去閉合例行賽前均不顯示；2024有850筆例行賽暖機未知（SP214／RP636），沒有補100。春訓／小聯盟／季後賽／熱身／訓練／傷病未知，冬季等長空檔的恢復受「僅記錄負荷」假設限制，百分比不是真實可投球數或健康。

四年合計83836筆開場／退場紀錄（含79筆All-Star）。2024例行賽SP4858次，4644筆可顯示，開場中位95.82%、退場16.31%；RP15837次，15201筆可顯示，開場中位51.76%、退場0%。SP退場0有221／4644筆；RP9030／15201筆（約59.4%），顯示初版後援參數有明顯下限飽和，已在頁面／摘要揭露，未事後調參。0不是已驗證耗盡，不能用它作監督標籤／自動換投條件；18優先校準角色／個人正常用量、恢復與消耗的配置。年輕95／老將85沒有硬編。

17.5：新PitcherBatteryPrototype與明確型別，搜尋／角色／投手、明星賽顯示、開場／退場／上限曲線、日期選取及排序、單場條與年齡／季內／近期／連投明細、暖機空值、loading／empty／retry；曲線按實際日期間隔，未知中斷、圓／方／虛線文字圖例、鍵盤選點；未新增PR或因果宣稱。原型先在研究頁，不代表Personal／In game整合已做（現20）。新增編號遷移提示，新17與舊收益門檻分開。

來源稽核核對逐年每顆physical pitch只扣一次、All-Star逐人球數、hash／時鐘／0–100與null契約；17項相關Python tests通過（含未來球數不影響開場、角色承接、負債超額、年齡／暖機、明星賽中途換投）。一次direct vue-tsc、UTF-8、strict JSON、855分片身分／6示例／manifest、snapshot／tracker79/92與73舊完成項一致性通過，diff只有既有CRLF警告；這些是source檢查，不是UI驗收。未操作browser、截圖、DOM、server或build，未commit/push；2025封存、model_fits=0、predictive_validation／strategy_efficacy／recommendation false。

重現順序：build_pitcher_battery_prototype freeze→sources→build→publish→audit；export_pitcher_battery_prototype start／finish為此次重排的發布器，再export_pitcher_decision_plan→sync_project_tracker。常數已凍結，改參數須另版；重跑舊16.11／16.10發布器可能覆寫重排，不可直接執行其硬編82／78計數流程。下一步只收本批畫面驗收，18須另行授權；22保留測試的預測／收益目標要事先分配，不能反覆用2025挑策略。

## 2026-11-22：16.11有限可行性／退出規劃，完成16.11.1（完成時快照）

使用者要求規劃後開啟下一步，並質疑是否dead end。本輪加入16.11.1–4，只完成第一項；73/82，下一步16.11.2，17–21仍planned、22 deferred，2025結果封存，未commit/push。既有dirty worktree與所有A／B／C／D研究保留，沒有訓練／重估收益／改門檻／操作browser或UI server。研究頁`/lab/decision-support#feasibility-audit`，人工畫面驗收待使用者。

必須修正前輪進階邏輯：固定D偏向換人每年只有211／213個介入點，原要求該active臂ESS≥500與設計不相容。Kish ESS=(Σw)²/Σw²≤正權重觀測數≤介入點；這個固定版本不可能靠重加權、換模型或縮lambda通過。ESS500是研究規範，不是自然定律；不能為讓已看結果的D過關事後調低。此結論只證明固定設計不可能達原資格，不證明策略真實效果必為0，也不證明所有受限問題都不可做。

16.11.1固定D篩選稽核，無y_wpa／y_re24值讀取：

| 年份 | 固定母體 | 情境／時點支持 | B正訊號 | 候補／機率後原始換人提案 | 同向兩PA機會 | 去重／冷卻後D換人點 | 觀測人選匹配 | ESS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023 | 20,493 | 11,882 | 3,818 | 1,877 | 290 | 211 | 27 | 24.94 |
| 2024 | 19,805 | 12,283 | 4,087 | 2,087 | 312 | 213 | 35 | 32.36 |

原始提案中1587／1775點未滿連續同向，另79／99點登板已介入，最終211／213；這兩年換人提案的team cooldown直接排除數為0，不應把所有損失籠統歸給冷卻。實際匹配只有25／35場、27／35登板，權重效率ESS/n約92.4%／92.5%；主要瓶頸是小樣本與匹配／支持組成，而非只剩極端權重。線性依當前yield推ESS500需約4230／3291個介入機會，僅規模提示，絕不是power、資料年數或獨立樣本保證。

保留相同情境與候補支持，但移除B符號／回放限制的較寬情境6243／6511個邊界，有1252／1419筆觀測人選匹配，Kish ESS997.79／1171.17。這只是診斷上限，未選新策略、未檢驗其收益或平衡；邊界也共享登板／比賽，不能把重複PA當獨立介入。固定D有目標質量卻沒有實際匹配的球路類別11／13種，較寬情境均有觀測，提示篩選導致有限樣本支持缺口；不能因此宣稱母體positivity結構性失敗或已修好SMD。

有限後續：16.11.2先評實務效應、群聚檢定力與資料成本，2023開發、2024已暴露診斷；不開2025。只有有理由且成本可行才做16.11.3一次事先限定的修訂／補資料實驗；無go不執行、不虛報模型完成，直接16.11.4裁決縮限／停止。16.11.4必須選繼續、縮限或結束現有資料下的超越歷史策略研究，不能因sunk cost無限加模型。即使樣本擴大，教練熱身／醫療等未測資訊、反事實不可同時觀察、自然後續調度混雜仍可能使因果收益無法可信識別。觀測燈號／WPA案例工具可保留，不能換稱已驗證會贏的策略。

來源：`audit_decision_feasibility.py`，`export_decision_feasibility.py`，`test_decision_feasibility.py`；完整產物`data/research/decision_feasibility_v1/`，摘要`data/sample/petehub_pitcher_decision_feasibility_v1.json`。協定／無收益值欄位白名單先凍結；28份D來源hash未變，逐點回放與兩臂ESS重現。12項相關Python tests、一次direct vue-tsc、UTF-8、strict JSON、snapshot／tracker73/82、manifest hash、漏斗數量守恆與diff檢查通過；既有CRLF警告不是錯誤。來源檢查不等於畫面通過。

重現：audit_decision_feasibility freeze→year_audit --year2023／2024→publish→export_decision_feasibility→export_pitcher_decision_plan→sync_project_tracker。舊16.10 update／audit含72/78完成時斷言，不應再用來覆寫73/82現況；之前研究的驗證結論與資格失敗保留。此輪沒有自動開始16.11.2或Slice17。

## 2026-11-21：16.10.1–16.10.4交付與17門檻（完成時快照）

使用者授權執行16.10.1–4並詢問何時建議17。四項已加入tracker並完成研究交付，72/78；17–21仍planned、22 deferred，2025封存，未commit/push。本輪保留全部16.9及原A／B／C資料、不新增模型擬合，沒有操作browser／UI server。入口`/lab/decision-support#baseline-improvement`，畫面待使用者驗收。新source：build_decision_baseline_improvement.py、export_decision_baseline_improvement.py、test_decision_baseline_improvement.py；資料decision_baseline_improvement_v1/、sample petehub_pitcher_decision_baseline_improvement_v1.json。

16.10.1先凍結protocol、17數值門檻與103份16.9最終產物hash，再看D結果。主要目標是相同固定panel／h／半局終點下對歷史調度的增量，不再把對續投當大盤。歷史實際回報＝已發生事件用同一凍結研究WE／RE重建，不是外站官方WPA、不是整季勝場。分列known-only h加權、觀測HT、normalized實際均值、模型direct歷史均值、模型增強歷史值；bridge=模型增強歷史−實際HT。D0不介入paired Direct／SNIPS／DR精確0，bridge另列，不能把模型offset當介入收益。2024 normalized歷史WPA約−.01360614（−1.3606pp，是截點至半局末平均，非勝率或全季市場）；bridge約+.00002931（+.002931pp），90%[-.00000859,.00005872]，在事先±.0005容許內。2023 bridge−.00000868，90%[-.00008177,.00005015]，亦通過。

16.10.2支持：當年母體由舊past_cell_support、e_old∈[.05,.95]、g_old>=.1、支持候補>=2與角色／phase規則重新算，核對原ordered IDs完全相同（2023 20493、2024 19805，共40298）；不以當年Y／R／actual action篩母體。過去forward panel 2022..year-1按role／phase／outs／bases格每種action>=30才支援，來源game-close嚴格早於當年first anchor。當年e_new∈[.1,.9]、g_new>=.8、lookback_complete、B cutoff<anchor；候補限原q>0、own_n>=100、c>=.02、p_joint>=.01、rest>=24h、load72<=40、L/R手別、snapshot<=86400s。q_D∝既有c於合格集合，>=2人、c-mass>=.5、e*m*mass>=.05，目標人選／behavior比<=20，不把cap當新機率。支持數不足回基準，不勉強補零。

16.10.3固定D：pi_D=(1−lambda*z)*前推估計歷史策略+lambda*z*目標，lambda=.25；B_wpa>.005偏向換人、<−.005偏向續投，同方向兩相鄰PA、同登板／半局、一登板一次、同隊2PA冷卻，缺口重設。B僅為篩選，不冒稱已估新q_D的收益。沒有當筆事後actual action當事前基準，也沒有直接實作SPIBB／套用其保證；baseline-fallback是保留策略機率，不是回看當筆實際換投。2023偏向換人211／續投786／fallback19496，2024 213／992／18600；約94–95%截點不介入。介入點也只是25%目標＋75%基準，不等於每次都實際換人。

16.10.4：paired DR=E_h[(mu_D−mu_ref)+R*(ratio_D/g−1/g)*(Y−mu_actual)]。相同實際normalized基準加paired增量為anchored研究值；未錨定DR對實際HT另列=paired增量+bridge。A／B／C對歷史點估核對與16.9完全相容，D0增量0，D機率和1。主D WPA 2023 +.005905pp CI[-.017800,.029265]；2024 +.014074pp CI[-.007749,.034077]。RE24分別+.00037557 runs CI[-.00178142,.00245931]、+.00020591 CI[-.00265792,.00275294]。兩年點估正但均跨0，且本輪固定模型條件下區間上緣亦未達預定+.05pp實務均值門檻；不能只靠放大lambda變顯著。

Active支持只算介入分布，不拿fallback湊ESS。2023換人target觀測27筆／ESS24.94／最大SMD.6858；2024 35筆／ESS32.36／SMD.5175，normalized max約1.91／1.49（極端權重較受限，但仍缺可比對照）。續投target 2023 ESS488.94／SMD.1069，2024 ESS609.54／SMD.0724；reference觀測分布SMD均低，換人reference ESS195／198仍低於500。2024換人方向貢獻+.01575pp區間正，但2023同方向負點估、且2024僅35觀測／SMD未過與多重探索限制，不能挑此分層宣稱換投有效。caps10/20/50不改符號是受限權重設計下預期，不是獨立三次驗證；不利target價值−.005情境2023D轉負、2024仍正；−.01兩年轉負。沒有隱藏混雜正式識別界。

17資格條件先固定且本輪未事後下修：兩年D0／時間安全／完整策略指紋、active SMD<=.1、有效臂ESS>=500、normalized max<=20；WPA bridge90%完全在±.0005（±.05pp）；paired DR平均>=+.0005（+.05pp／研究index）且95%下界>0；Direct／SNIPS非負、caps及不利.005 target情境非負。這些是本研究決策規範而非統計自然常數。17只代表可做一次受限名義池2025保留研究測試，不代表已贏歷史或正式推薦；實際熱身／醫療是產品策略另外條件，無需因全無medical資訊禁止所有假設研究，但不能假裝實戰可用。本輪support／meaningful_gain／positive_interval均未過，2023 adverse005亦未過，因此slice17_entry_allowed與research_entry_allowed false；原確認可用性策略及recommendation也false。

UI增加DecisionBaselineImprovement，實際／模型基準表、D0／A／B／C／D同母體增量與區間、active支持、兩年17逐項門檻及12個按D方向MD5固定案例；未新增D時間軸，原16.9八場曲線保持。canonical tracker／主文件／頁面snapshot／交接更新，17增加依賴16.10.4並明列受限研究測試／實戰資格分流。原16.9的68/74、16.8的60/66留作完成時快照；舊發布器的progress斷言不能拿來覆寫本輪72/78。

驗證完成：25相關Python tests、一次direct vue-tsc、103份凍結檔hash、40298案例同IDs／h、A/B/C點估對帳、D0精確0、q_D及混合概率和1、full thin replay重算、D預先方向不讀actual action/Y、候補clocks與B／過去支持cutoff、snapshot與72/78 tracker通過；新模型fit=0。UTF-8／strict JSON／diff另檢查，人工UI未通過。下一步應先處理換人介入區域的有效支持與行為模型可比性，不能用低SMD、改lambda或消耗2025來掩蓋；沒有自行開始下一研究Slice。

重現：build_decision_baseline_improvement freeze→prepare2023/24→evaluate2023/24→export_decision_baseline_improvement build→update→export_pitcher_decision_plan→sync_project_tracker→audit。初始builder／protocol及最終manifest均保存；依賴順序完成後再續跑，改策略需另版。old16.9 audit/update含歷史68/74斷言，不能當前版本直接原位重跑。

## 2026-11-21：16.9.1–16.9.8研究交付完成（完成時快照）

使用者授權跑完八項並講解成果與套用可行性。最新完成16.9.8，68/74；17–21 planned、22 deferred，2025封存，未commit/push。研究done不等於模型晉升，formal_efficacy／recommendation／17 entry仍false。A保留原特徵／風險／Q流程，B及固定單向規則C維持研究分支，沒有覆寫正式Stamina／Performance State／Plus、未進17、未操作browser／UI server。入口`/lab/decision-support#decision-advantage`，UI待使用者。

新`build_decision_advantage.py`、`export_decision_advantage.py`、`test_decision_advantage.py`；完整產物`data/research/decision_advantage_v1/`，摘要`petehub_pitcher_decision_advantage_v1.json`。frozen_A_manifest保存266份原正式／16.8及15.5風險來源，hash均未變。協定先固定；initial_builder保存初始實作，最終manifest保存完整code與產物。2021H2至2024原時點安全帳本及候補ASOF自身狀態共用，無2025 outcome讀取。

16.9.1–3：固定原支持IDs 2022／23／24為19793／20493／19805，共60091；h=e_new*(1-e_new)為前推可預測目標密度，用一次。目標q沿原支持名義池uniform，不因新結果改池或刪點；單次index後沿歷史自然調度至同半局末，全部官方play、IBB／跑者與未知標籤保留。新e四role/phase、名義池歸屬m、endpoint觀測g、加自身球質／手別／相性conditional softmax c，7×3=21個新nuisance；整場80/20 fit/cal、跨界排除，全部過去。p0=1-e、pj=e*m*cj、outside=e*(1-m)，質量和1。w0=Icontinue/(p0*g)、w1=Ipool*qj/(pj*g)；phi=mu_q−mu_0+R*(w1−w0)*(Y−mu_actual)。Q沿選定且前推的原A bounded模型，不使用16.8熵校準權重當機率。

16.9.4：2022只產前推DR學習資料作暖機，不虛報B2022驗證。B2023用2022閉合資料，B2024用2022／23；Ridge alpha1000、過去fit中位數／缺失／尺度／one-hot、h均值1作sampleweight、晚期cal intercept按n/(n+2000)收縮，WPA／RE各2fold共4主要B。B只用原始X及候補摘要，沒有A預測。為落實16.9.6純特徵消融另有B_core，完全相同phi／split／Ridge／校準只移除新增池摘要，額外4fit；feature_ablation_addendum說明原Q-only不同目標不能冒稱純特徵消融，沒有新選模／調門檻，原A/B/C點估與區間重算完全相同。總29fit=21nuisance+4B+4B_core。

16.9.5–6：預定角色／局中局間／早局／相對負荷1.5／成熟度／池quality coverage80%／B預測分層，至少200點及30場才報條件區間；B係數保存。joint門檻未過，沒有通過發布的換投條件規則。C為預先固定A風險達門檻且B_wpa>.005後才回放；A_common／B／C／B_core／Q_only／pitch／LI共用原支持重設、兩相鄰PA、一登板一次／同隊2PA冷卻。原全邊界A提醒另存，不與共同支持數混用。C沒有新訓練stacking器，不回寫A、兩模型不互造標籤。

16.9.7主要結果（DR對續投，每研究index平均，WPA為pp）：2023 A677提示−.03776 [-.23326,.16744]、B1031提示+.08566 [-.05344,.24798]、C255提示−.00461 [-.11463,.10867]；2024 A683提示+.12698 [-.03855,.32110]、B805提示+.06880 [-.13722,.21938]、C153提示+.02221 [-.10193,.10805]。2024 B−A−.05818pp CI[-.28502,.14233]、C−A−.10476pp CI[-.26496,.02425]。全部主要區間跨0，B未呈年度穩健優勢；C較少提醒不等於較正確。RE24 2024 A−.002860、B+.003905、C−.001730 runs，三者CI亦跨0。Direct和DR差距、caps10/20/50、replacement價值±.005/.01及rest>=24h/load72<=40且至少2原q候補的改池／不支持則續投敏感度另存，均依賴可交換性／MAR等假設，沒有confirmed readiness。

本輪完整平衡與16.8回溯邊際熵校準不同。2024 action overlap最大SMD RP局中.166／SP局間.154／SP局中.155，觀測續投對h約.038／.064／.048通過；實際人選對h×q為.214／.297／.280，ESS約453／518／604，SP局間最大normalized weight約23.9。人選／完整joint門檻未通過。2022 q候補最小新joint約.0000657，DR偽標籤WPA範圍約−14.89..8.69，是權重噪聲而非實體單次效果；B未裁主標籤、固定正則化，2024 B預測本身無超出[-1,1]。B對原Q／同標籤core的偽結果MSE增益區間未明確改善，不是真實個別效果MSE或決策正確率。bootstrap200次game×outgoing-pitcher、固定nuisance及B，未納完整重訓／多重比較，不能把60091相依index當獨立決策或相加季收益。

16.9.8：新DecisionAdvantageReview，年份／WPA-RE切換、策略值／對A及歷史配對、三類SMD／ESS／權重、caps、純特徵消融與分層、12個A提示分層MD5案例、狀態／模型增益／決策灰燈。DecisionResearchTimeline加可選advantageStudy／advantagePoints，沿舊MD5前8場不依新收益挑選，69個支持anchor，另外標A/B/C提示；曲線及actual changes事後圖層保留，清空原16.3留同人情境避免混標。來源B訓練截止與anchor可見、沒有個別因果CI，In game正式同步仍19–20。共享元件僅增optional契約，舊研究語意保留。

套用結論：研究展示、歷史案例比較與時間前推附加分數工程上可行，本輪來源檢查未發現新增時間洩漏。B／C沒有足夠穩健收益、人選支持與實際可用性，不能直接替換A或發實戰換投建議；先處理低機率人選／支持範圍、權重與反事實估值穩定性，再另版評估。不能為降低SMD任意刪特徵／改母體或把16.8權重塞回DR，17仍須獨立資格且無自動解封。

驗證完成：19相關Python tests、一次direct vue-tsc、來源audit（266原檔hash、60091 DR重算、q不變、人選clocks／joint mass、nuisance/B整場切分與嚴格cutoff、策略點估重算、timeline anchor對位、snapshot與68/74 tracker）通過，零本輪時點違規。UTF-8／嚴格JSON／diff檢查另核對；畫面不宣稱通過。

重現順序：freeze（含core消融addendum一次初始化）→prepare2021..24→nuisance2022..24→build_scores2022..24→fit_B2023/24→fit_core2023/24→policy_replay2023/24→evaluate2023/24→export_decision_advantage build→update→export_pitcher_decision_plan→sync_project_tracker→audit。不同year資料可分段續跑，依賴前序完成後才執行；固定研究變更須留版。舊export_decision_revision update/audit仍含歷史60/66斷言，不應拿來覆寫68/74現況。

## 2026-11-21：後續編入16.9.1–16.9.8（規劃時快照，後已完成）

使用者詢問目前Slice並要求把「保留原模型、從WPA／RE24學習換投價值、避免洩漏後整合燈號」編入後續。最新已完成16.8.4，新增八項planned後進度60/74，完成數未變；16.9.1是下一個執行項，這輪只改規劃／產生文件與頁面快照，未擬合模型、未執行新回測、未開封2025、未commit/push。畫面仍由使用者驗收。

A指目前特徵／狀態風險／半局Q與策略流程，先另存完整基準；B另立換投相對續投的連續收益分支，WPA主目標、RE24次目標；C為A狀態／風險與B時間前推增益分數的單向整合。與原Q差作比較，不能只重做換投後結果預測，不能把正WPA或pseudo-outcome當真實決策正確標籤；不只使用實際換投案例。

順序：16.9.1凍結A與B策略／母體／共同半局末／後續自然調度／實務門檻契約；16.9.2雙行動與時間安全結果帳本；16.9.3補16.8尚未解決的相容overlap目標、joint人選／觀測加權及rolling-origin cross-fitting；16.9.4限定一種正則化DR-learner等B候選與連續收益；16.9.5條件分層／規則／年度穩定性／未測可用性敏感度；16.9.6 A／B／C共同案例消融，C只接前推分數；16.9.7同目標Direct／SNIPS／DR策略價值及相依區間／負擔／穩健性；16.9.8研究燈號、版本選擇與17資格覆核。

里程碑：16.9.4能初看B數值，16.9.6看額外增益，16.9.7看策略收益，16.9.8才交付研究燈號與資格結論。無增益可保留A／B研究分支；17是否能進仍由正式收益、支持與可用性契約決定，不能把新增項目done當通過。17依賴加16.9.8；19補同場WPA實際換投／研究提示及來源版本，20沿原燈號結合收益／支持而非另造總分；18、21及22順序保留。

防洩漏要求寫入各Slice acceptance：整場分組、只用過去訓練與校準、跨標籤窗口排除、上游Plus／WE／RE同時點安全；B的當筆／同場結果不得回流C，禁止A／B互造真實標籤／自我驗證。2021–2023開發、2024重用診斷、2025共同封存；不允許A／B／C各自反覆開封測試挑贏家。名義池可持續做假設依賴研究，未知熱身／健康及整場牛棚成本仍明列，不能宣稱單次真實正確率。

同步PROJECT_TRACKER.json→export_pitcher_decision_plan.py→PROJECT_TRACKER.md／交接自動表；Lab完整Slice清單與下一步表同步。既有16.8樣本、研究manifest及歷史進度60/66保留；export_decision_revision.py的update／audit含當時66項斷言，是歷史發布器，不可原位重跑覆寫新74項規劃或當成當前進度audit。這輪使用規劃／JSON／依賴圖與凍結資料hash一致性檢查，不重跑舊模型或全量研究audit。

本輪規劃檢查通過：74個唯一ID、60 done、8個新planned、依賴無循環／缺失、16.8.4→16.9.1–8→17順序及產生文件／snapshot一致；其他專案與既有done Slice內容hash未變，16.8樣本／manifest及原正式摘要hash未變，UTF-8與git diff --check通過。未執行畫面驗收。

## 2026-11-21：16.8.1–16.8.4依序修訂完成（研究完成快照）

使用者授權依前輪四個順序調整。另版`decision_revision_v1/`，四子項工作完成，進度60/66；17–21未開始、2025封存，正式效益／推薦／17資格仍false，未commit/push。既有dirty工作樹保留，不操作browser／UI server，畫面待使用者本人驗收。新Lab入口`/lab/decision-support#decision-revision`。

本輪來源驗證：13項相關Python測試、direct vue-tsc、UTF-8／嚴格JSON／git diff --check通過；最終audit亦核對snapshot與60/66 tracker，重新呼叫freeze可驗證最初協定及最終實作manifest而不覆寫既有panel。這些不等於人工畫面驗收。

16.8.1固定原16.7 ordered decision IDs：2022／23／24分別19793／20493／19805點，不依新模型／結果刪點。完整m.NUM／m.CAT、缺失、base×outs、量測成熟度×pitch_band、負荷×狀態年齡及池快照年齡×球數；除補值矩之外，保留原先只在有效量測者計算的數值SMD，避免補值稀釋失衡。原比較與原OPE留版。

16.8.2四年共4308550個自身actor請求；每位名義候補、現任與實際池外actor重建嚴格早於anchor的同角色／同Plus版本近三次閉合相對Stuff／Location／球速、資料年齡、手別／三次登板球路。第一個預定棒次使用原過去棒次預測，絕不讀actual next batter；打者對手別能力回既有預測率，類型強度50再BvP強度20收縮、保留n。候補不借現任live資料，熱身／醫療未知。2024名義候補928422列：近期Stuff779320（83.94%）、Location779416（83.95%）、預定相性732915（78.94%）、自身BvP399395（43.02%）。列是option×decision，不是獨立人數。

固定v1 fit games／自然cap100000／labels／HGB架構，base／+quality／+matchup；12個新增Q擬合（2新增群×WPA/RE×3fold），6個舊bounded Q重用且預測逐列重現。2022／23平均WPA MSE依序.0119993133／.0120038905／.0120057967，選base。2024全部已知137715例：WPA MSE .0109599028／.0109612782／.0109601973；RE MSE .95519527／.95503765／.95502578；新增群配對200次比賽×投手固定模型95%區間皆跨0。原模型保留，不把補資料等同增益。

16.8.3只在2022／23固定ridge .1/.01/.001選擇，選.01。每個年度／角色／情境兩行動組都對齊同一overlap-pooled矩目標，使用當年歷史A/X、不看Y，屬transductive回溯熵平衡，不能稱可部署前推傾向機率。2024完整最大SMD：SP局間IPW .190251／overlap .154275→校準 .004634；SP局中 .205064／.155010→.002190；RP局中 .182858／.176913→.004085。IPW最大值增加是本輪加入交互作用，不是母體改變。校準兩臂ESS依序1425／2068、1284／3909、873／2842，三年9組均過已測SMD<=.1、ESS>=500及平均1後maxweight<=20。不能推論未測混雜已消失。

16.8.4建歷史shadow_YEAR.parquet，分開保存風險提醒、Q條件差、候補自身coverage、readiness unknown、實際事後終點；2024固定支持19805點中風險提醒686、Q差正11011，允許推薦0。案例按提醒／未提醒MD5各前六，非依收益挑選。頁面包含年份／相同評估母體切換、完整SMD/ESS、Q消融區間、coverage、固定12案例。這是回溯研究儀表板，前瞻append-only仍待21。

重現：`build_decision_revision.py freeze`→prepare2021..24→train2022/23→select→train2024與balance2024→`export_decision_revision.py build`→update→export_pitcher_decision_plan→sync_project_tracker→audit。初版每組Python rolling過慢停止，SQL窗口修復與原code/protocol存attempt0_unsegmented；只用補值矩的初版balance摘要／code存attempt1_imputed_benchmark，加入有效值SMD後從同權重重算開發年選擇，選項未變。最終manifest保存最終code／產物及attempts。資料audit核對19原輸入hash、127原正式產物、四年actor clocks、相同panel ID／順序、baseline重現、權重ESS與逐欄最大值；零時點違規。下一步需要與新overlap目標相容的joint人選／觀測加權與收益驗證、未測實際可用性／敏感度，而非把新權重直接塞進原DR。收益資格false，不能自行開封17／2025。

## 16.6平衡基準更正與診斷（2026-11-21）

使用者詢問無法落地、SMD與特徵雜訊。本輪核對發現16.6呼叫舊balance.diagnostics，只檢查CORE／STATE／FULLCAT，漏列新預定打者輸入。新增`audit_decision_balance_extension.py`與sample `petehub_pitcher_decision_balance_extension_v1.json`，以原evaluation ledger、相同權重補齊全m.NUM／m.CAT及缺失旗標，保留舊凍結檔與OPE。2024 RP局中IPW最大SMD完整值0.182858（forecast1_nonout），舊清單0.144945；overlap完整0.176913，舊0.121065。SP最大值不變。Lab正式表使用補充值，snapshot新增balanceExtension。這是診斷欄位覆蓋修正，非新增訓練或重新挑選母體，研究進度仍56/62、收益及17資格false。

另外確認新舊SMD不能直接接成趨勢：15.4overlap主要分母24243／70226／12134，16.6共同人選支持後6810／7817／5178，之前回報亦混用overlap與IPW。2024部分欄位加權反而變差，如SP局中空壘0.130→0.181，RP狀態量測缺失0.046→0.145。模型校準好不保證加權平衡；需要同案例／同基準的消融與直接平衡診斷，不能只靠增加特徵或刪最大SMD欄位。

2026-11-21 競賽PDF參考評估時的欄位勘誤：目前四群為A球質、B位置／控球代理、C對手接觸、D負荷／恢復壓力；下一打者與相性是另外的資訊，不能混稱「下一打者D」。15.4凍結source／protocol中該文字對應有誤，原產物保留，不靜默改hash。共同截點已有load_relative與個人負荷參考，仍未完成四群顏色／持續性／價值及人選／半局終點的整合覆核；下一打者另外需要時點安全的預定打線重建。9個SMD拒絕來自固定特徵的數值計算，未因這項文字勘誤變更；不能把D負荷資料全說成缺失。本輪只讀取使用者競賽PDF及參考文獻、評估可能修訂，不新增Slice、不重訓、不進16或開封2025。

2026-11-21 11:12 開發服務恢復：使用者回報 `/lab/decision-support` 顯示 `IPC connection closed`，現有 `frontend/.logs/nuxt-recovery-20261115.out.log` 亦有相同錯誤。原3000服務PID33704（11/15啟動）及已確認所屬Nuxt／esbuild子程序停止，原位重啟同專案同3000服務PID45524；另一專案3001未動。新日誌 `frontend/.logs/nuxt-recovery-20261121-111159.out.log`／`.err.log`。HTTP未登入請求正常導向 `/login?redirect=/lab/decision-support`，最終200且未見IPC錯誤；這不是已登入研究頁或畫面驗收。未操作browser、未建立替代帳號／UI server，未改研究或頁面源碼；請使用者原瀏覽器重新整理確認。

## 2026-11-21：16.4–16.7正式資格與名義策略診斷完成（最新）

本輪source-only完成：133項Decision Python測試、一次direct vue-tsc、UTF-8／嚴格JSON／git diff --check通過。新audit核對1699份先前產物、182份16.3產物及127份本輪最終／留版檔，四年546880共同邊界、33個最終fit，標籤時鐘、實際actor、候選時鐘、joint mass和1、未知保留、三出局、split時間、OPE點估計重算與56/62 tracker／snapshot一致。formal_efficacy_passed及slice17_entry_allowed仍false，UI由使用者驗收。既有HGB風險base/full的同角色已知母體配對Brier差區間兩者皆跨0，與僅球數／LI的AUC對照分開閱讀。

使用者授權完成16.4–16.7。四子項及16主項研究工作結案，進度56/62；formal_efficacy_passed=false、slice17_entry_allowed=false、推薦／個別排名false，17–21仍planned、2025封存，未commit/push。本輪估計版本為名義支持池的單次干預，之後回歷史自然調度到半局末；與原15.4確認熱身／健康／多燈／價值策略不同，原策略仍未識別。不能將研究工作done當作模型／推薦晉升。

`build_decision_formal_evaluation.py`（revision3）與`evaluate_decision_formal.py`，資料`decision_formal_evaluation_v1/`；四年共同anchor重新接actual half endpoint、候選早於anchor的快照與自身RP能力／72h／休息，排除已進場投手。所有半局play納入，三出局殘壘歸零，零球／跑者及未知旗標保存。2021H1缺WE／RE研究參考，從整個共同訓練窗口排除，以免研究參考暖機被學成一般缺失。歷史logN固定cap200、actor／候選N有界，原尺度半局Q作同樣本對照，無2024參數選擇。

33個最終模型：每fold4個role/phase行動HGB、池歸屬HGB、半局觀測HGB（單類回Laplace常數）、conditional softmax choice、raw/bounded各WPA／RE半局Q，共11×3。fit整場80/20、跨界排除、Q fit自然cap100000；choiceL2=.01，所有前處理與晚期cal只過去。初輪candidateN未一致cap與2021參考暖機修訂，source／protocol／試fit分存attempt0_choice_count_scope、attempt1_reference_warmup；回放過寬及類別adapter／初始化競態修訂存在attempt2_replay_width、attempt3_balance_category_adapter。這些不是獨立模型增益證據。

16.5風險沿15.5 full輔助run模型；球數／共同局面LI用過去cal90百分位，三者同持續性／同隊冷卻但實際提醒負擔不同。AUC限同可觀測續投PA，PPV不等於策略合理率。策略是單個index做選擇後沿歷史行為；沒有重寫整場、後續調度不是16.3留局末。主要SP全部及RP局中short_profile；過去cell>=10各action、e∈[.05,.95]、g>=.1、至少2個自身n>=30／開發期selected>=20／joint>=.005人選才進共同支持。每個policy的q為支持池uniform，人選未知可用性是一項尚未驗證假設。

機率(1-e)+e*m*sum(c)+e*(1-m)=1，包括池外殘餘；OPE用actual joint与g，未知標籤無殘差。Direct／SNIPS／DR對續投及風險對歷史教練機制另報，200次game×outgoing-pitcher配對multinomial區間、caps10/20/50與replacement價值±.005／.01偏移。固定nuisance、沒有完整重訓或多重比較保證；原fold共同residual平移與新replacement偏移都不是正式隱藏混雜界。

2022共同支持19793點／風險換投點560；DR對續投0.01134pp、區間[-0.26683, 0.25179]。名義主要平衡pass=False。

2023共同支持20493點／風險換投點665；DR對續投-0.13451pp、區間[-0.60599, 0.15938]。名義主要平衡pass=False。

2024共同支持19805點／風險換投點686；DR對續投0.11458pp、區間[-0.17798, 0.35124]。名義主要平衡pass=False。

摘要`petehub_pitcher_decision_formal_evaluation_v1.json`、audit另存；Lab#formal-evaluation，畫面待使用者驗收。重跑依序build freeze→prepare2021..24→train2022..24；evaluate --freeze一次後再分年evaluate；export build→update→docs→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit。凍結版本改動須另版或明確留attempt，不能重跑舊16.3狀態audit覆寫新進度。

## 2026-11-21：共用技能完成與正式Slice16啟動（最新）

來源檢查完成：四項技能quick_validate、metadata／UTF-8與參考連結，半局標籤時鐘／空值／三出局終止／manifest對帳，tracker51/62與前端formalReviewStart快照一致；direct vue-tsc通過。型別檢查發現上一輪時間軸shadow欄位誤用decision_id，已修正成既有decisionId並通過重查。研究圖表顯示契約補共用實作索引，修正Whiff%方向需按投打角色判定的文字。人工畫面仍待使用者驗收。

使用者授權建立四項共用skill及開啟16主項。`.codex/skills/`新增research-display、research-evaluation、ingame-integration、data-operations四個petehub命名技能，包含agents/openai.yaml，display另有chart/table參考。AGENTS及AGENT_WORKFLOW已接技能入口，.gitignore放行新技能版控。排行榜／圖表沿現有共用PR／色階／DataTable及canonical display contract，沒有全站畫面遷移；既有四個Ballpark技能繼續各自適用。四項quick_validate通過。

正式16主項延續in_progress，新增16.4–16.7四子項，進度51/62，16.4進行中。`prepare_decision_formal_review.py`及`data/research/decision_formal_review_v1/`已凍結來源與半局標籤。2024共138074共同截點、137715可觀測半局結果、111210在實際第一投手留到半局末的actor檢查相容，26505例期間有actor變動。這是觀測後續策略結果；不能直接用全部標籤驗證16.3留同投手模擬。採凍結2024WE／RE，三出局殘壘歸零，未觀測仍空值，半局標籤時鐘晚於anchor。此資料目前只2024診斷，正式跨年前推標籤及缺值／獨立跑者事件驗證仍待16.4續作。

16.4下一步以開發年修訂自然累積歷史N的有界表示，重新驗證範圍。16.5固定風險提醒及策略比較基準／名義人選與後續策略，16.6聯合行動人選傾向／後續行為與平衡支持，16.7相容direct／SNIPS／DR及群聚／未觀測混雜敏感度。正式效益尚未估計、推薦關閉、2025封存，17–21未開始。原1699+182研究產物及16.3摘要留版；其舊audit含51/58狀態斷言，是當時快照，不能在新tracker原位重跑為當前進度。上次已push ed29935，本輪修改尚未commit/push。

## 2026-11-21：16.1–16.3探索回測完成（最新）

使用者明確授權探索性16.1–16.3。新增三子項，進度 **51/58**，16主項仍in_progress（原正式direct／SNIPS／DR效益未完成），17–21未開始、2025封存，未commit／push。此前把正式效益資格與探索回測綁在一起過嚴，本輪另立協定放行探索，不改原15.4契約／失敗門檻、原模型或正式多燈；推薦／人選排名仍false，畫面驗收由使用者。

16.1：沿15.5兩角色下一PA失分模型，整合全部共同截點並採SP-to-RP同隊2PA冷卻，同半局／登板兩相鄰PA、一登板一次。2022–24全母體回放，沒有早局刪除或依實際換投／標籤挑點。2024共138074點／2427場，2748提醒、1172前三局、2506可觀測／242未知，觀測失分987／2506；同邊界208、提前1–2PA且600秒內288。這是既有合法cohort對應，非全部官方事件召回或正確率；未知不算誤報，尚未套正式四燈／替代收益門檻。合併後數量恰與分角色相同，不宣稱新冷卻降低提醒。歷史不因提醒而改寫，不是反事實整場路徑。

16.2：2021–24共同截點重建actual actor（續投與實際RP接任）觀測標籤，不編碼事後身分。候補池連嚴格先前名義快照，去除已進場及現任；自身ASOF角色九類能力／手別、72／120小時用球、距上球時間、最近三次同Plus量測版本已閉合登板的相對Stuff／Location／球速與資料年齡。候補當場PE／狀態保持NaN，不借現任；熱身／健康未知。首三棒僅由過去已完成棒次預測，不使用actual next batter。observed標籤需單一actor、organic PA起點不早於anchor、終點不晚於game-close且初始局面一致；官方第三出局殘壘轉半局終止post_base=0後才檢查守恆。2024可觀測137539例，其中自身歷史支持131742例。

六個新橋接擬合（base/rich×三前推年），整場80/20 fit/cal、跨界場排除、fit自然cap60000、HGB7葉60/L2=10、cal溫度；前推2022/23平均LL base=1.513550662、rich=1.513541286，依凍結最低平均LL排序選rich，微小差距不稱顯著增益。2024重用診斷；LL與AUC是含actual entries的新cohort，不與15.5原投手續投作純模型比較。

固定MD5前32場全部1791邊界，1517可估／274拒絕；39提醒中37可估、11有半局模擬支持。完整名義支持池：下一PA支持697／半局支持628；半局方向{'uncertain_or_unsupported': 1417, 'pool_higher': 63, 'continue_higher': 37}。個別點不代表獨立決策、不能相加成季效益。

16.3：uniform own-history-supported nominal RP、至少2人；256共同路徑、MAX32PA、兩臂皆選定投手留半局。第一PA用選定橋接，後續base且清空live PE／狀態，球數取訓練role×outcome分布；下PA休息回訓練局中現任中位數，不把入場前休息延續。前三棒後回先前UTC日聯盟先驗，WE／RE及轉移只前年度訓練。未模擬IBB／獨立跑者事件、後續教練行為或牛棚長期成本，非原15.4共同後續行為策略估計。unsupported最大類別質量>.01、任何路徑外推或截尾則未知；MC95只含模擬誤差、不含模型／因果不確定。群聚案例平均僅描述；休息>=24h、72h<=40球與未選用模型的共同支持敏感度另列。

`decision_exploratory_v1/`含全部逐點回放、own-actor標籤／32場options、六模型／split／排序、56批場景與排除、匯總、32場官方WE/WPA曲線及實際換投／影子提醒。共同anchor重新計WE與過去預定打者；實際事件圖層是事後描述。原1699檔hash留版。attempt0保存初稿型別／慢回放；attempt1保存未正規化第三出局殘壘的錯誤篩樣本、試算模型／場景及協定，不參與最終結果。正式SMD未重估；SNIPS／DR缺共同人選／可用性機率及後續策略支持，明列未估計，不能稱效益通過。

摘要`petehub_pitcher_decision_exploratory_v1.json`，audit另存；Lab `/lab/decision-support#exploratory-replay`。重現：先核對舊hash及protocol，build_decision_exploratory.py freeze→replay2022/23/24→prepare2021–24→train2022/23→select（必須先於2024新模型；既有版本不可原位重選）→train2024→scenarios --batch0..55；export_decision_exploratory.py build→traces→update→docs→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_exploratory.py。全部source-only，沒有browser／截圖／DOM或替代UI server。

## 2026-11-21：15.5.1–15.5.4預測修訂研究完成（歷史版本）

使用者授權完成15.5.1–15.5.4。新增四子項，進度 **48/55**（此前44/51），16增加15.5.4依賴且仍planned；16–21未開始、2025封存，不commit/push、不改原PA／xWPA／燈號或啟用推薦。原1556份產物（含15.4）留版。D負荷／恢復字典勘誤已明定，下一打者是另一資訊群，不修改舊凍結source/hash。

15.5.1/2：四年546880個共同截點，建立PA版PE代理（固定事件權重＋最後一球前球數＋已知EV）、最近1/2/3完整PA、3PA變化、部分累積與coverage、揮空／每PA強擊球及prefix好球份額。非原論文精確重現、不稱疲勞。接觸缺EV與IBB等留未知、打斷近期窗；無接觸不是缺EV。FF僅四縫線，最後已完成PA FF均值對截點前prefix及進場前最近50有FF PA參考；個人PE同樣進場前最近50、至少10才有均值，沒有全場未來平均或最終登板長度選取。

下三棒由先前已完成官方PA依9棒次循環的最近已出現球員推估，包括零球／IBB，不使用事後首發表或實際下一PA打者。未知首輪／代打保留不確定，身分吻合度只事後盤點，不篩樣本。歷史打者九結果ASOF、收縮20到前一UTC日已完成PA聯盟先驗，無日參考僅Laplace1未資訊先驗。身分／能力／聯盟時鐘、PE prefix／entry參考各保留。標籤只在原投手續投、下一完整organic PA同一physical actor且開始不早於anchor、結束不晚於gameclose時有值；換下者未知，不借接任結果。輔助失分是PA期間比分增量，不是anchor-to-half WPA。

15.5.3：SP/RP各三年前推，主要九類PA每折HGBbase/PE/full及linear_full/RF_full五模型；輔助run每折HGBbase/full兩模型，共30+12=42。整場80/20分fit/cal，跨界場排除；取已觀測標籤，自然抽樣fit最多60000、所有設定同一fit，補值／尺度只fit；late-cal溫度[.5,3]。HGB7葉60、線性L2alpha.001/100iter、RF100棵depth8/minleaf100/maxfeatures.7固定，無超參數搜尋。2022/23依失敗fold數再平均LL排序，選設定但不保證支持；selection/guard早於2024新輸出，2024已被過去研究看過，只診斷，不稱新獨立測試。

15.5.4：主要SP全部、RP局中short_profile（entry歷史）固定；九類LL、nonout Brier／AUC／校準及game×pitcher300次配對區間。輔助run風險在全部角色risk set回放，cal全部邊界風險90百分位取門檻（非依未來觀測／實際換投）；同半局登板連續兩PA、一登板一次、角色流內同隊2PA冷卻，沒有SP-to-RP全域整合。早局保留，未知警示後續另列，不算誤報；實際事件只既有合法母體，同邊界與提前1–2PA/600秒分開，非策略效益。RP另在同paired monitoring案例對照原15.3二元預測，訓練樣本／任務不同，不能當純演算法對照。舊十球任務不改、不參與排序。

研究排序：SP=hgb_full, development_support=True; RP=hgb_full, development_support=True。完整數值在摘要primary2024與folds，不挑2024其他較好模型回頭改選。沒有重訓行動傾向或重算權重，原15.4三年9項SMD拒絕保留，沒有因預測增益自動進16；共同截點四群／價值回放、人選聯合支持／實際可用性及同半局終點／共同後續策略仍需另行修訂。

新來源資料`decision_pe_features_v1/`、協定／42模型／split／逐點機率／排序／guard／風險回放`decision_pe_models_v1/`；摘要`petehub_pitcher_decision_pe_revision_v1.json`，audit另存。Lab#pe-revision，畫面使用者驗收。重跑先核對原hash，build_decision_pe_features.py cache各年→references→prepare各年；build_decision_pe_models.py freeze→train/evaluate2022/23各role→select→guard→train/evaluate2024→finish；export_decision_pe_revision.py build/finish→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_pe_revision.py。不能靜默改已凍結source／資料／排序。

2024結果：SP有92010個已觀測原投手PA，九類LL HGBbase1.512046→full1.504205，Δ=-.007842、game×pitcher探索性95%[-.009245,-.006551]，非出局AUC .52550→.53126；RP主要局中短型有10534個已觀測PA，LL1.527521→1.514653，Δ=-.012867、[-.017891,-.007990]，AUC .51905→.53162。完整HGB在兩角色2022/23開發及2024診斷均過新增PA預測條件；這些年度已被研究使用，不是全新確認。只加PE：SPΔLL-.000187、[-.000695,.000324]，RP+.000197、[-.001520,.001810]，皆跨0，未支持穩定獨立增益。完整RF有部分增益但不優於完整HGB，不能只因競賽用RF就換模型。完整群同時加個人參考／打線，尚不能歸因單一欄。

輔助PA期間失分：SP完整AUC .79052對基準.78616、Brier .068542對.068575，Δ區間[-.000082,.000015]；RP主要完整AUC .78919對.78681、Brier .105564對.105699，[-.000355,.000106]。Brier增益皆跨0，不能稱失分提醒已證實更有效，更不能比較此AUC與非出局.53為同目標改善。RP同6653個舊配對監測案例：原15.3非出局AUC .51671／Brier .215476，完整九類導出AUC .53918／Brier .214858，Brier差區間[-.001551,.000297]跨0；訓練任務／母體不同，僅補充對照。

2024角色全部母體完整HGB研究風險提醒：SP1939（後續可觀測1837／未知102、觀測PPV36.85%、前三局1152、同邊界85／提前1–2PA且600s內131）；RP809（669／140、PPV46.34%、前三局20、同邊界123／提前157）。這是PA期間失分研究提醒，並未套正式多燈／替代價值／實際可用性全門檻，不能稱新增1939／809次可用換投建議。提醒分母是角色全部母體，RP主要預測表是局中短型，不能混用。早期風險亦不等於疲勞；未知不算誤報，時間配對不證明合理或因果效益。

source-only完成：94項Decision Python測試、一次direct vue-tsc、frontend／backend及修改docs UTF-8、嚴格JSON通過。`petehub_pitcher_decision_pe_revision_audit_v1.json`核對1556份舊產物及98份新產物（15資料／83模型研究檔，非獨立樣本）、四年所有時鐘／actor／標籤／coverage及抽樣直接PE／個人／棒次重建、42個相同樣本fit與直接機率、每fold選中模型區間重算、所有run門檻由過去cal重算、2024前selection／guard、48/55與16未開始。原SMD／多燈／策略及畫面未宣稱通過；畫面待使用者。

## 2026-11-21：15.4凍結前推與16資格覆核完成（歷史版本）

使用者授權下一步15.4，本輪完成 **44/51**，16–21仍planned。15.4研究交付完成但16進入資格=False；沒有執行16、訓練新模型、產生新策略收益／推薦、開封2025、commit/push或瀏覽器／畫面驗收。原1546份產物（含15.3留版）按manifest核對保留。

15.4協定`decision_entry_review_v1/protocol.json`在這輪重算前凍結source／既有manifest／特徵／母體／模型／門檻／權重及16策略終點。SP沿15.2 hgb_full、兩phase分開；RP沿15.3 history_enriched、主要within_inning short_profile，其餘固定subset敏感度。沒有改選或重新擬合，2024早已診斷、15.3亦曾修正標籤，本輪不是獨立確認。2022/23/24共72個平衡結果（非模型數）、9個主要phase/year門檻，通過0/9。全部逐點覆核414,962，初步支持318,669，通過所有研究／實作資格0；不能把初步支持當有效建議數。

門檻沿既有SMD≤.1、兩臂ESS≥500、ECE≤.03、無fit警告，兩個開發年度與2024均過才取得比較資格。主要overlap及次要IPW分列不同estimand。新ledger只用當時已知母體、過去cell與有效機率作initial_support；年度／開發資格及review_rejection是回溯研究稽核，非當時可知訊號。實際換投／未來Y／觀測狀態不入資格判斷；不把被換下標籤補正常。

六個RP主要條件結果（兩目標×三年）增加300次game×pitcher pigeonhole配對Brier差95%區間；只針對固定模型、有觀測結果與各自過去常數，不含重訓不確定性、不解決選擇偏差，屬探索性邊際區間，不作多重比較保證。逐年覆蓋、缺失原因、g≥.1加權／最壞界限及odds情境重算保留。

16五道資格：前推比較、多燈預測支持、共同時點四群／價值／持續性回放、人選聯合支持與實際可用性、同半局終點及共同後續策略；目前均未取得通過。共同比較時點沒有可借用的未來打者D，原較晚時點xWPA／候選行為不能直接代入。這些是實作／識別缺口，不是調高門檻到沒建議，也不能用換分類器直接補齊。

16候選策略契約：同一合法index boundary比較續投與既有兩紅含A/B、成熟度、fresh-block持續性及14.2價值／合法／可用性等全門檻觸發換投；接任從當時合法、有自身歷史／聯合機率支持且確認可用的名義RP等機率抽樣，沒有支持或關鍵未知則abstain，不作最佳人選排名。兩臂後續用相同版本調度策略。主要終點守方WE(同當前／即將開始半局自然終點)-WE(anchor)，次要RE(anchor)-失分-RE(同終點)，納入所有中間play／IBB／跑壘與吸收終局；原nonout／十球偏離不替代策略收益。這是待實作的feasibility契約，沒有計算值。16才可在資格過後做direct／SNIPS／DR、相同joint支持及群聚區間／敏感度。

下一步先另立修訂協定處理拒絕清單，不自動跳16或以15.4done當授權。新產物`data/research/decision_entry_review_v1/`、摘要`data/sample/petehub_pitcher_decision_entry_review_v1.json`、audit另存；Lab#entry-review及規劃總覽同步。重跑先核對協定與原hash：build_decision_entry_review.py freeze→review --year2022/23/24→finish；export_decision_entry_review.py build/finish→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_entry_review.py。原產物及source不得靜默改。

主要結果：三年9個門檻全僅因balance_smd拒絕，ESS／ECE／fit warning均未觸發。2024 SP局間SMD.195083、局中.147563，RP局中短型.133375。2024條件Brier差（模型−自身常數）next_pa=-.000131、game×pitcher探索性95%[-.000564,.000298]；future_ten=-.018860、[-.045809,.005029]。2022/23兩任務區間亦皆跨0，不能確認穩定增益，更不能稱策略有效。2024已被看過，不是新獨立測試。

source-only完成：86項Decision Python測試、direct vue-tsc（新表達式語法修正後通過）、frontend／backend及修改docs UTF-8、嚴格JSON檢查通過。`petehub_pitcher_decision_entry_review_audit_v1.json`核對1546份既有產物與10份新產物、72平衡列及6個群聚區間重算、36個既有模型任務的抽樣直接機率、所有414962邊界／互斥拒絕分母、initial_support不借用行動或未來標籤、44/51及16–21維持planned；0新模型、0策略估值。資料稽核通過不代表SMD／策略／畫面通過，畫面仍待使用者。

## 2026-11-21：15.3 RP目標與受限母體研究完成（歷史版本）

使用者本輪只要求完成15.3，現 **43/51**；15.4／16–21維持planned。2025封存，沒有新推薦、改燈號、重跑xWPA、commit/push或瀏覽器／畫面驗收。15.1–15.2及更早協定／資料／模型／源碼留版。

進場前最近10次已結束RP登板，至少5次，歷史BF中位≤4且球數中位≤20為short_profile，其餘extended_profile，不足history_unknown。全體、已知歷史、短型、延長型、短型相對BF及球數≤1.5共5固定母體；主要局中short_profile在擬合前指定，不按2024或本場最終登板長度挑選。所有特徵沿15.1共同截點；不借用截點後打者或較晚狀態。

原投手next_pa目標：下一個完整自然PA的非出局（K／other_out為0，其他來源自然類別為1），同一實體投手且開始不早於anchor，並非xWPA或純安打率。future_ten：第一個完整位於anchor後的固定十球塊，預期編號ceil(當前session已投球數/10)，不跳過未量測的塊找較晚完整者；Stuff殘差≤-5或速度≤-.5或Location≤-5。缺任一量測則未知，不是已確認生理疲勞。換下者兩任務均未知，不能接接任者成績。監測為同已知球塊首個邊界，無完整塊時每登板首個起始機會；另報全部邊界與唯一未來球塊，不能把重複預測當獨立證據。

2024 RP全部共同截點邊界41,447、配對監測24,385。主要局中短型監測：next_pa 6653/7589 (87.67%); future_ten 639/7589 (8.42%)。兩種標籤含義不同，只與各自過去常數基準比較，不能跨標籤Brier判斷改善。

固定HGB自然抽樣及late-time Platt，兩phase×3前推年×(action、2觀測、2條件結果)共30任務產物，其中HGB27、預先稀少任務常數退路3。每個任務按整場時間80/20 fit/cal，嚴格早於次年驗證。conditional outcome只用R=1；observation用全部監測。protocol與confirmation_guard均在2024前留版，沒有超參數或母體挑選；2024已被前輪診斷使用，不稱全新獨立測試。

revision2修正紀錄：首次將來源raw事件錯當分組名稱，已知nextPA標籤全為1；source／protocol／資料／30任務產物／2024診斷完整封存attempt0_label_mapping。新增原始事件映射測試、按既有preparation事件與出局數規則修正後全重跑，未改母體、特徵、模型或門檻。修正版guard早於修正版2024，但2024已被診斷，不能稱獨立確認。

2024主要母體條件結果：next_pa Brier常數.215607→模型.215476，AUC.516710、ECE.013839，區分力弱；future_ten .228187→.209327，AUC.673089、ECE.037353，只限639個已觀測結果，沒有群聚區間支持晉升。2022主要PA模型Brier反而略差、2023略好，不能宣稱穩定提升。十球觀測權重g≥.1只留444例，ESS356.7；6950未知使最壞全母體界限2.93%–94.51%，odds假設情境26.18%／38.01%／51.62%。PA未知936，最壞界限27.54%–39.87%。固定母體所有2024新模型overlap皆未過完整門檻，不以較接近.1者回頭改主要母體。主要新舊SMD .133375／.131053，未顯示改善；主要失衡仍投手K能力、左右投及狀態量測缺失。

主要2024局中短型歷史、overlap，新增歷史模型最大絕對SMD=0.133375，換投ESS=1407.5、續投ESS=5622.3、ECE=0.013688，完整診斷門檻未通過。新舊15.2行動模型在同一subset、同一豐富基準含新增歷史欄位對照；完整矩陣有2022/23/24、5母體、2phase、2模型、2權重，不依2024改選或宣稱因果策略有效。

缺失敏感度包含g≥.1的逆觀測加權（caps無／10／20／50）、最壞情況界限、未知者預測odds×.5／1／2總體情境。所有原未知Y仍NaN，情境數值不回填、不進訓練，不能用觀測模型宣稱已解決非隨機缺失或換下後反事實。資料／模型證據`data/research/decision_rp_targets_v1/`，摘要`data/sample/petehub_pitcher_decision_rp_targets_v1.json`，source audit另存。Lab新增#rp-target-research，手動畫面驗收由使用者進行。

下一步15.4需據固定母體、平衡／校準／ESS與拒絕原因作凍結覆核，明定16策略與終點；工作完成不等於獲准啟用推薦。沒有支持時維持研究／未知。重跑先核對舊manifest與新protocol：build_decision_rp_targets.py prepare --year2021..24→freeze→train2022/23各phase→export_decision_rp_targets.py guard→train2024→evaluate→export build/finish→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_rp_targets.py。不可靜默覆寫已凍結研究產物。

本輪source-only驗證：81項Decision Python測試、一次direct vue-tsc、frontend／backend UTF-8與修改docs UTF-8、嚴格JSON檢查通過。`petehub_pitcher_decision_rp_targets_audit_v1.json`核對1365份既有產物未變、新181份產物（含失敗留版，非獨立樣本）、四年共同RP分母、進場前歷史抽查、來源PA事件獨立重建、後續球塊時鐘／換下缺值、30任務split與直接機率、固定主要母體平衡及缺失情境重算、43/51與15.4／16–21未開始。source checks不代表平衡、策略或畫面通過；畫面驗收待使用者。

## 2026-11-19：15.1–15.2共同時點與平衡修訂完成（歷史版本）

使用者要求改規劃並開始15.1–15.2。新增15.1–15.4四子項，進度由40/47改為 **42/51**；15.1／15.2完成研究工作，平衡門檻仍未過。15.3 RP觀測任務／母體、15.4凍結前推覆核planned，16增加15.4依賴；不自動開始15.3、16或開封2025、不commit/push、不開browser/server。原研究產物與源碼全部留版。

15.1：共同截點＝前一個全場已完成play結束+1ms，必須嚴格早於原官方行動時間、現任已進場及局面可重建。546930點中排除50個時點不能嚴格確認的點，留546880（2021 131918、2022 137323、2023 139565、2024 138074）。這仍繼承原回溯合法／身分／完整play母體，不是部署覆蓋或真實教練思考時點。

所有球數、BF、72/120h其他場用球、角色能力、當前原因區段均ASOF重取；個人負荷中位數固定進場前，避免把現任整段當過去。累積pitcher／game clocks相減處理同場與跨場負荷。局間以已知比分及規定壘包重建，局中沿前play出局／壘包；未來打者身分／能力及舊時點WE/LI不沿用。牛棚採截點前最近名義RP快照，扣除截點前已登板者並保留年齡／未知，非完整active／熱身／醫療資訊。不能只改decision_at沿用舊欄位。

2024 RP共同截點到舊時點的中位間隔，局間續投132.6秒／換投91.9秒；局中續投27.9秒／換投61.5秒。差異方向依情境變動，需把局間／局中分開；不能將其直接稱成疲勞或斷言造成多少舊偏差。保留原官方時間與所有排除對帳。

原15 RP監測19115例，缺16630：當下換投4641、後續投球機會不足10553、量測／參考不足1267、原支持範圍外142、區段／session缺口27。有量測2485。分類以舊15目標為準，只作事後稽核，不入模型；不足機會包含稍後換下／原固定區段要10–19球等，不等同資料缺檔或生理疲勞。SP缺16828另列1812／6244／2883／5730／159；有量測21259。沒有開始15.3的新RP目標／觀測模型。

15.2：4個固定設定（共同時點HGB、核心樣條logit、完整樣條logit、固定矩條件平衡logit）×兩離場角色×局間/局中×三前推年度，共48模型。學習分段80/20整場時間、所有label早於次年首anchor；僅HGB做late-time Platt，線性模型保留原機率。所有候選以同一豐富數值／缺失／類別基準檢查平衡；核心消融不能刪檢查欄位過關。主目標overlap weights、次目標IPW(.05/.95)，兩母體分開，不以結果挑目標。

只用2022/23前推排序，SP/RP都選hgb_full作最穩定研究對照，但各4個phase/year門檻全未過，沒有取得晉升資格。selection與confirmation_guard在任何2024結果前凍結；2024已用診斷，不稱獨立新測試。2024主要overlap最大SMD：SP局間.195、局中.148；RP局間.255、局中.108，仍均高於.1。新舊時點、分組、欄位與目標不同，不能宣稱比舊15改善多少%。2024部分logit表面較好也不回頭改選。

固定矩條件模型最小化IPW平衡矩加L2、限制150迭代／係數範圍；不是官方CBPS實作、沒有精確平衡保證。共4模型有收斂警告，保留失敗，不加迭代調到2024過。原研究矩陣48模型的重複兩scheme共96結果，不是96個獨立模型。原xWPA／PA模型、名義人選、兩紅、11／0及新0多燈研究候選全部未變；推薦／排名關閉。

留版：15.2首次兩個2022 HGB模型擬合後，IPW診斷遇pandas唯讀mask錯誤；原source/protocol/2模型/機率/split留attempt0_readonly_mask。revision2只複製mask再篩選，模型與門檻／母體／排序不變；沒有2024結果時即修正留版。15.1的源碼／資料協定凍結在15.2模型之前，所有核心源碼不可靜默改。

產物 `data/research/decision_common_clock_v1/`（逐點時點／重取特徵／缺失原因／時鐘快取）及 `decision_balance_revision_v1/`（協定、splits、48模型／機率、排序、guard、結果、manifest）；小型證據 `data/sample/petehub_pitcher_decision_overlap_revision_v1.json`。新Lab#overlap-revision，舊15收進歷史組並保留#overlap-research，規劃表依數字顯示15.1–15.4及依賴。畫面使用者驗收。

接下來依15.3檢查RP目標及受限母體；15.4再凍結完整前推、明定16策略與終點，未達支持不晉升。本輪只完成15.1–15.2，不進後續。方法局限包括未來打者於新截點未知、牛棚快照不完整、歷史選擇、未記錄意圖／健康與觀測缺失，平衡過關也不能直接稱策略有效。

重跑分段：build_decision_common_clock.py cache→prepare/missing_audit --year2021..24→freeze；build_decision_balance_revision.py freeze→train --year2022/23 --role SP/RP→select→confirmation_guard→train --year2024→finish。export_decision_overlap_revision.py build／finish→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_overlap_revision.py。原協定／來源先核對再重跑，新方法另立版本。

本輪source-only完成：75項Decision Python測試、一次direct vue-tsc、frontend／backend及修改docs UTF-8檢查通過；audit核對1205份原產物、160份新產物（24共同時點／136平衡研究，含留版不是獨立樣本），以及ASOF actor／個人參考／牛棚快照時鐘、未觀測標籤維持、每模型直接機率重算、2024之前凍結排序、同分母平衡重算及42/51與未開始15.3–15.4／16。證據 `data/sample/petehub_pitcher_decision_overlap_revision_audit_v1.json`。2024新HGB主要失衡：SP局間跨場72h負荷、局中K能力；RP局間本場球數／牛棚負荷、局中球數／BF。沒有模型／策略晉升或畫面通過宣稱。

## 2026-11-19：Slice15選擇偏差／重疊研究完成（最新）

使用者授權「開始slice15並回報成果」。工作完成 **40/47**，研究結果的平衡門檻未過；不自動進16、不開封2025、不commit/push、不開browser/server或驗收畫面。原969份研究檔、14.2.2–4的112份及凍結源碼／v1與v2燈號均保留；原11預警／0配對及新0有效多燈研究候選不變。

分開四項：P(換投|X)、P(之後有全未來有效量測|X)、P(進入名義RP池|換投,X)、P(該RP|換投且池內,X)。前兩者以固定HGB7/60＋時間內Platt，池內人選以固定L2條件softmax＋時間內temperature。所有輸入只用離場者／候選本人的決策前資訊，incoming ID只作標籤；遊戲closed時鐘作保守label available，2021→22、21–22→23、21–23→24，fit/cal整場時間分開，沒有2025結果。

母體546,930個2021–24回溯合法／身分／已完成play邊界，54,669次換投；恢復原38個實際接任者不在名義池的案例，不再以此結果排除調度傾向。仍繼承回溯身分、法定合法、已完成play、強制換投排除，非部署母體。2021後續量測只有晚季已具凍結正常進程分數，不能直接以全年比率比較。

2024：SP 96,630邊界、4,515換投，主要e∈[.05,.95]且過去分格各行動>=10後14,691（15.2%），換投ESS1943、續投ESS8769、最大絕對SMD0.209；RP 41,457邊界、9,819換投，保留31,196（75.2%），ESS4062／15948、SMD0.296。預先平衡門檻0.1兩角色皆未過，AUC雖SP.948／RP.883不能當正確率或可用因果權重。偏差主項SP為D缺失與投手K/BB能力，RP為出局、資料年齡及壘包。

監測以每完整10球block第一個合法邊界去重，目標anchor>=decision且最多來源後2個編號。SP38,087機會缺16,828（44.2%），RP19,115缺16,630（87.0%）；R=0只代表沒有有效後續量測，future_bad仍NaN。全四群、g>=.1母體SP15016中11244有量測，觀測權重ESS6983／平衡SMD.100附近；RP5271中1424有量測，ESS1002／SMD.147。這仍依賴無法驗證的觀測機制假設。主要R>=.1使1/g<=10，所以10/20/50 cap相同屬預定範圍的必然，不能稱截斷敏感度已證明穩健；調度與候選的cap敏感度另列。

SP兩紅觀測加權未來偏離率63.6%對參考34.5%，差29.1pp，200次比賽×投手重抽樣區間[-4.94,50.69]pp跨0；不是因果效果，也沒晉升。RP在g>=.1及有完整未來量測之後兩紅0例，不強算區間。樣本支持旗標只代表足夠例數算區間，不等於預測支持。固定32場2376原始、1791有調度分數、633過初步重疊；1737可算值中604過初步重疊，但整體平衡仍不通過，不能叫604個有效策略建議。

方法留版：初次fit因nullable Int64在transformer即被拒、沒有成功模型或預測，原source/protocol/split留attempt0_nullable_dtype；revision2只修float/NaN輸入後才擬合。原18模型及結果先封core_manifest（96檔）。診斷後發現兩階段人選分數不能當無條件機率，另凍結pool_mass_v2並加6個RP池歸屬模型，顯式保留池外機率；不改原18模型／原結果，不稱新的獨立2024確認。最終人選機率是P(change)*P(in RP pool|change)*P(actor|change,in pool)，池外＋續投＋池內合為1；展示候選門檻只是初篩，整體平衡及active／熱身／醫療／人工未知仍阻擋可操作建議。

完整逐點、候選、monitoring、time splits、24模型、機率、權重／平衡在 `data/research/decision_overlap_v1/` 及 `decision_overlap_pool_revision_v2/`；小型證據 `data/sample/petehub_pitcher_decision_overlap_v1.json`。核心方法及補正協定各有SHA，凍結後不得靜默改。Lab `#overlap-research` 新增主要重疊、觀測缺失、個別人選與cap／區間結果；只做source檢查，畫面待使用者。

建議下一步先做15後續平衡修訂（另立協定，不按2024結果反覆調到過）：比較受限平衡模型／預先縮小母體，分開RP短登板結構性不可觀測與量測缺失。過關後才明定16可評估策略、終點與群體；目前多燈策略0有效候選，不能直接作有效策略估值。17–21仍planned。

重跑：build_decision_overlap.py prepare --year2021..24→freeze→fit --year2022..24 --role SP/RP→evaluate；核心源碼目前已凍結，只能相同協定重跑；core_manifest固定原產物。build_decision_overlap_pool.py freeze→run為顯式池外質量補正。export_decision_overlap.py build→finish→export_pitcher_decision_plan.py→sync_project_tracker.py→manifest→audit_decision_overlap.py。

本輪source-only完成：69項Decision Python測試、一次direct vue-tsc、frontend／backend及修改docs UTF-8檢查通過。audit核對1081份既有凍結檔、原96份core留版及最終124份新產物（含留版重複計數，非獨立樣本），驗證時間分段、來源／個人參考嚴格早於決策、未觀測目標NaN、候選自己的過去選用次數、池內＋池外＋續投機率和1、固定32場原值不變與40/47／16–21仍planned。證據 `data/sample/petehub_pitcher_decision_overlap_audit_v1.json`。最終人選初篩SP1620／4515、RP6382／9819，未截斷人選聯合權重ESS718／2132；這不是合理率或策略效益通過。畫面仍pending user。

## 2026-11-19：Decision Support頁面依Slice整理（最新閱讀方式）

使用者要求整理上方Slice並說明後續與驗證階段。本輪僅調整 `frontend/pages/lab/decision-support.vue` 閱讀結構：完整47項清單移到上方並用數字順序排序（P0、0、1…12、12.1…，子項接主項）；歷史成果按0–10資料、11–12.7樣本基準、13–14.1.1模型與價值、14.2原預警四組收合，最新14.2.1–4多燈維持可見，另加閱讀捷徑與15–21驗證里程碑表。原panel anchor保留，直連會展開對應歷史組；任務依賴／47項身分及39項完成狀態未改。

入口 `/lab/decision-support`，最新 `#signal-lights`、後續 `#next-validation`、完整清單 `#slice-list`、歷程 `#research-history`。現在可驗收展示與事件；15檢查選擇偏差／重疊／有效樣本；16開始初步離線策略效益評估；17凍結2025年度保留測試（非完全未接觸年度，其他研究暴露需揭露）；18為2026回溯部署與提醒負擔；19–20整合Personal／In game／雙層燈；21用凍結後2027+新資料作真正前瞻影子監測。任一步無支持均不晉升，現有零新候選不能當策略效益已通過。未開始15、不開封2025、不重訓、不改任何凍結研究產物；畫面／互動由使用者本人驗收。

僅做一次Vue source parse／script／template編譯與保留／新增anchor唯一性檢查，通過；沒有browser／DOM／server或畫面驗收，也未重跑模型、完整audit或全站build。

## 2026-11-19：14.2.2–14.2.4多燈正常進程／增益／事件回放完成（最新）

進度 **39/47**，本輪止於14.2.4。15–20仍planned，2025結果封存，不自動進15或commit／push。畫面由使用者驗收。保留原969份凍結研究產物及14.2的11預警／0配對，v1燈號資料未覆寫，原三份顯示源碼另存previous_display_contract。

14.2.2：2021–2024共244,179個完整且不重疊10球塊。進場前同人／角色／球種／量測版本至少20球個人參考；固定Ridge100控制累積／單局用球、局間時間、配球與過去打者能力，內部校準不優者回個人參考。4時間窗×2角色×4目標32個正常進程模型；EWMA=.3與不平滑、常數基準比較。2024六個角色×原因組合均未通過同時改善的群聚區間門檻，不能宣稱去雜訊已提高預測。SP滿35球、RP滿10球只是研究觀測成熟，SP>100／RP>60或量測不足灰；正常模型只限制預先指定支持範圍，尚非全面OOD檢定或生理疲勞真值。

14.2.3：四季545,204個有機PA，當前原因只接精確outgoing，incoming不借其A/B/C；D以進場前最近10次已閉合同角色登板中位數（至少5次）及14日完整負荷。control／A／B／C／D／all共同缺值與資料年齡控制，先2022/23前推排序，再2024固定分母確認（SP92,013、RP45,686）。兩角色所有新增方案均未通過對control及實際保留模型的增益門檻；保留SP原global及RP原rich tree+temperature，不覆寫值模擬、不另生成新的第一PA敏感度產物。正常進程與殘差均入候選特徵，但未因此取得決策模型替換資格。

14.2.4：兩個新的相鄰10球區段且同session確認，重複PA讀同block不算持續；灰暫停不當恢復。兩個新區段A/B綠、C非紅可解除，D累積負荷可仍高；恢復後同登板可重新形成事件，結束未恢復則設限。兩紅／三紅組合只以2022/23決策後「全未來」區段選支持（該區段anchor>=decision，下一塊已開始則找再下一塊）；不依官方配對挑設定。兩角色兩紅組合均不通過，三紅SP只有3例、RP0，不擴大解釋；2024診斷不能改選。

固定32場2,376原始邊界、1,737可算、842四群皆支持（SP591/1242、RP251/495）；1次SP描述性狀態事件，0次實際觀測解除、0新增研究候選、0官方對應、208官方換投、操作推薦0。這不能叫「降低錯警已驗證」，也不是沒有疲勞；組合尚缺預測支持，灰與未來續投缺失均保留。恢復／重啟僅規則測試通過，此32場沒有實際解除例。

Lab `/lab/decision-support#signal-lights` 顯示校準尾端色、增益與回放摘要、原11例＋固定MD5前24例＋明示1個狀態事件導航例；這36例不是估計分母。0–8總分仍為展示，新增validation gate（實際fail），可用性unknown。C實際只驗證條件接觸率代理，未完成鎖定球種／擊球品質／熟悉度因果辨識；B位置也不是主觀控球意圖。

完整產物 `data/research/decision_signal_calibration_v1/`：normal／feature／model／episode四份凍結協定、fit/cal ledgers、模型、逐區段分數、actor特徵、角色消融與機率、episode選擇及32場逐點／事件／候選／對應表；manifest與audit另列SHA及時鐘檢查。首次協定序列化guard在訓練前失敗，原稿留attempt0_protocol_serialization，revision2修正tuple/list一致性後才開始擬合。2024已使用診斷，2025不開封；小樣本區間及續投選擇偏差尚需15研究，15是研究下一步，不是上線批准。

重跑分段：build_decision_signal_calibration.py prepare→freeze→fit_normal --fold→score_year --year；build_decision_signal_models.py prepare→freeze→fit_load→finalize_features→freeze_models→screen→confirm（按角色）；build_decision_signal_replay.py freeze→select→normal_diagnostics→replay。最後export_decision_signal_calibration.py build→finish，export_pitcher_decision_plan.py、sync_project_tracker.py、manifest與audit。模型／核心腳本凍結後不得靜默修改；新方法另留協定版本。畫面仍pending user。

本輪source-only完成：62項Decision Python測試、12項燈號契約測試、一次direct vue-tsc、frontend／backend及修改docs UTF-8檢查通過；audit核對969份舊檔與112份新研究檔SHA、4份凍結協定、三份v1顯示源碼封存、角色同分母／機率和、fit/cal與actor／全未來目標時鐘、2376點值沿用、39/47權威與15–20未開始。證據 `data/sample/petehub_pitcher_decision_signal_calibration_audit_v1.json`。這不代表模型增益、疲勞識別或畫面通過。

## 2026-11-19：多原因燈與景氣式綜合狀態14.2.1完成（歷史）

使用者要求把多個原因燈組成景氣式總燈並調整後續流程。本輪完成14.2.1契約／介面，新增4個前置子項，進度 **36/47**（新增4項、完成其中1項）。14.2.2／14.2.3／14.2.4及15仍planned，不自動訓練／校準或進15；2025測試封存。未commit／push、未開瀏覽器／server／截圖，畫面由使用者本人驗收。保留全部既有dirty worktree及969份先前凍結檔案。

新入口 `/lab/decision-support#signal-lights`：A球質、B位置／控球代理、C對手掌握、D負荷／恢復每群一票；綠0／黃1／紅2，0–8研究展示分數，0綠、1–2黃綠、3–4黃、5–6橙、7–8紅。任一灰不補0、不重算分母，總分null／總燈灰，仍列已知異常群。未校準真實訊號一律灰，不能因raw Stuff或用球數直接亮紅。

換投評估是獨立條件：展示暫定四群皆可判讀、至少兩紅且包含A或B、原因持續成立，並且替代收益／名義合法／實際可用性通過；高總分不能略過。gmLI／相性作脈絡不計票，收益的兩點連續不冒充原因的兩段持續。綜合狀態紅不直接換投，綠不保證健康。這些分數／門檻尚未校準，demo或未來研究候選也永不將recommendationAllowed改true。

資料由原14.2的11則預警快照轉接，其中7則16–33球未達現行35球支持；35是觀測支持不是疲勞切點。真實11例的A–D全部尚未校準為灰，保留原始數值與缺值／資料年齡scope，不偽造新燈色或新配對。可另外切到「互動規則示範」，手動調四燈／四個條件或選預設情境，始終標明示範、不代表真實比賽。原32場11預警／0配對完全留版。

後續順序：14.2.2用訓練內個人同球種／累積與單局球數／局間時間建立正常進程、異常殘差、觀測成熟與受限平滑；正常下降仍進表現預測、累積負荷不跨局歸零，不能用未來恢復。14.2.3分SP／RP校準分燈、群間相關與增益、有限組合設定；需影響xWPA者另做角色增益，不用前端門檻假裝SP已納入疲勞。14.2.4研究解除／新事件重啟及冷卻，完整序列評估提醒負擔與恢復／預測／對應，原14.2不覆寫。15加入14.2.4依賴，20正式雙層燈號消費已驗證契約，不重造另一套分數；合理性／策略價值與封存測試仍留15–18。

新增 `frontend/components/charts/DecisionSignalLights.vue`、純規則 `frontend/utils/decisionSignalLights.ts`、契約測試 `frontend/scripts/test-decision-signal-lights.cjs`、資料／流程publisher `backend/scripts/export_decision_signal_lights.py`。小型來源快照 `data/sample/petehub_pitcher_decision_signal_lights_v1.json`，版本資料及來源SHA在 `data/research/decision_signal_lights_v1/`；不新增API、不重訓、不重新計算研究預警。source-only檢查不等於畫面驗收。

本輪source-only完成：10項新分燈契約測試、vue-tsc與frontend／backend／修改docs的UTF-8檢查通過；小型資料稽核核對4份既有輸入SHA、3份顯示來源SHA及builder SHA，原11例／44個未校準原因群皆灰，舊11／0不變，36/47快照與15／20依賴一致。未重跑模型／模擬或完整舊969份audit，畫面／互動／響應式仍待使用者本人驗收。

## 2026-11-19：Slice14.2完整時序預警與官方換投對應完成（歷史）

使用者授權「開始14.2並解釋成果」，現已完成，Decision Support **35/43**。本輪止於14.2，15–20仍planned，2025最終測試未開啟；未commit／push、未開瀏覽器／server或執行畫面驗收。既有dirty worktree、935份舊凍結產物及原484點留版。

固定2024 prepared母體按MD5(game_pk)前32場，不按實際換投／收益／配對挑場，不做全季或獨立測試宣稱。沿本輪SP基準、RP tree_rich_7＋溫度；僅第一PA有狀態特徵，後續global matchup／2023年底聯盟打者池。256共同路徑、8次舊共同比賽refit，不新增訓練。每場SHA(seed:game)亂數相同於兩方案及9模型；role池均勻抽人，無最佳手別／類型或個別排名。

事先凍結門檻：中央ΔxWPA>=0.005（0.5pp）、MC95與模型中央80下界>0、9模型皆無截尾／球數或首PA範圍外推、最差模型平均缺轉移質量<=1%；RE24另報不選門檻。相同登板／同守備半局相鄰2個原始邊界合格才發；任何資料缺口／拒絕點中斷。每登板最多1則、同隊發出後2個已完成守備PA冷卻。非打者／未完成play保留原始缺口，但不增加PA窗口。配對只用同game／team／outgoing appearance，先同邊界，否則提前1–2個已完成守備PA且<=600秒，依預警時序取最早合格事件，一對一，無事後最近配對。

結果：2376原始邊界、1791既有cohort邊界、1737有支持選項可算、1674無截尾／外推支持、133單點門檻合格、11獨立研究預警。官方換投208，有模型同邊界186／固定窗口內機會190；預警同邊界對應0、提前對應0、未配對預警11，未配對事件208。各角色／各場／原始點與事件原因、未配對保留，不能以配對率當正確率或教練行動當合理真值。固定小樣本，可能低提醒或零配對也不改閾值；序列多次查看並未有整體錯警率保證。active／熱身／醫療／人工可用性未知，操作推薦0、個別排名false。

凍結結果的規則診斷rule_review另存，不新增配對：官方有可算同邊界186個，其中13個單點合格、0個達持續條件。原固定配對窗口內，有單點合格的事件16個、有持續合格點的事件1個；若已同登板發過預警，仍依原規則拒絕重發。早期1–3局預警7則，與同一離場事件的中位提前14.0個已完成守備PA。短半局替代池優勢不等於先發疲勞或最佳換投切點；不以放寬窗口增加配對率。這組補充不改原11／0結果，建議下一步檢查Slice15早換選擇的重疊／支持，規則敏感度另立新版本，不覆寫本輪凍結結果。

新資料 `data/research/decision_alerts_v1/`，核心 `build_decision_alert_research.py`、純規則 `decision_alert_rules.py`、發布 `export_decision_alert_research.py`、稽核 `audit_decision_alert_research.py`。protocol／manifest、所有原始點point_ledger、alerts、matches及event_ledger均存檔；小型證據slice14_2_v1.json／alert_research_v1.json，source-only audit另存sample。前端 `/lab/decision-support#alert-research` 顯示完整分母、規則、角色／場次／每則提醒與原因；畫面由使用者本人驗收。下一步需使用者指示Slice15重疊／選擇偏差，後續16策略評估及17凍結測試，不能自動開始。

本輪source-only檢查完成：52項Decision測試通過，vue-tsc通過，frontend／backend及修改docs的UTF-8檢查通過；935份舊凍結檔案與34份新產物SHA均通過，共969份。另核對原始時序／已完成PA計數、官方事件完整分母、同登板去重／冷卻、嚴格時鐘及一對一配對、機率和、35/43權威快照與所有預警的兩個有限區間端點。型別檢查曾發現JSON一般陣列與tuple宣告不符，已對齊一般陣列並保留缺值顯示後通過；沒有更動凍結預警或配對結果。所有畫面／操作仍待使用者本人驗收。

## 2026-11-19：模型診斷補丁完成，停在14.1.1（歷史）

使用者授權執行13.6.1–13.6.3及14.1.1，現已完成，Decision Support **34/43**。14.2及15仍planned，本輪不自動接續；2025最終測試封存，2024已使用診斷，不能稱獨立確認。沒有commit／push、開瀏覽器／server或代替畫面驗收。既有dirty worktree與全部舊版本保留。

13.6.1：補舊baseline／plus／states／all的訓練與2024逐類校準，2021–2024角色／scope／量測版本分布與缺值。舊完整群在訓練資料也較基準差，不能只歸因過擬合。current有效球數與closed-history有效登板數不混作同單位；候補歷史不當本場觀測。

13.6.2–3：2021→2022及2021–22→2023選設定，整場固定SHA pilot fit約30,000、cal至多約10,000，全年全分母驗證。base獨立加current／recent／batter，alpha=.001/.01/.1；唯一非線性家族淺層HGB base／rich、7／15葉、60迭代。各16 learner設定×raw／溫度模式×兩窗／角色，先凍結六族，再解除pilot上限用2021–23時間分離fit／cal、2024完整同分母確認。補值／尺度／編碼只fit學習段；跨界比賽排除。兩角色及多候選同時區間、Brier／ECE／分群傷害／年度穩定／收斂共同判定；新增特徵另需勝過同演算法調整基準。

結果：SP保留原基準；tree rich雖比原基準平均分數好，新增特徵相對tree base的同時區間仍跨0。RP選tree_rich_7（temperature），2024 LL 1.511457→1.506936、Brier 0.707436→0.705636，通過預先研究門檻。固定模型按同月／scope／過去角色的整群置換另存，是模型依賴而非疲勞／熟悉度因果；不得將整群增益說成每一項都有獨立貢獻。

14.1.1：通過候選已另版重跑原484點；僅第一PA更動，研究方向與區間逐點留版。原484研究點方向替代池較高／續投較高／不明或不足=43／11／430；相對v2方向變動51點、正反直接翻轉0點。另有1,072條件池比較。僅RP第一PA改用通過候選，SP第一及全部後續PA維持13.1修訂global matchup；沒有把未知狀態固定投到局末。256共同路徑、8次同一全域game計數重抽樣，新角色固定中央前處理／先驗、時序分離的校準再估溫度；中央快取與重複列直接推論差0。原可用性、後續打線時點、截尾／外推與長期成本限制不變，推薦／個別排名關閉。這些是研究比較點，不是獨立預警或正確率；14.2才做去重／事件對應。

新資料 `data/research/decision_model_diagnostics_v3/`、`data/research/decision_action_sensitivity_v3/`，小型證據 `data/sample/petehub_pitcher_decision_model_patch_v3.json`，source-only驗證結果 `data/sample/petehub_pitcher_decision_model_patch_audit_v3.json`。新scripts：build_decision_model_patch.py、run_decision_model_patch_impact.py、export_decision_model_patch.py、audit_decision_model_patch.py。原2025／2026預測仍是v2，不冒充新模型已上線。Lab `/lab/decision-support#model-patch` 新增候選／訓練誤差／置換／coverage摘要；下方原版本保留歷史。畫面與操作由使用者本人驗收。

本輪source-only檢查完成：45項Decision測試通過、vue-tsc通過、frontend／backend及修改docs的UTF-8檢查通過；792份舊凍結檔案及143份新檔案SHA均通過，共935份。時間切分、候選順序、機率和、同分母keys、候補本場遮罩、共同比賽refit與34/43權威快照已核對。中央首PA快取與重複列直接推論差0；此項不等於畫面驗收。

## 2026-11-18：13.5、13.6及14.1完成，停在14.1（歷史）

使用者授權跑完13.5／13.6／14.1。本輪完成打者前序出棒／掌握與相性資料、SP／RP同分母消融及原484點固定半局重跑。Decision Support **30/39**，權威PROJECT_TRACKER.json；14.2去重／官方換投對應與15均未開始。保留原dirty worktree、全部舊v1及13.1–13.4凍結輸出，未push／commit、未開瀏覽器或server。新摘要／表格與操作待使用者本人驗收，不能記成視覺通過。

13.5 `data/research/decision_batter_matchup_v1/`、`build_decision_batter_matchups.py`：六季824,462個實際actor請求，只用決策前已完成PA；同場打者last1／2／3、同投手／其他投手／全隊last3與歷史BvP／粗類型／球系分開，收到占比、球種出棒率、出棒組成與接觸／揮空／界外／場內／有效EV各有分母／n／時間。零球IBB占PA窗不製造球數。類型只用此前觀測角色last3閉合登板、>=50球、手別×主導family×速球速度band；BvP20→type50→過去打者能力，family回嚴格過去手別／球系參考；沒有同季整季tag或心理鎖定證明。

來源稽核找到110個多打者或官方／實投身分衝突完成PA（六年21／18／18／13／16／24），已從歷史排除，逐年identity_exclusions保留；這些本來就不在有機下一PA模型分母內。原未篩資料、協定、源碼、初步描述與樣本完整保存在attempt1_pa_identity_unfiltered。描述分析另以 `audit_decision_familiarity.py` 凍結 `familiarity_identity_clean_v2`：13.4原curve cohort與乾淨PA交集，排除2021及2024各1個無有效描述目標列；預測特徵不變。12個接觸／揮空／EV×交手／實投曝光×角色條件面板，2024有支持且同時區間排除0的區段0個；不等於不存在熟悉度效應。原描述保留，最新小型證據 `slice13_5_v2.json`。

13.6 `decision_role_ablation_v2`、`build_decision_role_ablation.py`：修訂 `forecast_role=現任本次角色／接任RP`；原option_role仍保留過去角色。2024有285個接任者過去為SP，不能分到本次SP或把SP三狀態／Plus先驗冒充RP進場狀態。初輪過去角色分組及第二輪未清身分來源的部分模型／輸入／源碼／協定分別保存在attempt1_previous_role_grouping、attempt2_pa_identity_unfiltered；沒有因看分數改門檻。各25個預定設定共用missing-aware分母，控制支持n／年齡／scope；逐組加入與移除派生項、純72／120小時負荷／連投／季內序號對照，訓練內補值標準化與固定L2=.001／能力收縮20。原決策risk用前推模型在同cutoff重算，候選entry risk缺值。

訓練SP271,558／RP135,947；2024 SP92,013／RP45,686，共137,699。200次比賽×投手配對Poisson bootstrap、角色內全部設定同時97.5%帶及兩角色校正、Brier／>=500PA分群／收斂門檻。兩角色均選baseline：SP LL1.497407、Brier0.699711；RP LL1.511457、Brier0.707436。All各為1.521122／0.705733與1.579233／0.726754，未通過增益。完整訊號敏感度SP117,223／53,114、RP55,434／23,163，也未通過。SP Plus的Brier微降但LL未改善，不能晉級。本次固定模型／切分沒有證實新特徵改善下一PA，不表示這些資訊永遠無用或疲勞不存在；這是九類PA目標，不能和13.4二元下降Brier直接比。2025／2026只有選定模型機率、未讀結果指標。

14.1 `decision_action_values_v2`、`build_decision_action_revision.py`：原484點完整保留；5,811原選項經RP支持篩選留下3,880列。因兩角色新設定未通過，第一及後續PA均用13.1修訂global matchup，沒有把未知狀態凍結到半局末。原2023年底聯盟打者／用球與合法轉移／WE／RE參考保留；修訂訓練球數上限已核對仍SP126／RP109。首打者當時已知，存檔事後打序無獨立公開時點證明，484全部明示後續聯盟池回退，不讀實際未來打序／代打。game名單、active時點、名義合法、熱身／醫療／人工確認分開；長期牛棚預算未知不加扣WPA。預計新增用球／BF與剩餘名義RP另列。

每方案256共同亂數路徑、8次共同比賽分類器重抽樣，均無收斂警告；另有1,072個條件池比較（左投309、右投480、粗類型283），共1,556列／模型。粗類型此輪只作分組，未通過的相性分數沒有進價值模型；條件池不是最佳池或個人排名。中央模型完整欄位模擬與 `run_decision_action_projected.py` 的必要欄位記憶體投影逐值完全相同，證明在runtime_projection.json及保留中央檔；未變模型、凍結輸入、亂數或科學設定，投影僅限兩角色baseline，完整原模擬入口仍可重現。

角色池437／484未觸發截尾／外推旗標（原439）。ΔxWPA研究方向由原55／12／417改成 **50替代池較高／11續投較高／423不明或支持不足**。原正向33保留、22轉不明；原負向6保留、6轉不明；原不明17轉正向、5轉負向、395保留；無正負直接互反，合計50點分類改變。這些不是合理建議數／正確率／獨立預警。新減舊WPA差均值+0.000137746勝率單位（+0.013775百分點），RE差均值+0.000815147分，只是固定分層樣本，不是聯盟／因果效益。每PA平均排除的轉移機率質量均值0.00006425、最大0.00790286，另列且非整半局失敗率。

小型證據位於data/sample：`petehub_pitcher_decision_slice13_5_v2.json`、`petehub_pitcher_decision_slice13_6_v2.json`、`petehub_pitcher_decision_slice14_1_v2.json` 及 `petehub_pitcher_decision_matchup_revision_v2.json`。新三套manifest分別93／206／29份SHA；舊201＋13.1–13.4的263份保持。`export_decision_matchup_revision.py`只手術更新本專案權威三項狀態／摘要／下一步；`export_pitcher_decision_plan.py`同步主文件／Lab快照，`sync_project_tracker.py`同步TrackerMD及交接標記區。

本輪source驗證完成：44項pytest、單次vue-tsc、UTF-8與git diff --check通過；`audit_decision_matchup_revision.py --stage full`對帳792份產物SHA、現行及中止協定／源碼／輸入、兩份正式Plus metadata、六季主鍵／嚴格過去時鐘／比例與回退／角色範圍、同分母137,699驗證鍵與機率和、2025／2026僅預測結構、1,556模擬列／484原點／未知可用性及30/39快照。中央模型完整欄位與投影檔逐值相同，證據在`petehub_pitcher_decision_matchup_full_audit_v2.json`及runtime_projection。這些不等於畫面或操作驗收。

重跑：`build_decision_batter_matchups.py sources → histories → features → freeze → associations`；`audit_decision_familiarity.py` → 前者finalize；`build_decision_role_ablation.py features → freeze → train → score → finalize`（可分train --role SP／RP後combine）；`build_decision_action_revision.py prepare → freeze → bootstrap → simulate → finalize`。必要欄位投影可在完成原中央模型0後執行 `run_decision_action_projected.py`，會強制完整中央結果逐值相同再往下；協定或輸入不同會拒絕。來源／全量檢查由 `audit_decision_matchup_revision.py --stage sources|full`。

人工入口 `http://127.0.0.1:3000/lab/decision-support#matchup-revision`：查看30/39、打者覆蓋與25設定／純負荷對照、原484點新舊方向／條件池、固定前12個decision ID的WPA／RE差、兩類區間、用球及轉移支持。表格閱讀、details展開、窄畫面水平捲動都待使用者驗收；下方原v1單場時間軸保留。尚未做14.2去重／官方換投對應或15，所有推薦／個別排名關閉。

## 2026-11-18：13.1–13.4完成，停在13.4（最新）

使用者授權完成13.1–13.4。本輪完成負荷修訂、SP／RP當場觀測、同角色近期狀態、全體／個人條件曲線與下一十球相對Plus下降模型。Decision Support **27/39**，權威為PROJECT_TRACKER.json；原13／14 v1為歷史，不覆寫。未開始13.5、13.6、14.1、14.2或15，未push、未開瀏覽器／server。新頁面與圖表操作均待使用者本人驗收。

版本 `data/research/decision_role_observation_v2/`：10,415,470現任／候選選項列、272,905去重近期profile，來源4,270,416顆實投及125,429次登板。負荷嚴格以已完成時間<t取24／72／120／168／336小時；2筆結束時鐘異常另標並使相關完整窗口缺值。零球進場計登板不計球，復賽session不重複加季內登板。核心連投改為實際／假定進場前的紐約登板日；決策日投球／登板streak、同日其他登板、本場與跨場負荷、進場休息與live idle分開。2024實際續投RP與舊基準不同7,334／31,638列；另20列與舊實投session日欄不同，已用登板日期／實投日期逐列獨立重建核對。舊覆核7,332是舊session口徑，勿混稱同一標準。

13.2以原決策前現任與實際PA單一actor首球前兩種anchor分開，保存prefix／最近十球、同球種變化、進場前個人參考、CSW／揮空／接觸／界外／擊球品質、過去已完成PA結果與三項狀態的n／時間／支持。三項狀態沿原暖機、球數上限、>8h重啟及模型版本限制；2021不完整為訓練暖機與來源支持，沒有整季回填未來模型。13.3只取已閉合同角色歷史，last1／3／5及近72／120小時已可用摘要，原始有效球數保留history，描述性80%範圍n>=2；無出賽不補正常、歷史不是今日準備度。Plus／狀態不跨版本混算。

固定舊白名單基準在相同2024 n=137,699重訓：workload LL1.519098／Brier0.708905；matchup LL1.500161／Brier0.701660。五日窗與新狀態未提前作13.6選模，舊v1半局55池較高／12續投較高沒有重跑，也不能拿新風險分數重解讀成建議。

13.4名冊投手cohort為2021=179,881、2022=180,054、2023=182,045、2024=180,906。先全體SP／RP×7指標×BF／球數／當前打序slot交手／特定打者交手4軸，共56面板；條件控制對手、個人、球路、局面等，200次比賽×投手Poisson bootstrap，面板內同時95%帶。預定200PA／50登板／30投手、實務幅度、相鄰兩區及同一訓練選定區段在2024重現門檻，**0面板通過**；不能給通用球數／輪次或已驗證個人切點，亦不表示不存在下滑。個人曲線只用歷史並收縮，未證實優於角色曲線。官方存檔slot僅定位當前已觀測打者，不用來讀未來打線；反應期球種配比只進描述曲線，不進預測。

下一十球風險為前十球均值對比未來十球下降>=5研究Plus點、各窗>=8有效測量，SP／RP時間前推L2及訓練內校準。2024可觀測SP51,925、RP13,840；Stuff Brier SP0.077829→0.069210、RP0.086338→0.078712，Location SP0.089144→0.077895、RP0.104461→0.089281；AUC約0.75–0.78。只是可觀測續投條件下的相對下降，包括回歸均值／抽樣噪音；未來不足設限，不填負類；不代表低於個人基準、疲勞或換投優勢。負荷獨立增益待13.6。2025／2026只凍結評分，不讀結果指標。

可重跑入口：`build_decision_role_observations.py sources → lineups → references → workload → pa → prefix → recent_history → recent`；`build_decision_role_models.py adapter → cohort → freeze → baselines → curves → risks → risk_score`；`export_decision_role_revision.py`發布證據、圖及Tracker完成狀態；最後`export_pitcher_decision_plan.py`、`sync_project_tracker.py`。freeze拒絕不同實作／輸入。revision3保存原tuple/list guard中止協定，`attempt2_roster_filter_missing/`保存初輪漏篩1,302個非名冊投手PA的協定／源碼／模型，修正後全部重跑且不改門檻。263份新遞迴hash及原201份產物／正式metadata guard需對帳。規劃區一度經Windows stdin導致中文成問號，已從UTF-8來源快照恢復；後續中文修改用UTF-8檔案，不能只靠「合法UTF-8」檢查問號遺失。

本輪source驗證完成：38項pytest、單次vue-tsc、UTF-8及git diff --check通過。`audit_decision_role_revision.py`核對舊201／新263份artifact SHA、兩份正式Plus metadata、凍結協定、六季主鍵／嚴格過去時鐘／缺值支持、四季名冊投手cohort、同分母基準機率、2025／2026僅評分結構、SVG來源與發布檔SHA及27/39權威快照一致；結果在`data/sample/petehub_pitcher_decision_slice13_validation_v2.json`。這些檢查不等於畫面驗收。

人工入口 `http://127.0.0.1:3000/lab/decision-support#role-revision`：確認27/39、六年SP／RP有效數、兩張條件曲線與空心支持不足點、四項風險分母及設限限制；窄畫面表格／圖的閱讀與舊時間軸皆由使用者驗收。未來接續先等使用者指示13.5打者前序出棒／掌握與相性，再做13.6及14.1／14.2；不要自行開始。

## 2026-11-18：補入牛棚近期狀態、打者出棒掌握及輪次下降規劃（最新）

使用者要求牛棚加近期狀態；對打者希望看本場先前打席出棒球種／掌握度，熟悉度增加是否伴隨掌握提升；並先分析投手整體約在第幾輪／第幾名打者壓制力開始顯著下降。此次只重新安排既有planned子項，未重訓、未執行新研究，維持23/39及原13–14凍結輸出。權威內容在PROJECT_TRACKER.json，主文件及Lab規劃快照同步產生。

13.2擴為SP／RP當場觀測，明列全隊對手表現與當前打者接觸歷史的不同scope。13.3明列名義牛棚的近3／5日與最近1／3／5次已結束登板之球質／位置／物理測量／三項狀態及有來源支持的壓制指標；各自保存n、個人同球種基準差、趨勢、區間、觀測時間與資料年齡。視窗只是訓練內待選候選，不能看測試挑窗；近5日沒有出賽不等於狀態正常，歷史狀態不是熱身／健康證明，本場資料仍用13.2更新。

13.4順序改成先全體SP／RP隨BF序號、球數、打線輪次、對同一打者第幾次交手之條件壓制曲線，再樣本足夠時估個人曲線。BF代理不能冒充精確輪次；代打與零球IBB的打席交手／實際看過球數分開。控制球數、打者能力、手別、球路與投手差異；長局數保留者的調度／倖存選擇及未觀測續投明列。下降切點需報效果幅度、n、群聚區間、多點搜尋與留出驗證，允許未發現穩定下降，不把歷史換投球數當下滑真值。

13.5擴為打者先前已完成1／2／3個打席或訓練內預定滾動窗的出棒／掌握輪廓，再連類型相性。分開收到球種占比、對該類收到球的出棒率、全部出棒中該球種占比；接觸／揮空分母為出棒，擊球品質用有效場內擊球，保留界外。分開本場對該投手、本場其他投手、歷史H2H／類型及全隊近期打席，不能把不同打者混成一人的熟悉度。控制球數／位置／球質／球種曝光，不能由出棒就認定心理鎖定；熟悉度與掌握變化先作條件關聯及預測假說，不稱因果。任何本次／未來打席資料禁止進特徵。

13.5新增依賴13.4；13.6在相同分母新增近期牛棚狀態、BF／輪次、打者前序出棒／掌握與熟悉度交互作用的消融，描述曲線仍須驗是否改善下一段預測。14.1／14.2沿原依賴接續，未開始15；2025測試仍保留。沒有新增畫面或啟動瀏覽器／server，本次僅規劃。

## 2026-11-18：使用者八點換投拆解納入規劃（最新）

使用者將SP決策拆成當天球質／位置、對手本場表現／熟悉度、個人歷史下滑球數、下一打者在下滑後的傷害風險、替代投手壓制力、可換牛棚、打者對該類型相性及本隊是否有對應弱點類型，最後換算xWPA／xRE24；RP希望改看歷史對戰、近3／5日用球與連投。本輪對照資料與調整planned工作，沒有修模型／重訓。

規劃改為13.1–13.6、14.1–14.2，共8個planned子項，原23項完成不變、23/39。13.1新增120小時窗；13.2保留本場已觀測狀態、對手已實現結果與同打者已見次數分開；13.3補RP投前歷史先驗與季內軌跡。新增13.4個人歷史條件下滑風險曲線、13.5投打類型相性，原13.4消融順延13.6；14.1依賴13.6，新增有支持的手別／類型替代池、當時已知打序與資源限制；15仍待14.2。

關鍵限制：Location是位置價值代理，無目標位置不能直接當控球精準量測。歷史換投球數不是下滑真值，未觀測續投與倖存／調度選擇須列帳。直接BvP與類型相性常有小樣本，按原始n、收縮與回退處理；八點重疊，不能手工加權或假設獨立相乘。狀態風險與打者條件共同形成完整PA結果／合法轉移分布，再用相同終點WE／RE比較行動。傷害不能只看安打／硬擊，BB與出局等也須保留。

RP不能用近期負荷取代當天已投資料；投前用歷史／負荷估起始狀態，登板後依本場資料更新。直接對戰與本場熟悉度兩角色都可存在。候選前次狀態不是今日準備度，名單／法定合法／熱身／醫療／人工確認可用性分開；短期半局比較尚未含完整長期牛棚成本，不隨意加扣分。

另一專案player-archetypes-pitch-strategy已有球路形態、打者特徵、前季tags與嚴格過去H2H／pair maps，但Slice5主要驗證配球預測，不能當相性或打擊傷害驗證；整季tag也不能同季回填。僅借方法與時間相容的原始／過去特徵，必要時重建。14.1若重建後續打序，只能用當時已公布打線及已發生替換，無法確認則明示聯盟池回退，不讀賽後打線或未來代打。

## 2026-11-18：13–14修訂與SP／RP分層規劃（最新）

使用者詢問是否需重排13／14，以及SP當場狀態／壓制力、RP連投或當季第幾次登板的Stuff／Location下降能否作換投依據。完成唯讀覆核及規劃，沒有重訓或開始新Slice。保留13／14原始v1歷史完成紀錄，權威Tracker新增6個planned修訂項：13.1負荷契約修正、13.2先發當場狀態與壓制、13.3後援連投／季內登板軌跡、13.4角色分層增益、14.1半局比較重跑、14.2研究預警去重／實際事件對應；進度23/37（原23項完成未變），15新增依賴14.2，不能跳過修訂直接進15。細節依PROJECT_TRACKER.json產生主文件。

2024可靠一般打席、實際續投：SP92,013列，Stuff／Location各91,992，Quality53,212／Physical53,132／Command53,194，五項齊全53,114；RP31,379列，Stuff／Location各31,364，五項齊全15,766。這是organic cohort，與連投問題audit的全部觀測續投RP31,638分母不同。三項狀態目前未證明下一PA整體增益；個別SP分群也不能憑小幅平均差認定顯著。原Plus有小幅增益，不等於其下降已能判定該換投。

新的季內欄位核對：原 `prior_observed_relief` 是跨年累積的已觀測closed history，2024最大296，且沒進核心白名單；不能當本季第幾次登板。13.3需每季重置、同球員轉隊合併、分開總登板與RP登板、復賽session不重複算。要控制個人基準、同球種配比、同模型版本、角色、本場球數與季內日期；不把季內序號直接當疲勞。

Performance State另案已有SP/RP過程／結果下滑與恢復研究可借方法，但v2歷史Plus含現行回溯模型，部分fit到2025；不可直接搬到2021–2024決策特徵，必須沿本案時間協定重算或確認cutoff。現有模型及輸出均未改，2025最終測試繼續保留。觀測下滑、下一段預測、換投優勢需分開驗證；被換下後的續投結果不可用接任者結果代替。

## 2026-11-18：換投對應數與後援負荷口徑覆核（最新限制）

使用者詢問累積建議／實際對應／合理性，以及後援連續出賽與近三日球數。唯讀覆核保存於 `data/sample/petehub_pitcher_decision_workload_review_v1.json`：正式建議0。484個角色池比較中，pool_higher55（實際同邊界換投24、續投31），continue_higher12（換投5、續投7），不明／支持不足417（換投163、續投254）。55點分布45場／48個登板，尚無冷卻去重或提前窗口匹配；對應數不是正確率或合理性驗證，尚未通過15–18／20。

**新發現需要修訂：** 近1／3／7／14日球數、休息、前次球數及連投欄位已在Slice12–14核心模型，但 `build_decision_baselines.py` 現任option的 `consecutive_days` 接的是 `prepared_features.prior_session_consecutive_days`（前次已結束登板開始前的連投紀錄），並非本次登板前的 `workload.current_session_consecutive_days`。候選則按決策日重建streak，兩者語意不一致。2024實際續投RP31,638列皆有本次登板streak與近72小時用球；7,332列streak不同。全部實際續投123,753列中有8,419列不同。

原時間／hash／機率等source檢查通過不代表驗過此語意。既有凍結版本與201份artifact均未改，原55／12方向只是待修訂研究結果，不能解讀成已驗證疲勞或推薦。下一步先統一現任／候選的決策時點連投定義、保留前次登板streak獨立欄、分清滾動72小時（含本場已投）與先前出賽負荷，再另開版本作RP專屬加入／移除消融及重跑受影響比較；不要覆寫原凍結模型、不要先開2025測試。本輪僅覆核／記錄，未重訓或開始15。

## 2026-11-18：Slices 13–14 完成（最新）

使用者授權完成13–14，並唯讀參考 `C:/intern/data_fixed/wpa_fixed__peter_0821` 的單場WPA呈現；未授權開始15–20。Decision Support 23/31；既有dirty worktree保留，本輪未push、未開瀏覽器或server。新Lab消融／時間軸畫面與操作待使用者本人驗收，不能記成通過。

Slice13 `decision_ablation_v1`：`build_decision_ablation.py features → freeze → train → score → finalize`。接任者只用此前已結束登板的三項狀態與同fold Plus，續投才用當次prefix；嚴格來源時間違規0。共同支持訓練176,027／2024驗證77,794，支持基準LL1.502931、Plus1.502216、三訊號1.502980。Quality／Physical／Command單獨或三項合併未通過增益，Plus保留研究候選；十個消融、角色／行動分群、按比賽群聚100次區間及missing-aware全分母對照完整保存。全分母All對自身支持基準改善，但對原Slice12基準Brier未改善；不晉升正式模型，也不把All改善歸給三訊號。2025／2026僅凍結機率，未開結果指標。

Slice14 `decision_action_values_v1`：`build_decision_action_values.py prepare → freeze → bootstrap → simulate`，接 `export_decision_action_research.py traces → finalize`。2024分層樣本＋兩場按hash固定選取，499邊界、484個有歷史RP池、439個全部模擬無截尾／球數外推。比較現任投至半局結束 vs 名義RP池均勻選一人投至半局結束；之後不再換人，遵守最低打者／局末例外。第一打者已知，後續使用2023年底聯盟打者池的同身分配對抽樣，不讀實際後續打序／投球；用球從訓練期角色×結果類別分布累加。使用Slice12完整覆蓋基準，不推演未觀測三項狀態。

每方案256路徑、8個比賽群聚重抽樣分類器：MC95為模擬誤差，中央80%模型範圍固定前處理、轉移與WE／RE；不涵蓋完整模型或隱藏混雜。研究方向55替代池較高、12續投較高、417不明或支持不足；全部recommendation_allowed=false、individual_ranking_allowed=false。這是固定半局、聯盟打序中性情境，不是實際可調度牛棚、因果效果或聯盟平均；熱身／醫療、長期資源成本及真實未來打序未知。

離線根目錄 `data/research/decision_ablation_v1/`（35份hash）、`data/research/decision_action_values_v1/`（27份hash），小型證據 `petehub_pitcher_decision_slice13_v1.json`／`slice14_v1.json`。兩場範例：744839 MIA@WSH（136個前後點／6次官方換投）、745964 MIA@MIL（154點／5次換投）。官方快照與另一專案的參考源碼SHA保存，未修改另一專案、未沿用CPBL勝率表。時間軸為實際局面對應的凍結WE直線與50%中線，上軌實際換投、下軌決策前研究比較；事後WPA／描述標明事後資料。

In game尚未接線，後續以year/game_pk、pitcher_id、decision_id與官方PA/event_id定位；pitch_uid需要既有官方／Statcast驗證映射，eventIndex不能直接當pitch_number。正式同步留19，推薦／燈號要等15–18與20。下一步先等使用者人工驗收與決定是否開始15，不能自動續做。

本輪source驗證：相關pytest共29項通過；vue-tsc與UTF-8通過。準備100＋原基準39＋新消融35＋半局27＝201份artifact SHA均對帳，兩份正式Plus metadata guard未變；兩套新協定的實作／輸入一致。完整支持十模型／missing-aware兩模型主鍵及分母一致，機率和為1；2025／2026僅查預測結構。兩場曲線WE在0–1、前後錨點與事件順序唯一且遞增；未進行畫面、hover、點選或鍵盤驗收。

人工入口 `http://127.0.0.1:3000/lab/decision-support`：確認23/31與消融未通過項目；切換兩場時間軸；查看官方換投／研究點的不同標記；hover／點選／方向鍵與前後打席標籤；窄畫面水平捲動。這些皆尚未人工驗收。

## 2026-11-18：12.5–12.7 與父項 12 完成（歷史紀錄）

Decision Support 21/31。使用者授權續做 12.5–12.7，視覺部分保留本人確認；未授權繼續 Slice 13／14。新研究版 `decision_baseline_v1.2` 根目錄 `data/research/decision_baseline_v1/`，腳本 `backend/scripts/build_decision_baselines.py` 依 candidates → freeze → train → score → finalize 執行。既有 dirty worktree 保留，本輪未 push。

12.5：824,462 決策、9,591,008 筆名義候選，現任／候選共用 option schema；observed_features 依實際接任者對位，不能把換投後結果配給被換下投手。能力歷史、負荷、過去角色及最後已結束登板狀態均嚴格早於決策；逐欄與 any/all 候選 coverage 可追溯。2024 幾乎每個決策至少一人有三項狀態，全部候選均有僅 3.16%。能力非空含訓練參考回退；熱身／醫療／精確當日異動未知，個別排名維持關閉。

12.6：局面、再加負荷、再加投打九類歷史率／手別／n 三層白名單；Plus 與三項狀態留 Slice 13。補值＋missing indicator、標準化與 one-hot 只 fit 2021–2023。2024 選 L2／收縮，2025 測試保留至 Slice 17，2026 回溯；後兩年只存預測，不檢視結果。協定保存輸入／實作 SHA，參數／分母凍結。兩次未完成實驗保存在 attempt1_nullable_category_failure、attempt2_terminal_constraint_revision；v1.2 修正 nullable boolean 編碼及再見非 HR 得分上限，原協定 SHA 明列，未變更切分／特徵／選模規則。

12.7：407,505 訓練、137,699 驗證一般打席；額外跑者守恆排除 0。局面／加負荷／加能力的 2024 PA log loss=1.520314／1.519161／1.500242，Brier=0.709403／0.708929／0.701695。保留能力層 alpha=0.001、收縮20，無迭代上限警告；相對局面 log loss 差=-0.020072，比賽群聚100次區間[-0.021011,-0.018995]。2024 同時選設定，區間不是獨立測試證據。完整逐類校準箱與稀有事件支持另存。

能力層聯合轉移 log loss=1.776664，下一 PA WPA RMSE=5.2783pp、RE24 RMSE=0.502300；對局面基準的價值誤差改善很小，不能宣稱換投效益。此為下一打席模型；固定半局策略及替代池價值仍在 Slice 14，因果與個別建議 gate 未開。正式 Stuff／Location metadata guards 保持原 SHA。

小型證據 `data/sample/petehub_pitcher_decision_slice12_5_v1.json` 至 `slice12_7_v1.json`，離線 manifest 與協定可對帳；主文件與前端 build-time 快照由 export_pitcher_decision_plan.py 產生，Tracker 由 sync_project_tracker.py 同步。Source-only 檢查與 UI 驗收分開；新增 `/lab/decision-support`「候選歷史與下一打席基準」摘要、coverage／樣本流向及群聚診斷，未開瀏覽器或 server。

本輪 source 檢查：新基準7 tests、準備／時間管線／Tracker14 tests通過；vue-tsc通過。準備100份＋新基準39份 artifact SHA、凍結實作／輸入、正式模型2份 metadata SHA一致。2024／2025／2026三層所有預測鍵唯一、九類機率和誤差<1e-9，WPA／RE均有值；後兩年僅查預測結構與涵蓋，沒有開結果指標。另以1000筆真實context檢查batch定價，以及再見／第三出局／守方符號的局部測試；這些均不是畫面驗收。

人工入口 `http://127.0.0.1:3000/lab/decision-support`：確認21/31及下一步文字、三層驗證表、展開候選coverage／樣本流向、展開凍結設定／群聚區間、窄畫面表格捲動。畫面一律待使用者驗收，不能記錄自動通過；先等使用者決定是否開 Slice 13。

## 2026-11-18：12.1–12.4 完成（歷史紀錄）

Decision Support 17/31，父項 12 尚未結案，下一個工作 12.5。新離線版本 `data/research/decision_preparation_v1/`，腳本 `backend/scripts/build_decision_preparation.py` 依 source → probe → labels → history → ability → signals → coverage → finalize 執行。六季既有官方快照 14,577 場核 SHA；全部輸入資料及正式模型保留。

12.1 核對 1,371 筆差異（789 自動跑者、582 其他決策前事件），2,066 筆故意四壞另標（含 1,527 零球），一般打席可靠轉移 821,933。標籤從決策起點重算，原標籤與不可靠終點旗標保留。12.2 保存逐欄 coverage／字典與補齊清單，2020 來源 probe 僅六年以前賽程及一場 CSV 小樣本，未進行整季回填。

12.3 從 1,091,590 個可靠打席建立投打能力歷史與 frozen reference 回退；同時刻／未來標籤排除，另保存排除原因。手別取官方快照 game-listed 欄位，來源可能事後修訂；左右開弓預期反側屬明示假設。12.4 接上同登板嚴格更早的研究 Plus 均值／n、三項原有區間／收縮權重及缺值原因。三項缺值與 2021 暖機仍保留；補值／標準化／正則化選擇在 12.6，尚未開始 12.5–12.7 或 13–14。

## 2026-11-18：Slice 12 補齊與建模準備分項（只規劃）

使用者要求將仍需建立／補齊的欄位排入正式 Slice。新增 12.1 決策起點與標籤清洗、12.2 coverage 與條件式補齊、12.3 投打能力／手別、12.4 研究 Plus／三項狀態 adapter、12.5 候選歷史／可用性、12.6 前處理與時間協定、12.7 三層基準及 2024 驗證。父項 12 在子項完成後結案，13／14 沿原依賴接續。進度 13/31，新增七項皆 planned；完成工作數未變。下一個工作 12.1，尚未開始實作。

12.2 先評估可補算、可補來源及結構性缺值。更早年度資料、未知熱身／醫療與歷史不全均各自列帳；條件式來源工作須有可行性、範圍與預期 coverage。三項狀態的基準增益留 13 檢驗。主文件與 Lab 規劃快照從權威 Tracker 產生。

## 2026-11-18：WPA 榜驗收、gmLI 圖與 Slice 12 開工評估

使用者明確回報 WPA 排行榜驗證通過。球隊榜下方已加三區間進場占比及總 WPA 熱圖，採當季換投資料，依 >2 區間占比排序，顯示各組次數與有效 gmLI 分母。新圖待人工驗收。

使用者要求先評估再決定是否進 Slice 12–14。本機唯讀盤查 824,462 筆納入列，1,527 筆零球均為故意四壞，1,371 筆 play 起點／決策局面異同須在 Slice 12 的轉移標籤分流核對。基準可開工，無須先補舊正式成績檔。三項研究訊號缺值、罕見轉移及時間切分規格見 Decision Support 主文件的開工評估；Slice 12–14 仍 planned。

## 2026-11-18：Pitcher Decision Slice 11 與 RE24 Lab 球隊調度榜

Slice 11 離線決策樣本完成，Decision Lab 13/24；六季納入 824,462 個打席邊界（741,172 續投、83,290 換投）。特徵、名義候選、實際結果和排除清單分檔，時間／主鍵對帳通過。新頁面區塊在 `/lab/decision-support` 待使用者驗收；下一批 Slice 12。重跑 `backend/scripts/build_pitcher_decision_sample.py`，不要重新訓練已凍結的 Slice 6–10。

`/lab/leverage` 球員表以接手 gmLI 三區間 WPA 取代四個 LI 欄，增加換投／代打球隊榜及各分母。換投是接任段，代打是同一打席，2025／2026 皆有 30 隊。新增表待人工驗收。圖法供使用者選擇，尚未併入頁面。

## 2026-11-15：Swing Timing 字級、展開寬度與水平拖曳條

使用者回報排行榜／展開明細太小、右側裁切且沒有可見水平拉條。查得 `docs/RESEARCH_DISPLAY_CONTRACT.md:12` 已規定桌面正文 14px／表頭 12px、最低 12px，以及寬表水平捲動；本頁原 9–10px 表頭／明細不符。僅修改 `frontend/pages/batters/lab/swing-timing.vue`：主表數字／姓名 16px、表頭 12px、展開明細 14px／次要字 12px，增加欄寬及表格最小寬 2056px；標題操作列可換行。表格上方新增具 aria-label 的 range 拉條與原生 scrollLeft 雙向同步，底部原生 scrollbar 加粗上色。ResizeObserver 只供產品執行時量測容器寬度，限制展開面板為可視容器寬並 sticky left，避免跟著整張寬表撐大；三維卡片／matrix／gear 明細依容器與換行呈現。未改資料或模型，未做瀏覽器／DOM 視覺檢查或啟動 server；只一次 Vue template／TS syntax／scoped CSS compile 與 diff 檢查。人工入口 `/batters/lab/swing-timing`，待使用者核對字級、展開右側、頂部拖曳與底部水平捲動、窄窗換行。未宣稱畫面通過。

## 2026-11-15：Swing Timing 搬入 Stuff Attack 回歸功能

使用者要求保留 Stuff Attack 原可選欄位，再加入 Swing Timing 欄位。已於 `/batters/lab/swing-timing` 排行榜上方加入折疊回歸區，展開才用原 API 的 `include_regression=true` 載入，保留頁面全部條件與最低樣本限制。新 service `batter_swing_regression_service.py` 重用 Stuff Attack flags／同樣 Adjusted 公式，以向量化聚合提供原 20 軸＋21 個 K／BB／三維對位軸＋Age／Season PA／Filtered Swings／Filtered Terminal PA 共 45 選項；原 Stuff Attack 頁面不改。無 Stuff+ 門檻套到本區，缺值不填零；對位欄跟既有 summary／matchup_event 模式一致。距離／時間偏差用表格同樣的絕對幅度；負 RV／K−BB／有向角度不取絕對值。

新 `BatterTimingRegression.vue` 共用 `linearRegression.ts`，顯示散點、回歸線、N／Pearson／R²／斜率／p／雙尾檢定；用全部有 X／Y 的合格球員與姓名搜尋，實際值等權 OLS，不受 PR 模式影響、不截前 200 名。切軸／條件清舊結果，過期回應忽略；可點頭像開原球員展開資訊。`timingRegression.ts` 處理有限值完整樣本與軸範圍，JS 檢查涵蓋真零／負數／null／NaN／Infinity、無變異、少樣本、>200 人、不修改來源。16 項 regression／timing／matchup／Stuff Attack Python 測試通過，正式 2026 DB 第一次額外聚合約 2.575 秒、同條件快取 0.004 秒；不是 UI 時間。未操作瀏覽器／截圖／server，人工入口相同頁面，驗收展開載入、45 選項、執行／清除、樣本與缺值、原排行榜保持可用。其他 Slice 與 lineup 跑壘修正未開始。

## 2026-11-15：Swing Timing 主欄位新增五項條件統計

使用者要求在三維切頁 Swing 與 Avg Miss Distance 間加入 avg bat speed、ideal bat angle%、K%、BB%、K−BB%（口述四項但明列五項，已明示按五項實作）。`SwingTimingLeaderboardRow`／前端型別新增角度與 K／BB／差值、三個分母；`batter_swing_matchup_service.filtered_batting_metrics` 以正式逐球來源 SQL 精確篩選、去重與聚合，summary／matchup API 皆用 model_copy 合併，不污染 Savant cache。棒速 competitive 口徑、Ideal Attack Angle 5°–20°；K／BB 以條件內終結 PA 為分母，不從只有 bat tracking 的 swings 計算。既有整季 PA 欄／PA 門檻不變，新增欄位 tooltip 顯示各自分母；球種依終結球判定。三切頁共用五欄，支援排序、PR 與 Heatmap、mph／百分比單位，寬表填滿容器且保留水平捲動。

驗證含完整 DB 李灝宇全條件／FF＋R／FF＋R＋NYY（皆有隨條件改變）、9 項 timing／matchup 測試與一次 vue-tsc。人工入口 `/batters/lab/swing-timing`；核對三切頁五欄順序、切球種／左右手／球隊的數值、PR／排序／上色、缺值與橫向捲動。未操作瀏覽器／server／截圖，畫面待使用者驗收；未修前一輪另外發現的 lineup 跑壘邏輯，未恢復其他 Slice。

## 2026-11-15：打者期間比較篩選修正與影片／Plus 串接

使用者回報李灝宇 6/12 前 0-0 AVG=0 但 PA Hit 有球。核對 701678 正式 DB：0-0 共 87 球，終結球為 8 個 field_out、其餘 79 非終結，故 H/AB=0/8 正確；17 顆 0-0 屬最終安打 PA，這與終結球 AVG 不同。比較頁補口徑文字；修正 PA 結果篩選須先於球數／球種，並依使用者新增 `Pitch result=Hit`（只取安打終結球）。比較服務原未載入正式逐球分數，現在接既有 Stuff／Location 快取；該 87 球均有分數與影片映射。補 balls／strikes／is_swing／zone，Discipline 點擊逐層傳到既有 ComparisonPeriodVideos 的 A/B 影片視窗，切篩選清空選球；沒有把缺值顯示成零，沒有補造 Stamina。

減少每面板重算 flags，加入最多 8 組、來源版本與 120 秒時間桶失效的球員年度快取。服務量測原 1.713 秒，修後冷載 1.610、重複 0.703 秒；只量後端，不宣稱 UI／遠端影片驗收。16 項期間比較與 discipline 測試、一次 vue-tsc 通過。沒有啟動／操控瀏覽器、截圖或另開 server。人工入口 `/batters/comparison/period`，年度 2026、李灝宇、以 6/12 分窗，核對兩種 Hit、0-0、分數與點球影片、反覆篩選。其他模型／Slice 仍暫停。

2026-11-15 進站故障修復：使用者回報 Nuxt 500／`IPC connection closed`。僅核對並重啟原本 `C:/intern/project_transfer/frontend`、127.0.0.1:3000 的 Nuxt 程序及其同專案子程序，未另開驗收環境，也未動 3001 舊專案或後端。新日誌在 `frontend/.logs/nuxt-recovery-20261115.{out,err}.log`；啟動後對原投手網址的無登入 HTTP 請求回正常 302 登入轉址，未使用 cookie／fixture、瀏覽器或 DOM。此為服務恢復證據，登入後畫面及熱圖仍由使用者驗收，未推定通過；未修改模型或恢復其他 Slice。

## 2026-11-15：In game 直接共用 Batter Personal 逐球熱圖

使用者明確要求「照抄 batter personal 熱力圖，預設 Swing%／100%」，已以既有 `personal/discipline` 的逐球位置資料取代 Game／Pitcher Personal In game 的分區 PR 圖。`StrikeZoneScatter.vue` 原有 64×52 Gaussian 計算抽至 `frontend/utils/pitchLocationHeatmap.ts`，Personal 原數學與預設不改，In game 共用此函式且選 choice=Swing%、Blend=1；保留 Density／Bat speed／滑桿，預設所有球數、可選僅看目前球數。依當前投手手別及打擊側篩選，來源是所選年度完整賽季描述，不是 before-date 情蒐預測。

`batter_service._build_batter_location_points` 只新增 `p_throws`／`stand` 欄位供前端篩選；沒有新 API、沒有補抓或重建 PR。舊分區 API／快取仍保留，但此圖已不依賴。原始資料、球路及影片未修改；Personal 顯示 X=-plate_x 只反轉一次回 replay 實體座標，3D 保留好球帶邊界、去除內部九格線，貼圖涵蓋平滑資料的帶外範圍。既有 Pitch Scout 僅在使用者開啟面板時請求，仍用原 prior-date 契約，不與整季熱圖混稱。

共用熱圖與快取來源／數學檢查、一遍 direct vue-tsc、逐球來源手別／站側／Swing flags 與 UTF-8 檢查完成；未開瀏覽器、server、截圖、DOM 或宣稱畫面通過。人工檢查入口 `/pitcher-personal?tab=in-game` 與 Game Replay：預設 Swing%／100%、平滑無灰色九格、切球／打者／手別及滑桿更新。其他模型／Slice 與動作設計仍暫停，沒有開始 Slice 11。

## 2026-11-14：Slices 6–10 完成、UTF-8 修復、研究模型保留晉升門檻

使用者授權「可以 開始slice6-10」，網路中斷後要求接續並修復 Slice 1–5 的問號亂碼。本輪已完成 `pitcher-decision-support` P0／0–10，**12/24**；11–21 planned、22 deferred。亂碼來自先前寫入字元轉成問號，已依 evidence 重寫權威 `PROJECT_TRACKER.json`，再產生主文件、前端快照與進度表；本專案內容已檢查 UTF-8 與連續問號。不要只改產生的 Markdown。其他專案既有佔位字樣不在本次修正範圍。

研究產物在 `data/research/decision_support_temporal_20261114/`；小型證據 `data/sample/petehub_pitcher_decision_slice6_v1.json` 至 `slice10_v1.json`。`protocol.json` 在訓練前凍結，`models/` 保存各 fold 的 joblib／metadata，`validation.json` 與 **151 檔 SHA manifest** 保存來源檢查；正式 Stuff／Location metadata SHA 不變，既有正式 Stamina／Performance State 未替換。研究方法與正式分數不同，不得直接補進正式快取。

Slice 6–7：四個參考期，2021 H2 使用截至 2021-07-01、2022 使用截至 2021 年底、2023 使用截至 2022 年底、2024–2026 均凍結截至 2023 年底；訓練比賽必須在 cutoff 前已結束。主要速球只取此前已關閉登板的 FF／SI／FC，至少 20 球。以官方 eventIndex 逐球和 Statcast 速度／位置／球種驗證對位，歧義不硬配。研究 Location 預測位置／情境的投手正向 RE，研究 Stuff 預測扣除位置／情境後的物理殘差，並非正式 marginal-context Stuff+。2021 上半年 346,433 顆實投保留暖機；2022–2026 研究 Plus 覆蓋約 98–99%。100 是訓練參考中心，不保證當年中位數 100，也不以 110 解讀為好 10%。

Slice 8–9：SP 前 20＋至少 15 球、RP 前 5＋至少 5 球，分開 Quality／Physical／Command，保留同球種基準、支援比例、近似 80% 抽樣區間與 n/(n+20) 收縮權重（不是經校準的正確機率）。早段／晚段只納入來源可用且對位的實投；>8h 中斷重新暖機。Ridge 角色預期控制用球數、早段狀態、已關閉歷史及嚴格更早的打席邊界近期用球、休息、連續日、同日、過去角色／長局數與 PA-LI。候選僅附登板前已結束登板的最後觀測狀態，不用本場前五球，不是準備度預測；所有個別排名關閉。2024 SP 有 prefix 的登板 4,716、RP 13,529；短登板、支援不足與 2021 暖機保留缺值。

時間檢查曾抓到候選 ASOF 的同名欄位衝突，已改用唯一的 `completed_state_available_at`；不能把 prefix 自身的過去基準 `history_available_at` 當成該完整登板狀態可用時點。候選必須同時滿足 `max(prior_state_closed_at, prior_state_observed_at) = prior_state_available_at < cutoff`。另有 2026 一顆投球完成時間比換投事件晚 6.474 秒，歷史可用時點取兩者較晚；不得提早採用。最終候選與決策時間檢查皆為零違規。本版先發評到 100 球、牛棚評到 60 球，超出範圍決策狀態為 `outside_modeled_pitch_count` 並清空分數及區間，不把最後一次分數當作仍在更新。

Slice 10：歷史中性 WE、24-state／延長賽收縮 RE、預期絕對 WE 波動的研究 **PA-LI**；不是同年實際 WPA 平均，也不宣稱精確重製 FanGraphs LI。WE 參考期內按完成比賽時間 80/20 固定 Platt 校準；七局、終局、再見與延長賽跑者規則有測試。全部 1,099,754 個官方決策都有前置列，暖機／壘包或來源不可靠不填分，缺 LI 不補 1。2024 固定 WE Brier 0.157961、log loss 0.472171；中性 WE 不包含球隊強弱或換投效果。

**下游只用窄特徵契約**：`pitch_features_YEAR`、`decision_states_YEAR`、`context_features_YEAR`、`candidate_state_priors_YEAR`；`pitch_labels_YEAR`／`context_labels_YEAR` 是另存結果。`observations`／`features`／`scored` 是訓練與稽核倉儲，包含結果欄位，不得整列交給決策模型。模型參考下的實現 WPA／守方 RE24 不是換投因果歸屬，原始來源 WPA 仍保留在 play 表。

事件身分修正：發現原 parser 將部分代跑當作當下打者替換；改為只倒推真正打者的替換鏈，僅改官方 events／decisions 的 `batter_id`，其餘欄位與投手／時間／實投／負荷／候選排除保持一致，保存 `before_identity_*`、`batter_identity_changes_*` 與 `batter_identity_repair.json`。剩餘 27 顆來源打者 ID 歧異另列 `batter_identity_disagreements_YEAR` 與 `source_batter_consistent`；後續對戰模型必須確認或排除。此錯誤 ID 未列入本輪模型輸入。修復腳本重跑只驗證，不覆寫原始修正證據。

2024 已觀測 prefix 路徑比較：SP Quality RMSE 2.2869 vs 近期負荷基準 2.4408，Command 2.0890 vs 2.9139；RP Quality 4.9598 vs 5.3614，Command 4.7608 vs 6.4539。另有純用球數基準及重疊 prefix 描述性持續度。這些不是下一段預測或決策因果驗證；Plus 的物理殘差增量很小（Location RMSE 0.244997，加入 Stuff 殘差 0.244993），不晉升正式模型。2025／2026 只評分與覆蓋，沒有檢視其結果指標來挑模型；2026 是歷史重播，不是前瞻部署。

重跑順序（backend .venv）：`freeze_decision_temporal_protocol.py` → `build_decision_temporal_observations.py --year YEAR` 六年 → `--references` → `train_decision_temporal_plus.py` → `build_decision_temporal_context.py` → `build_decision_prefix_states.py` → `repair_decision_batter_identity.py` → `finalize_decision_temporal_research.py` → `export_pitcher_decision_plan.py` → `sync_project_tracker.py`。prefix 支援 `--fit-only` 與不重訓的 `--publish-only`；不要無故重跑已完成訓練。正式 guard／協定不可默默重設。

已完成 22 個局部 pytest、一次直接 vue-tsc、UTF-8／權威與產生快照一致性及六年時間／鍵檢查；均為 source-only，沒有 browser／server／DOM／截圖或任何畫面驗收。`/lab/decision-support` 新增 Slice 6–10 結果區、覆蓋表與限制，**新增畫面仍待使用者人工驗收**。未開始 Slice 11、xWPA／xRE24 行動模型、Personal 電池條、In game 同步、換投燈號或任何 Ballpark Slice。

## 2026-11-14：授權 Slices 2–5，研究資料層交付、新結果待人工

使用者回覆「都可以 開始繼續slice2-5」，Slice 1 新報告區塊已人工接受。本輪 `pitcher-decision-support` P0／0／1／2／3／4／5 done，7/24，6–21 planned、22 deferred；未開始 Slice 6。`/lab/decision-support` 新增 Slices 2–5 摘要、逐年表與名單信心限制，舊 Slice 0／1 明示補齊前快照。僅新增結果區待使用者人工驗收，不撤銷既有 P0／Slice 1 驗收。沒有 browser／server／DOM／截圖。

Slice 2：兩場最新公開 Savant game CSV 精準修復，2024 game746731：319→320（PA68 第4球改回 blocked_ball、第5球 strikeout），2026 game823244：10→258；DB／年度 gzip CSV／本機 meta 已同步。`data/research/decision_support_slice2_20261114/` 保存原始 game／CSV／meta 備份與來源 URL／UTC／SHA。其他 game 的全列 hash 不變，CSV EXCEPT ALL round-trip 通過；既有 lookup 原已完整，不重建全季。正式 Plus／Stamina／Performance State 產物不重訓、不晉升；舊衍生快照不冒充新來源，後續依版本處理。

Slice 3：`data/research/decision_support_pipeline_20261114/` 保存六年 `events_YEAR`／`plays_YEAR`／`decisions_YEAR`／`appearances_YEAR`／`roster_YEAR`／`runners_YEAR`。共14,577場、4,866,152事件、4,270,416顆實投、1,099,754 play、125,429登板段（含21零球段／重新上丘，不是官方G）。唯一鍵與 BF 對既有官方帳本一致，結果只存 play 一次；386個 WE 邊界留 null 待 Slice10。代跑承接壘包、打席中換投、繼承跑者、零球、再見與2021七局已處理；121場七局依 linescore.scheduledInnings，不從缺欄的 gameData.game 猜9。未知壘包標記，3場來源時鐘問題／234個邊界另標，不強改時間；Statcast與官方逐球不能僅按pitch_number假定同鍵。

Slice 4：`workload_YEAR`／`workload_sessions`／`closed_role_history` 共125,412實投session（4個中斷重開session），依UTC嚴格 t'<t、跨隊／SP-RP累積1/3/7/14日滾動小時窗。紐約日期算連續登板，同日多場不依gameID；>8h切段是資料規則，不是恢復假設。封閉後才使用總用球／角色歷史，前2021／春訓／小聯盟未知，2021開頭13,187邊界標14日左截斷。200獨立邊界×4視窗 brute-force一致；所有決策時間違規／重複0。2021七局修正沒有改負荷輸入的實投key/actor/time指紋。

Slice 5：`bullpen_sets_YEAR`／`bullpen_candidates_YEAR` 是完整官方game-day玩家名單的**名義候選**，不是最終出賽者名單或已證實實際可用牛棚。72組指定日期active-roster公開快照保存在`dated_roster_probes/`：66一致、6衝突；大多數日期仍`official_game_roster_date_unverified`，另有不足／衝突標記。候選排除現任、已用、換下、位置切換不明與常規三打者門檻不支持者，附嚴格過去負荷、前次用球、連續日、同日、先發／長局數歷史；醫療／熱身 null、精確同日異動／停賽未知，所有 `individual_ranking_allowed=false`。不得宣稱全日期active驗證、完整當下可用或最佳人選；Slice6須先凍結這些信心／排除條件。

重跑命令（backend .venv）：`scripts/repair_pitcher_decision_sources.py` → `scripts/build_pitcher_decision_ledger.py --year YEAR` → `scripts/build_pitcher_decision_workload.py` → `scripts/build_pitcher_decision_candidates.py`（可 `--year`）→ `scripts/finalize_pitcher_decision_foundation.py` → `scripts/export_pitcher_decision_plan.py` → `scripts/sync_project_tracker.py`。源碼在新 service `app/services/pitcher_decision_ledger.py`，小型證據 `data/sample/petehub_pitcher_decision_slice2_v1.json` 至 slice5。14局部pytest、一次vue-tsc、六年key／時間／名義候選排除／null可用性及1,066,310列候選負荷對精確SQL四視窗一致性檢查通過；畫面仍待人工。未訓練xWPA／xRE24、未做Personal／In game電池／預警，也未開始任何Ballpark Slice。

## 2026-11-12：Pitcher Decision Lab 規劃頁通過、Slice 1 完成

使用者回覆「通過 開始slice1」，P0 規劃頁人工驗收完成。本輪 Slice 1 完成六年賽程／來源與缺漏核對，`pitcher-decision-support` 目前 P0／0／1 done，2–21 planned，22 deferred，3/24。主文件 `PITCHER_DECISION_SUPPORT.md` 與前端快照由 `backend/scripts/export_pitcher_decision_plan.py` 產生；`/lab/decision-support` 新增 Slice 1 結果區，僅此新增區待人工，不撤銷 P0 既有驗收。

Slice 1 只新取 6 份無 key／cookie 的公開 StatsAPI 賽程，沿用捕手研究 14,577 場既有官方 raw feed，讀取所有來源 DB 均 read_only 且 mtime／size 未變。唯一完成賽程／本機 IDs 均 14,577，缺整場與整日 0；2021／2024／2026 各 1 場 Cancelled 排除（abstractGameState=Final 也可能取消，須依 detailedState）。2026-03-25 game 823244 本機 10 球 vs feed 258 顆實投，缺 248；2024-04-06 game 746731 PA68/pitch5 另 1 顆需核對來源修訂。2022 game663053、2023 game716704／717170 的最後比分差異是再見 balk，不能當缺投球。另有 14,017 本機編號鍵不對應、262 官方完成 play 無本機列、598 本機序列無終結事件；多含自動球／零球／時鐘與編號語意，留 Slice 3 正規化，不直接刪資料。

完整 Slice 1 evidence 在 `data/research/decision_support_slice1_20261112/`（sources URL／UTC／SHA、逐年 games／issues／feed inventory、逐日 CSV、report）；小型版本化證據 `data/sample/petehub_pitcher_decision_slice1_audit_v1.json`。可重跑 `backend/scripts/audit_pitcher_decision_sources.py --year YEAR --fetch-schedule`、`--year YEAR`、最後 `--finalize`。3 局部 pytest、六年 source／hash／snapshot／UTF-8 與一次 vue-tsc 通過；未開 browser／server／截圖。資料核對完成不等於資料已修復或新增畫面通過。

下一步須使用者指示 Slice 2，僅對上述兩個 game IDs 核對／補抓 Statcast，官方 feed 估新增下載 0；不要重抓全季。**本輪未補寫來源、重訓、重建歷史指標、Personal／In game 或任何 Ballpark Slice。** 正式 Stamina／Performance State 版本及其 gate 保留；2026 僅回溯，2027+ 才前瞻。

更新日期：2026-11-14
專案根目錄：`C:\intern\project_transfer`

## 最新背景修正：全站純黑（2026-11-10，待人工）

使用者要求全域搜尋並修正母站／Game等仍非黑色的背景。全域background／surface／muted／plot-bg改為#000，移除body橘色漸層；首頁、Game、投打個人頁、Lab、比較、輪值、球隊、登入／註冊、管理頁及Ballpark等局部裝飾漸層與寫死面板底色同步改黑。基礎文字／邊界色適配黑底，Location Lab原淺色畫布的軸字／框線同步調整。保留資料色階、圖例、狀態／選取色、場景圖片及3D場景內容。只改CSS，播放／API／跳轉腳本未改；CSS與來源一致性檢查通過，不代表畫面驗收。未開瀏覽器／server／截圖，待使用者驗母站Game與其他頁；Slice狀態不變。

## 最新小修：全場景浮動提示移除、室內無 guide（待人工）

使用者指出前批只移除portal提示，室內物件／NPC提示仍在。現移除runtime整個浮動prompt文字物件及所有GUIDE · generic頭頂標籤；Campus guide人物保留但沒有浮動字。自動guide只建立Campus，室內／吸菸區generic guide不渲染也不出現在可互動目錄／nearest triggers，避免隱形guide。固定設施招牌／Coach-GM地面標示、Nearby HUD、E/Enter/R/C和實際物件入口保留。沒有新增球員NPC或動作。僅兩個runtime/catalog檔案局部修改，畫面／操作需使用者本人驗；不重跑build/typecheck或browser。

## 最新：DaPeter Logo／純黑 Ballpark，3I 逐球熱區＋Pitch scout 待人工

使用者提供 `C:\Users\郭睿承\Pictures\dapeter.png`，原檔複製為 `frontend/public/brand/dapeter-logo.png`（1672×941，SHA256 74687b57e6e98058d124837a001a8c57057943b82c14f3b540c32aaf0ac3ace5），無重畫／修圖。共用SiteBrandMark／PetehubLogo接Classic app header、首頁、投手首頁、登入／註冊、Ballpark與favicon；兩舊theme皆DaPeter，原首頁／登入目的地保留，球隊徽不改。Ballpark Walk及Static頁首／外圍改純黑；body attribute只在Ballpark生效，不改場景PNG。原圖與跳轉／底色由使用者人工驗。

使用者已接受上一批打者切換加速，再授權逐球情境熱區＋Pitch scout兩短批，現已接入共用Game／Personal。新增Game Center Slice3I in_progress，6/18；Ballpark仍40/66。預設逐球context，使用比賽當日以前資料，固定投手手別／打者側、count、前球type/result，30球門檻逐層回退；PA>30 prior gate、每格分母5、絕對率非PR，取消勾選保留整季PR。Scout按鍵顯示歷史Swing/Take／family／集中區與世界座標收縮環；不使用當球type／location／outcome、不宣稱意圖／預測／最佳球。冷取數等候再播、有限下一球預讀及late guard。五項backend tests、request／Vue cache／rate contour與renderer-free geometry source checks、一次vue-tsc及局部SFC compile通過，非人工驗收；source約414/196/0.3ms非UI延遲。詳見GAME_CENTER_ANALYSIS_MODULES.md／API_CONTRACTS.md。先請用戶驗新功能，不開browser／server／DOM／截圖，不恢復任何人物動作／節點／density。Batter scout未啟用，既有Sequence仍全季描述branch。

本文件只保存「接手下一個對話所需」的短摘要。專案完整歷史已移至 `docs/archive/PROJECT_HISTORY.md`，不得在每次開新對話時整份載入。

## 2026-11-09 最新修正交付待人工

Game／Personal 同用 PitchReplayPanel：左側原寬、篩選右緣對齊回放，右欄上移、投打資訊卡下接 compact Sequence；點擊續播、一鍵收合與 PR 熱圖保留，density 已依用戶取消。中斷後已接續完成 This PA 排除未來球（只同 game／pitcher／PA、較小 pitch_number）、白球 hover／pick、可操作的球員／影片連結；Replay payload 沿用既有 Stuff／Location／Stamina 資料接線。Ballpark 建築入口浮動「Team Office · E / Enter」類提示移除，入口／R 等操作保留。前球／比較篩選 source checks、局部 backend replay payload pytest 1 passed、一次 vue-tsc 通過，均非畫面通過。下一步只請用戶驗 This PA 首球／換PA、白球資訊／連結／影片、Ballpark 提示移除；不開瀏覽器、不恢復動態重建、不開始新 Slice、不改 done。後續細節見 GAME_CENTER_ANALYSIS_MODULES.md 2026-11-09 段落。

## 2026-11-07 目前決策與下一步（下方為舊快照）

**最新掛載修正待人工：** 使用者截圖回報影片彈窗只有header/footer、沒有播放器，球場下方也沒有Sequence。元件內都有無條件heading/loading/error，故先處理新元件自動註冊／lazy掛載疑點；Game／Personal 明確 import `PitchVideoPlayer`，`PitchReplayPanel` 明確 import／直接使用 `InGameSequence`，移除 Lazy 名稱依賴。三處 SFC compiler binding 檢查確認 template 直接使用 `$setup` imported component，不經 resolveComponent；一次 vue-tsc PASS。這是 source 接線證據，不是執行中根因／播放／畫面通過。仍等用戶驗原頁刷新後彈窗原生影片、球場下方 `Sequence · Conditioned branch` 及切球同步；不再宣稱前次UI已成功。

**最新已接線待人工：** 使用者再要求移除 3D 投手、大張 Arm angle 圖與底部 Selected Pitch 表格，已移除；保留來源金點／數字／打者。熱圖 controls 與 View／Compare／Reset 同列對齊、按鍵框縮寬。投打卡改到 `PitchReplayPanel` 真正最右 sidebar，非場地內側欄，各六球種／More。下方 `InGameSequence` 改既有 **Conditioned branch**：條件是目前 balls-strikes＋打者L/R＋同PA相鄰前球；season anchors 匹配後保留同PA downstream／count descendants，不把前球 predicate 再篩後續。`/personal/sequence?previous_pitch=` 為向後相容新增，`__first__`／缺球界線明示。Game／Personal 影片彈窗共用 `PitchVideoPlayer`，既有 `teamDirectVideo` 解析 MP4→原生播放器，不嵌 Savant 整頁；保留來源連結／Retry／late-response guards。backend3局部 tests、frontend前球／影片source checks及一次vue-tsc PASS。無browser／DOM／截圖／新server。40／66不變，F2.4／F2.6／F2.7待人工，不進F3、不恢復動作。先驗五組：無投手與打叉區塊；按鍵與最右側卡片；Conditioned branch換球同步／首球缺球；影片only與關閉／錯誤；原熱圖與R返回。

**本日最新修正仍待用戶：** 使用者拒絕抱胸投手／球塊手套／熱圖透明洞與版面。3D 投手改逐球 arm-angle 固定伸臂示意（L/R、負值；腳/root不動，不動畫、不硬拉手去真實金點），手套為淺掌袋／拇指／指套並跟手朝向。熱圖低樣本／缺PR格改中性灰而非透明洞，不造PR。移除兩個 close-up 按鈕，exact-count 投打卡移側邊、主表各六球種，More pitch types 展開，窄版回下方。`check-static-pitcher-pose.mjs`／`check-batter-zone-contours.mjs` 與一次 vue-tsc PASS，無browser／DOM／截圖。40／66不變，F2.4／F2.6／F2.7繼續待人工，F2.5跳過，不恢復捕捉／動畫或自動進F3。先交這批給使用者驗。

**最新交付：使用者要求完成 F2.4／F2.6／F2.7、跳過 F2.5，不再動態重建。** 已實作共用 `PitchReleaseGuide` 逐球金色 release X／Z＋黑色 arm-angle 示意線／通用人形／正背切換，來源 XYZ／height／extension 分別保留；肩與2ft線長明示 schematic，負角度／缺值保留。圖卡不依賴 trajectory/WebGL。Game／Personal 共用，原熱圖／影片／靜態人物不改；3D 角色失敗狀態及 Retry 3D 已接。兩牛棚 canonical 直達母站 In game 新增 `bullpen=west|east`，官方 active-roster 手動選單含 freshness／retrieved/source-as-of，不替代名單、不覆蓋指定歷史投手，換人清場次、手動場次保留／最新預設，R 原房間不增加浮動按鈕。原比較／Lab／個人入口保留。局部數值／in-memory roster／lazy／cleanup source 檢查及一次 vue-tsc PASS，無 browser／DOM／截圖／server／build。證據 `petehub_static_release_delivery_v1.json`。**F2.4／F2.6／F2.7 已交付但仍 in_progress 等用戶人工回報；F2.6／E6 實測資源／裝置 gate 未完成，40／66不變；F2.5與G1–G6 deferred。** 下一步只收這批五組人工清單，不開始 F3、不恢復動畫／捕捉。完整最新紀錄在主文件頂部，下方舊「planning only」等文字已被覆蓋。

**最新靜態主線規劃：F2.4 改為 Static arm angle and release visualization；本輪只更新計畫，未改新 UI。** 使用者希望參考 Savant 正／背人形＋角度線呈現來源 arm_angle 與 release XYZ／height／extension。資料已存在：2026 正規賽 716,544 球，五欄合有 711,697、含負角度；沒有肩／肘／腕來源座標。原來源點為真實資料，示意肩點／線長／人形屬 generic；不能唯一還原身體、不能改球路配模型、不補45°、不把extension當跨步。先在母站共用 In game 做逐球靜態圖卡／線與正背視角，切球更新資料，播放只動球。

F2.1–F2.3 保留 Done；F2.5 與 G1–G6 全部 Deferred、不再阻擋當前 F2。當前剩 F2.4 → F2.6 靜態共用整合／release → F2.7 投打站功能／名單與場次選單，再 F3；F2.7 不要求動畫。總計仍40／66，F2現行必要六子項完成三個；暫緩不當完成，E6 效能／裝置仍未結案。F3–F6 業務與既有 Ballpark 2D 移動／NPC 互動方向保留。新靜態功能未實作／未人工驗，不能改 done。完整定義在主文件最上方；資料證據 `data/sample/petehub_static_release_plan_v1.json`。

**最高最新：使用者要求「暫停一切動作設計，就放個人在打擊區跟投手丘」。** 已停用動作研究入口、Perdomo 自動載入與套模，投打人物只顯示 ready 靜態站姿；Play／Timeline 仍是原來源球路，熱圖與出手資料保留。G5 改 Deferred，G3／G4 保持 Deferred，40／66 不變；不得因舊授權恢復動作、捕捉、訓練或下一批。歷史候選與素材留存，不是人工通過。本次不跑畫面／瀏覽器／測試流程，立即交回。

中斷前已修正熱圖第二個根因：建快取的全域 Python DuckDB 1.5.2 與運行後端 .venv 的 1.5.5 版本標籤不一致，實際投球指紋相同。移除版本標籤失效比較，以 .venv 核對內容後同步快取；兩手別 ready／Swing 九格有 PR，屬 source 回應核對，不是畫面驗收。後端現有 --reload 程序已載入新 worker，未另開環境。下方動作開工／待下一批敘述都被本段覆蓋。

**最新追加授權及交付：Perdomo B 接到主場景 3D 打者，分批完成，第一批待使用者。** 共用 Game／Personal In game 的 Scene playback 選「Perdomo · B swing reference」再 Play，L／R 可切，原 Pause／Replay／Speed／Timeline 驅動相同場景；可切回 Historical pitch。不是只有獨立標點面板。B body／影像平面 root＋通用握棒／ground clearance、neutral 腳向；雙腳 X／Z 可移動。缺失段留空，無實測 bat endpoints／contact；參考模式隱藏未同步歷史球路／出手數字，熱圖依 Perdomo＋來源投手手別保留。衣服鞋子資產不改，投手開關仍 false。

熱圖根因：DuckDB 整檔 stamp 因影片表更新而變，舊 PR 基準 stale，色值全 null。改以正規賽投球欄位內容 fingerprint，重建 2026 基準 571 合格／705 groups；Perdomo 兩手別 Swing／Whiff 九格有 PR。過期訊息移到收合外、有 Retry、不快取 stale。7 局部後端 tests、Vue 編譯與 rig source 數值檢查通過，不是畫面／自然度通過。G5 in_progress／40 of 66；入口同下方母站網址。先等用戶驗熱圖、左右打與來源、握棒／衣物／鞋子／腳步、播放／seek／切模式，再做下一批；不恢復投手模仿。

**最新 G5 局部授權：Perdomo 實際左右打各一支，先驗來源標點＋B 骨架，接在母站共用 Game／Personal In game 收合面板。** 入口 `http://127.0.0.1:3000/pitcher-personal?year=2026&role=SP&team=SD&pitcher_id=681190&game_pk=823246&tab=in-game`，展開「Geraldo Perdomo · 左右打揮棒標點試作」切換 L／R。`output/ballpark/perdomo-swing-v1/` 保存來源、manifest、raw-v2、兩側 review 與 rejected 首輪候選；API 沿既有登入保護 `/api/personal/motion-review/batter/672695/{L|R}/{data|video}`。

左／右明列分析窗口 1.05–4.1／0.05–4.1 秒，影片完整時間保留，切鏡前特寫不入模。人體觀測率 80.2／84.8%，雙肘雙腕同時信心達門檻僅 14.3／3.7%，遮擋不足以交付可靠完整揮棒。來源低信心點留空；B 對應估測骨段灰色虛線，短缺口僅供模型上下文、不顯示補點影格。非實測場地三維／步幅，未套人物、未訓練、未鏡射另一側、未造 bat endpoint／contact time。需使用者驗身份、準備至收棒與腳步、左右手／遮擋、播放／seek／相機及換側；尚未人工接受。

`data/sample/petehub_perdomo_swing_pilot_v1.json` 記來源契約／Vue 編譯檢查及外部 repo 檢視。`sernadesigns/baseball-game` 只有 console、隨機結果、局數／壘包／記分與事件拆分可參考，無動作素材／捕捉；未複製程式或安裝依賴。G5 in_progress、40／66 不變。**投手 G3／G4 仍 deferred，停用開關與原快取 SHA 保留，不因打者試作恢復投手模仿。** 下方「本輪不再辨識」限制指投手；這次僅使用者新授權的打者源影片研究，無 app 瀏覽器／截圖／DOM 畫面驗證。

**2026-11-07 最新：使用者拒絕 Burnes／Kelly 人物套模，指出腳位固定、缺少實際大跨步，決定停止投手動作模仿，改保留來源出手資訊。** B 的相機相對深度與影像平面 hip 位移沒有可靠的球場前後 root／步幅；extension 不能當作跨步距離。兩支 B 標點的接受不等於人物動作接受。

已撤下兩人人物動作預覽，關閉 B retarget、procedural delivery 與舊 video retarget，分析場景隱藏投手人物。共用 Game／Personal In game 僅播放原來源球路，獨立顯示 Release X／Y／Z（出手高度）、Arm angle、Extension；缺值 unavailable、不套 45°。保留金色真出手點／高度線，Release close-up 對焦來源點。標點研究區預設收合，來源資料保存，不再處理人物動畫。

缺失診斷／快取候選覆蓋率研究保存在 `data/sample/petehub_pitch_motion_quality_v1.json`，僅啟發式，不證明合理投球。`petehub_b_reference_retarget_v1.json` 已記使用者拒絕；骨長、finite、seek 與旋轉數值檢查不可當步幅或自然度通過。

40／66 不變。F2.4 改為來源出手資訊模式，待使用者驗新呈現；G3／G4 動作重構 deferred，未經新指示不再訓練、下載、辨識或套模。本次僅必要編譯檢查，無瀏覽器／截圖／DOM 畫面驗證。下方人物動作規劃為舊快照，本段優先。

**2026-11-07 最新：使用者接受 Thompson「B · MotionBERT-Lite · 側別修正」局部版本，並授權響尾蛇先發每人先做 1 支、標點與 B 骨架接入母站 In game。** 此接受只涵蓋原局部候選，不等於全球員／完整重構／角色 retarget 通過。原 Thompson raw 與 Yesavage ref5 SHA `f2b3a65fefd7a2ea6856bbfa230b66cf35fd981a85db5c9ab1130c05a0ad0fe2` 保留。

首批依當次官方 AZ active roster 快照，交集本機 2026 至少 3 場第一局投球的先發候選：Eduardo Rodriguez、Merrill Kelly、Brandon Pfaadt、Ryne Nelson、Mitch Bratt、Kohl Drake、Jose Cabrera、Corbin Burnes，共 8 人；這是明示篩選規則，不宣稱球隊正式輪值或補入所有 2026 出賽者。每人選定 1 支 2026 官方逐球影片，失敗替代來源／狀態均保留於 `output/ballpark/team-motion-az-v1/manifest.json`。共 3,738 個完整來源時間軸影格，2,147 幀有部分候選骨架；缺失段留空，來源影片可播完。這些數量不是身分、接地或三維正確率。

`build_team_pitch_motion.py` 重用凍結 MotionBERT-Lite 權重，不訓練新模型、不碰原 5／10／20／holdout。逐片裁切與外觀／投手丘時間追蹤，短段不足的三人另保留原候選後改用 mound-crop-temporal-v1；身份仍需人工確認。沿每個連續有觀測且下肢信心足夠的區間，做兩狀態下肢標籤關聯；端點原解剖側別是待驗假設，不套 Thompson 的秒數、不搬動標點、不鎖腳、不跨缺失強補。原始／修正的二維與 B 三維可切換。

母站 Game 與 Personal 的共用 In game 內新增「來源標點 / B · MotionBERT-Lite · 響尾蛇先發投手」，按需載入每人的來源影片＋二維標點／B 三維骨架，同影片時鐘、暫停、變速、重播、拖軸、相機旋轉與八人姓名連結。來源日期／game／PA／pitch 獨立標示，**不是下方所選場次每球的個人動作或已接回人物網格**。檔案經現有登入保護的 `/api/personal/motion-review` 讀取，不另開 HTML／server。舊失敗角色 delivery／video retarget 仍停用。

依最新圖示移除共用 In game 的身高說明、Release／Plate、Character motion 控制與手動 2D schematic 按鈕；熱圖控制置左、View 置中、Compare／Reset view 置右並底部對齊，窄版換行。原 2D 失敗 fallback、來源球路／熱圖資料不改。此前工作使用者已明確回報通過；本批新排版與八人結果仍待用戶。

證據 `data/sample/petehub_team_pitch_motion_az_v1.json`；最窄 source 檢查核對 roster／球員鍵／完整時間／原始不變／標籤置換／有限數值／影片及模型 hash／檔案路由；Vue 編譯檢查另記。沒有瀏覽器、DOM 畫面檢查、截圖或代理操作驗收。40／66、G1／G3／F2.4 維持 in_progress；F2.5–F3 仍等動作 gate，不直接放行。

人工入口：`http://127.0.0.1:3000/pitcher-personal?year=2026&pitcher_id=593958&tab=in-game`；姓名列可換另外七人，Game 的 In game 選到同一批也可看。請驗：標點是否始終跟投手而非打者；遮擋時左右腳／真實離地是否保留；B 與來源放球／跨步的同步及缺失提示；播放／seek／變速／轉視角與換人清理；移除項目與控制列對齊。

最新中斷後用戶回報F2.4整段胸口朝本壘很不自然，要求參考影片，**未通過**。已實際分析Yesavage／Thompson兩支Savant逐球短片（playId／URL／hash／近似phase區間在`output/ballpark/f2-motion-reference-v1/`），未開browser或截app畫面。投手改側身set／lift、頭看本壘、髖先開肩後開、前腳先plant、放球後腿帶出，low-slot低抬腿／軀幹下沉、post-pitch不倒滑回踏板；保留source release／arm angle、打者與球路。這是影片觀察後的人工generic配方，不是ML／實測3D／個人mechanics。新的側身／髖肩時序／plant source檢查及既有出手／握點數值通過；vue-tsc另記結果。F2.4 in_progress、40/66，F2.5–F3暫緩等這項動作回報。中斷前尚缺的F2.4證據檔與manifest/交接收尾本輪補齊，不把舊「source PASS」當自然度驗收。

F2.4首動作批已接線待用戶：共用Chart全時間軸（pre1.2s／source flight／post0.8s）、Release／Plate seek、pause／speed／切球／hidden取消；逐球arm_angle與release XYZ／身高／手別驅動generic軀幹／手／跨步，源extension不當步幅。準備白球隨手、release後沿既有source path；左右打take／swing／unknown依description，generic收棒／recover，不造contact。修正數值發現的收棒副手脫棒（握點轉為chest frame）；左右投高矮高低slot的release與angle、重複seek、左右打61點握點與場景source檢查及一次vue-tsc PASS，無browser／畫面。40/66、F2.4 in_progress；請只交主文件最新五項人工清單，接受後依現有授權接F2.5→F2.6→F2.7→F3。此輪未動G、未全季影片抓取、不稱整段完成。證據`data/sample/petehub_replay_motion_f2_4_v1.json`；可動配方在TS，原10個ready/idle GLB clips未冒稱full-motion clip。

最新使用者授權調整計畫並開始F2.4至F3：F2.4 in_progress、40/66不變；先逐球release XYZ／arm_angle／extension／身高約束的通用投手與可seek時鐘，再左右打動作；依人工關卡接F2.5 source／adapter、F2.6整合但不假放行裝置／效能、F2.7官方名單牛棚／設施parity、F3 released Lab工具。extension不是步幅、arm_angle不是肩關節Euler角，不改真球路或把generic稱個人動作。影片學習流程已補G1資料／G3離線pose與retarget／G4個人範本與逐球約束，均planned、本輪不跑G或全季影片抓取。F2.3已接受不重問；所有新畫面仍只由用戶驗。

最新使用者明確表示這部分驗收完成：球衣／袖口／釘鞋與通用ready／idle外觀、上下鏡頭範圍小修已接受。**F2.3 Done，40/66**，不是代理畫面測試；不重問外觀。下一步F2.4投打動作與共用clock，尚未實作：先投手跨步／手對source release＋命名事件與可seek時鐘，再左右打load／stride／swing／follow-through／recover／take。來源球路、release與球速不改；無實測contact／bat path保持generic／unknown。全隊個人臉、精準edition、F2.5資料與F2.6／E6效能gate未因本次接受完成。下方in_progress／39/66／待驗均為舊快照。

最新袖口回報：釘鞋批後使用者指出隊色袖口突出，未回報F2.3通過。已移除剛性前臂圓環，袖口改用袖子原面與完全相同skin權重／POSITION／JOINTS，資產重烘焙 **4,107,456 B／13,864 tris**。只跑最窄角色source檢查，無browser／視覺驗證／重跑typecheck。白色是generic主場、客場隊色上衣灰褲，依當場攻守而非favorite team；非精準edition。僅待用戶驗左右側Ready／Idle袖口，F2.3 in_progress、F2.4 Planned，39/66不變。

最新F2.3仍未接受：使用者回報球衣不明顯與裸腳只塗色。本批加強寬鬆球衣胸腰／袖輪廓，加領袖口與開襟隊色滾邊，更新胸標／鈕扣；移除裸腳面，每腳新增獨立封閉鞋面／鞋底／四道鞋帶／八顆鞋釘，剛性蒙皮到各自foot joint，實際納入glTF／GLB。握棒、土丘、source球路與主客隊色規則不改。新GLB **4,107,044 B／13,864 tris／65 joints／10 clips**。角色source／衣服材質／釘鞋骨架數值及一次vue-tsc檢查，沒有browser／截圖／圖片比較。只等用戶在Game／Personal近看驗球衣、鞋型鞋釘、Ready／Idle接縫，F2.3 in_progress、F2.4 Planned、39/66。不要把下方舊塗色裸腳或先前候選當已接受。

最新第二輪F2.3仍被回報衣物／襪子斷裂、手腕反轉。已參考Epic官方持物two-bone IK與modular character（非宣稱MLB The Show內部程式）：改**主手palm socket帶動bat，副手IK追下握點；前臂twist與手腕分開，局部手腕偏轉≤.60rad，取消相反180度掌基底**。衣物從同一母網格重塑殼，完整原面集合分skin／cloth，接縫共用同POSITION／JOINTS／WEIGHTS與骨架，刪除圓管及最近頂點權重移植。GLB重烘焙 **4,052,180 B／14,318 tris／65 joints**；editable source／recipe／manifest更新。新手腕／掌心／接縫數值與vue-tsc PASS，無browser／截圖／圖片比較或視覺通過。只等用戶檢查肩袖／褲襪接縫、左右打正常握棒及idle拉裂；F2.3 in_progress、F2.4 Planned、39/66。土丘、extension及source球路不動；舊圓管方案是失敗候選，不再拿它當已修好。

最新F2.3人工指出握棒、裸身輪廓、雙圓土丘問題，**尚未通過**。已修：兩掌向與各節手指繞握把圓柱目標／拇指；隱藏被衣服覆蓋的解剖表面並新增獨立寬鬆skinned球衣／袖／領袖口／褲，非裸身上色，腰帶鈕扣隨之調整；遠端雙圓／截錐刪除，單一Lathe坡面土丘保留中央.254m及踏板；GLB重烘焙 **3,920,544 B／11,776 tris／65 joints**，source與manifest更新。骨架／手指距握把範圍／衣服skin、受影響scene幾何及vue-tsc PASS，無browser/畫面測試/build。只待用戶四項新修正，F2.3 in_progress、F2.4 Planned、39/66不變。

Extension答覆：有逐球release_extension與release XYZ，球路起點未改；現在顯示Source extension ft及缺值狀態。人物仍ready，與金色真release點未對齊，跨步／手部release對位是F2.4待作，不能把source起點吸附人物胸前／踏板來遮掩。舊「只有塗色衣服／14,318 tris／3,898,236 B／截錐丘」為舊候選記錄。

最高最新：使用者接受Game熱圖修正，並明確選擇「F2.3外觀批先交、接受後F2.4」。**F2.3 in_progress，F2.4 Planned，39/66不變**。已接Quaternius CC0 Standard免費Superhero Male（不是付費Regular／.blend），65 joints／14,318 tris、3,898,236 B GLB，可編輯glTF/bin/三色圖在`output/ballpark/f2-character-source-v1/`，原始source／授權與可重現Python+Node匯出保留；manifest `petehub_replay_actor_manifest_v1.json`。臉／眼是真3D網格但generic，未做個人臉／歷史背號；球衣是當場home/away與上下局推導的generic隊色款，非favorite/current team或精準edition。

共用Game／Personal新增Batter/Pitcher close-up、Show/Hide、Ready／Idle preview；列冊身高＋未知1.83m generic、左右打握點／腳位／視線、左右投對側手套、球棒／帽盔。10 clips含neutral ready/idle與八個烘焙完整左右姿勢；runtime明確正scale左右IK配方。Idle為獨立呼吸preview、Ready可停，非F2.4投打clock；金點仍真release，ready人物手尚未對release，不改source球路。缺資產保留定位guide與分析，timeout/abort/late disposal已寫；WebGL實機／perf未驗。純骨架數值＋受影響scene source＋兩replay測試＋修正後vue-tsc PASS，無browser/DOM畫面/截圖/server/build。**下一步只等用戶五項外觀清單（主文件最上方），不要直接做其餘clips或稱F2.3/F2.4 done**；外觀不喜歡就小批修，不重畫園區或回PNG人物。

最新人工回報：身高及其他項目通過，僅Game熱圖消失；使用者更正Personal熱圖正常。程式定位為共用Chart的Heatmap僅在activeView=catcher掛載，Game切Pitcher時卸載並清overlay。單行修正為3D各視角均保留Heatmap，2D仍沿catcher條件；未改統計／資料／貼圖材質，未執行瀏覽器、typecheck、build或舊audit。新修正待使用者僅驗Game三視角切換與Show heatmap／Metric，Personal原Catcher不重驗；39/66不變，不自動開始模型。

最高最新：使用者授權身高接線，已交付`player_bio_v1`（獨立schema／服務，People API依MLBAM ID按需批次，最多50人／7天TTL／失敗缺人15分鐘冷卻，raw身高＋英吋／公尺、體重／投打側、來源／時效，stale／unavailable，磁碟錯誤不擋replay）。Game／Personal共用replay帶兩人bio及nullable arm_angle；Chart顯示列冊身高，cyan線用打者height_m，缺值1.65m通用參考，不是正式模型／眼高。新服務三人live查詢成功；局部12後端測試＋3D數值身高fallback＋direct vue-tsc PASS，無browser／DOM畫面／截圖／server/build，新增畫面待使用者。F2.3／F2.4仍Planned，39/66；原2D／球路／PR／影片不改。

球速原選單／readout已有mph；主客隊球衣與臉部原只有泛稱，已在Ballpark主文件明列：F2.3共用rig／列冊比例／home-away服裝材質／通用頭臉＋分批球員外觀及來源／LOD；F2.4來源時間／1×與慢放倍率不改真實release_speed；F2.6依歷史當場home/away與攻守／球員身份接衣服，不能用favorite team或current team。具體edition未知用明示generic，單張headshot不是3D掃描／可動人物；F4仍是2D roster NPC，完整全隊臉與G個人mechanics不自動完成。本批不製作球衣／臉部／動畫。

身高來源最新補查：本機pybaseball2.2.7的`people()`走Lahman，設定archive下載URL本次HTTP404；未升級／下載整包。MLB官方People API小樣本成功，5／5（Snell、Senzel、Moreno、Judge、Ohtani）有height／weight／batSide／pitchHand，證據 `data/sample/petehub_pitch_motion_bio_source_probe_v1.json`。缺的是本機bio契約／快取，不是外部來源不存在；小樣本不等於全聯盟覆蓋，current列冊bio不冒充逐年／當場實測。使用者提出只呈現release＋手臂方向＋arm angle的可選方案，已記主文件，未直接替換F2.3／F2.4或動工；arm_angle是肩至球連線與水平夾角，缺肩點／肘腕／臂長／深度不能唯一還原人體，示意須明標generic。下一步仍可選bio接線或較小分析示意批，本輪只有來源查詢／文件，無UI／API變更、補抓全隊或驗畫面，39/66不變。

最高最新：使用者明確接受最新F2.2（含遠端紅土半徑10/3m），**F2.2 Done，39/66**；F2父項in_progress，F2.3–F2.7仍Planned，E6/F2.6量測未完成。本輪要求先做資料初查，未開始模型／動畫。2021–2026本機DuckDB唯讀盤點與2026 roster／boxscore／Timing快取結果在 `data/sample/petehub_pitch_motion_data_audit_v1.json`，可重現程式 `backend/scripts/audit_pitch_motion_sources.py`。2026 716,544筆R：arm_angle711,723（99.33%，868位投手都有至少一筆），球路所需release/velocity/acceleration713,878（99.63%），手別100%；bat_speed等scalar在指定揮棒分母97.23%，不是逐幀bat path。六年度庫無height/weight或逐幀骨架；既有roster72筆、boxscore284位person也未保留身高／體重。arm_angle在Movement有用，但In game replay scalar未轉出，需nullable契約接線；身高不可由sz_top/release_z估。建議模型前先補有來源與時效的bio快取＋replay motion availability小批，不自行補抓或開模型。初查不等於F2.5 adapter完成；下方38/66及F2.2待驗為舊快照。

最高最新：使用者接受主隊預設選場，要求姓名白色後F1即結案，並授權F2及子項。白色link/visited已改，**F1 Done；F2 in_progress；F2.1 Done（資料／技術契約），F2.2 in_progress（新三維場地待用戶），38/66**。F2.3–F2.7依已排人工gates待執行，G/F4/H未開工。不要把舊「F2未授權」當現況，也不要直接宣稱F2全完成。

本批 Three.js/@types **0.187.0** 精確依賴與lockfile；Chart async client元件→mounted dynamic scene import，不進app shell。新場地同世界原值球路、丘／踏板／本壘／打擊框／zone，捕手／投手／側面preset與真orbit/dolly。金點是實際release，cyan僅站位/通用高度guide；正式可動模型下一批F2.3，不能把guide當球員。舊背景照片與PNG打者、任意前景translate撤接，原檔保留；2D schematic fallback不含這些圖，影片／白字姓名／PR／熱圖／exact-count兩卡／R保留。物理座標(X,Z,-Y)*.3048，source feet不變；API／backend公式未改。基準b7d720c加 `output/ballpark/f2-preflight-v1/f1-preserved-ui.patch`保留最新F1差異，這輪沒有commit/push。

`check-pitch-replay-3d.mjs`純數值/scene-graph/lazy source檢查＋一次direct vue-tsc PASS，無WebGL renderer／browser／DOM畫面／截圖／server/build；不代表新透視／GPU／手感通過，E6/F2.6仍待量測。契約／來源／hashes見 `petehub_pitch_replay_3d_f2_1_2_v1.json`及Ballpark主文件最上方，使用者只測新五項幾何／相機清單；不要重問F1或再產人物PNG。F2.2場地尺度接受後接F2.3可編輯rig與ready外觀，再F2.4動作／clock，遵守10分鐘拆批及用戶本人畫面驗收。

最新F1人工回報：使用者表示其他沒有問題，只要求Game預設在當日有主隊比賽時選主隊場。已小修：明確有效game_pk優先，其次favorite team的主／客場，最後首場；不為主隊跳日期或清除Viewing team篩選，主隊即時變更時有對應場可改選。既有F1來源檢查新增四種情況後PASS，沒跑browser/build/typecheck。原F1其餘交付接受，不重問整套；僅新主隊小修待確認，F1保持in_progress、36/66；F2未開工。以下五項全待驗文字為本次回報之前快照。

最高最新：使用者授權 git push → 收可保留 UI → F1。前段142檔 checkpoint **d25f602 已推 origin/main**；F1 source implementation 已交付，tracker 改 in_progress、仍36／66，等新五項人工清單；不把「開始」當驗收。Game 保留並同步 year/date/game_pk/pitcher_id/tab、歷史場日期還原／latest-request／empty-error-retry；Leaderboard 同步 year/team/tab/role 與 cutoff 限制；Campus GAME／三物件／記分板／DOM 連結沿用 canonical routes，球隊與年度保留。真名 Personal 連結／收合說明／exact-count 卡片與 API 沿用，逐球 details 也用姓名；無浮動R，鍵盤R及輸入／彈窗guard保留。F1純Node/Vue資料契約與一次vue-tsc PASS，無browser／DOM／HTTP／server／backend全測；證據 `petehub_ballpark_f1_source_gate_v1.json`，完整≤5項清單見Ballpark主文件最上方。F1待用戶，F2七子項全Planned，拒絕貼圖候選留待F2替換，不自動開工。下方「未提交checkpoint／F1尚planned」為本次交付前快照。

- 使用者否決母站 Catcher 的照片 pan／zoom、獨立前景 translate、固定 PNG 打者，以及最新下移／打擊框的整體呈現；停止微調／生成站姿貼圖，不記接受。現行候選碼仍在，本輪未回退或替換。已接受的 3H 資料／影片／PR 及 D、E1–E5 不重開。
- 已在 Ballpark tracker 新增 **F2.1–F2.7 全 Planned，36／66**（原 36／59 加七項，沒有扣除完成工作）：契約／安全點 → 三維場地／真相機／出手 → 通用可編輯 rig → 投打 clock → swing 資料 audit／adapter → 共用接線／release → 原設施 parity／兩牛棚 actors。詳細交付與人工 gates 只維護 Ballpark 主文件最上方；Game Center 主文件列消費／保留契約，不另建重複 Slice。G1–G6 保留 Planned，限後期專屬／進階 Motion Lab，重用 F2；F4 全隊 NPC、H simulation 未開工。
- 只獲授權規劃／工作盤點，**尚未獲 F2 實作開工指示**。Three.js 為優先候選，待 F2.1 來源／單位／載入／預算決策，不安裝引擎、不產模型、不把整個 2D 園區或 V2/V3 角色改成 3D。Nuxt 保持 UI／route／auth owner，母站兩頁共用 renderer。
- 開工前建議收尾：經審閱的 Git checkpoint（HEAD 3761955 與 upstream 當時 0/0，但新修改／素材仍大量未提交）；確認最新姓名／收合說明／exact-count 卡片與浮動 R 移除的有限 pending UI。舊功能入口與 R 返回先前已接受，不重問；圖片候選不再追求驗收。這輪不 stage／commit／push。
- E6 操作已接受，數值／裝置仍未量測；建議使用者保留現況基準，缺完整裝置矩陣不阻止另獲指示的隔離原型，但不能將 E6／F2.6 release 標通過。母站 Location／Sequence／Tags／Movement 仍 in_progress；影片全季補齊尚無本輪完成證據，皆分開列帳、不擅自重跑。
- source 球路已由 release_pos_x/y/z 重建；問題是照片／投影沒有同世界對齊，不能把球起點吸附丘中心或改 source 配動畫。逐球 scalar／整季平均不等於逐幀 bat path，generic／average／measured 分開。所有畫面／鏡頭／動作驗收仍由使用者本人，本輪沒有瀏覽器／截圖／server／測試／產品碼變更。

2026-11-05 最高最新（前段接受、母站新稿待驗）：使用者已明確接受「所有功能物件直接進母站」與 R 返回的前段修正；新要求移除浮動 R 提示，保留同帳號有效來源與輸入／彈窗防護下的鍵盤 R，已完成。下方單連結限定／保留中繼頁／R 待驗為舊快照。E5 done、36／59；E6 數值／裝置 gate 仍未量測，不自動開始 F。

母站共用 In game 新增投打真名 Personal 連結、收合熱圖說明與 Catcher guide、全季同側同 exact count 的投手／打者球種卡片；API `/api/games/matchup-context`，原始軌跡／影片與已接受的 PR 計算不改。新寫實背景 v2、打者 v4（依使用者最後的白色大學球衣照片姿勢，非真球員建模）；舊側向 v2 與未接入背向 v3 均被否決。捕手現在背景／打者／本壘板／好球帶／熱圖／球路共同 pan／zoom；投手保留 3D orbit。最新素材／縮放與新增 UI 仍待使用者，不能記 visual PASS。資料契約／來源證據見 Game Center 主文件與 `petehub_in_game_catcher_redesign_v1.json`。不得自行瀏覽器／截圖／操作驗證。

最高最新：使用者「都通過」接受直接跳過單連結中繼頁與放大提示文字；不再重問。本輪按要求在 BallparkClassicReturn.vue 加入母站 R 回來源房間，僅有效且屬目前帳號的來源 token 啟用；輸入／選單／可編輯／彈窗／IME／Ctrl-Meta-Alt／長按／已處理事件不觸發，卸載移除 listener，沿 E5 恢復位置。這項是使用者新授權，舊文件「Classic 不註冊 R」不得拿來否決，但仍不能搶表單輸入。R 小修待使用者驗收，沒跑瀏覽器/typecheck/build/audit；36／59不變。下一個未完成仍 E6 效能／裝置證據，之後 F1 Game/Leaderboard、F2 投打設施；真實球隊 NPC 是 F4，未自動開工。

最高最新：使用者回報 E5／E6「操作上都沒問題」，E5 依整體人工操作接受 Done，36／59；E6 操作接受但數值效能／裝置未量測，不放行、不捏造特定裝置 PASS。新要求已小修：只有一個 Classic 目的地的 links 物件直接導航（含 Coach workspace），不再中繼確認；多工具選擇及 Game／In game／選人／對話保留。保存 team／season／checkpoint／返回，admin 限制不變。Canvas 互動／guide／出口／方向文字分別放大至20／18／20／22px、粗體、高對比、雙倍文字解析度。新小修等使用者驗收，不重跑 typecheck／build／舊audit／瀏覽器。下方 E5 待驗及35／59 是歷史快照；F4 未開工。

2026-11-05 最高最新：使用者明確釐清 E3～E4「都通過」，E3／E3.1–E3.3／E4 全 Done，35／59；先前限縮成 Campus 兩項是代理誤讀，不重問舊清單。使用者接著授權 E5～E6，已交付 E5 versioned 本機帳號隔離位置／面向／房間／Viewing team 保存、refresh／relogin／Classic 返回、安全座標與壞版／壞檔 fallback；不做 server／跨裝置同步、不動 avatar profile。Portal spawn 只使用一次並清 query，C／R 與 Safe reset 保持指定入口。E6 新增手動 Record 20 seconds／JSON（dev 標示、raw frames／moving／p95／heap availability／owned runtime counters）、reduced motion／Canvas 切換保留 pose、context-loss 與清理。七組來源契約＋單次 direct vue-tsc PASS，完全沒開瀏覽器／截圖／操作／另開 server。E5／E6 in_progress 待新五項人工清單；正式部署 LCP／input／bundle、forced-GC retained heap／GPU／真低階裝置及多瀏覽器尚未量測，不可把 dev sample 當 release PASS。詳見主文件最上方 E5／E6 段與 `petehub_ballpark_e5_e6_source_gate_v1.json`、`petehub_ballpark_e5_e6_release_gate_v1.json`。F4 真實球隊 NPC／隨機刷新／個別美術未開始；核准背景／碰撞未改。下方所有 E3/E4 pending、30／59、局部接受是舊快照，本段與 tracker 優先。

2026-11-05 最新 E3／E4 交付待驗：使用者授權 E3＋E4（含 E3.1–E3.3），五項 source implementation 已完成但保持 in_progress，30／59 不變，等使用者五項人工驗收。44 個互動／guide 綁定、10 位虛構 stationary idle guide、物件 E-Enter／點擊／DOM 選單、mini-map／九場景 travel、Nuxt paused overlay／URL／focus／scroll／close-back 與 Classic 原設施返回連結。Game／左右牛棚重用母站 Vue/API，官方 roster freshness 保留；Shape 與 In game 分離。舊五場景業務物件為命名入口＋Classic equivalent，完整房內 F parity、真實球員／隨機巡遊／個別對話／活動動畫未完成且未開工。核准背景／collision／v4 環境 JSON 未改；app.vue 只加條件式返回連結，無全域引擎；PitcherInGameTab 只加 optional select-game event。來源證據 `petehub_ballpark_e3_e4_source_gate_v1.json`；互動契約與直接 vue-tsc PASS，不是畫面驗收，沒有 browser／截圖／DOM 視覺檢查／角色操作。完整五項清單見主文件最新 E3／E4 段，網址 `/ballpark/play`。不可提前 done 或自動開始 E5／E6／F；下方「E3 未開工」是歷史快照。

最新 NPC 需求釐清：使用者所指為「所屬隊的真實球員，隨機出現在園區與各房間」，不是 generic guide。現有正式素材僅 V3 User＋V2 Gabriel Moreno 樣本，未完成全隊球員。F4 需要官方 roster 身分、V2 代表素材、全園區／各房間生成與對話；數量／時機／去重／巡遊／活動規格仍待細化，不能把 Clubhouse 8–10 代表誤讀為只在該房間出現。本輪不開始建模／隨機球員實作。Campus guide 僅見標籤的回報，來源定位為 [770,811] 被 west-entry-fence depth815 蓋住，已把該 guide 獨立站位改 [850,745]，不抬高所有 NPC depth 或修改背景／遮罩／碰撞；修正待使用者人工確認。E3.3／E4 未驗收完成，不標 done。舊來源 gate 的 guide anchor/hash 是修正前快照，未為這項小修重跑 typecheck/build/audit。

## 1. 開始順序與權威來源

最新人工回報：使用者對 Campus guide 完整顯示及 E／Enter／點擊開啟對話兩項回覆「兩個都可以」，兩項已接受，不重問。其餘 E3／E4 完整清單尚未明確確認，五項 Slice 保持 in_progress，30／59；程式實作至 E4，E5／E6／F4 未開始。不能把本次局部回覆擴大成全部房間／Game／牛棚／Classic／travel／權限通過。上方 guide 修正待驗文字為本次回覆之前快照。

開始工作前：

1. 用 UTF-8 完整閱讀`docs/NEXT_CHAT_HANDOFF.md`：目前跨對話限制、近期修改與接手注意事項。
2. 用`Get-Content -Raw -Encoding UTF8`解析完整`docs/PROJECT_TRACKER.json`，但先只輸出專案摘要與本次相關project；它是專案、Slice、狀態與下一步的唯一權威來源，不必把整份JSON印進對話。
3. 用 UTF-8 完整閱讀`docs/AGENT_WORKFLOW.md`：前後端、文件生命週期與更新規則。
4. 只讀本次工作直接相關的契約或專案主文件；不要預載全部 `docs/` 或歷史封存。

`docs/PROJECT_TRACKER.md`由 JSON 自動生成，不可單獨手改。若摘要、舊報告或歷史紀錄與 tracker／現行契約衝突，以 tracker 與現行契約為準。

開始前一律執行唯讀 `git status --short`。工作樹可能有未提交修改；不得 reset、checkout、restore、clean 或覆寫不相關內容。所有中文 Markdown／JSON 使用 UTF-8；PowerShell 讀取時明確使用 `Get-Content -Raw -Encoding UTF8`。

`C:\Users\郭睿承\Desktop\實習個案\abs2025\claude`與`C:\轉移\mlbpython`只可唯讀參考，除非使用者明確授權修改。

對話中的「更新區」固定指首頁入口 **Per aspera ad astra** 對應的 `/admin/updates` 頁面；除非使用者另行指定，不要把它解讀為 tracker、交接文件或其他更新流程。

## 2. 當前進度（由 tracker 自動同步）

2026-11-05 最新聯盟PR／Outside修正待驗：使用者授權15–25分鐘兩批完整處理，選打者角度（低Whiff/SwStr等偏紅）與更鮮艷色盤。離線腳本 `build_batter_zone_baseline.py --year 2026`已完成唯一一次全季建置：716,544球／662打者、571名PA>30、705 hand/zone/metric reference groups；JSON在data/MLB2026/batter_zone_baseline_v1.json（4,130,003bytes）。共用原aggregate_zone_rates，格分母>=10、至少5peer才有PR；weighted league mean與equal-batter midrank PR分開，ties=50。AVG/wOBA/HH/Contact等高紅，Whiff/SwStr/CalledStrike/Strike/CSW/O-Swing反向，Swing/ZSwing/Foul/Inplay為頻率不評好壞。API附league avg／raw/colorPR／peerN／status；cache含DB/WAL與算法fingerprint，raw cache deepcopy，不在HTTP重建；先只有2026，其他年或stale無PR不得退回舊絕對值給色。前端顏色PR0藍#0050ff、50近白、100紅#ff142d／alpha.86，保留16metric原值／分母，平滑PR不是原百分比。16 targeted tests與PR source-contour／direct vue-tsc PASS；AJ Ewing805999 vsR中心Swing83.61 vsLG75.42 rawPR81.48、Whiff5.88 vsLG10.50 favorablePR76.01；數值不是實際畫面通過。

同批使用者指出Outside zones大矩形及橫向接縫：改白框外距離<.28的窄圓角halo、向外漸淡且上限低於內圈；同色alpha合compound path。只改顯示，不刪帶外球／不改表值或PR；帶外仍粗分組示意，非逐球KDE。最後一輪source-contour／vue-tsc通過，等使用者確認新配色、Ewing左右投／PR、Outside開關與旋轉縮放；未用browser／截圖／fixture／新server。證據petehub_batter_zone_pr_source_gate_v1.json，3H仍in_progress，Ballpark30／59、E3未開工不變。下方舊絕對色階／13項／初版hash皆為先前快照。

2026-11-05 最新熱圖等高線風格待驗：使用者要求如Personal等高線上色，已共用原Personal配色／八階至 `heatmapPalette.ts`（原Scatter數學及色值不變），Ingame用 `buildZoneRateContours` 對9/17個彙整區的分子／分母高斯插值，48×48採樣＋橫列合併減少polygons。不是逐球KDE或新增統計解析度，UI已提示表格為精確原值；缺樣本洞保留空白、真0冷色、Z/O不跨inside/outside混色。原白線／座標／16指標數據／球路及帶外開關保留，camera只重投影。新source-only數學檢查腳本PASS、一次direct vue-tsc PASS，無後端重跑／build／browser或畫面驗收。使用者可在Personal In game及Game Catcher檢查平滑樣式／比率切換／拖曳縮放，3H未done，BallparkE3仍未開工。舊hash／方塊色盤說明是前版快照。

2026-11-05 最新母站熱圖outcome extension：使用者要求AVG/wOBA/HardHit%，同選單已擴至16項。Service讀取launch_speed/woba_value/woba_denom，以完成PA最後pitch做唯一結果入格（不套每球）；AVG H/AB、wOBA有效原權重／正分母、HardHit>=95mph／有有效初速的場內BBE，缺值不補0。Schema numerator/denominator允許浮點，metric metadata新增format；前端AVG/wOBA三位小數、HardHit百分比，獨立圖例／色階不把wOBA當百分比或截斷實值。10項targeted測試、8個格式／色階assertions及一次direct vue-tsc PASS，無browser／畫面測試。實際2026 batter682998 vsR有位置結束球H84/AB400、wOBA144.35/455、HH140/300僅唯讀資料對照；source gate `petehub_batter_in_game_outcome_metrics_v1.json`。3H仍in_progress，請使用者重新整理Personal In game／Game Catcher，驗三項新指標、分母／缺資料、左右投與原熱圖比例／播放。Ballpark30／59及E3未開工不變；下方13項／初版hash屬舊快照。

2026-11-05 最新熱圖比例修正待驗：使用者提供catcher畫面指出好球帶視覺失衡，已僅改Chart通用人物catcher縮放0.95→0.76、人物定位與好球帶同深度；BatterInGameHeatmap帶外八區預設隱藏，新增Outside zones開關，選O比率自動顯示。白框17吋／原sz_bot/top、Statcast球路、率分母與全17區數值表不變。未重跑資料測試／typecheck/build或任何畫面測試；3H仍待用戶驗收。本次只小幅呈現修正，下方初版來源hash／測試屬之前快照，不當作本次畫面PASS。

2026-11-05 最新母站熱圖第一版：使用者授權完整可操作第一版，已新增 `GET /api/batters/personal/zone-rates`、schema/service、`BatterInGameHeatmap.vue` 與共用 chart catcher overlay，Game／Personal同步；Ballpark 30／59不變，E3未開工。整季唯一完成PA>30資格，從所選球 p_throws 預選左右投；手動L/R/All、13種比率、九格＋8帶外區、開關／圖例／數值分母表。事件flags與PA計數共用既有實作；率與分母逐格算，null不是0，低樣本淡色。每球sz高度正常化、17吋寬與原projection；舊Discipline固定框不同且未改，不能說Z/O逐格完全同值。新API唯讀必要欄位，不載入影片／Plus、不改軌跡；client latest-request／cache與server DB/WAL revision LRU隔離資料。七項targeted測試＋單次direct vue-tsc PASS，2026打者682998實際R/L樣本coverage相符；既有API未登入401，無替代帳號／fixture／browser或畫面測試。來源證據 `petehub_batter_in_game_heatmap_source_gate_v1.json`，五項人工清單在 GAME_CENTER_ANALYSIS_MODULES.md 6.1。3H仍in_progress，待用戶登入在Personal In game與Game Catcher視角驗收。下方「熱圖尚未接母站」屬本次之前規劃快照。E3框架及3.1舊五場景／3.2三新設施／3.3genericNPC對話travel只說明，未開工。

2026-11-05 最新 E2.5 通過與手別確認：使用者對 v4 五項人工清單回覆「都可以」，E2.5 Done，30／59，E2 原項及 E2.1–E2.5 全部完成。已同步 tracker／主文件／v4 acceptance metadata／manifest，來源檢查證據保留初次 hash 快照，不重跑 typecheck／匯出檢查／畫面測試；E3 尚未開工。使用者提醒投手手別已有欄位，已確認 replay 每球 scalar columns 包含 p_throws、summary 有 pitcher_hand，前端 Selected Pitch Throws 使用 p_throws；Batter Personal 原始 rows 及 pitcher_hand_split 也有它。熱圖後續可直接用選球的 p_throws 自動選左右投；需要補 Discipline 查詢參數與各格比率，不是新造或推測手別資料。詳見 GAME_CENTER_ANALYSIS_MODULES.md 6.1。本輪沒有母站功能修改。下方 E2.5 pending／29／59 屬歷史快照。

2026-11-05 最新 E2.5 開工／統一包交付：使用者明確要求 E2.5，現 in_progress，29／59 不變（人工待驗）。新增 `build_ballpark_scene_package.py` 組包 v3＋Game＋Batting/Pitcher＋annex，輸出 `scene-kit-v4.json` 628 行（每個座標記錄保持 compact，不是新加數千行邏輯）；原來源／背景留存。runtime 與 play fallback 改單一 v4，9 場景／59 物件 index、211 collision／147 foreground／21 portals／2 hotspots；manifest／九場景 SVG／compact JSON 在 scenes-v4。來源組合／實際 imports、59 refs、portal/spawn、尺寸／可重現匯出及單次直接 vue-tsc PASS；不重跑舊 BFS／build／完整 audit，無瀏覽器／畫面測試。下一步使用者驗統一包固定導覽、Campus 三新站、C-R、team與fallback，不重審畫風，不自行開始 E3。NPC：E3.3 通用角色／靠近對話基礎，F4 才所屬隊伍 8–10 名 V2 美術／真實名單／個別對話及吸菸聊天，F2 牛棚投手，正式 mechanics G3–G5。

同次使用者詢問共用 In game Catcher 視角打者九宮格，已明確選「整季總 PA > 30」資格（不是手別 PA）並要求自由切換各比率；依當前投手 p_throws 預選 vs LHP/RHP，允許切換、分母及空值／低樣本需正確。現有 Batter Discipline 有 pitcher_hand_split，但 route/useApi/service 沒有獨立 pitcher_hand filter，stand 是打者站位，不可混用；現有 heatmap 多為density不能冒充比率。具體需求／資料與cache／九宮格捕手projection／驗收方向已寫 `GAME_CENTER_ANALYSIS_MODULES.md` 6.1。熱圖未實作母站，3H仍in_progress；後續沿同共用面板做，不分裂新模組、不改軌跡。此規格不代表本輪已做 NPC 或熱區UI。

2026-11-05 最新人工通過：使用者對新增後門／吸菸區及五項清單（含物件盤點）回覆「都可以 通過」，E2.1 Done，29／59；E2 原項及 E2.1–E2.4 均完成，E2.5 仍 Planned，未開工。新門／C-R 往返／新區及盤點 acceptance metadata 已同步，不再重問。使用者接著詢問 User/NPC 走路、蹲、坐、抽菸、碰拳、臥推、傳接球、揮棒是否已規劃：現有正式素材只有 idle/walk；吸菸聊天 E3.3/F4、牛棚 generic 投球 F2、正式 pipeline/投球/揮棒 G3-G5 已有方向；其他日常／社交／訓練動作與 User 主動動作選單尚無完整 clip／接點／狀態／驗收規格。候選需求記於主文件最新動作盤點，尚未凍結新 Slice 或授權動畫開工；不重開 D4、不產角色、不自行開始 E2.5／E3／F／G。下方 E2.1 待驗與 28／59 屬歷史快照。

2026-11-05 接續中斷完成：使用者已接受 E2、E2.3，兩項 Done，總進度 28／59。新指示為 Clubhouse 餐飲區右牆黃框增小門，靠近 C 進吸菸庭院，南出口 R 回同門旁；之後由使用者盤點才可關 E2.1，不能提前記 done。新素材 `clubhouse-backdoor-v1.png`（實際寬 1670 明確映射世界 1672）及 `clubhouse-smoking-area-v1.png`，原圖／v3 source 保留不覆寫。獨立 `scene-kit-clubhouse-annex-v1.json` 包含 Clubhouse 背景 override／portal addition、吸菸庭院 17 collision／15 foreground／1 R 出口／5 物件候選；runtime 支援 C 門與固定導覽，保留 Nuxt URL／team／focus 與等價按鈕。盤點現在九場景／59 物件；新增長椅、煙灰缸、兩個未來球員抽菸／聊天站位及返回門。完整 prompt／來源 hash／縮放／檢查與五項人工清單在 `petehub_ballpark_clubhouse_annex_v1.json`。中斷前兩處 JSON tuple 型別錯誤已修正，直接 vue-tsc 重跑 PASS；資料／站位檢查 PASS，不代表畫面通過，未開瀏覽器／操作場景。新門／庭院／C-R 返回待使用者驗收，E2.1 等盤點；E2.5 改規劃九場景統一包，尚未開始。未來偶爾球員抽菸／聊天寫入 E3.3／F4，遊戲虛構情境不推論真人習慣，名單／頻率／動畫／對話待細化，本次未新增 NPC 或動畫。不重開已過 E2／E2.2–E2.4／D5／E1，也不自行開始 E2.5／E3 之後。下方舊進度與待驗文字以本段及 tracker 為準。

2026-11-04 最新驗收：使用者對 Pitcher In game v2 及三項人工清單回覆「都可以」，E2.4 Done，26／59；E2.2 Game、D5／E1 保持 done，不再要求重驗。已同步 Pitcher provenance／場景 acceptance metadata／manifest／盤點。尚未明確人工結案：E2 原輸入防護／失焦暫停表單／移動 Safe reset／可用 touch-gamepad；E2.1 52 物件盤點完整性及功能分配；E2.3 Batting 房間入口／走道圍網遮擋／R 出口／team與direct fallback。E2.5 尚未製作，不能當現成待驗或自行開工。隨機投手／投球／選單仍為 E3.2／E4／F2 future requirements，本次只記使用者人工通過，無瀏覽器／操作測試。下方 Pitcher 待驗與 25／59 文字皆為歷史快照。

2026-11-04 最新 Pitcher 配置變更：使用者要求兩牛棚改 In game、移除左台原 In game，並規劃未來隨機所屬投手投球與投手／場次選單。局部 image_gen 編修為 `pitcher-mound-v2.png`（原 v1 保留），runtime 改讀 v2；碰撞／遮擋／portal 不改。`scene-kit-e2-3-4-v1.json` 將舊 `bullpen-lanes` 拆為 `in-game-west`／`in-game-east`，左 `pitch-analysis` 僅 Shape，Pitcher 6 物件、全盤點 52。編修 prompt／hash 與 future contract 存 `petehub_ballpark_pitcher_in_game_layout_v2.json`，可編輯匯出／manifest／盤點同步。新圖／配置待使用者於 `/ballpark/play?room=pitcher-mound` 驗收；E2.4 仍 in_progress，25／59 不變，不假裝已接受 v2。F2 已補隨機投手／generic 投球（favorite team 預設、Viewing team 切換、官方 active-roster 候選、手動選擇優先、無資料狀態、分開歷史軌跡）；E3.2／E4 預留等價選單／共用 Personal In game 與面板返回。角色／刷新／動畫／選單尚未實作；道內 actor 需在 F2 拆前後網遮擋。舊 e2_3_4 source gate 保留原 hash／typecheck 歷史，不當成本次新圖 PASS，沒有瀏覽器或操作測試，不提前開始 E3／E4／F2。

2026-11-04 最新 Game 人工通過／Batting 與 Pitcher 交付（優先於下方舊待驗快照）：使用者明確回報 Game 介面通過，E2.2 Done，Ballpark 25／59；D5／E1 保持 done。按同次開工指示，兩張已核准原圖 byte-identical 複製為 `batting-cages-v1.png`／`pitcher-mound-v1.png`，新增獨立 `scene-kit-e2-3-4-v1.json`：Batting 16 collision／14 foreground，Pitcher 19 collision／17 foreground，各 1 R 出口／5 物件定位。runtime／play.vue 加兩房間固定導覽及 Campus batting／pitching portal overrides，R 回各自 Campus 到達點，保留 team query／Static／Classic。原五場景 v3 hash 不變，並非 E2.5 八場景統一包。可編輯 SVG／compact JSON、manifest、盤點與來源證據同步；只做新包數值幾何／匯出及一次直接 vue-tsc，無瀏覽器／操作驗收。人工網址 `/ballpark/play?room=batting-cages`、`?room=pitcher-mound`，依 `petehub_ballpark_e2_3_4_source_gate_v1.json` 五項檢查；E2.3／E2.4 保持 in_progress 等使用者回報。物件功能仍 E3.2／F2，投手 In game 共用母站模組尚未由場景物件啟動。不得重審已核准素材、重新開 D5／E1 或開始 E2.5／E3／E4／E5／F；E2／E2.1 仍待獨立明確結案。

2026-11-04 最新三圖核准／Game 製作：使用者明確回覆「三張都可以接受」，Game／Batting／Pitcher 設計已核准，不再要求同圖批准。按耗時限制先交 E2.2 短批 Game：`game-center-v1.png` 原圖 byte-identical，`scene-kit-e2-2-v1.json` 獨立追加 21 collision／19 foreground／1 return portal／3 未接線物件 bounds；可編輯 SVG／compact JSON 在 `output/ballpark/scenes-e2-2-v1/`，manifest 與來源證據 `petehub_ballpark_e2_2_source_gate_v1.json` 已保存。runtime 與 `/ballpark/play` 加 Game；只覆蓋 Campus GAME target，原 v3 五場景 hash 0bf16290… 不變。可由 Campus E/Enter 或固定 Game 按鍵進入，靠南側 CAMPUS 出口按 R 回 Campus GAME 到達點；Static／Classic／Viewing team 保留。數值幾何／物件站位、可重現匯出及單次直接 vue-tsc PASS，沒有 Nuxt prepare/build／瀏覽器／畫面／操作測試。Game URL `/ballpark/play?room=game-center` 及五項人工清單見來源證據；等使用者回報才可關 E2.2。Batting／Pitcher 美術已接受但未分層／接線，下一短批續做，不重新產圖；E2.1 不因藝術核准自動 done。24／59 不變，D5／E1 done 不重開，不開始 E2.5／E3／E4／E5／F；Schedule／Analysis／In game 仍未啟用，頁面有明確說明且保留 direct Game 入口。下段「候選待核准／未改 runtime」只屬核准前紀錄。

2026-11-04 最新 E2.2–E2.4：使用者重新要求開始三站製作，已沿用盤點配置、用內建 image_gen 以既有 Team Office clean v1 作畫風參考，產出三張 1672×941 候選，保存在 `output/ballpark/e2-facilities-v1/`（Game Center／Batting Cages／Pitcher Mound）。完整 prompt、原始輸出路徑、參考來源／hash、大小／PNG hash 記於 `petehub_ballpark_e2_facility_concepts_v1.json`，盤點表補候選參照及投手共用 Personal In game context。候選待使用者核准，未修改既有五場景／runtime，沒有新碰撞、foreground、portal／互動範圍，也沒有代理畫面／瀏覽器／圖片比較／操作驗收。新圖依素材規範停在 concept gate；確認後才製作可編輯包與接線。使用者的「E2.1盤點完的話 開始2.2-2.4」記為開工指示，不擅自當完整盤點／新圖人工通過；E2.1–E2.4 均維持 in_progress，24／59，D5／E1 done 不重開。下一步只請使用者確認這三張新圖或指出具體修改，不再要求同一 Campus GAME 門／既有背景核准；不開始 E2.5／E3／E4／E5／F。

2026-11-04 最新影片補抓方向（取代下段「需取得分批方向」）：使用者改要求在 Per aspera ad astra 的 `/admin/updates` 自行按鍵啟動，已新增 `AdminVideoBackfill.vue`「補齊缺漏影片」，沿用既有 video job／StatsAPI worker，只補所選年度未快取完整的場次，不跑全更新／模型。狀態每 5 秒讀取，顯示每 50 場保存後的覆蓋率、待補數、active／latest job、失敗及重試；同 backend 程序防重複排隊。關閉頁面仍執行，後端須保持運行；重啟會遺失記憶體工作狀態，使用者再按可跳過已保存場次，非 durable queue／自動續跑。server admin＋精確 peter1010 授權未改。6 項針對性後端測試、兩個 SFC／TypeScript 語法檢查 PASS，未做完整 typecheck/build／瀏覽器／播放驗收。代理沒有啟動全量補抓；985 場為先前單場補抓後的缺漏快照，應以面板即時統計為準。3H／Ballpark Slice 狀態不變；待使用者自行按鍵、離頁返回確認工作狀態，並在補後確認 Stuff／In game 影片，官方無影片者不得造鏈或當播放通過。

2026-11-04 最新首頁／影片事故：使用者回報首頁 index.vue dynamic import 失敗，HTTP 診斷定位到 reka-ui 舊 optimize hash 回 504 `Outdated Optimize Dep`。只重啟原 3000 前端程序（原 PID 10316→43976），未刪快取或新增平行 UI server，未改首頁碼；最佳化完成後首頁兩層依賴 33 個模組 HTTP 均 200（reka-ui／lucide hash cb5a93d4），不是瀏覽器畫面通過，仍請使用者自行重新整理確認。復原日誌在 `.runlogs/frontend-recovery-20261104-145057.*.log`。

影片診斷：2026 lookup 原有 424,030 rows／1,443 of 2,429 games，11-02 metadata 記 986 failures；8 月 joined video 為 0，9 月僅部分，因此 Stuff／In game 可同時缺影片，非所有資料消失。來源由 StatsAPI playByPlay 每球 playId→lookup→pitches_enriched 依 game/PA/pitch join；既有 service 的有效樣本 game 824948 pitcher 688297 仍 48／48 rows 有影片 identity。使用者已要求補齊；本短批先用原 backfill_video_lookup(max_games=1) 補 game 822708（2026-07-12），joined 281／281 rows 有影片，現 424,311 lookup rows／1,444 games，查詢剩 **985** 場不完整。此前先試讀的另一場 822678 為 308 playIds，但未宣稱已寫入。未做前端影片播放驗收。

寫入前原三份 lookup CSV／meta 備份在 `data/MLB2026/video_lookup_backups/before-single-game-20261104-145057/`；新 meta 的 failed_games=[] 只代表這一場批次無失敗，絕不是全季補齊。未啟動全量 985 場長跑；需依使用者時間止損規則取得分批方向（建議先 50 場，進度／錯誤可見、可續跑，無結果工具不超過 60 秒），不可盲重跑全季或清空既有 lookup。首頁驗收與影片補抓是獨立事項，不把任一 HTTP／資料結果記作 3H 人工通過。

2026-11-04 最新 In game 逐球 followup：使用者希望比照 Stuff 看每球資訊及開影片。共用圖表／面板已補詳細欄位、軌跡 hover／鍵盤聚焦資訊、點擊或 Enter／Space 選球並開影片；使用獨立 open-video 事件，不由下拉／自動換球觸發影片。保留 Open Video 與無映射說明，Game／Personal 兩端同步；只讀現有 payload，不新增 API／補造 Plus 或改軌跡。缺值／零值／影片 URL／資料不變與兩個 SFC 語法來源檢查 PASS，未重跑 typecheck/build／完整舊測試，也沒有 browser／圖片／實際互動驗收；3H 維持 in_progress，人工清單已補。前段初次 typecheck／v1 證據為先前快照，不能冒充本次新 hash 或互動通過。

2026-11-04 最新母站優先：使用者明確要求先把 Game 球路面板共用並接入投手個人頁，分頁叫 **In game**（不可叫 Replay）、預設所選年度最近一次出賽。新增 Game Center **3H in_progress**（5／17，3D–3G done 不重開）：共用 `PitchReplayPanel.vue`、`PitcherInGameTab.vue`、排序／篩選工具 `pitcherInGame.ts`；Game replay 分支改委派，Personal 新增 lazy 分頁，既有圖表僅加可自訂 title。沿用 personalOutings 與 game/pitcher replay API/cache，不改後端／座標公式或新增整季軌跡；有效 game_pk 深連結優先，無效退最近場。source-only 八項檢查＋單次 Nuxt typecheck PASS；證據 `petehub_pitcher_in_game_source_gate_v1.json`，五項人工清單在主文件 `GAME_CENTER_ANALYSIS_MODULES.md` 3.3。使用者驗收 `/pitcher-personal?tab=in-game` 與 `/games/today` 的原 Replay；代理未開瀏覽器、截圖或 server，不宣稱新 UI 通過。Ballpark 24／59 及 E2.1–E2.4 暫留原狀，本輪不做新圖／場景接線，未授權 E3／F。

2026-11-04 最新開工（優先於下方舊待驗／未授權文字）：使用者明確回報「E1可以，開始E2.1–2.4」，**E1 Done、24／59**，人工清單的 E1 兩項以整體接受同步，不推定裝置／GPU／效能；不再要求 E1 重驗。E2 維持正向回饋待明確結案。E2.1–E2.4 In progress 第一短批：新增 `petehub_ballpark_object_catalog_v1.json`、`build_ballpark_object_catalog.py` 與生成的 `output/ballpark/object-catalog-v1.md`，共 51 語意物件／候選＋現行全量 138 collision／82 foreground／16 portals／2 hotspots。source pin／ID／refs／來源覆蓋檢查 PASS，不是畫面完整性或互動 PASS；幾何列不是獨立物件數，未定位物件／背景裝飾群明列限制。

接續先讓使用者確認盤點表與三站 layout：Game 賽程／分析台／回放；Batting 名冊／個人分析／比較／Lab／練習網；Pitcher 名冊／球路／比較／工具／投球道；皆保留南側中央 R 出口與開放主走道。配置確認後才產三張新背景候選，每張經使用者核准才製作碰撞／foreground／portal 包。目前尚無新圖／新場景幾何，也沒有 runtime 修改或任何瀏覽器／圖片測試；既有五場景／D5 不重開。本輪授權只到 E2.1–E2.4，不自動做 E2.5／E3／E4／E5／F，也不重做角色。完整表由 JSON 生成，勿手改生成 MD 或將 planned intent 當既有功能。

2026-11-04 最新 Slice 重排（優先於後方歷史數量）：使用者要求把全部既有房間物件及三個新設施明確納入規劃。新增 E2.1 全場景物件／功能盤點、E2.2 Game、E2.3 Batting Cages、E2.4 Pitcher Mound、E2.5 八場景包；E3 收斂共用互動框架，新增 E3.1 既有五場景物件、E3.2 三新站物件、E3.3 generic NPC／對話／mini-map／fast travel。新增八個獨立 Planned 工作包，**23／59**，不是原有進度退回；D1–D5 不重開。僅文件規劃，沒有製作新圖／資料／程式，不等於授權開工；下一個建議為另獲指示後 E2.1。細節與依賴見主文件 Section E。

使用者回報「E2 目前測試沒大問題」，只記正向整體回饋，未補造個別輸入／硬體通過；E1／E2 保持 in_progress，E1 仍待快速切換／取消與 Classic 離開返回不重複畫布／角色／輸入的明確人工結案。使用者詢問 E1 能否 done 不視為已回報通過。三站目前直連 Classic，沒有 R 出口且 Back 可能回較舊的 Training URL；這是 E4 的來源設施／物件及關閉／history bridge、E5 的安全位置恢復範圍，不以重排宣稱已修復，也不拿精確位置恢復阻擋 E1 lifecycle 驗收。新背景先功能配置再新圖核准／分層製作；既有背景不重畫，E3 接線不代替 F 業務 parity。全部畫面由使用者驗收，無代理瀏覽器／測試 server／截圖／subagent。

2026-11-04 最新 E2 三處碰撞修正：Team Office 中央雙門／盆栽壁龕、右側入口盆栽櫃，以及 Clubhouse 左側電視上方櫃體已補獨立碰撞，現行 **138／82／16**。來源／匯出同步，針對性 numeric 阻擋／鄰近走道／出生點／入口／來源差異檢查 PASS；使用者畫面與手感尚未確認，不重開 D5、不開始 E3。此前 E1/E2「未改碰撞」僅指初次交付；本次三項為使用者後報的 E2 修正。沒有重跑 typecheck/build/完整 audit，既有 D5/E1-E2 證據是當時快照，不冒充新三處人工通過。

2026-11-04 最新 E1–E2：使用者同意先做這一批。已沿用 V0 補 AbortSignal／latest-load gate，取消過期載入並忽略過期回呼；錯誤／unmount 清理 observer／visibility／abort，舊 destroy 不會清空新 canvas。E2 補失焦／表單／暫停阻擋及輸入清除，手把須回中立／放開 A 後恢復，每次按下只互動一次。D5 圖片／碰撞／zoom／速度／入口不動；新增 `runtimeGuards.ts` 與純來源檢查 `check-ballpark-runtime.mjs`，五項契約檢查＋單次 Nuxt typecheck PASS。證據／五項人工清單為 `petehub_ballpark_e1_e2_source_gate_v1.json`／`petehub_ballpark_e1_e2_manual_acceptance_v1.json`。E1／E2 in_progress，23／51 不變，等使用者測快速切換／Classic 往返／失焦暫停表單／移動相機reset／可用touch-gamepad；不代測瀏覽器、不開始 E3。靜態 import 檢查不是正式 bundle graph，Phaser 次幀銷毀不是已量測 GPU／listener 零殘留，E6 保留。

2026-11-04 最新決策：使用者明確回報 D5 驗收通過，**Section D 完成，23／51**。人工清單、場景／角色 acceptance 及資產限定 readiness 已同步；最終 `petehub_ballpark_d5_release_gate_v1.json` asset gate PASS／零 findings，135 collision／82 foreground／16 portals 不變。`production_ready=true` 只指 D5 素材，不代表網站或 E6 runtime release；實機／瀏覽器型號與數值效能未提供，不自行補測或推定。Section E 尚未授權實作，接續應從 E1 開始而非直接跳 E5。背景可於後續版本修訂並局部重驗；E3／F4 已規劃通用 NPC 與主隊 8–10 名球員，但全園區／室內隨機出現及漫遊尚無凍結規格。E5 是安全場景／位置存檔與版本／壞檔復原，不是 NPC 生成。下列 11-03 待驗紀錄為歷史，不能重新打開已驗收 D5。

2026-11-03 最新通道修正：Coach 會議桌右緣與文件櫃之間原只餘 19px，桌椅右側碰撞外緣 x556→536 後改為 39px；角色 footprint 不變。右側繞至下方通道的來源幾何檢查完成，背景／入口／其他場景不動，`collision_overrides`／匯出／manifest 已同步，總量仍 135／82／16；人工手感待驗。D5 source gate v2 早於這次修正，不宣稱新增全 gate／browser PASS，不重跑完整 build/audit。D4 保持 done，D5 保持 in_progress。

2026-11-03 D5 收尾（優先於下方早期紀錄）：最新 **135 collision／82 foreground／16 portals** 已完成 D5 source-only 檢查，零 findings，證據 `petehub_ballpark_d5_source_gate_v2.json`；v1 保留歷史。代理程式／資料工作完成，D5 仍 in_progress／22 of 51，`production_ready=false`。使用者尚需回報 `petehub_ballpark_d5_manual_acceptance_v1.json` 的五項：Team Office 新碰撞、五場景載入／遮擋／邊緣、窄版／可用實機、reduced-motion、缺圖 neutral／silhouette／Static／Classic fallback。詳細網址／步驟見主文件 D5 章節及 JSON；缺圖由使用者 DevTools 暫時封鎖請求，不刪素材、不另開 server。已驗收的 D4／隊色／RLS／Campus 網子／頁寬不重測。未測實機不當作通過；不代驗畫面、不自動進 Section E。

2026-11-03 最新 D5 followup：Team Office Coach 看板／櫃體與 GM 螢幕／櫃體穿模已依使用者要求補兩個 rear-wall-equipment 碰撞。只改獨立碰撞及同步輸出，沒有新觸發功能；現行 **135 collision／82 foreground／16 portals**。已完成針對性 source geometry／入口／走道／匯出一致檢查，使用者人工驗收仍待回報；D5 不結案、D4 不重開。下段 11-02 的 133 數量及 source gate 證據是此次修正前紀錄，不覆蓋新碰撞；不重跑整套 audit/build，不代驗畫面。

2026-11-02 最新補充（優先於後方歷史摘要）：使用者已明確回報 D4 與全部 followup「都通過，進入 D5」。**D4 Done，22／51**；favorite-team 隊色、R／L／S、移除樣本按鈕、圍網與 70vw 頁寬不再待驗。現行 v3 **133 collision／82 foreground／16 portals**。D5 已授權並補齊角色／來源／組合／紋理 source-only gate，零 findings、十項 focused tests PASS，證據在 `data/sample/petehub_ballpark_d5_source_gate_v1.json`。PNG 12.44 MiB，單房＋User RGBA8 估算 18.70 MiB，不是實測 GPU／heap。D5 只剩載入／depth／邊緣、窄版／實機、reduced-motion、缺圖 fallback 的使用者結果；不可重問 D4 功能或同張素材。`production_ready=false`，D5 保持 in_progress，無代理瀏覽器／截圖／操作驗收。FPS／LCP／cleanup 的 E6 尚未開始，不自動進入 Section E。

<!-- PROJECT_PROGRESS:START -->
Tracker updated: 2026-12-23

| Project | Status | Slices | Current direction |
| --- | --- | ---: | --- |
| Ballpark 三維化與園區重構 | in_progress | 61/97 | Ballpark 三維化 L1–L2 已收到使用者回報，後續階段尚未啟動。J2 保留官方連結及每月授權快照讀取，商業榜單展示及錄音播放仍待授權。 |
| In game 共用介面與投打場景重構 | in_progress | 26/53 | G–L、P–Q 已實作，J–K 和近期擊球調整收到正面回報，保留原分項驗收狀態。D1 待裝置數據。M1–M2、N1、O1–O2 為三投手離線試辦，正式回放仍用通用骨架，N2 暫緩。 |
| Ballpark 美術升級 | in_progress | 25/50 | B 區與 D11 已結案。靜態地圖至 3D 廣場入口另待驗收，實機效能數據待補。下一步為 C1 模型相容與單人試接。 |
| Player Similarity Migration | in_progress | 10/18 | Discuss ten-facet definitions, neutral batted-ball style, duplicated/correlated features, sparse same-side offspeed and switch-hitter support; preserve official Timing summary grain versus event Stuff. Feasibility evidence and proposal in roadmap section12; no model fitting, fixed ten clusters, radar UI or Similarity E/F implementation yet. |
| Research Workbenches & Batter Data Expansion | in_progress | 18/28 | User checks: pitcher Regression data/role/IP/photos; both-role multiple-X fits and invalidation; compatible count GLMs and missingness; both-role ML submission/progress/cancel/history/export; model comparison/coverage/prediction scatter and contained responsive layout. Core implementation through G3 delivered, no visual acceptance inferred. Next detailed pitcher-content work is planned E3-E6, beginning with user-directed E3 overview design; do not auto-start H1. |
| Batter Comparison & Research | done | 10/10 | Only reopen when a verified exact timing, stance, roster or injury source becomes available. |
| Pitch Quality Leaderboards | in_progress | 12/13 | Keep Stuff+ v2/v5 research-only; allow Location+ v2 to enter shadow monitoring, then proceed to Slice 11 historical backfill/release gate only after prospective checks. |
| 換投決策與預警研究 / Pitcher Decision Lab | in_progress | 113/134 | 止於21；下一可授權22.1為依本輪裁決打包完整模型與特徵血緣，22.2單一入口、22.3逐球一致、22.5可重現研究推論套件。23預測validation/test另按協定，24展示／25收益未開；不因研究done開警示或讀2025。 |
| RE24 & Leverage Lab | done | 5/7 | User verifies the new team gmLI distribution and WPA heatmap. Collected reference cutoff automation remains planned. |
| Daily Data Reliability | done | 7/7 | Observe the next 03:00 scheduled run in the selected mode. During the off-season, pause daily game refresh while leaving transactions enabled; use explicit --step or --retry-failed for manual recovery. |
| Project & Slice Tracker | done | 4/4 | For future material work, update the project document and tracker JSON, run the sync script, then keep only recent cross-project changes or live blockers in the concise handoff. |
| Stamina+ Research & Lab | done | 24/24 | Treat Slice 0–19 as complete. Reopen only for a genuinely untouched season validation, or begin the separate Player Health & Availability research with its event-source audit. |
| Pitcher Metric Explorer | done | 1/3 | Slice 2 can add a separate pitcher-game explorer for Game Score, WPA, pitch count and the aligned Quality／Physical／Command game states; it must not mix game rows into the season-level regression. |
| Pitcher Performance State, Collapse & Rebound | active | 28/28 | Keep the strict 2026 replay locked and wait for untouched 2027 prospective rows; compare the frozen Primary and shadow candidates append-only before any production integration. Upgrade the Lab player timeline only after a point-in-time v2 artifact is specified. |
| Player Archetypes & Pitch Strategy | active | 21/25 | When authorized, D4 uses the frozen D3 probabilities and D2 event identities to explain supported pitch-choice patterns with sample pitches and outcomes. |
| Pitch Strategy Simulation & Game Theory | planned | 0/8 | Begin Slice 0 by freezing the completed Slice 4–6D inputs, chronology, pre/post-pitch boundary and replay vocabulary before adding any new location, transition or simulation model. |
| Catcher Descriptive Metrics | done | 9/9 | No required catcher-descriptive Slice remains. Reopen only if the park-factor source URL/methodology and an exposure-weighted adjustment formula are frozen, or if a separately validated batter-response layer changes the strategy release boundary; otherwise preserve the current no-composite, no-causal-value contract. |
| Game Center Analysis Modules | in_progress | 6/18 | User validates 3I count/previous-pitch/hand context updates, season-PR toggle, empirical Scout target/probabilities, low-history fallback and pause/rapid selection. Keep 3I in_progress; no prediction-validation, visual/device PASS or resumed actor motion is implied. Existing full-season Sequence branch remains descriptive. |
| Petehub Ballpark Game System | in_progress | 40/66 | User acceptance only for latest F2 revision: pitcher/large diagram/Selected Pitch table removed; aligned heatmap/View/Compare controls and outer-right matchup sidebar; automatic Conditioned branch based on exact count/L-R batter/previous pitch, preserving PA descendants; native video-only popup in Game and Personal; original heatmap/R return. F2.4/F2.6/F2.7 still in_progress, F2.5/G motion deferred. Do not start F3 before this handoff/acceptance; E6/F2.6 performance/device release evidence remains outstanding. |
| Player Health & Availability Research | planned | 0/7 | Begin with Slice 0: audit and, if the official source is stable, backfill immutable year-scoped transaction/IL event caches before fitting any alert model. |
| Player Salary & Value | idea | 0/0 | Define trusted salary sources, the value model and slices before implementation. |
| Batter Core GMM Research | in_progress | 5/6 | User review of v3 report, PCA loadings and sensitivity. Preserve continuous facet descriptors and observed low-N data; current multi-component results are preprocessing/population sensitive. Do not auto-publish types or start a new model. A3 website manual acceptance remains pending. |
| Batter Chinese PR Tags | active | 5/6 | 情蒐 A 區已驗收。後續週／月報進度由 batter-period-reports 管理，下個 Slice 是 B1 資料與口徑盤點。 |
| Batter Weekly and Monthly Reports | done | 9/9 | Pitcher scouting follow-up is tracked under player-archetypes-pitch-strategy C1-C5. |
| Scouting Reports and Dual-Perspective Assistant | planned | 0/5 | Build reliable period reports and pitcher profiles first, then E1-E4. Descriptive chat need not wait for strategy identification; F1 requires separate Ballpark activation and current gates. |
<!-- PROJECT_PROGRESS:END -->

上表只作快速導航；完整 Slice deliverable、verification與next step仍以`PROJECT_TRACKER.json`為準。已完成專案不得因新對話自動重跑；新需求若是不同研究問題，先在tracker建立獨立Slice或專案。

## 3. 前端規定

- 研究排行榜與Lab遵守`docs/RESEARCH_DISPLAY_CONTRACT.md`：固定合格母體、tie-aware PR、越高越有利方向、同一績效色階、缺值不補0，搜尋／隊伍篩選不得改變PR母體。
- 玩家列優先顯示正式姓名、頭像與可用的個人頁連結；不可在有既有player master／leaderboard resolver時退回`Player <id>`。
- 好球帶、影片modal、排行榜控制、球員連結等既有互動應重用共用元件；不得在新頁另畫語意較少的簡化版本。
- 每張資料表／面板必須有loading、empty、error狀態；可展開列需支援鍵盤與`aria-expanded`。Ballpark 畫面、瀏覽器、碰撞與互動驗收一律由使用者本人執行；代理不得開啟或控制瀏覽器、截圖、做 DOM 視覺檢查或宣稱人工驗收通過。
- 公開導覽、Lab入口與頁面歸屬以`frontend/config/siteArchitecture.ts`及現行router為準。Vue只負責UI狀態與呈現，棒球公式留在backend service／versioned artifact。

## 4. 後端、資料與模型規定

- API契約以`docs/API_CONTRACTS.md`為準；Stuff+／Location+以`docs/PLUS_METRICS_CONTRACT.md`為準；各研究線公式與限制以該專案唯一主文件為準。
- 計算需保留原始分子、分母、樣本數、coverage、資料版本與source fingerprint。局數一律用outs計算，只有顯示時轉成棒球局數記法。
- 長時間更新使用immutable／resumable cache、atomic replace、durable progress與可針對失敗步驟重試；不得因一次重按就覆寫有效完成品或重跑全部重型步驟。
- 缺資料要標示unavailable、limited或明確fallback；不得用補值製造不存在的精確度。回歸、模型與描述性統計不得混稱，未通過時間外驗證的結果不得包裝成因果價值或production score。
- 真實大型資料與runtime secrets只留本機忽略路徑。舊Streamlit與舊資料來源不是現況權威；使用前先核對現行service、artifact與測試。

## 5. 自動更新與文件維護

- 修改`docs/PROJECT_TRACKER.json`後執行：`python backend/scripts/sync_project_tracker.py`。它會重建`PROJECT_TRACKER.md`並只替換本文件第2節的marker區塊，不改寫人工維護規則與近期事項。
- 日常資料更新、retry、heartbeat、freshness與單年度歷史回填以tracker中的`daily-data-reliability`、`docs/API_CONTRACTS.md`的Data Operations章節及`/admin/updates`為準。後端工作可在頁面關閉後繼續，但backend process必須保持運行。
- 同一小專案只維護一份人工可讀主文件；Slice是主文件內章節，不建立新的頂層`SLICE*.md`。精確執行結果存JSON／Parquet／manifest／immutable snapshots。
- 完成實質工作時：更新專案主文件、tracker JSON、執行同步、補本文件的「近期修改／未解事項」。詳細舊紀錄只追加到`docs/archive/PROJECT_HISTORY.md`，不要再膨脹本文件。

## 6. 近期修改與未解事項

### 2026-11-02 Petehub Ballpark D2.1–D2.6

- 使用者已完成最新人工驗收：Clubhouse 中央通道不再被沙發／桌子阻擋、Team Office 顯示 `◀ COACH`／`GM ▶`，且 `0.8` camera zoom 與依 viewport 高度調整的頁面尺寸可接受。
- D1、D2.1–D2.6、D3、D4 為 Done；Ballpark 進度為 22／51。D5 source-only PASS、人工 gate 待驗。
- 現行 v2 為 66 collision polygons、36 foreground masks、12 portals；Clubhouse 使用 `clubhouse-corridor-v2.png`，Team Office 有地面方向標示。source-only 技術 PASS 與使用者人工畫面驗收分開記錄。
- 使用者已完成 D2.5 五項操作及 R 出口鍵驗收。D2.6 統一包 `d2-scenes-v3` 已完成：`scene-kit-v3.json`、`petehub_ballpark_scene_manifest_v3.json`、`output/ballpark/scenes-v3/`，共 132 collision／82 foreground／16 portals。runtime／inventory 改讀 v3，舊兩包保留；背景、碰撞、遮擋、spawn 與實際入口目標逐欄等價，沿用既有人工驗收。source-only 匯出可重現／五場景 hash 與 fallback／Nuxt typecheck PASS；沒有新 browser／performance PASS。v3 source 曾逐座標展開為 7,082 行，已改回 351 行且值不變。Section E 尚未開始。
- 使用者於 2026-11-02 指定角色標準：球員／NPC 採 V2（64×96）、User 採 V3（96×144 分件）；概念圖在 `output/ballpark/character-studies/`。D4 已授權並交付實作候選：`avatar-source-v1.json`／`build_ballpark_characters.py` 獨立編寫形狀與關節姿勢，不取概念圖像素作 atlas；兩角色各 48 格（四方向 idle 4@6fps／walk 8@10fps），User 四材質圖層、neutral atlas、0–99 背號及 Moreno 樣本。八張可編輯分件 SVG 在 `output/ballpark/characters-v1/`，hash／來源／匯出工具記於 `petehub_ballpark_character_manifest_v1.json`。User 不綁定 Moreno 外觀；世界高度候選 80、footprint 維持 18×10。
- D4：Character 已接四方向／Idle／Walk／Pause 預覽及 Moreno 樣本切換，現有 Save／Undo／Reset／Cancel／API 沿用；runtime 使用保存外觀與新 atlas，不再正常使用 player-v0，缺件顯示 neutral／silhouette 並保留原外觀。角色匯出可重現與 Nuxt typecheck PASS；外觀品質、手腳動作、比例、保存及桌面／窄版／reduced-motion 由使用者驗收，尚未回報，D4 維持 in_progress／21 of 51。下一步僅等待／修正 D4 回饋；不開始 D5、Section E 或 F4 roster NPC。D5 完整角色組合／紋理／裝置 release gate 尚未跑，`production_ready=false`。
- Ballpark 畫面測試完全由使用者執行；不得使用 Playwright、CUA、computer-use、截圖、另開 UI server、登入 fixture 或替代帳號環境。

### 2026-10-30 Petehub Ballpark A3–B2

- Ballpark 專案已完成 A3 四個 repo-local skills、A4 Classic UI baseline，以及 B1 journey／fallback 與 B2 zone IA contracts。
- `/` 在 H5 決策前維持 Classic 預設首頁；未來 `/ballpark` 是可選 lazy route。走路、fast travel、direct Classic URL 必須等價，Nuxt 保持唯一 auth／router／DOM owner。
- 現有 55 條 Nuxt page routes 已全數盤點：53 條 authenticated routes 分配到 owned zones，2 條 public auth routes 留在 world 外；Video Room 在 E4 前明示沒有 standalone route。
- Ballpark tracker 為 6/40；下一個允許開始的是 B3 visual art bible。尚未加入 Phaser、Babylon 或其他 runtime dependency。
- 主文件第 11 節已凍結版本生命週期：Classic 不追溯亂標 `v0`，Ballpark 正式發布前用 `0.x`、穩定版用 SemVer；產品／build／API／DB／save／simulation／asset 各自版本化，並區分 Classic fallback、artifact rollback 與資料 downgrade。
- B3 visual art bible 已完成；concept board 只作方向參考，正式資產仍由 D2 pipeline 生產。B4 本機互動原型已通過 desktop／narrow／reduced-motion／fallback／locked browser checks，目前版本建議 `0.1.0-design-preview`。
- B4 已由使用者核准並關閉；C1 也已完成註冊主隊、帳號 profile migration、default-avatar/skip bootstrap 與修改主隊流程。8 項 auth/schema/API 測試、Nuxt UTF-8/typecheck 與 Playwright NYY bootstrap 驗證通過；下一步為 C2，不加入 Phaser。
- `AGENT_WORKFLOW.md` 已加入 System Test Agent 契約：產品碼唯讀、隔離 DATA_DIR／DB／cache／ports／build/profile、只報告不自動修；現有前端 E2E／HTTP integration／CI 仍是明確測試缺口。

### 2026-10-24 文件生命週期整理

- 原本約213 KB的交接檔已封存為`docs/archive/PROJECT_HISTORY.md`；現行交接縮為約10 KB，歷史只在需要時搜尋局部內容。
- `PROJECT_STATUS.md`與`WORKBOARD.md`確認為2026-07過時快照，已移至`docs/archive/`並標示superseded；migration／legacy文件已標示reference，不再與current status混用。
- tracker同步腳本現在同時生成`PROJECT_TRACKER.md`與本文件第2節；marker以外的人工規則不會被覆寫。

### 2026-10-24 Game Center／Outing／Stuff

- Game Center名稱解析改用年度`player_master`fallback；Box Score／Feed的姓名、頭像與個人頁連結已接回既有球員呈現契約。
- Game Center已將原本獨立的Pitching頁籤併入Box Score；頂層只保留Feed與Box Score，Box Score內依序呈現Batting與Pitching。
- Batting box改以官方boxscore的`battingOrder`重建棒次與換人層級，保留0 PA守備替補；官方payload以年度／game_pk atomic cache，來源暫時不可用時才退回逐打席輪轉。2026-09-27 HOU–ATH已核對LaMonte Wade Jr.、Nick Allen、Raynel Delgado、Jorge Barrosa、Michael Stefanic、Tommy White與Denzel Clarke均掛回正確棒次。
- Game Center Box Score的AVG與ERA統一使用官方boxscore `seasonStats`，表示截至該場結束的球季累積；其餘PA／AB／H／HR等仍是單場數據。
- Game Center與Outing Report改用共用`StrikeZoneScatter`，保留Stuff+、Location+、Stamina與影片identity；2026影片lookup損壞cache可重建，CSV輸出改atomic replace。2026-09-27 HOU–ATH實測332／332球有`video_url`。
- Pitcher Personal Stuff已重排資訊區；movement／outcome表按需展開，Stuff+ consistency移至圖下方，Pitch Out在後端計分、coverage、variability及前端圖表全部排除。
- 驗證已通過：相關backend tests 20 passed、Nuxt typecheck、UTF-8與`git diff --check`。尚未完成登入後的最終像素級browser視覺檢查。

### 接手限制

- Catcher Descriptive Metrics Slice 0–8已完成，主文件為`docs/CATCHER_DESCRIPTIVE_METRICS.md`。Park factor僅完成候選正規化；在來源URL、方法與exposure-weighted公式凍結前不得回寫指標。
- Player Archetypes & Pitch Strategy Slice 0–6D已完成，主文件為`docs/PLAYER_ARCHETYPES_PITCH_STRATEGY.md`。Pitch Strategy Simulation是獨立planned專案，不得因相關而直接重跑舊Slice。
- Pitcher Performance State維持research-only並等待真正未見的2027資料；不得用retrospective 2026結果開production gate。

## 7. 歷史與文件索引

- 完整過往進度、研究限制與事故：`docs/archive/PROJECT_HISTORY.md`（需要特定舊問題時才搜尋／局部讀取）。
- 2026-07舊產品盤點：`docs/archive/PROJECT_STATUS_2026-07.md`（已淘汰）。
- 2026-07 Pitcher Personal workboard：`docs/archive/WORKBOARD_2026-07.md`（已淘汰）。
- 文件分類、生命週期與過時稽核結果：`docs/AGENT_WORKFLOW.md`。
