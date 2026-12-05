# Research Workbenches & Batter Data Expansion

更新日期：2026-12-05（Asia/Taipei）

狀態：2026-12-05使用者已接受A1–D4，並另明確授權一次實作核心E1–E2、F1–F3、G1–G3。最新第34節交付投手101項目錄／六年coverage、共用投手Regression、描述模型及兩角色ML背景實驗；E2／F區／G3畫面待使用者驗收。第35節新增E3–E6投手內容雕琢規劃，留後續細修，H1未開始。A–D接受及其來源限制不變，未操作瀏覽器或重訓正式Plus／Decision模型。

本文件為本專案唯一人工可讀主文件；Slice 狀態以 `PROJECT_TRACKER.json` 為準。範圍是 Classic 網站的表格密度、打者資料契約、共用 Regression、擊球分布與真實球場圖，之後擴充投手 Regression。與 Ballpark 遊戲的場景／角色／碰撞工程分開，不啟動其既有待辦。

## 1. 已確認的現況

| 層級 | 已有實作 | 共用程度／缺口 |
| --- | --- | --- |
| 回歸數學 | `frontend/utils/linearRegression.ts` | Stuff Attack、BatterTimingRegression、Pitcher Metric Explorer 共用 OLS、Pearson、R²、斜率、截距、雙尾 p-value；另有 Spearman 與 ties 平均排名工具。 |
| Stuff Attack UI | `frontend/pages/batters/lab/stuff-attack.vue` | 圖表、選軸、篩選、回歸摘要內嵌在頁面，未抽成通用元件。20 個研究軸，另有非選軸分析欄與樣本數。 |
| Timing UI | `frontend/components/batter/BatterTimingRegression.vue` | 已是元件，但綁定 SwingTimingResponse、打者 ID、Timing filters 與 API；尚不能直接供投手使用。`timingRegression.ts` 有取值、complete-case、domain helper。 |
| Timing 資料 | `backend/app/services/batter_swing_regression_service.py` | 按需整合 Stuff 研究軸與 Timing summary。45 個選項含4個年齡／樣本欄，不等於45個獨有進階數據；須經 canonical key／alias 去重。 |
| 投手入口 | `/lab/pitcher-metrics` | 已有 Metric Explorer，35 個登記指標、分類選軸、coverage、OLS、Spearman、來源狀態。未完成所有可算資料盤點，不能再另開一份相同工作台。 |
| 打者榜單 | `BatterLeaderboardTable.vue` | 共用 PR、performanceColor、顯示控制，但用自製 table，未用 DataTable。310px 名字最小寬、1760px Production 最小表寬、78px 列高、58px 頭像與自動欄寬造成密度問題。 |
| 共用表格 | `components/tables/DataTable.vue` | 投手與捕手等頁使用；預設字級仍需逐消費者檢查，不能只換元件就宣稱密度改善。 |
| 資料刷新 | `backend/scripts/daily_update.py`、`admin_service.py` | 已有原始資料、模型衍生資料及 batter_timing stages；未有本專案完整 registry／球場幾何 stage。沿用既有 lock、atomic write、retry、freshness，不另建排程系統。 |

先前修復使 Henry Davis Personal／一般榜單的棒速、EV與Whiff可對上使用者案例，但 Stuff／Timing 的短打辨識、揮空事件分類與季／條件棒速基準仍須核對，不宣稱全站口徑已統一。

## 2. 產品入口與共用邊界

- 打者新增 `/batters/lab/regression`，在 `/batters/lab` 與 `/lab?area=batter` 都可到達。
- 投手擴充既有 `/lab/pitcher-metrics` 為 Pitcher Regression 主入口，在 Pitcher Lab 命名一致；保留舊 URL。是否另加別名由 E2 決定，不能產生兩份資料服務／UI。
- 擬新增 `components/research/RegressionWorkbench.vue` 與少量純函式 helper。UI 接收 metric definitions、observation rows、context、loading/error 和事件；不自行讀打者／投手 API，不硬編碼角色或球員 ID 名稱。
- 角色 adapter 負責資料載入、合法篩選、join、快取與 player links；數學沿用 `linearRegression.ts`，資料運算由既有服務與共用 metric builder 提供。
- Stuff Attack 保留面對高 Stuff+ 的研究問題與反應曲線；Timing 保留三維對位與球種矩陣。兩者用同一 Regression 元件的受限設定或預設連結，不能各維護一份回歸公式。
- 擬新增 `/batters/lab/batted-ball` 作擊球型態表與 Spray Chart 入口，再由 Personal 傳入球員／年份。這是實際歷史資料圖，不是 Ballpark 遊戲的新場景。
- 只在實作通過必要來源／型別檢查後加入可用入口，不先放導向不存在頁面的卡片。

## 3. 「所有能算能取得的欄位」契約

所有候選欄位納入可搜尋的 registry；只有已驗證、粒度相容且有有效值的欄位可進回歸。未接來源、無資料年份或無法重建的欄位仍列在目錄，顯示原因，不補零、不偽造樣本。

每個 metric 至少登記：

| 類別 | 必要資訊 |
| --- | --- |
| 身份與說明 | canonical key、aliases、名稱、中文定義、類別、角色 |
| 公式與單位 | numerator、denominator、unit、scale（0–1或0–100）、計數／率／差值／角度／模型值、是否僅為metadata |
| 粒度 | player-season／player-window／player-pitch-type／pitch，row key與可用aggregation，是否可跨球種加總或加權 |
| 支持範圍 | 可用年份／左右手／日期篩選、最低PA／swings／BBE／outs等樣本條件、實際source-supported n、coverage與missing reason |
| 來源與版本 | raw/local-derived/official-summary/research-model、來源URL或檔案、source-through、fetched-at、公式／模型版本、input fingerprint |
| 解讀與相容性 | 是否有好壞方向、代數關係／共同分母／模型target lineage、合法join與比較範圍 |

資料與分析規則：

1. 預設一季、一位球員一列、球員等權重。轉隊按 MLBAM ID 合計，球隊顯示與球隊限定樣本分開；不能把多隊列當不同人。
2. Whole season、指定日期／條件、player-pitch-type 分成明確模式。Summary不能回答任意日期或對手篩選時，顯示整季參考區或停用，不冒充篩選後結果。
3. X/Y可自由選合法欄位，不強制好壞方向；角度、Swing%、樣本量等可以探索，但不因選為軸就建立PR／能力grade。ID、rank、source status不是連續數值軸。
4. 成對排除null、NaN與Infinity，列出篩選後人數、X有效、Y有效、共同有效與排除原因；禁止只取畫面top200來回歸。
5. 顯示N、Pearson r、Spearman ρ、R²、斜率、截距、雙尾p-value與單位。少於3個完整案例、相同X/Y或零變異不執行；樣本小仍揭露，不把N≥3視為可靠性保證。
6. 回歸用實際值而非PR；預設OLS含截距，雙尾p-value僅對當前單變量關聯。揭露多重探索與代數耦合，例如OPS與OBP/SLG、K−BB與其分項、模型與其target。
7. X/Y、樣本篩選、搜尋／隊伍、來源版本改變時結果失效；保留待重新執行狀態。研究搜尋會改變分析樣本，與排行榜搜尋不改PR母體的規則分開說明。
8. 多年度合併、同人跨季／跨球種、多變量、加權回歸、信賴區間方法與樣本外預測留後續明確擴充；第一版不對重複觀測套獨立樣本p-value。
9. IP回歸以outs/3的十進位數值運算，棒球記法僅用於顯示；不能把6.1 IP當6.1。百分比、角度、左右打鏡像不靠前端猜測。
10. 正式模型與research-only欄位分開標示。Pitcher Decision封存年份／模型沿用該專案契約，本專案不得重跑、修改或發布其未授權結果。

## 4. 欄位家族與資料收集

| 領域 | 第一版盤點範圍 | 不可直接假設存在／可算 |
| --- | --- | --- |
| 打者結果 | PA/AB/H/HR/BB/K、AVG/OBP/SLG/OPS、wOBA、expected stats、地方RE24 | 自算RE24不是官方BRV；官方修訂與本地截點需分開 |
| 打者決策 | Swing/Zone Swing/Chase/Contact/Whiff、球數與左右投打split、Raw/Adjusted | Stuff條件與無Stuff門檻不可混用；Adjusted模型依版本 |
| 球棒追蹤 | Bat Speed/Fast Swing/Swing Length/Attack Angle/Direction/Ideal Angle/Path Tilt | 2021–22缺tracking、2023部分；competitive cutoff與短打排除需統一 |
| Timing | Miss Distance、三維比例及條件平均、Flawed/Perfect/Competitive | Summary不是逐次X/Y/Z；任意日期／對手需獨立來源 |
| 擊球分布 | BBE、GB/FB/LD/PU/AIR、Pull/Straight/Oppo、方向×GB/AIR、EV/LA/HH/Barrel | 不能用Attack Direction代替spray direction；官方方向邊界尚待核對 |
| 候選官方補充 | Squared-Up/Blast/Swords、官方BRV與BBE summary等 | 先稽核來源可取性、歷史、粒度、授權／使用限制與更新方法；不預先保證全部准入 |
| 投手（後段） | 結果／workload、ERA/FIP/xERA等、discipline、球速轉速位移出手、球種組合、Plus、Stamina、leverage與run value | 實測35欄登記只是起點；WAR等外部模型值不是從pitch CSV直接還原；SP/RP與混合角色定義需固定 |

收集狀態分為 available / partial / stale / not-collected / unavailable，source-through與下載時間分開；缺值永遠保留。各模組引用registry與共同builder，避免新增頁面再寫一套公式。沒有獨立確認的Squared-Up等逐球公式，不從EV與棒速自行造官方值。

## 5. Slice清單與依賴

A1–A4結果見第11–14節，B1–B4見第15／23–25節，C1–C3見第16–20節，D1–D4與延伸UI見第28–32節。最新第33節記錄使用者明確回報截至D4「全數通過」，A1–D4均done；第22節的B2未接欄與其他待辦屬當時盤點，已被後續交付／驗收取代者不得重開。E1–H1仍planned。UI人工驗收與來源檢查分開，不把已接受的示意／缺值限制改寫成完整資料或精準校準。

編號固定按階段往下排：A1–A4基礎整理、B1–B4打者Regression、C1–C3來源與擊球分布、D1–D4球場與刷新、E1–E2投手Regression、F1–F3進階回歸、G1–G3 ML實驗、H1收尾。原F1收尾移至H1；其他專案編號不變。模型階段須先完成各自協定，不因列入計畫就開始訓練。

| Slice | 交付物／邊界 | 依賴 | 驗收條件 |
| --- | --- | --- | --- |
| A1 · 契約 | 凍結metric registry、observation row、Regression props/events與各模式API設計；先寫API契約再做UI | 無 | 用兩個打者與兩個投手案例展示欄位metadata、合法／非法join、缺值與單位；不開始大量實作 |
| A2 · 表格密度 | Batter名字欄有界、44px頭像、約56–64px列高、數字14–15px、表頭12–13px；共用DataTable小型density/column設定或adapter，保留PR、排序、連結 | A1 | 固定PR母體與數值不變；100%桌面／窄版人工確認欄寬、文字、水平捲動與sticky；不全站改CSS |
| A3 · 資料盤點 | 所有打者候選欄位、服務與來源去重；產出逐年coverage、分母、公式與暴露位置的機器可讀inventory | A1 | 2021–2026核對schema→service→API→UI；區分可算、已有未顯示、僅summary、待收集與不可得；不直接以schema欄數當完成數 |
| A4 · 口徑修復 | 統一Whiff/contact taxonomy、所有短打（含in-play bunt）、competitive baseline、EV/HH/Barrel/expected-stat分母；補API漏欄 | A3 | Henry Davis等含短打、左右開弓、小樣本案例對帳；跨Personal/Leaderboard/Stuff/Timing同條件一致；不能對不相容官方數字硬調公式 |
| B1 · 共用Regression | 從既有三個消費者抽出通用workbench；沿用數學工具、加入安全取值／樣本／domain／unique chart IDs／失效狀態 | A1 | 已知資料驗證r/ρ/R²/斜率/截距/p；null、零變異、ties、常數Y、小樣本、多圖ID與鍵盤；不改原有研究問題 |
| B2 · Batter資料集 | 實作Batter Regression API adapter與版本化快取；合併可兼容的結果、discipline、bat-tracking、Timing registry | A4 | player-season唯一、metadata完整、snapshot日期可見、重複欄位去重；日期／球種無來源時明示停用；切軸不掃全季、不在請求中下載官方資料 |
| B3 · Batter入口 | `/batters/lab/regression`；分類搜尋X/Y、顯示可用人數、球員篩選、散點／回歸線／結果、球員頁連結與query還原 | B1,B2 | 總Lab與Batter Lab可達；全體有效案例參與回歸；相同條件結果可重現；每次條件改變清除舊結果；人工驗收 |
| B4 · 舊頁遷移 | Stuff Attack／Timing回歸接共用元件與dataset adapter；保留其既有篩選、曲線、profile與Personal連結 | B3 | 遷移前後同X/Y、同樣本的數字一致；Stuff+ band不悄悄傳進一般Timing；不再維護三份選軸／圖表／失效流程 |
| C1 · 官方補充來源 | 凍結來源URL、下載參數、年份、粒度、hash、截止日；收集首批缺少的官方summary與BBE參考，建立source manifests | A3 | 逐年覆蓋／revision差異報表、合法鍵、缺值與failure state；只納入實際驗證的欄位；不覆寫舊快照、不自動啟動全部歷史補跑 |
| C2 · Batted Ball資料 | BBE與14比例、方向分類builder、實際球場mapping所需keys；校準spray座標與官方direction bins | A4,C1 | Davis198 BBE與五種球型先對帳；方向×GB/AIR以全部BBE為分母；左右開弓逐球stand；missing bb_type/xy保留coverage；方向未過對帳只可標研究值 |
| C3 · 擊球分布入口 | `/batters/lab/batted-ball`分組表頭、PR/heatmap的合法欄位、Personal帶context連結；Regression註冊已發布的新分布指標 | C2,A2 | PR母體／中性傾向欄位方向先定義；Pull AIR不被誤讀為占AIR比例；不為所有分布欄硬套好壞；排序、缺值、捲動人工驗收 |
| D1 · 球場資料 | venue ID＋年份／configuration manifest；官方距離／牆高、SVG輪廓來源與版本；game_pk→actual venue mapping | A1,C1 | 30隊主場coverage表＋特殊／歷史場缺口；輪廓與距離來源不混；臨時主場、海外賽不能只靠home_team推定 |
| D2 · 單場校準 | PNC Park先導Spray Chart；同一SVG viewBox、原點／比例／方向控制、hit/event圖例、選點tooltip；僅呈現真實歷史擊球點 | D1,C2 | 本壘、壘包、界線和牆體錨點source校驗；座標殘差與缺值報告；區分hc擊球點／接球點語意／HR projected distance；人工確認放大縮小對位，不宣稱精確物理落地 |
| D3 · 全場擴充 | 把通過校準的同一元件擴到30隊主場與實際有來源的其他venue／年份 | D2 | 逐場manifest與人工驗收清單；缺輪廓或版本顯示unavailable／明示generic，不套錯誤球場；不從五個距離猜精確牆線 |
| D4 · 更新與效能 | Regression、BBE與venue artifacts接既有更新／freshness契約；明確依賴、原子快照、重試與mtime/hash失效 | C1,B2,C2,D3 | 來源失敗保留前次snapshot並標stale；冷／熱API耗時、request取消與樣本大小量測；年度補跑可恢復；靜態球場不必每日全下載 |
| E1 · 投手全盤點 | 在既有35欄目錄上盤點所有可取得／可聚合資料；加入第9節被打擊表現家族，定義SP/RP／混合角色、season與pitch-type模式、正式／研究模型版本 | B3,A4 | 同一套registry，PA／AB／BBE／swings分母清楚，outs/3數值正確，xERA來源區分、pitch-level到season加權可重建、missing不補平均；不重訓／推進Decision等其他研究 |
| E2 · Pitcher入口 | 擴充原`/lab/pitcher-metrics`為Pitcher Regression，套共用workbench與投手adapter，擴充通過盤點的欄位 | E1,B1 | 舊連結保留、合法資料全列可選、母體／角色／coverage明示；與原Explorer重疊指標同條件一致；人工驗收 |
| F1 · 多元OLS | 共用workbench支援單一Y、多個X，後端擬合、係數表、adjusted R²、殘差及CI；先限一季一球員一列等權重 | E2,B4 | 檢查rank／共線性／代數組成，明訂complete-case、樣本與特徵上限、穩健誤差及多重探索提示；同資料與已知數值案例可重現，禁止把係數稱因果 |
| F2 · 正則化回歸 | Ridge優先、Elastic Net其次；區分同季描述與預測模式，共用欄位／結果匯出 | F1 | preprocessing與調參只在development folds；固定任務／split／seed，與簡單baseline比較；不用普通OLS p-value解讀正則化係數 |
| F3 · 適用模型擴充 | 逐項准入Binomial／計數GLM、Spline／GAM；只發布有相容outcome、分母與可檢查依賴的模型 | F1,F2 | successes/trials、offset及過度離散規則清楚；不可把xwOBA當事件機率；候選逐球／重複觀測需另定粒度、群組與不確定性契約，未支援者顯示不可用 |
| G1 · ML任務與資料協定 | 同Lab分開ML工作流程；先固定target、feature clock、horizon、案例、資料快照、train/validation/test與baseline | E1,F2 | 時間前推、重疊標籤purge/gap及player/game依賴依任務明訂；處理來源歷史暴露與tracking年代限制；不挪用Decision封存資料 |
| G2 · 受控ML執行 | 沿既有job/cache機制加入提交／取消／進度、配額、seed、hash與可重現artifact；先比較線性baseline、有限RF／HGB | G1 | rows/features/CPU/記憶體/耗時上限；共同案例、train-only預處理、holdout只按凍結協定使用；不在HTTP請求或切軸時計算訓練 |
| G3 · ML實驗入口 | 打者／投手Lab的ML工作流程共用任務、job狀態、結果與來源元件；視task顯示誤差／校準／重要度 | G2 | Regression與ML共用registry、不混淆同季fit與未來預測；顯示失敗／取消／未達支持，限制重要度解讀；人工驗收；實驗不自動改Plus或排行榜 |
| H1 · 收尾與交接 | 對各資料builder／API／型別／文件做範圍內整合檢查；記錄各階段獨立可用成果及source-check／人工驗收狀態 | A2,B4,C3,D4,E2,F3,G3 | 列出accepted／pending／unavailable；資料版本與結果可重現；不以型別檢查冒稱UI、ML有效性或30場校準通過 |

## 6. 建議執行順序與可獨立交付

1. 先 `A1 → A2 → A3 → A4`：先改善可讀性，再完成欄位與口徑基礎。
2. 再 `B1 → B2 → B3 → B4`：獨立Batter Regression先上線，不等待所有新資料或球場完成。
3. 接 `C1 → C2 → C3`：補來源與擊球型態；通過的指標逐批登錄到Regression。
4. 接 `D1 → D2 → D3 → D4`：PNC先校準，再擴全場與自動刷新。單一球場失敗不阻止已校準球場使用。
5. 接 `E1 → E2`：投手利用已成熟共用workbench擴充，納入被打擊表現。
6. 再 `F1 → F2 → F3`：先多元OLS，再正則化與有相容資料的GLM／平滑非線性；逐項准入，不一次宣稱支援所有模型。
7. 最後 `G1 → G2 → G3 → H1`：先凍結ML任務與驗證，再做受控訓練及入口，最後整合交接。B／E階段可先交付，不等F／G完成。

每次只推進一個明確Slice；較大Slice可在本節下再分checkpoint，對外回報目前交付與剩餘項，不把規劃當完成。使用者表示人工驗證由其處理時，交回當前Slice，不自行開始下一個。

## 7. 首版API與驗收方向

以下是設計提案，不是已發布端點：

- Batter dataset：`GET /api/batters/lab/regression`；request包含模式、賽季、合法條件；response包含registry、rows、source_status、cutoffs、warnings、dataset_version。Registry可獨立快取，回應只帶所需數值／支持量，不傳全季pitch rows。
- Pitcher沿用現有metric-explorer服務／路由，依E1契約擴充；兩種角色輸出轉成相同的UI observation型別。
- BBE dataset與venue manifest端點於C2/D1先寫入`API_CONTRACTS.md`再實作；回歸、榜單、Personal共用同一builder，不能各自從hc座標重算不同分類。
- 圖表預設全體有效觀測以固定大小點呈現，選取球員才強調頭像；母體數量、有效n、單位、截止日與來源可見，圖可鍵盤操作。大量點的視覺抽樣不得改變回歸樣本。
- 功能型source checks採精準fixtures、資料契約與單次必要型別檢查；不執行瀏覽器／截圖／DOM視覺驗證。每個UI Slice提供檢查網址與最多五項人工測試。

## 8. 來源與延後範圍

2026-12-02唯讀調查已確認Savant球場尺寸頁資料含33個2026 venue（30隊主場＋其他場）；球員頁載入程式含38個venue SVG元件。這是來源可取得性的證據，不是輪廓已匯入、年份已全校準或可直接再散布的宣稱。

- 官方BBE定義：<https://baseballsavant.mlb.com/leaderboard/batted-ball>
- 官方球場距離／牆高：<https://baseballsavant.mlb.com/leaderboard/statcast-park-factors?type=dimensions&year=2026>
- Statcast欄位說明：<https://baseballsavant.mlb.com/csv-docs>
- MLB venue fieldInfo範例：<https://statsapi.mlb.com/api/v1/venues/31?hydrate=fieldInfo&season=2026>

本專案首版不包含多變量預測模型、跨年talent grade、因果推論、自動全欄位掃描顯著性排名、反事實「換到別場必定全壘打」、3D擊球物理模擬、捕手精確蹲姿／站位與未確認的逐球傳球速度。可列為候選後續工作，但不能拿示意資料冒充官方實測。

## 9. 投手「被打擊表現」候選欄位（E1–E2範圍補充）

2026-12-02查核官方Savant的投手版Expected Statistics及Batted Ball Profile、FanGraphs的投手擊球型態說明。這些是投手面對的打席／擊球結果；不能取每位對手打者自己的整季數字平均後冒充投手被打數據。

| 家族 | 建議登記欄位 | 分母／來源與注意事項 |
| --- | --- | --- |
| 實際對戰結果 | BA/OBP/SLG/OPS allowed、ISO allowed、wOBA allowed、BABIP、HR/PA、HR/BBE | 各依AB、PA、wOBA denom或BIP定義；球員轉隊與球種split按真實事件，保留BF／AB／BBE |
| 預期結果 | xBA/xSLG/xwOBA allowed、xwOBAcon allowed、wOBA−xwOBA | xwOBA包含相容的K/BB/HBP貢獻；xwOBAcon只看擊球。不能直接對非空estimated_woba逐球平均當全PA xwOBA |
| 接觸品質 | Avg/Max EV allowed、EV50 allowed、Avg LA、Hard-Hit%、Barrel%、Barrels/PA、Sweet-Spot% | 追蹤BBE、全部BBE、PA分母分別標示；EV50投手端是最慢50%擊球的平均，不能套打者最快50%；本地短打與缺值規則須核對官方 |
| 被打方向／型態 | GB/FB/LD/PU/AIR、Pull/Straight/Oppo、方向×GB/AIR六比例 | 方向永遠依當次打者stand判讀，左右開弓逐球處理；方向×AIR以全部BBE作分母；FanGraphs與Statcast的FB/PU分類不可直接合併 |
| 對手出棒反應 | Swing/Zone Swing/Chase/Contact/Whiff、對手Bat Speed/Fast Swing、Attack Angle等可用tracking | 分母為面對球數、帶外球數、swings或tracked swings；表示對手對此投手的反應，未自動校正對手能力或球種混合 |
| 情境分層 | 左右打、球種、球數、日期窗、主客場／實際venue、SP/RP、打線輪次 | 分層後重算支持量；季summary來源不能套任意篩選。球場／守備／對手強弱調整是另一個明示研究模型 |

Pull%本身是分布／風格，不預設越低越好；高Pull AIR可能對應較多危險擊球，但仍需搭配EV、Barrel、球場與樣本量解讀。xwOBA等是接觸／打席品質量，不等於投手完全可控的因果能力。先用被打結果＋預期結果＋品質＋14項分布，追蹤反應視年份／來源逐批准入。

來源：

- <https://baseballsavant.mlb.com/leaderboard/expected_statistics?type=pitcher>
- <https://baseballsavant.mlb.com/leaderboard/batted-ball?type=pitcher>
- <https://baseballsavant.mlb.com/statcast-metrics-context>
- <https://library.fangraphs.com/pitching/batted-ball/>

## 10. 多元回歸與ML設計（已排入F1–F3、G1–G3，尚未實作）

### 10.1 產品分區

同一個角色Lab下建議分成「Regression／關聯分析」及「ML／預測實驗」，共用metric registry、資料集版本、欄位選擇器、球員身份與部分圖表；工作流程依研究目的區分，不把回歸與ML當互斥的數學分類。線性回歸、Ridge也可用於ML預測。

Regression先支援一個Y與一個／多個X；ML先選任務與預測時點／horizon、再選資料及模型。多元指多個解釋變數，不先做多個Y。初期主頁仍是B階段的單變量探索，後續排定順序是F區多元OLS→Ridge/Elastic Net→合適GLM／非線性，再進G區受控ML實驗；本輪只執行A1，未啟動訓練或新增產品路由。

### 10.2 候選模型與問題

| 模型 | 適合問題／欄位 | 需要新增的設計 |
| --- | --- | --- |
| 多元OLS | 如同季wOBA與Bat Speed、Chase、BBE型態的條件關聯；投手被打xwOBA與球質／位置／品質的關聯 | 多X選擇、係數／截距、adjusted R²、殘差、共線性與rank檢查；選穩健或player/game cluster誤差與CI方法；係數不是因果效果 |
| Ridge／Elastic Net | 眾多相關特徵，例如EV/HardHit/Barrel、Stuff/球速/位移；建立穩定線性預測baseline | 標準化和調參僅在training folds；顯示alpha與係數。正則化係數不套普通OLS p-value，也不把挑到特徵當因果發現 |
| Logistic／Binomial GLM | 逐次揮棒是否whiff、逐BBE是否HardHit/Barrel、或有成功數／試驗數的比例 | outcome型別與分母必須正確；aggregated率提供successes/trials；xwOBA是加權結果而非0–1事件機率，不直接套logistic |
| Poisson／Negative Binomial | HR數、K數等非負計數，控制BF／PA暴露量 | exposure offset、過度離散診斷；不能只比較不同出賽量的raw counts |
| Spline／GAM | EV×LA、球速／位移／落點與結果的平滑非線性關係 | 平滑複雜度、交互作用與區外外推限制；比黑箱更適合先看曲線，但仍需驗證 |
| Random Forest | 非線性與交互作用的tabular baseline | 固定深度／leaf支持量與訓練預算；heldout指標、permutation importance，相關特徵的重要度要一起解讀 |
| Histogram Gradient Boosting | 較大量逐球／BBE表格資料的非線性分類或連續預測 | 時間驗證、early-stopping資料邊界、校準、共同案例比較；importance／SHAP不是因果效果 |
| Mixed effects／階層模型（較後） | 同球員重複賽季／球種／逐球資料，投手與打者的交叉情境、小樣本部分池化 | 明確群組與時間結構；不把一百萬球當一百萬個獨立球員，資料量與獨立樣本量分開 |

目前季層級每年僅數百名球員；即使跨六季，重複球員仍多。這類資料優先低維多元／正則化與簡單非線性模型。逐球資料量較大，可以跑樹模型，但需按目標決定game／player群組和時間隔離。首批不建議把深度神經網路當預設，沒有證據保證較複雜模型更好。

### 10.3 任務範例與洩漏界線

- 探索：同季投手的Pull AIR allowed、EV、球種組合與被打xwOBA如何相關；不是預測未來，也不能把所有共線欄一起丟入。
- 預測：用截至某日的過去球質／位置／對手組成，預測未來固定PA窗口的xwOBA或whiff；先固定feature clock、outcome horizon與最低未來樣本。不能使用窗口結束後才產生的球季統計。
- BBE模型：EV/LA預測擊球結果或重建xwOBA，目標是在接觸後評估擊球品質；不能稱為投球前能預知結果。xwOBA已使用EV/LA，較高樣本內R²不代表發現新投手能力。
- 成分洩漏／代數關係：OPS含OBP/SLG、xERA可能使用同源xwOBA；GB+AIR=100%、Pull+Straight+Oppo=100%。含截距的模型須去掉參考類或拒絕完全線性依賴；有相關性但不完全依賴仍要揭露不穩定性。

### 10.4 執行架構與驗證

輕量單變量沿用瀏覽器工具；多元推論優先後端statsmodels，受控預測模型優先scikit-learn等既有Python生態。網站提供表單、啟動／取消／進度與結果，訓練交由有配額的後端job worker；不在每次切軸或HTTP請求裡訓練，不允許任意Python執行。重用現有job／cache機制，設定rows、features、模型數、CPU／記憶體／耗時上限，保留seed、資料hash、超參數、split與程式版本。

預測驗證先與同目標／同案例的平均／前期表現及簡單線性baseline比較。未來任務用按年／日期前推的train→validation→test；同日比賽與重疊label windows不能跨分割，必要時purge／gap。一般random k-fold不自動適用。Scaling、imputation、feature selection、超參數及機率校準只在允許的development資料內擬合；資料缺tracking的年代差異保留為來源限制。

連續目標看heldout MAE、RMSE、R²與bias；事件機率看log loss、Brier、校準及適合的ROC／PR指標，不能只看accuracy。相關／樹模型沒有一組通用係數p-value；模型重要度也不替代效果區間。跨player／game不確定性依任務處理。既有Pitcher Decision holdout規則不受本節改寫，不指定其封存年當新實驗可隨意讀取的test。

模型版本在實驗區保留，不自動替換正式Plus、球員grade或排行。若日後要採用為產品模型，另定研究發布gate與前瞻證據；不以漂亮樣本內fit當發布條件。

參考文件：

- <https://scikit-learn.org/stable/modules/linear_model.html>
- <https://www.statsmodels.org/stable/glm.html>
- <https://scikit-learn.org/stable/modules/ensemble.html>
- <https://scikit-learn.org/stable/modules/cross_validation.html>
- <https://scikit-learn.org/stable/common_pitfalls.html>

## 11. A1 · 共用契約（2026-12-02）

### 11.1 版本、metadata與角色adapter

契約版本為`research_workbench_v1`。後端可驗證schema在`backend/app/api/schemas/research_workbench.py`，前端wire types及未來元件props/events在`frontend/types/researchWorkbench.ts`。目前沒有新HTTP路由、Vue元件、資料掃描或fit實作；B1/B2/E2才接入消費者。A1先凍結首版模式及邊界，不假裝已盤點全部指標。

- Dataset帶purpose、dataset_version、scope_id、scope、sources、metrics、rows、warnings。scope包含單一role、season、grain、起迄日和canonical filters；來源有獨立scope、版本、input fingerprint、source-through與fetched-at。相同有效內容必須產出相同版本；版本／scope ID由adapter對scope、公式與輸入hash建立，不用頁面載入時間。
- Metric記錄key/aliases、定義、角色／類別、unit/scale/kind、公式與分子分母、grain／aggregation、支援條件、支持量單位／最低門檻、來源、方向及lineage。模型與官方來源值不同key或版本，不靜默覆蓋。完整候選清單、可用年份與coverage留A3/E1產出，不能從這四個案例外推。
- Row identity為(scope_id, player_id, pitch_type)。season／window模式每球員只一列、pitch_type為null；pitch-type模式要求球種。轉隊球員以一個MLBAM ID合計，teams可多隊。資料來源的球隊樣本篩選與純顯示隊伍篩選分開；adapter先決定研究樣本再傳完整rows。
- 每列帶所有canonical key；值是{value,status,supported_n,reason}。非available必須有reason；available須有足夠已知支持量。limited/stale可保留參考數字，首版擬合只用available；missing/not_collected/incompatible_scope只能null。0是有效值，NaN/Infinity不能入wire schema。coverage依候選數、有效值及支持量揭露，不由null補平均。
- scale只接受native、percent_100、fraction_1。Swing%=45表示45%，不猜成0.45；xwOBA不是機率，不套0–1上限；IP=outs/3，19 outs=6.333…，顯示可為6.1但回歸不能用6.1。方向類欄位不預設PR好壞。

### 11.2 合法join與三種模式

| 模式／例子 | 准入／拒絕 |
| --- | --- |
| Batter同季Swing%與相容xwOBA | 同角色、同年、同scope與球員ID可join；缺少expected PA contributions的球員保留null，不能平均非空estimated_woba |
| Pitcher同季IP與Pull AIR allowed | 同scope可join；IP用outs/3；Pull AIR分母為全部面對BBE，方向依當次打者stand |
| 日期窗配整季official summary | 非null一律拒絕；欄位保留incompatible_scope/null，或由頁面在獨立整季參考區顯示，不能用來fit日期窗 |
| 同年度但左右手／對手／Stuff條件不同 | source.scope與dataset.scope不同即不相容；即使source.scope相符，metric未登記supported_filters也拒絕 |
| player-pitch-type配player-season | 拒絕複製整季數字進每球種列；須有同粒度來源與版本化aggregation，首版不能混模式擬合 |
| 同人多隊、多年或角色混合 | 轉隊合計成一列；跨年與跨role不塞進同一Dataset。重複球員／球種身份及alias碰撞一律拒絕 |

Request設計在`API_CONTRACTS.md`：Batter首版先支援player_season；window／pitch-type需adapter capability與來源驗證後才開。保留模式契約不代表三種模式均已發布。非法模式／條件回422；合法模式下單一summary不支援時保留明確null。Pitcher現有`GET /api/pitchers/metric-explorer?year=...`與舊response不變，E2以adapter轉換，不能提前破壞舊消費者。

### 11.3 Workbench與fit邊界

父層adapter負責API、canonical filters、快取、資料join、候選顯示與球員連結。通用Workbench接dataset、loading、error、chartNamespace、selectedObservationId，發出run(request)、select(observationId)、invalidate()。選取事件交父層決定Personal URL，元件不硬編碼batter_id/pitcher_id。

run request含dataset_version、scope_id、X/Y canonical key、完整選取observation_ids、method=ols、weighting=equal_observation。B1負責計算與呈現；B1須驗證ID／版本、排除metadata與不可用欄、同X/Y及零變異、至少3個完整案例，列出候選N、X有效、Y有效、共同有效、各狀態排除數。全部完整案例進fit；點的視覺抽樣／畫面捲動不影響N。這不是訓練API。

沿用`linearRegression.ts`與Spearman工具，不新寫統計公式。顯示原單位N/r/ρ/R²/slope/intercept/雙尾p與限制；沒有CI計算就明示未提供。任何選軸、scope、來源／資料版本或研究樣本變更立即失效，不沿用舊fit；chartNamespace由父層確保多實例唯一。F區才擴充多X與方法，G區另建任務／job協定，不預留任意模型或Python執行入口。

### 11.4 契約案例與source checks

`data/sample/petehub_research_workbench_contract_v1.json`含兩個合成打者、兩個合成投手（人工ID、purpose=contract_fixture、source kind=contract_fixture），不使用真實球員姓名或官方數字。驗證涵蓋真0／null、未收集候選、轉隊唯一身份、百分比、IP、粒度／scope錯配及非法join；fixture不得標成production。案例每角色只有兩列，依規則本就不執行回歸。

檢查結果：A1當輪17個精準pytest通過；新增TS型別以tsc --noEmit --strict獨立編譯通過（當輪未執行全站Nuxt typecheck）；契約／案例／文件UTF-8、JSON與git diff --check通過。Tracker及handoff由既有sync工具同步，其他16個專案物件hash不變。A1沒有頁面修改或畫面驗收；後續A2進度見下一節。

## 12. A2 · 打者排行榜密度（實作完成，人工驗收待使用者）

`BatterLeaderboardTable.vue`保留原排序與固定PR母體，採共用`utils/tableDensity.ts`設定：44px頭像、60px列高、14px數字／姓名、12px表頭，名字欄260px（窄版220px）、數字欄92px、排名48px。用fixed table layout與colgroup約束欄寬，移除1760px最小表寬；長名字省略且保留完整title／Personal連結，表頭與名字仍sticky。沒有把姓名欄留白交由自動table layout放大。缺PA顯示—，不再冒充0。

保留打者自製表格作adapter，共用PR、color與display controls；沒有為此次密度變更重寫整個DataTable。DataTable新增opt-in `density="research"`，共用相同列高／字級／padding；既有消費者default設定不變。型別source check通過不等於版面或鍵盤操作通過。

使用者人工清單（最多五項）：

1. `/batters/leaderboard`於100%縮放切Production／Contact，確認姓名欄留白、數字與表頭可讀性；窄視窗可水平捲動。
2. 左右／上下捲動，確認名字與表頭固定且不遮字；長名字完整提示、頭像fallback及姓名連結可用。
3. 用滑鼠或鍵盤排序、切Actual／PR及Heat map，搜尋／隊伍篩選前後同球員PR不變。
4. `/batter-personal?year=2026&batter_id=680779`確認棒速74.2、EV90.3、Whiff25.6%、HH40.9%、Barrel8.6%；整季官方xBA .199、xSLG .342、xwOBA .290（來源修復見第14.1節）。
5. `/batters/lab/stuff-attack`及`/batters/lab/swing-timing`切球種／左右手／對手條件，確認操作與缺值呈現；不同資料範圍不能期待數字與整季相同。

A2交付當時3000／8000沒有服務監聽。其後使用者回報前後端停機，已按該診斷／恢復要求重新啟動正常3000／8000服務；後端health、前端首頁及proxy health均HTTP 200，未登入資料API回401。未找到本次崩潰堆疊，不能斷言程序停止原因。無瀏覽器／畫面通過宣稱，A2人工驗收仍pending。

## 13. A3 · 實際欄位、來源與逐年盤點（完成）

重現入口：`backend/scripts/audit_batter_metric_inventory.py --catalog`及逐次`--year 2021`至`--year 2026`。只唯讀原始DB／既有CSV，不請求外站、不更動正式資料；證據寫入`data/research/batter_metric_inventory_v1/`。`catalog.json`含schema→service→API→UI binding、別名／單位轉換、scope／grain、公式、分母、來源欄與未准入原因；每年JSON含實際raw non-null counts、球員有效值coverage、source snapshot、summary來源hash及缺值。不把schema欄數當進階指標數。

本輪清單共116個canonical候選／已實作概念：89個已有計算／來源binding、7個待收集、20個可由現有來源研究計算但尚未實作；其中包含樣本量、metadata、16個空間cell指標與官方summary，**不是116個已發布可直接互相比較的進階回歸軸**。既有Stuff維持20軸、Timing45選項，不新增產品入口。89也不表示每個年份均有量測或每種scope均可算。

| 年份 | 例行賽原始逐球列 | 球員數 | bat_speed非null列 | Timing summary |
| --- | ---: | ---: | ---: | --- |
| 2021 | 712,320 | 1,049 | 0 | 未收集／無此年代tracking |
| 2022 | 710,210 | 693 | 0 | 未收集／無此年代tracking |
| 2023 | 720,684 | 656 | 144,298 | 已有，部分年度tracking |
| 2024 | 711,899 | 651 | 316,685 | 已有 |
| 2025 | 712,528 | 673 | 329,251 | 已有 |
| 2026 | 716,792 | 662 | 331,303 | 已有 |

表中bat_speed列數是source non-null，未剔除短打／非competitive，不能當回歸有效N。每年另記球員結果有效人數及null數。Local-axis coverage刻意是未限定Stuff score/bin的全季資料；不冒充原Stuff榜單的條件支持量。期間／對手／空間cell不是一季一球員一個scalar，其bindings有獨立scope，未擬造整季coverage。Summary的generated_at只記下載時間，無可核實source-through就保留null。

候選清單已區分：正式BRV、Squared-Up／Blast／Swords、Sprint Speed及外部wRC+／WAR等缺來源；14個BBE分布及ISO／BABIP／EV50／Hyper Speed／Intercept摘要可研究但未准入；精確捕手蹲姿／守備逐球座標不能由現有intercept或fielder ID推得。原始欄位可能有其他角色量測，raw inventory不會把pitcher release／arm angle誤標為打者／捕手能力。

## 14. A4 · 口徑修復與對帳（完成，官方來源差異明列）

共用`batter_metric_contract.py`，套Personal／Leaderboard、Stuff、Timing本地tracking／Regression、Period Comparison及打者zone／discipline panels。投手panel原預設不變。修復：

- Whiff／Swing納入foul tip與罕見bunt tip／swinging pitchout；此站Contact=Swings−Whiffs，避免同一事件兩邊同算。歷史in-play別名也納入BBE。
- 全部短打由description、sac-bunt events與play text辨識；完整球季非短打追蹤p10先定，再套球種、手別、隊伍或Stuff條件，保留60mph＋90EV例外。對手tracking門檻cache加DB／WAL指紋，避免來源更新後沿用舊門檻。
- EV／LA及bat-tracking平均排除短打；Chase的幾何區域路徑不把缺座標當帶外球。Statcast-zone Chase與geometric Chase分開登記。
- HH／Barrel分母為all BBE，EV／classification支持量另記；整組無來源時維持null。修正nullable整數classification使Timing誤用197而非198 BBE的分母。這是分類計數定義，不是把缺少EV／class的原始欄填0；source coverage仍可見。
- xBA／xSLG必要BBE預期值缺少時回null；xwOBA不再用實際擊球wOBA補缺少的預期擊球貢獻。xwOBAcon保留接觸支持樣本與其分母，不能冒充全PA值。新資料修補留C1。
- 修正`BatterLeaderboardRow`過濾掉avg_bat_speed、local RE24、sweet_spot_rate與chase_rate的API漏欄；既有前端型別已支援，沒有另開新API。

`parity_2026.json`為實際Henry Davis、Shohei Ohtani、左右開弓Cal Raleigh的同範圍對帳：Personal／Leaderboard、共用Stuff計算builder、Timing本地Regression axes的Bat Speed／EV／Whiff／HH／Barrel及Timing context棒速全數符合0.0011容差。它是未套Stuff分數條件的共同案例校驗，不拿不同研究母體硬對齊。合成fixtures另驗證短打、缺欄、小樣本、nullable分類、條件filter及API序列化。

Davis本地2026結果可四捨五入為74.2mph／90.3mph／25.6%／40.9%／8.6%，對上使用者提供的這五項截圖值。xBA／xSLG因不完整預期擊球來源變為null；local xwOBA約.291、tracked-LA SweetSpot約29.4%與截圖.290／27.8%仍有來源／口徑差異，沒有為貼齊截圖改公式。官方BRV仍未收集，local RE24不改稱官方值。Timing官方3D summary保留其自身支持母體與缺值，不被本地重算值冒充。

檢查：76個範圍內pytest通過（含A1契約與既有discipline／zone／comparison），vue-tsc依現有Nuxt tsconfig通過、UTF-8通過、六年JSON與實際球員對帳已產出。source checks和使用者畫面／操作驗收分開；A2保持active等待回報。B1未開始。

定義查核來源：[Savant Bat Tracking](https://baseballsavant.mlb.com/leaderboard/bat-tracking)、[CSV欄位說明](https://baseballsavant.mlb.com/csv-docs)、[Statcast Metrics Context](https://baseballsavant.mlb.com/statcast-metrics-context)、[MLB Launch Angle](https://www.mlb.com/glossary/statcast/launch-angle)。來源存在不代表全部官方修訂已下載或全站數字已與任意截點完全相同。

### 14.1 A4缺值處理修正 · 官方整季expected stats（2026-12-02）

使用者回報Yordan／Soto／Wood／Alonso／Ohtani大量xBA／xSLG空值。追查證實本地逐球輸出少量AB缺expected BA/SLG，上一輪complete-case gate把整季清空；不是球員沒有官方季統計。Yordan452 BBE僅2個有效AB缺值（其他5個為犧牲飛球）；原CSV只143 PA，不能補目前本地692 PA的球季。這是A4實作的取值政策錯誤，不把它解釋成官方無資料。

本次targeted查核／下載Savant Expected Statistics，`min=1`含未達官方qualifier球員，2026 snapshot含使用者案例完整季值。`batter_expected_stats_service.py`以year+player_id提供官方est_ba/est_slg/est_woba；Leaderboard與Personal同用，保留本地actual stats／PA與官方PA／BBE差異、URL／fetch time／hash metadata。沒有摘要才回原本complete-local fallback，依然不造逐球估計。獨立日期／對手／球種模式不使用此整季摘要。

既有daily pipeline新增`batter_expected_stats`，可單獨重試；本次只跑2026此stage，completed，未啟動原始逐球或模型補跑。原CSV按內容hash保存，manifest+數值同檔原子更新；驗證失敗保留上一份，GET不下載。Personal與reader快取納入摘要檔案變更，freshness另列source-through未知。原A3／A4報告保留為修復前歷史；本次證據為`data/sample/petehub_batter_expected_stats_repair_v1.json`，重現指令`backend/scripts/audit_batter_expected_stats.py --year 2026`。C1整批其他來源仍未開始。

| 球員 | 官方xBA | 官方xSLG | 官方xwOBA |
| --- | ---: | ---: | ---: |
| Yordan Alvarez | .318 | .636 | .442 |
| Juan Soto | .295 | .574 | .411 |
| James Wood | .271 | .548 | .403 |
| Pete Alonso | .285 | .563 | .402 |
| Shohei Ohtani | .286 | .552 | .397 |
| Henry Davis | .199 | .342 | .290 |

2026 Minimum PA=100共465人：修復前xBA/xSLG各265人空、xwOBA 8人空；修復後三欄皆0空值。官方摘要可能修訂：Yordan官方691 PA與本地692 PA相差1，不把兩者當相同原始樣本；前端來源說明及每列metadata均保留此差異。原第14節xBA／xSLG缺值及local .291的描述為修復前狀態，目前官方.199／.342／.290已接入。LA SweetSpot與BRV仍維持原有範圍，沒有順帶改其他指標。

修復source checks：46個針對來源／錯誤保留／快取失效／API欄位／原pipeline及freshness的pytest通過，vue-tsc通過。人工請重新整理`/batters/leaderboard`的Contact與Henry Davis Personal確認值／來源說明；未宣稱瀏覽器驗收完成，B1未開始。

Runtime：本次發現原Uvicorn reloader停在Reloading、worker未換新，因此僅重啟已確認的本專案8000 PID樹，改以無autoreload的正常Uvicorn載入修正；前端3000不動。後續Python程式修改需重啟後端，摘要資料更新仍會自動失效快取。未操作瀏覽器或其他專案程序。

## 15. B1–B4 · Regression實作與A2頭像重驗（2026-12-02）

本節取代前章當輪「B1未開始」的進度描述。B1–B4程式實作完成；B2資料契約檢查通過，B1/B3/B4的操作、圖表和連結仍由使用者驗收，狀態active，不記為畫面通過。C1、投手E區、多元模型與ML未開始。

### 15.1 A2頭像：使用者拒收後的修復

歷史git版本及A2之前均直接讀取MLB CDN，以MLBAM ID組成`people/{id}/headshot/silo/current`，A2只改尺寸，沒有換圖片來源。問題在於MLB對不同球員回HTTP 200、相同7239-byte JPEG／SHA256；瀏覽器不會觸發onerror。使用者已明確授權ESPN備援。

共用`MlbPlayerHeadshot.vue`現讀取`frontend/data/playerHeadshots.json`及`playerHeadshotSources`。目前manifest標示MLB回共用替代圖，因此對已驗證身份直接使用ESPN；未配對或來源失敗顯示姓名縮寫。離線更新腳本`refresh_player_headshots.py`以MLB People姓名別名＋完整出生日期配對唯一ESPN roster ID，拒絕歧義／不同生日，不能把MLBAM ID直接當ESPN ID。來源恢復後重新產生manifest，正常模式可依MLB→ESPN→縮寫順序回退；不在瀏覽頁面時抓整份名冊。

目前2944個本地已知身份中配對1080人；2026 PA≥100共465人配對386人，其餘79人沒有已驗證的ESPN對應，顯示縮寫，不能宣稱全員頭像恢復。Yordan、Soto、PCA、Davis的ESPN圖片HTTP檢查回200且內容hash不同；這是來源檢查，不是圖片／畫面驗收。A2仍為使用者拒收後待重驗。

### 15.2 B1：共用工作台

`frontend/components/research/RegressionWorkbench.vue`與`utils/researchWorkbench.ts`沿用既有linearRegression.ts／Spearman。元件不fetch、不硬編碼角色URL，接A1 dataset、loading/error、初始軸、選取ID、chartNamespace及optional參考值；發出run/select/invalidate/axes，Personal連結由父層slot提供。

具分類／名稱搜尋的X/Y、各軸有效人數、公式與單位、分母與支持量、候選／X有效／Y有效／共同／排除N、狀態原因、散點、選取球員、OLS線、r/ρ/R²/斜率/截距/雙尾p。無CI即明示；0–1比例與0–100百分點保留原尺度並標明係數單位。只fit available有限數值、足夠已知支持量、不同X/Y、至少3個完整案例且兩軸有變異。全部有效列等權重，不取top200；不使用PR。原先遷移誤改成圓點，已依使用者要求恢復每位球員照片（15.7）。每實例useId隔離SVG ID，點可Enter/Space選取；此處為source實作，鍵盤與多圖操作等待人工驗收。

資料版本、scope、列集合／值、X/Y、loading或error改變即清除舊結果。模型僅為同季描述性關聯；未宣稱因果、信賴區間或樣本外預測，多重探索及同分母／代數成分關係均提示。

### 15.3 B2：相容整季資料集

`GET /api/batters/lab/regression?year=2026&mode=player_season`實作於batter_regression_service.py。只開整季2021–2026，日期、球種、對手及未知參數回422。轉隊合併一個MLBAM身份，teams保留各隊；Team篩選選的是研究球員集合，沒有把其整季數據變成隊內split。

116是目錄概念數，並非116個可跑的進階指標。B2納入相容的整季local／official expected／Timing scalar；非scalar、未實作／未收集候選仍列出明示null與原因並停用，不把任意日期或Stuff+ band套入官方整季摘要。2026有662列、65個至少一人available的數值軸；2021/2022各38軸，2023–2025各64軸。官方x-stats以官方PA作支持量並明示未提供AB／wOBA denominator，不能冒稱本地同一批PA。

版本包含DB/WAL、Timing CSV及meta、expected snapshot內容指紋及builder版本；lru有界3季，來源mtime/size改變重建、前後signature不同則503重試，caller取得deep copy不能污染快取。GET不下載；切軸在前端。來源截止日與fetch time分欄，未知截止日保持null。

實際六年讀檔／schema audit：1049、693、656、651、673、662位唯一球員。首次冷建立約10.8–44.8秒；2026本次冷40.917秒、暖0.718秒，序列化約8.35MB。這是service量測，非端到端網路或畫面延遲；重啟／LRU淘汰後仍可能冷建立，不能宣稱首次載入已低於5秒。持久化artifacts及更新效能後續依D4處理。

### 15.4 B3／B4：入口與舊頁遷移

新頁`/batters/lab/regression`提供年度、最低PA、球隊與球員搜尋，query保存year/min_pa/team/search/x/y/player；request取消／generation避免舊年份回應覆蓋新年份。總Lab、Batter Lab及Personal Overview加入入口。模型執行使用當前全部完整案例，篩選改變需重跑。

Stuff Attack及Timing回歸使用`batterResearchAdapter.ts`接同一元件，保留原API數字及支持量，不重新計算或改用一般整季API。Stuff保留球種、左右投、Stuff+ band、Minimum seen、反應曲線／profile／Personal；修正原top200限制，搜尋會改變研究樣本，但排行榜PR母體維持原規則。Timing保留既有filters、3D、矩陣與選取球員，不帶Stuff+門檻；summary與local source分開，event mode不冒充官方整季summary。舊API adapter的payload-fnv32只識別回應，未冒稱原始檔SHA256。

### 15.5 檢查與交付

24個新契約／資料集／身份測試、12個既有Stuff／Timing／regression測試通過；前端純函式檢查已知r/ρ/R²/slope/intercept/p、ties、null/Infinity/zero、常數軸、小樣本、250列全樣本、來源adapter數字及支持量、資料失效與頭像來源序列通過。vue-tsc通過。缺少httpx2的環境以直接ASGI request測422，未安裝依賴或建立登入fixture。

精確資料／版本／code hash證據：`data/sample/petehub_batter_regression_v1.json`，離線重建工具`backend/scripts/audit_batter_regression.py`。本次僅重啟已確認的本專案8000 Uvicorn父子程序載入新API；正常3000前端不動，8000 health與3000 proxy health均200，未登入資料API受保護。無瀏覽器／DOM／截圖驗收。

人工檢查（最多五項）：

1. `/batters/leaderboard`：Yordan／Soto／PCA頭像及失敗縮寫，桌面100%欄寬與水平捲動。
2. `/batters/lab/regression`：任選兩軸執行，核對共同N、圖、結果與單位；不可用候選不能選。
3. 新頁改年度／最低PA／Team／搜尋／X/Y後，舊結果清空；快速切年及重新整理URL可還原條件。
4. 點散點或用鍵盤選球員，Personal帶正確year／ID，返回／query選取狀態正確。
5. `/batters/lab/stuff-attack`與`/batters/lab/swing-timing`：共用回歸、原篩選／曲線／profile／3D與連結正常；Timing無Stuff+門檻。

### 15.6 Regression載入／缺欄回報：限定修復

使用者回報屬實。原實作只有記憶體快取，重啟即重新掃描／聚合整季；目錄又預設列出116個概念，容易誤讀為全部接完。B2原done改為in_progress，不能以schema通過代替全欄位交付。

2026有65個有值欄位，其餘51個分為：8個既有其他頁面欄位未接整季adapter（swings、batted_balls、zone_swing_pct、rv_per_100_seen、adjusted_rv_per_100_seen、avg_attack_direction、season_bat_speed、bat_speed_delta）；20個可推算但未實作（ISO、BABIP、EV50、3項追蹤候選及14項擊球分布）；7個未收集官方來源（Squared-Up、Blast及5項official candidates）；16個spatial-cell指標不適用單一整季scalar。8個既有欄位有些限Stuff或event context，須核對口徑，不能把過濾數值直接搬進一般整季。

本輪只修載入與狀態呈現：batter_regression_b2_v2增加`data/Batter/regression_cache/{year}.json`持久化聚合，source signature及builder/上游程式內容hash吻合才讀取；原子寫入、schema驗證、損毀或版本不符重建，同process加鎖避免並發重建，保留3季記憶體快取。來源更新後仍需建立新聚合，未整合每日預算stage，未重跑六年。

已預先建立2026：建立19.661秒，清除記憶體後磁碟載入0.521秒、相同dataset_version，662人／116目錄／65有值欄位。證據`data/sample/petehub_batter_regression_cache_v1.json`，單季工具`backend/scripts/check_batter_regression_cache.py`。這是service量測，不代表瀏覽器整頁0.52秒；2021–2025尚未預建，首次仍可能慢。15.3的10–45秒為持久化之前／失效重建紀錄。

workbench預設只列可用欄位，明列可用／目錄總數，可勾選查看未開放欄位及未接入／未計算／未收集原因。沒有補假數字，也沒有補齊51欄。7個cache/dataset/422測試、前端純函式、vue-tsc通過；已重啟確認的本專案8000程序載入，health200，未操作瀏覽器。

人工重新整理`/batters/lab/regression?year=2026`確認載入、可用數量與未開放開關；畫面仍pending。後續先處理8個既有欄位的相容接線，不自行跳去新Slice。

### 15.7 使用者拒收圓點與投手照片失效：恢復照片散點

使用者明確指出原本的照片散點被改壞。原因是共用RegressionWorkbench遷移時改用circle；投手`/lab/pitcher-metrics`仍用獨立MLB CDN URL，沒有接已授權的ESPN備援，且原本只對最高IP的前200人放image。此處屬既有功能修復，不啟動投手E區。

新增共用SVG元件`MlbPlayerScatterHeadshot.vue`，Batter Regression／Stuff Attack／Timing共用workbench及既有Pitcher Metrics均使用。所有有效觀測都嘗試照片，獨立useId圓形裁切、來源失敗才顯示姓名縮寫；保留點選／鍵盤及投手Personal連結，未改fit資料或數值。投手移除前200張照片上限，表格原有200列範圍未改。

來源沿已驗證的MLBAM→ESPN身份manifest，`playerScatterHeadshotSources`提供80px ESPN縮圖→原圖回退；避免每點下載約200KB原圖。Skenes／Cole／Strider／Skubal四個官方ESPN原圖HTTP200、image/png、SHA256互異，Skenes縮圖HTTP200約9850 bytes。來源檢查不等於視覺驗收；未配對身份仍有縮寫，不能宣稱全員照片均已取得。

共用顯示契約已記錄使用者指定照片散點，後續不能因一般圖表預設規則又改回圓點。前端來源序列純函式與vue-tsc通過，沒有使用瀏覽器、DOM或截圖驗收。人工檢查只需：Batter Regression照片／選取、Stuff與Timing照片、Pitcher Metrics照片／Personal連結（均可選2026）。B1/B4及投手照片修復保持pending user。

### 15.8 A2使用者通過與導覽調整（2026-12-03）

使用者明確回報「A2通過」，A2人工驗收完成；前章A2拒收／待重驗為歷史紀錄。B1為共用`RegressionWorkbench.vue`，目前在獨立Regression、Stuff Attack及Timing回歸區使用；B3為獨立`/batters/lab/regression`頁。沒有另一個名叫B1的頁面，也未將B1/B3當作使用者已通過。

依使用者框選，移除BatterOverviewTab頂部「在Regression比較整季欄位」文字連結及整段meta.warnings展示（僅移除展示，不改計算／來源metadata）；移除Regression頁標題上方紫色底線Batter Lab文字連結並縮小頁首空白。使用者明確不接受這類裸文字跳轉，後續不得加回。

新增共用`GlobalSiteNavigation.vue`掛於app.vue，各非登入／註冊頁頂端顯示Ballpark、Teams、Pitchers、Batters、Fielders、Games、Lab膠囊按鈕；sticky置頂、目前區域標示、鍵盤focus、窄螢幕換行。Teams沿用既有隊伍名單與目的地、全域列採按鈕開啟；首頁原重複導覽移除，球員搜尋保留。舊固定logo改由共用頁首提供，取消原108px補位。Ballpark僅共用頁首納入，不改runtime／場景。

這輪為UI原始碼調整，單次vue-tsc與diff檢查；未啟動伺服器、未操作瀏覽器或宣稱畫面通過。人工檢查：①Personal框選區已移除；②Regression無Batter Lab裸連結；③跨首頁/球員/Regression頁的置頂導覽、Teams選單與帳號互不遮擋；④窄版換行與按鈕目的地。A2既有通過不需重驗，本輪新導覽仍pending。

使用者隨後回報首頁區域入口全部消失，本次導覽調整未通過。已立即補回index.vue原Logo與Ballpark／Teams／Pitchers／Batters／Fielders／Games／Lab七個入口；首頁保留原導覽，其他分頁共用導覽改為app.vue明確import，首頁不重複掛載。source/diff檢查不等於畫面驗收，不得再以抽共用元件為由先移除既有入口。

## 16. C1首批來源收集（2026-12-03）

使用者回報「這幾區驗收通過，開始C1–4」，記錄近期UI及B1/B3/B4人工驗收通過；B2尚未完成的8欄不因畫面驗收而關閉。現有C區只有C1–C3，已用問題確認C4是否指補齊既有欄位；在答案到達前不擅自新增C4或改編D區。C1收集、C2計算對帳、C3頁面與接線分開執行，這輪先交付C1首批。

### 16.1 官方來源與實際收集

`batter_supplement_source_service.py`與顯式單年度CLI`collect_batter_supplement_sources.py --year 2026`收集：

| 來源 | 列數／本地匹配 | 參數／粒度 | 狀態 |
| --- | ---: | --- | --- |
| [Bat Tracking](https://baseballsavant.mlb.com/leaderboard/bat-tracking) | 660／660 | type=batter、seasonStart=seasonEnd=2026、gameType=R、minSwings=1、minGroupSwings=1、groupBy=playerid、csv=true；一人整季一列 | partial：1人部分無分母比率為null |
| [Batted Ball Profile](https://baseballsavant.mlb.com/leaderboard/batted-ball) | 658／658 | type=batter、season[]=2026、gameType[]=R、min=1、minSplit=1、splitYear=1、csv=true；一人整季一列 | available：14率及BBE完整 |

只收集2026，未自動補跑歷史。2021–2026覆蓋表在機器證據中：2021/2022 Bat Tracking屬官方尚未提供，2023從下半季才有（官方來源定義）；尚未收集年度標not_collected，不補假值或宣稱完整覆蓋。Bat CSV沒有year欄，year證據明列為request-bound；Batted Ball CSV逐列驗year。來源截止日未提供，保持null，下載時間／America/New_York來源日期上限分開保存。

資料放`data/Batter/supplement_sources/{kind}/{year}/`，SHA256命名的原CSV與標準化JSON不可變；current.json為最後有效指標，last_attempt.json獨立記錄available/partial/stale/unavailable、錯誤與revision_changed。錯誤不覆寫舊有效snapshot，raw hash改變才新增snapshot並保留前版。讀取函式只讀檔，不在GET下載；未另外建立排程，也未冒稱D4每日更新整合完成。

### 16.2 分母與後續准入限制

Bat Tracking的contact／competitive swings與全BBE分開；Squared-Up/Blast分別保留per-contact與per-swing兩種原欄，不合併成未定義百分比。Swords是count，不能冒稱已取得Swords%；batter_run_value是該頁來源定義值，尚未核對為正式整季BRV，不能拿來取代站內或其他官方Value欄。rate保留0–1，field_contracts記來源分母，UI百分比由後續consumer依契約轉換。

Henry Davis官方參考：棒速74.205985753 mph，Squared-Up/swing22.1135%、Blast/swing11.1546%；Bat Tracking BBE183，Batted Ball Profile全BBE198，兩者不能混用。Profile GB36.8687%、AIR63.1313%、FB25.7576%、LD19.6970%、PU17.6768%；Pull52.5253%、Straight31.8182%、Oppo15.6566%，Pull AIR30.3030%占全部198 BBE，並非占AIR的比例。這些只是官方參考，尚未宣稱本地hc座標方向已校準。

### 16.3 檢查與下一步

來源驗證含必要欄位、數字／有限值、MLBAM正整數唯一、year、count支持量與率0–1、AIR=FB+LD+PU與每方向GB+AIR的分母恆等式。3項pytest通過，涵蓋錯年／重複ID／非法方向率、失敗保留前快照、修訂保留舊版、stale/unavailable及日期限制。相同請求第二次hash不變，revision_changed=false。

精確來源hash、覆蓋、每欄nonnull與Davis原值見`data/sample/petehub_batter_c1_sources_2026_v1.json`。本輪沒有改頁面、重新聚合六年或發布新Regression軸，仍是65個有值欄位。C2要先核對本地198 BBE、bb_type與逐球stand方向分箱；C3再建立分組表格與接入合法指標。C4等待定義，不自動跳D區。

## 17. C2／C3交付與限制（2026-12-03）

使用者已確認先完成既有C1–C3，不新增C4。以下為C1收集之後的計算與頁面Slice；第16節「尚未接UI」是前一階段紀錄。

C2：`batter_batted_ball_service.py`共享regular-season、依game_pk/at_bat_number/pitch_number去重的BBE計數。GB/AIR/FB/LD/PU分母一律全部BBE，缺bb_type／hc／stand保留coverage；逐球stand鏡像，不以球員固定左右打取代。事件原始資料保留game_pk等鍵，實際venue映射留D1，不靠球隊猜場地。

Davis本地198 BBE：GB73、FB51、LD39、PU35，與官方一致。658位球員的本地／官方BBE有8位差異；五種型態比例各649–650位完全一致、最大差0.794個百分點，修訂差異保留而非抹平。證據`data/sample/petehub_batter_c2_batted_ball_2026_v1.json`。

方向校準限制：公開hc座標的固定原點＋±15度候選不能重現官方方向，Davis候選Pull115／Straight44／Oppo39，官方104／63／31。未針對單一球員調參；本地分類只保留research_direction_values，不發布為官方等價指標。依原契約「方向未通過只能研究值」，正式方向九欄使用已驗證C1整季官方摘要，並明示來源。無摘要年份只顯示完整可計算的本地五種型態，方向null；型態coverage不全也不補0當完整率。這不是宣稱本地spray座標已校準。

C3：`GET /api/batters/lab/batted-ball?year=2026`與`/batters/lab/batted-ball`上線實作，兩層表頭依GB、AIR=FB+LD+PU、All Batted Balls及六個GB/AIR方向交叉分組；44px頭像、受限名字欄、14px數字、內部水平／垂直捲動及null-last排序。可篩年份／Minimum BBE／隊伍／球員／搜尋，Personal以year/player帶入且預設選該球員；總Lab與Batter Lab均有入口。方向傾向沒有固定好壞，因此只顯實際值，不擅自設定PR或紅藍能力熱圖。原有頁面／照片／首頁導覽不改。

Regression註冊14個官方整季比例（0–100），supported_n用同份官方BBE；來源kind=official_summary，無favorable_direction，不以本地方向混替。2026由65增為79個有值欄位，仍116個目錄概念；缺官方球員保留null。來源失敗狀態stale不能進fit，快取納入來源pointer/snapshot/last-attempt與上游程式fingerprint。2026已重建磁碟快取：本次26.389秒，清記憶體後讀0.822秒，非整頁延遲。2021–2025官方方向未收集，不冒稱補跑完成。

檢查：13個來源／BBE／鏡像／缺值／分母／Regression准入測試通過，vue-tsc通過；僅重啟確認的本專案8000程序，health200。未開啟瀏覽器或自行驗收。C2發布含上述研究限制，C3保持active等待使用者畫面驗收；B2八個既有欄位缺口未順帶宣稱完成。

人工驗收：①新分布頁Davis198 BBE／Pull AIR30.3%；②分組表頭、排序、水平捲動與名字欄寬；③Personal按鈕帶正確球員／年；④Regression可選14欄且重跑fit／照片正常；⑤切到無官方摘要年份，方向顯示缺值而非假數字。

## 18. Personal右側資訊／篩選調整（2026-12-03）

使用者要求六卡3欄2列，右側增加Pitch Hand、Batted Ball及分成三組的Timing九類勾選。已改Personal專屬summary-grid為3欄，縮小數值與卡內距，未全域修改SummaryCards。

Pitch Hand沿CheckboxDropdown支援RHP/LHP多選；Batted Ball支援GB/AIR/FB/LD/PU多選，同組OR、不同篩選AND，AIR=FB+LD+PU且排除非in-play。所有summary／location／panel／detail table用同一filtered frame，原日期／球種／球數／stand保留。DisciplineFiltersBar只加slot，其他頁無新增控制。API新參數與非法值422見API_CONTRACTS。

使用者追問Timing來源，已查歷史f78390a：最早版本也是抓官方彙總CSV，九類百分比用n_swings加權，平均偏差用n_swings×class rate加權，並非以每球hc位置／出棒時刻重建。逐球服務只有棒速、whiff、angle等；本地雖有intercept X/Y及miss_distance，沒有完整Timing九分類或逐球時間偏差標籤。介面依Horizontal／Timing／Vertical分三組九checkbox，但全部disabled並明示限制；官方方向及GB/AIR方向交叉九項也無可用逐球正式類別，先disabled。不能把這部分標成可篩逐球完成；需後續可驗證逐球來源／算法。

11項新舊batter service測試與vue-tsc通過，測試含R/L與GB/AIR聯集、跨組交集、重疊AIR+FB不重複、空集合。僅重啟確認的本專案8000載入參數；本次Batter service檔案hash使Regression快取失效，已單獨預建2026，未重跑六年。無瀏覽器／DOM／截圖驗收。人工確認：①六卡3×2；②RHP/LHP與多個擊球型態時，卡片／圖／篩後數量同步；③Timing三組與停用原因清楚。D1未開始。

## 19. Personal內嵌與Swing Path來源替換（2026-12-03）

使用者回報篩選沒有出現，且Personal不應跳Lab。Personal改明確import BatterContactFilters及DisciplineFiltersBar；Batted Ball Profile由外連改為activeTab=batted頁內按鈕，抽出BatterBattedBallProfile讓Lab與Personal共用。embedded只依Personal年／球員顯示，年／球員改變更新同一表格，不修改Personal URL去跳Lab；未加入未校準的假落點圖。依畫面與任務脈絡修改Batter Personal，沒有擅自加到Pitcher Personal。

Timing實際讀取`data/MissDistance/{year}_batter_timing_summary_all.csv`及`_R.csv`／`_L.csv`，同名.meta.json記來源與下載日期，並非資料庫逐球九分類。原始端點是swing-timing-miss-distance，仍保留原有Timing消費者。

使用者先要求Stance，隨後明確改成官方`https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle`。撤下新建Stance頁面／API／Lab入口，原始下載與使用者原CSV留存；改用Swing Path頁/API與`data/Batter/swing_path/swing-path_{rhp|lhp}{year}.csv`，不可混成Timing九分類來源。

已驗證新端點正確參數為seasonStart=seasonEnd、gameType=Regular、minSwings=1、minGroupSwings=1、pitchHand=R/L、**groupBy=api_pitch_type_group03**、csv=true。舊split[]參數會被忽略，沒有api_pitch_type欄的匯出拒絕准入。身份鍵是year＋pitch hand＋player_id＋bat side＋pitch type，不能把分組列直接平均。CSV包含competitive_swings支持量、棒速、tilt、attack angle/direction、ideal rate與站位／攔截位置，rate轉百分比一次，其餘保留度／英吋／mph。

收集2021–2026共12個檔：2021/2022兩手皆0列（官方表頭空檔，metadata unavailable）；2023 R4387/L3550、2024 R5322/L4520、2025 R5440/L4548、2026 R5235/L4689。列數為球員×打擊側×球種，不等於球員數。來源URL、參數、hash、fetched_at、unknown source-through與query-bound year在各meta與`data/sample/petehub_swing_path_2021_2026_v1.json`。2023僅官方可提供的追蹤覆蓋，不宣稱全年完整。

`/batters/lab/swing-path`沿用DataTable研究密度、44px照片、Personal連結與排序，支援年度、投手手別、球種、搜尋。描述性角度／站位不硬套好壞PR。Stance不再是現行入口，未刪使用者原始CSV。2個分組／篩選針對測試與vue-tsc通過，後端已載入新路由；未操作瀏覽器。Personal控制項、頁內表格及新Swing Path排行榜仍待使用者驗收，D1未開始。

## 20. 官方逐球擊球方向與Personal篩選（2026-12-03）

使用者要求把方向分類完成。改查官方Statcast Search，確認CSV雖未直接輸出方向欄位，但`hfPull=Pull|`、`Straightaway|`、`Opposite|`可分別匯出官方逐球集合。因此不再調hc角度去湊Davis比例，改以game_pk＋at_bat_number＋pitch_number＋batter正式接回母逐球；原hc ±15°候選仍僅歷史研究診斷，未升格為正式規則。

`collect_batter_directions.py --year 2026`先遇整季逾時，改按母資料實際比賽日期分週；三個並行請求、55秒分段預算，成功分段hash驗證後續跑，全部完成且事件無重疊才原子發布。來源位於`data/Batter/direction/2026/`，含分段原始gzip、normalized CSV、URL/參數/hash/fetched_at及manifest；fetch時間不當source-through。2026共124,611標籤，母逐球124,620 BBE，9球沒有官方方向標籤，保留缺值。2021–2025這輪未收集，UI停用該年方向並說明；GET不下載。

全聯盟658人三方向數量與官方一致；九項含GB/AIR交叉657人完全一致。678011有一顆二壘安打（game823344、AB17、pitch6）母資料bb_type為null，Oppo AIR少1球，保留未分類，沒有硬補。Davis198球全部有標籤，Pull/Straight/Oppo=104/63/31；Pull GB/AIR=44/60、Straight GB/AIR=25/38、Oppo GB/AIR=4/27。證據`data/sample/petehub_batter_direction_events_2026_v1.json`。

Personal Discipline方向三選項及交叉六選項依charts.direction_available啟用；Type/Direction/Cross各組內OR、跨組AND，其他投手手別／日期等條件繼續AND；缺標籤與缺型態不假分類。年份切換清除方向條件、保留型態選取。整季Profile與Regression來源維持官方整季摘要；Timing九類仍為官方彙總，沒有解鎖逐球Timing。

13項來源身份／缺值／方向交叉／原batter功能測試及vue-tsc通過；實際服務Davis方向104/63/31及Pull GB44、Pull AIR60，單次約1.7–2.4秒（不是瀏覽器整頁時間）。已預建2026 Regression快取，磁碟命中0.504秒。僅重啟確認的本專案8000；畫面人工驗收仍待使用者，D1未開始。

使用者隨後明確回報「驗收通過」：本節2026方向與方向×型態篩選的人工驗收完成。此回報不自動關閉未收集歷史年份、B2八欄或其他未明確驗收項目。

## 21. D區互動擊球圖的交付順序（規劃，尚未開始）

使用者要求說明下一步，以及每個擊球點串接資訊／影片、Pull/Straight/Oppo分界、內外野與實際球場圖的進度位置。這些列入既有D1–D4，不另開E區、不開始新Slice。

- D1：盤點逐球座標與遊戲身份、影片對照覆蓋，建立game_pk→實際venue，以及venue-year輪廓／距離／牆高來源清單。先建立可畫圖所需的資料契約；不因球員隊伍或home_team推定球場。
- D2：PNC先導共用SVG擊球圖，放在Batter Personal的Batted Ball Profile內，與Lab共用。第一版包含本壘／壘包／界線／內外野、方向參考線、按結果分色、hover與點選資訊卡、選球後沿用影片播放器。點位依事件鍵連到日期／局數／投打／球數／球種球速／結果／EV-LA-distance／可用預期結果等；缺值不補。全部BBE與Hits-only分開。方向採官方逐球標籤；分界線須校準且依打擊側切換，不重用未通過的hc ±15°當官方邊界。
- D3：先導經使用者對位及點球影片驗收後，擴到有版本化來源的其他球場與年份。整季跨球場總覽用明示的通用參考底圖；實際球場模式只顯示該場發生的球，不默認將全部客場擊球套進主場圍牆。僅有數個牆距不冒充精確輪廓。
- D4：資料更新、來源失敗、可續跑補抓、快取與效能接現有流程。歷史方向補收按明確年份分批處理，不讓六年補跑擋住2026先導交付。

唯讀盤點：Davis2026母資料198顆BBE均有hc_x/hc_y；既有Personal正規化後198顆均有play_id與video_url對照（不等於所有片段已播放驗證）。原始pitches沒有venue欄，actual-venue對照仍需D1建立；尚未完成各球場輪廓／牆高的正式來源驗收。SVG底圖與擊球點必須使用同一座標轉換，不能拉伸圖片再任意蓋點。B2尚未接入的8個研究欄不阻擋2026擊球圖先導；其缺口持續保留。

## 22. D1前再次盤點與必要性裁決（2026-12-03，唯讀稽核）

本次對照tracker、交接、主文件、目前程式與本地產物，不開始D1、不補抓、不重跑六年資料，也不將單一篩選驗收擴大為所有頁面已通過。A1/A3契約及盤點、A4已交付定義／2026修復的source checks保留；A2、B1/B3/B4及2026方向篩選的使用者通過不重開。

### 22.1 仍未結案的項目

| 項目 | 現況／未過範圍 | 對D1的必要性 |
| --- | --- | --- |
| B2既有8欄 | swings、batted_balls、zone_swing_pct、rv_per_100_seen、adjusted_rv_per_100_seen、avg_attack_direction、season_bat_speed、bat_speed_delta未接整季adapter。有些受Stuff/event條件限制，有些可能重複或整季差值退化，需逐欄裁決，不能只填值 | 建議D1前收尾原承諾；不是venue唯讀盤點的技術硬依賴 |
| 6個可算候選 | ISO、BABIP、EV50、Hyper Speed、Intercept X/Y未實作／准入 | 不擋2026擊球圖；個別若成為點位顯示欄，再先驗證定義 |
| 7個官方候選 | Squared-Up、Blast、正式Batting Run Value、Swords、Sprint Speed、wRC+、WAR尚未進Regression。2026快照已含Squared-Up/Blast的比率及Swords計數，舊「全部未收集」理由不精確；正式BRV不能用同名近似值替換 | 不擋D1；應修正目錄狀態，後續按分母／支持量相容性准入 |
| 16個空間cell概念 | 本來是區域內數值，不是單一player-season scalar；在整季Regression停用有意義 | 無需補成16個整季軸；不屬缺欄bug |
| Swing Path新增來源盤點 | 10個來源欄已按投手手別＋球種收集／顯示，尚未做新版整體registry去重、整季可聚合與支持量對照；原A3盤點早於此來源 | 建議先補狀態／映射清單；不必先全部接Regression才D1 |
| C1歷史來源 | supplement bat_tracking／batted_ball及官方逐球direction發布目前皆只有2026；2021–2025未收集。Swing Path另有12檔，2021/22官方空檔、2023–26有量測 | 不擋2026先導；要宣稱相應歷史年份完整時才必要 |
| C3與延伸人工驗收 | 分組表格的排序／捲動／切年、14個新Regression軸及來源缺值呈現、新Swing Path頁、捕手完整detail/strategy bridge沒有整體明確通過紀錄 | 留待使用者驗收；不擋只讀D1，不把本次方向通過擴張成全頁通過 |
| 載入效能 | 只預建2026 Regression，最新建立15.965秒、磁碟命中0.504秒；其他年份／版本失效後冷載及整頁瀏覽器時間沒有通過證據 | 不擋D1；未來圖表不得依賴同步掃全季／HTTP補抓 |
| 逐球缺值 | 2026有9顆BBE缺官方方向，另1位球員1顆已分類Oppo擊球缺bb_type，交叉少1球；原因尚未逐筆完整裁決 | 圖中必須保留missing及coverage；不必湊滿數量才盤點球場 |
| Timing及守備精確量測 | Timing九類仍無逐球標籤；現有CSV不提供精確野手起始座標、捕手蹲姿、逐球傳球速度／Pop Time | 不擋D1；缺來源即維持停用，不能用hc／投手arm_angle／打者intercept代替 |

實際2026 persisted dataset為662列、116目錄概念、79軸至少一人available；其餘37＝8既有未接＋6可算未做＋7官方候選未准入＋16非整季scalar。這不是79個欄每個球員／年份都有值，也不是116個獨立進階數據。舊65／116、51個未開放及20個未計算是C1/C3前歷史，不能作目前完成度。

### 22.2 本次新確認的兩個收尾缺口（尚未修）

1. `data/Batter/direction/2026/manifest.json`已available且124611筆，但`last_attempt.json`仍是先前failed/52 errors：collector成功發布時沒有同步完成最後嘗試狀態。現行Personal讀已發布events，該錯誤紀錄沒有改變已驗收篩選結果；未來freshness不可直接沿用這個殘留狀態。
2. `batter_batted_ball_service.batted_ball_signature`只看DB/WAL/current.json，沒有納入last_attempt及其snapshot內容。來源刷新失敗只改last_attempt時，Profile記憶體快取可能保留舊state；不是目前證明數值錯誤，但來源狀態失效契約未完成。Regression另有last_attempt fingerprint，不應把它的已測結果推成Profile亦通過。

建議先修這兩項並以精準測試驗證，再開D1；技術上不阻止只讀盤點。它們不能等到D4才發現，亦不需六年重建、模型重訓或重新驗收所有既有頁面。

### 22.3 建議順序與真正門檻

先做小收尾：兩個狀態／快取修正、B2八欄相容性裁決與合法接線、目錄來源狀態及Swing Path映射更新；其餘候選／歷史補收保留獨立待辦。之後開D1。這是避免原B2承諾懸空的工作順序建議，不新增要求37欄全上線的gate。

全聯盟／各年份XY與影片對照coverage、game_pk→actual venue、PNC/其他球場輪廓與牆距／牆高來源、venue-year版本及特殊主場缺口，就是D1要完成的工作，目前只有Davis個案證據；不把它們誤列為「D1開始前就必須已完成」。這些資料及座標／方向參考線校準，要在D2正式圖表交付前完成適用先導範圍。UI仍由使用者驗收；D1維持planned。

## 23. D1前限定收尾完成與B2可行性裁決（2026-12-04）

使用者授權完成上節小收尾並列出B2真正無法的欄位。本輪不開D1、不進E、不做六年補抓或模型訓練。兩個來源缺口、原8欄的合法處理及新來源盤點均已交付；B2全候選仍非全數發布，避免把「未實作」改寫成「無法」。

### 23.1 狀態與快取

- direction collector成功發布後驗證manifest/hash/筆數/身份唯一/標籤，再同步last_attempt。既有2026用`collect_batter_directions.py --year 2026 --repair-state`驗證後恢復available，124611筆及原SHA256不變，source_fetched_at仍2026-12-03；沒有重新下載。
- Profile signature納入last_attempt及normalized snapshot。精準測試模擬current pointer不變但最後收集失敗，確認版本及state更新為stale、原數值保留；不把Regression已測失效機制當Profile測試替代。

### 23.2 原8個既有欄位

| 欄位 | 本輪裁決／支持量 |
| --- | --- |
| swings | 已接入：本地全部揮棒含短打；事件分類支持量為pitches |
| batted_balls | 已接入：本地全部fair BBE含短打；與官方摘要BBE分開標示 |
| zone_swing_pct | 已接入：sz_top/sz_bot＋plate座標的既有幾何zone；支持量為zone內可定位球 |
| rv_per_100_seen | 已接入：100×mean(delta_run_exp)，只取已知RV球 |
| adjusted_rv_per_100_seen | 已接入：100×[mean(RV−相同context的RV均值)＋league RV均值]；known-RV配對分母，不讓缺RV球混入expected平均 |
| avg_attack_direction | 已接入：非短打揮棒已測attack_direction均值及該量測樣本數；原生有號度數，這是棒頭方向，不是擊球spray角度 |
| season_bat_speed | 整季時與avg_bat_speed同概念，標別名並維持停用，不重複加入同一回歸；其他條件頁仍可用它作baseline |
| bat_speed_delta | 需要日期窗／球種等條件值減整季baseline；目前只開整季，整季減自己固定0，不發布假研究軸。metadata明訂player_window/player_pitch_type，整季回incompatible_scope |

共用grouped builder保留原20個Stuff軸與45個Timing選項，原消費者數值比對通過。新增六項以無Stuff門檻整季母體計算；計數為count，方向為native signed deg，其他依比例或runs/100定義，沒有套好壞PR。

2026實際：662研究球員、85／116目錄概念至少有人有值；Davis揮棒594、BBE198、Zone Swing77.413%（支持487球）、RV/100 −0.716、調整後−0.687（各1121球）、平均棒頭攻擊方向−5.476°（565球）。個人缺值／tracking年代差異仍保留，不保證各年每人皆85欄。

### 23.3 剩餘31個概念與「無法」的範圍

31＝6個可算未實作（ISO/BABIP/EV50/Hyper Speed/Intercept X/Y）＋7官方候選未准入＋16不適合單一整季scalar的空間cell＋上述2個別名／條件限定欄。16 cell可在區域／逐球工具保留，不需硬補成16個整季軸。

七個官方候選中，Squared-Up/Blast比率及Swords計數已有2026快照，應先確認canonical分母及相容支持量再准入，不是永久無法。正式Batting Run Value目前只有未證實等同完整官方整季值的Bat Tracking同名量，不能用本地RE24替換；Sprint Speed缺競爭性跑壘量測；同版本官方wRC+／WAR缺外部權重、球場／聯盟／價值模型及相應非打擊資料。因此目前母逐球不足以重建這四項同口徑官方結果；仍可另收相容外部來源，不宣稱永遠做不出。

### 23.4 新來源盤點與檢查

`audit_batter_b2_closeout.py`產出`data/research/batter_metric_inventory_v2/catalog_admission_2026.json`與`data/sample/petehub_batter_b2_closeout_2026_v1.json`，保留v1歷史。逐欄分離靜態宣告、2026實際准入／coverage、來源已收／未准入。Swing Path十個欄全數對照concept、native單位及fraction→百分比、year＋hand＋player＋bat side＋pitch type身份；新站位欄／樣本計數不硬併舊欄，分組均值未經支持量驗證不混入整季。只讀12份歷史metadata，不重掃／補抓各年母資料。

32項focused pytest通過：原Stuff/Timing parity、六軸數值／單位／缺值支持、調整RV配對分母、alias/scope guard、Bat Tracking新快照失效與未准入說明、來源失敗state失效及方向state修復不下載。2026快取已預建，磁碟命中0.557秒（service測量，非整頁）。原始資料及未授權研究均未改；畫面留使用者驗收。

## 24. 現有資料可接欄位交付（2026-12-04，待使用者驗收）

使用者明確允許口徑無法確認者保留，要求其他可接者接完再人工驗收。本輪補齊6個本地候選及官方Squared-Up/Blast率，另新增官方Swords次數而不猜Swords%的分母。B2有限範圍source交付完成、狀態active；未開始D1，沒有補抓六年資料或修改其他研究模型。

### 24.1 新增9項

| 欄位 | 來源／算法／支持量 |
| --- | --- |
| ISO · local | 從deduplicated terminal PA的total bases、hits及AB直接算(TB−H)/AB，不拿已四捨五入AVG/SLG相減；AB排除保送/HBP/犧牲觸擊（含DP）/高飛犧牲（含DP）/妨礙捕手等；零分母null |
| BABIP · local | 同一terminal母體(H−HR)/(AB−K−HR+SF)，包含strikeout_double_play及sac_fly_double_play；零分母null |
| EV50 · local top half | 非短打BBE已知有限EV排序，取最高ceil(n/2)顆平均。奇數採ceiling，ties不擴大集合；支持量為實際選入顆數。官方描述為hardest50%，未聲稱本地奇數／短打細節與官方完全相同 |
| Avg Hyper Speed · source | 非短打BBE的原始hyper_speed均值；不重建或改寫成max(88,EV)。實際124062筆有EV的BBE中有4筆與該公式差0.1，因此忠實保留來源值，沒有宣稱它是完全重建的官方Adjusted EV |
| Avg Intercept X／Y · source | 非短打出棒已知原始intercept_ball_minus_batter_pos_x/y_inches均值、英吋、各自支持量；不鏡像、不換成Timing毫秒、守備站位或蹲姿 |
| Squared-Up%／Blast% · official swings | 直接讀官方per_swing比例×100一次；支持量用同列swings_competitive。先驗證contact＋whiffs=competitive swings、率×SW為整數且與per_contact×contact同分子。無分母或不一致保持null；stale保留值但不准入fit |
| Swords · official count | 官方匯出計數，支持量是1筆官方player-season record；是count、沒有好壞PR。Swords%原目錄項繼續停用，不能拿competitive swings當已驗證的分母 |

官方定義與欄位來源：https://baseballsavant.mlb.com/leaderboard/bat-tracking （包含EV50、Adjusted EV、Squared-Up／Blast／Swords說明）。本輪只讀已下載2026快照；沒有在GET或切軸時下載資料。Squared-Up與Blast的兩個分母交叉驗證不等於本地所有揮棒母體，不能拿本地594個SW代替官方511個competitive SW。

### 24.2 實際值、保留與驗收

2026為662列、94個至少一人available軸、117目錄項。Davis：ISO0.140625（256 AB）、BABIP0.1837837838（185 denominator）、EV50 100.666mph（95顆）、Hyper Speed94.628mph（190顆）、Intercept X38.396in／Y29.623in（各564顆）；官方Squared-Up22.1135%、Blast11.1546%（各511competitive SW），Swords14次（官方紀錄）。其餘23＝四個外部／完整官方來源候選＋Swords%分母未確認＋16空間cell＋整季棒速別名與條件棒速差。使用者已接受不強接口徑不明項，本輪不再把這23項當必須補滿的開工門檻。

證據：`data/research/batter_metric_inventory_v3/catalog_admission_2026.json`及`data/sample/petehub_batter_b2_available_2026_v1.json`，保留前版85／116證據。35個focused測試通過（含全無EV不變假0、短打與缺量測排除、EV50奇數樣本、ISO不以rounded值計算、BABIP零分母、官方分母錯配拒收、stale失效及原Stuff/Timing parity）。2026快取已重建；只重啟確認本專案8000，前端3000不改。

人工入口`/batters/lab/regression?year=2026`：①新增9欄可選、94/117數量及停用原因；②Davis上述值及支持量；③切X/Y執行回歸、照片與選取仍正常。這些是待使用者檢查事項，代理未操作瀏覽器或代為宣稱通過。

## 25. B2人工通過、逐球粒度盤點與共用純影片（2026-12-04）

使用者明確回報「過關」，記錄B2在第24節限定範圍內人工驗收完成，不重開舊軸驗收；並授權最後逐球可行性盤點及將打者／投手影片改為首頁式標題＋原生影片。本輪仍未啟動D1或投手E1。

### 25.1 117個概念的粒度盤點

| 分組 | 數量 | 現況 |
| --- | ---: | --- |
| 有逐球基礎、已開放整季指標 | 67 | 53本地逐球聚合＋14擊球型態／官方逐球方向可重算概念；目前14項整季發布仍引用官方彙總，逐球重算受來源修訂／9球無方向／1球無型態影響，不宣稱每個條件皆與官方快照完全一致 |
| 有逐球基礎、區域格指標 | 16 | zone_cell系列，適合空間區域，不是單一整季scalar |
| 有逐球基礎、別名或需條件模式 | 2 | season_bat_speed／bat_speed_delta，前者整季別名、後者需條件子集 |
| 目前只接彙總來源 | 26 | Timing20＋官方整季xBA/xSLG/xwOBA3＋Bat Tracking Squared-Up/Blast/Swords3；不能直接把整季值當該球量測。母資料另有逐BBE estimated_*，與官方整季指標不可互換 |
| 球員背景 | 1 | age，可以附帶顯示但不是該球物理量測 |
| 來源／分母不足 | 5 | 正式BRV、Sprint Speed、wRC+、WAR、Swords% |

有逐球基礎共85（67+16+2），目前整季可用94（67+26+1），兩者是不同維度。這些數字是B2打者2026目錄概念，**不是85個獨立raw columns、不是每球有全部量測、不是已完成投手E1盤點**；聚合率／平均數也不是單顆球自帶的值。逐球資訊卡目前仍只暴露其既有欄位，不能以本表推論67項已全數接入每個點。機器證據`data/sample/petehub_batter_pitch_grain_2026_v1.json`，由`audit_batter_pitch_grain.py`只讀已驗收cache產生，未掃六年資料。

### 25.2 影片共用現況及修改

原因：Batter Personal直接以iframe載入sporty-videos整頁，故出現Savant導覽、搜尋與好球帶。Pitcher Personal原已使用`charts/PitchVideoPlayer.vue`解析MP4；首頁另有自己的native video彈窗，原本並非同一套；Period Comparison在direct失敗時另有iframe備援。

新增共用`charts/PitchVideoDialog.vue`（沿首頁Reka Dialog樣式／焦點與Esc機制），由首頁、Batter Personal、Pitcher Personal明確import。三者都使用同一`PitchVideoPlayer.vue`，只呈現標題、說明及原生video；Personal舊footer／Savant網頁iframe移除，原圖點與資料／影片事件身份不改。播放器沿用首頁相同teamDirectVideo API取direct MP4，發出當前來源標題，無MP4時顯示重試／外開來源，**不把Savant整頁嵌回彈窗**。

Period Comparison A/B選球亦改共用player，移除iframe備援，增加每側request generation guard避免快切球晚到回應覆蓋目前球。Game頁既有player沿同一核心受益，其獨立外框不在本輪重排。首頁12個推薦卡與預覽來源／載入邏輯保留，只抽出彈窗；關閉卸載播放器時pause及清src，未完成metadata回應被版本guard忽略。沒有修改Ballpark遊戲或任何原始逐球資料。

### 25.3 檢查與待人工驗收

前端純記憶體來源測試涵蓋direct URL、metadata title、空來源／錯誤、快切MP4晚到排除、關閉取消、三個消費者共用Dialog與無iframe、Comparison A/B快切晚到排除；一次vue-tsc及因Comparison guard新增後的必要複查均通過。沒有瀏覽器、DOM視覺檢查、影片解碼／播放或新server；來源檢查不宣稱影片可播與畫面通過。Backend未改，無須重啟。

人工清單：①Batter Personal點球只見本站標題／影片、無Savant頁首；②Pitcher Personal同樣呈現且仍對應所選球；③首頁推薦片仍可播放；④快速換球、關閉／Esc後不留聲音；⑤Period Comparison A/B選球與無來源狀態。D1仍planned。

使用者隨後回報「都可以，通過」：本輪共用影片呈現與上一答列出的打者／投手／首頁、快切及關閉檢查，人工驗收通過。B2及影片既有通過均保留；此回報不擴張成所有C3表格／Swing Path／捕手內容均已驗收。使用者接著詢問現成顧問型skills／agents，本輪只調查選項，不安裝、不啟動整站稽核或D1。

## 26. 共用好球帶簡化、小圖選球與篩選診斷（2026-12-04）

本輪依橘框所在位置移除`StrikeZoneScatter.vue`背景橫直網格，改由plot-bg矩形明確畫最外層座標框；保留刻度、好球帶／heart／shadow／chase及本壘參考，不改座標或分類。所有使用該共用元件的圖一致受益。打者Personal的DisciplinePanelBoard原未接select-point；投手Personal的DisciplineTab亦未把同事件傳回頁面，現補齊至既有openPitchVideo／openSelectedPitch及共用PitchVideoDialog。小圖原已有點擊／鍵盤hit area，沒有新增每球請求或預抓影片；只有選球後解析影片。

後端service直接量測（同一Python程序、含cProfile額外成本；不是HTTP／瀏覽器端到端）：2026 Henry Davis全球2.636秒、序列化0.009秒、JSON 2,874,623 bytes、32 panels共4,324筆重複分組點；PU 1.547秒，重複PU 1.510秒，JSON 159,370 bytes、32 panels共220筆點。重複PU中讀取／正規化球員資料0.632秒，建立panel groups 0.390秒；另有多份summary/split反覆建立discipline flags。前端只渲染目前選中的panel group，但後端仍建好並傳回全部group；篩選watch逐次請求，現有generation guard防舊結果覆蓋，沒有取消已啟動的後端工作。

因此仍有改善空間，拆成兩個頁籤本身不保證提速。後續效能Slice應先處理來源版本失效的球員逐球快取、等價請求合併／取消與短暫合併連續篩選、只建／取需要的group及避免重複點資料；再衡量瀏覽器實際繪圖成本，必要時延遲掛載下方圖。不得把上述service時間宣稱成使用者實際延遲，也未承諾未量測的改善秒數。本輪沒有更動API、資料來源、模型或啟動D1–D4。

一次vue-tsc通過；未開瀏覽器或聲稱畫面／點擊影片人工通過。檢查網址沿既有Batter/Pitcher Personal的Discipline頁籤，待使用者確認背景線與外框，以及下方點球的正確影片、Esc關閉和快切。

## 27. 中文共用篩選器、Zone／Discipline拆分與A/B（2026-12-04）

使用者授權先擴充共用篩選器後拆頁，並明確指定「比對」為建立兩組條件、比較圖表／數據。`DisciplineFiltersBar`增加進階groups／filters模式，委派同一`PitchFilterPanel`展開多選、搜尋、全選／取消、重設、日期與比對；舊模式及其他消費者保留。Batter Personal改為「進壘區域Zone」與「打擊紀律Discipline」兩頁，各自獨立A/B、編輯狀態與熱圖設定；跨頁保存條件，同球員年度共用一份逐球資料。首次比對複製A至B，修改B不改A，關閉／重開保留B；A/B可能重疊，不做因果／顯著性宣稱。

新`/personal/pitch-dataset`只讀來源，輸出每球一次的columns＋rows、官方方向、既有flags與32項panel membership。前端篩選只處理記憶體資料，無API呼叫；只建立目前小圖group，明細展開才建表。保留缺座標球在統計分母中，圖上仍由既有共用元件排除無法定位點；點球沿已驗收共用影片元件，不預載影片。新資料集保留真實事件身份，原discipline API供其他消費者保留。

實際可接壘包、對戰投手（打者頁語境）、捕手ID、投手手別、打擊側、球數、Statcast zone、判決description、擊球型態、方向／方向×型態、Statcast六分類品質、球種、打席結果及日期。來源有runner欄但ID為null才代表壘空；整個runner欄不存在則不可用。venue_id目前母資料沒有，不以主隊猜場地；Timing只有彙總，仍明確停用。捕手目前先顯示來源ID，沒有另行抓取姓名。

快取16份玩家年度JSON，母資料／direction／Stuff／Location與WAL／模型metadata的mtime/size及公式版本失效；前端保留當前年度資料，既有5分鐘更新檢查版本。換球員／年份重設條件並abort舊請求，generation guard排除晚到；更新失敗保留舊資料並提示。沒有增加排程、球場收集、D1或投手E1。這次頁籤拆分及資料集只遷移Batter Personal；Pitcher Personal既有模式未偷偷改成另一套資料流程。

來源驗證：4項pytest測試涵蓋缺座標／壘空與缺欄、來源失效、快取物件隔離、空球員與缺年度。Node純記憶體測試核對7組條件下六卡、32種panel及8張表，也測跨組交集／組內聯集、方向、日期、缺值、A/B獨立、跨頁保留、單次請求共用及取消／晚到回應。TypeScript檢查通過。EV未四捨五入平均相符；少數半位數邊界因pandas與前端加總順序造成最後0.1 mph顯示差，明確記錄，不假稱顯示逐字完全相同。最後一次fixture檢出2處，原始查詢順序也會影響此邊界。

一次資料層量測：Davis1121球，緊湊JSON803,011bytes；冷1.118秒、暖0.006秒，Node本地篩選＋六卡平均約0.074ms。這不含瀏覽器繪圖／網路／影片，不能宣稱畫面達此速度。後端已依實際專案程序重啟，未重啟／另開frontend或瀏覽器；新UI待使用者驗收，不回改既有通過狀態。

人工檢查：①Zone只有大圖、Discipline顯示分類小圖／可展開明細；②多選／全選取消、壘包／左右投／球數等條件及中文；③兩頁各自保存且不連動；④按群組比對、修改B、關閉重開比較；⑤兩頁點球影片與快切球員／年份不殘留舊圖。網址沿`/batter-personal?year=2026&batter_id=680779`。D1仍planned。

### 27.1 Zone比較高度與預設Choice小修

使用者回報整體沒有大問題，另指出Zone比較兩側高度落差及要求預設Choice。來源檢查顯示座標domain原已固定；不同圖例換行高度導致每側獨立auto grid tracks拉伸。僅Zone並排比較改共用subgrid tracks，逐段對齊標題、六卡、熱圖標頭、plot與legend/footer；比較SVG解除620px最小寬以符合兩側欄寬。1200px以下回單欄內容排列。共用BatterZoneHeatmap預設choice，Bat speed仍可切換。未改資料、篩選公式或API，未重啟server／開瀏覽器／執行整包測試。這兩項調整待使用者確認，不能據此擴張其他C3/D區驗收。

使用者隨後明確回報「驗收完成，開始D1–2」：27.1兩項人工通過，既有通過不重開；授權執行D1與D2，不擴張成D3/D4或其他C3全部驗收。

## 28. D1來源盤點與D2 PNC先導（2026-12-04）

### 28.1 D1來源及六年coverage

`collect_ballpark_sources.py`以官方年度MLB schedule的game_pk→venue取得實際球場，Savant dimensions保留逐年距離／牆高／configuration欄。raw採SHA256檔名、來源URL／取得時間及雜湊，pointer原子指向不可變snapshot；重跑可沿有效raw恢復，不在GET下載、未加新排程。`data/venues/current.json`是入口，30隊主場coverage及特殊場缺口在snapshot各年度內。PNC2026輪廓從Savant版號化player asset的feet path擷取，未執行外部JS；來源的31個physical outline ID只做inventory，僅PNC2026啟用，不聲稱30場或歷史輪廓已校準。先前第8節38個SVG元件屬另一套來源可取得性盤點，不是此次physical path個數。

| 年度 | 去重BBE | 有原始hc XY | 有母資料play_id | 實際球場可對應BBE | 尺寸venue數／30隊主場 |
| --- | ---: | ---: | ---: | ---: | --- |
| 2021 | 121,707 | 121,624 | 0 | 121,581 | 33／全30隊有主場尺寸 |
| 2022 | 124,275 | 124,221 | 0 | 124,275 | 31／全30隊有主場尺寸 |
| 2023 | 124,246 | 124,179 | 0 | 124,246 | 30／全30隊有主場尺寸 |
| 2024 | 124,207 | 124,154 | 123,906 | 124,207 | 31／全30隊有主場尺寸 |
| 2025 | 124,899 | 124,842 | 124,666 | 124,899 | 32／全30隊有主場尺寸 |
| 2026 | 124,620 | 124,548 | 124,420 | 124,620 | 33／全30隊有主場尺寸 |

早期沒有母資料play_id不等於官方永遠沒有影片，這是現存來源欄位coverage。2021餘126 BBE屬632208／633224／633246三個官方schedule有多球場紀錄的續賽；單讀game feed最後venue也不能保證每球實際地點，故保留null，不按主隊或最後venue硬填。特殊場尺寸缺口各年venue ID分別為2021[2735]、2022[2735]、2023[2735,5340,5381]、2024[2735,5150,5340,5381]、2025[2397]、2026[5340]。此為D1已盤點的缺口，不宣稱均已補齊。

共用`batter-pitch-dataset`以同一manifest補venue_id/name，版本signature納入venues/current.json；Zone／Discipline原「場地」可使用已映射場次。新欄不改逐球統計，7組舊統計／32panel／8表及A/B獨立狀態來源測試仍通過，Davis1121球資料包由803,011→811,837bytes。

### 28.2 坐標校驗與不混用的來源

母hc_x/hc_y不能假設用固定125.42／198.27原點及單一比例就等同官方feet：Davis2026的184個同play_id來源點做二維affine候選，RMSE約21.32ft、最大軸向殘差123.33ft，拒絕發布此轉換。改接官方`/player/full_spray?playerId=680779&playerType=2`的hc_x_ft/hc_y_ft，同年play_id相符後另查date、events、原始hc容差0.011及球數；不符不繪圖，母資料與缺點保留。此輪只收集Davis先導來源，未批量爬全聯盟球員；其他球員缺snapshot時顯示提示、仍可查明細。

PNC來源輪廓的LF／CF／RF界線ray距離與Savant尺寸差分別約−0.185／−0.089／+0.438ft，三點在1ft內；本壘(0,0)、壘距90ft、投手板60.5ft以相同feet frame繪製。±22.5°的gap診斷ray與來源LF/RF gap數值差約−11.14／−4.25ft，但官方表沒有明示gap方位角，因此不把它當同一錨點通過、不扭曲輪廓配數字，gap數值只列在來源說明。SVG與點、線及縮放共用viewBox；放大不移動資料自身坐標。HC圖點不是已認證物理落地，HR projected distance另顯示，不用它當落點半徑。

### 28.3 D2產品入口與來源檢查

`BattedBallSprayChart`＋`BatterSprayPanel`由Personal與Lab的`BatterBattedBallProfile`同用。Davis2026整季198 BBE、184可繪；PNC實際場次112 BBE、103可繪。PNC預設只篩實際venue_id=31；整季使用通用參考圖，不能把客場球貼到PNC牆。全部BBE／僅安打、左右投、打擊側、官方方向與擊球型態篩選皆為前端記憶體處理。方向線±15°只作可切左右打的視覺參考，不重做官方分類。圖例按結果區分、hover／鍵盤／點選逐球資訊、含缺點明細、縮放／平移／重設及既有純影片Dialog已接上；換球員／年份取消舊請求並排除晚到結果。資訊保留日期／局數／投打／球數／球種球速／EV-LA／棒速／projected距離／逐BBE expected值、球場與事件身份，null保留。

API及coverage約定已先寫API_CONTRACTS.md。9項spray單元測試、4項既有pitch-dataset測試、Node純來源幾何／filter測試、7組既有統計／狀態對帳及一次vue-tsc通過。資料層spray冷約0.309秒、暖0.003秒，不含瀏覽器繪圖或網路。後端重啟既有8000服務；未開新frontend、瀏覽器、截圖或DOM視覺檢查，不宣稱球場對位／播放／操作通過。證據`data/sample/petehub_ballpark_d1_d2_v1.json`。D1盤點done，D2實作待人工，D3/D4未開工。

人工清單：①Personal的Batted Ball Profile看到PNC先導；②切PNC／整季與全部／僅安打，核對112/103及198/184覆蓋；③左右打參考線、內外野／本壘壘包與放大平移對位；④選球／缺點明細資訊與影片；⑤Lab同球員同年份呈現相同內容、換球員年份不留前球。網址`/batter-personal?year=2026&batter_id=680779`及`/batters/lab/batted-ball?year=2026&player=680779`。

## 29. Overview三欄、官方逐年Standard與點球直接影片（2026-12-04）

使用者回報D2比預想好，授權點球直接開影片、改善100%閱讀密度，並依綠／藍／橘三欄重新配置Overview。此回報不擴張成所有D2對位／操作檢查已通過，亦不啟動D3/D4。

左欄保留五項featured＋五項Timing，共十項既有數據；其下新增逐年Standard，再下方WPA／rolling wOBA。中欄使用原BatterPercentileProfile／PercentileMirrorCard，不改PR母體／公式／好壞方向；修正窄欄220px軌道最小寬。右欄用同一BatterSprayPanel compact模式，落點圖下顯示簡要逐球資訊，其他篩選與完整來源可展開。既有球種表／近況移到主三欄下方，功能保留。三欄各有有界垂直捲動，窄視窗兩欄／單欄；個人頁移除sticky全站導覽之後多餘的76px頂部留白、調整hero／頭像／selector／tabs並擴大可用內容寬至1900px，不改全站導覽或用browser zoom假縮放。

共用TimingFingerprint、Trend及Spray新增明確compact opt-in，避免父層deep selector誤把元件根節點當子節點、或被子元件更高specificity覆蓋。WPA compact使用560×300viewBox，保留原累計與rolling資料，只改繪圖映射；source測試核對兩種模式值相同。共用Spray select現在有影片URL即開既有PitchVideoDialog，涵蓋Overview／Batted Ball／Lab；hover只預覽，無影片只選資訊，不預載所有影片。

Standard以Savant常用欄位呈現，實際來源為MLB官方StatsAPI yearByYear/career（Regular MLB）。批次本地快照已覆蓋2021–2026名單1667位打者，34個來源batch；只收有正式資料的年度，無資料不補。前端新端點只讀快照、保留source/fetched_at，預設PA AB R H HR SB AVG OBP SLG OPS，另可展完整欄。年份固定欄／表頭／合計列及上下左右捲動；合計截至所選年，來源career可用則採來源，較早年從計數重算，不平均各年比率、不重複轉隊合併列。原十項Local／官方混合來源與Standard不同，數據定義不偷偷替換。

`audit_batter_standard.py`以保存的Savantcareer表及球員頁footer比對Davis2023–26與career共90個欄值，全部相同；證據`data/sample/petehub_batter_overview_standard_v1.json`。3項新pytest涵蓋計數加權／缺值／half-up、轉隊總列去重、截至所選年與cache隔離。Node純記憶體測試涵蓋表格放置、SFC template/CSS語法、點球開正確影片／首次不開／缺URL不開，以及compact趨勢值一致；共用影片source測試與必要vue-tsc通過。既有8000後端已重啟載入Standard端點；未開新frontend、瀏覽器、截圖或視覺驗證。

人工驗收：①100%下左數據／Standard／WPA、中PR、右圖與圖下資訊，三欄捲動可用；②Standard年度／合計與完整欄，換年排除未來季；③點球直接影片、關閉後仍選中該球；④換球員／年份不殘留前表／圖／影片；⑤窄視窗重排及Batted Ball／Lab共用點球行為。網址`/batter-personal?year=2026&batter_id=680779`。右圖仍沿D2官方圖點先導來源，未以本輪版面改動冒稱其他球員／球場已收集；D2／本節畫面待使用者驗收。

### 29.1 使用者回饋：頁首數據與三欄精簡（2026-12-04）

本節取代第29節的各欄捲動／新到舊排序配置。OPS、wOBA、xwOBA、Barrel%、K−BB移至Hero的Season／Team／Data through同一格列，全部使用同一格尺寸；直接讀既有overview，不新增請求。Overview以4:4:5配置，左欄從Timing摘要開始，取消三欄高度上限與內部垂直捲軸，隨內容自然增高。補compact Timing第五格Miss Distance右框。Standard改年度由低到高、移除所選年橘線與表格垂直高度上限，保留必要的水平捲動。

Overview compact落點圖移除其他條件按鈕、coverage文字、圖表工具列、方向說明、空資訊提示及每球／來源摺疊區；保留場地、全部BBE／僅安打、圖例、方向線與選球後資訊及共用影片。圖欄最大520px、SVG最大420px／高320px，完整Batted Ball／Lab未啟用minimal時仍保留原工具。未收集官方圖點的提示保留，不把缺值當無擊球。未更改座標、PR、統計值或D2資料範圍。

人工驗收網址同上：①頁首八格大小與五項數據；②4:4:5及自然頁高、Miss Distance右框；③Standard年度遞增、無橘線；④右圖精簡縮窄，點球影片及圖下資訊。未執行瀏覽器或視覺驗證，不記錄人工通過。

### 29.2 摘要再精簡與六項單列（2026-12-04）

依最新指示，Overview左欄順序改為alignment→WPA→Standard；alignment只留On Time／Centered／Perfect三項單排，移除Lined Up／Miss Distance顯示。Standard預設顯示截至所選年的最近三個有資料年度，仍由低到高；「完整資料」同時展開所有年度及完整欄位，可收合，換球員／年份回復近三年。合計仍為截至所選年的完整生涯總計，不改成只加畫面三年。

Zone及Discipline的六項SummaryCards均改為一排，A/B各組相同；只改BatterPitchWorkspace的scope，未改其他SummaryCards消費端或統計／篩選邏輯。窄寬及A/B空間不足時採水平捲動維持六項一列，保留既有A/B圖表對齊。此為小型UI調整，只做來源語法檢查，未開瀏覽器或重新跑build／完整audit；仍待使用者驗收。

## 30. D3場地擴充、D4更新與Zone Treemap（2026-12-04）

使用者授權Overview比例1:1:1及D3–D4，並於中斷續行時新增Zone一般／比較模式Treemap。不將授權推進等同D2全項人工通過；既有明確接受保留，D3實作交付後仍active待本人對位／互動確認。未啟動E、其他遊戲D2.5／D2.6或模型工作。

### 30.1 D3實際來源範圍

共用`BatterSprayPanel`與`BattedBallSprayChart`擴為實際venue選場；Overview／Personal Batted Ball／Lab同用。下拉選單只列這位球員確實發生BBE的球場，預設為本人在下半局BBE最多的球場；這只是選場預設，事件venue仍僅使用game_pk對照，不補缺值。整季generic顯示全部BBE；實際場模式只篩所選venue，缺輪廓時文字明示通用底圖，不能把客場球套入主場牆。

沿官方player頁取得版號化asset，解析靜態feet path，不執行外部JavaScript、不從五個牆距重畫精確牆線。所有年度／球場寫geometry manifest，2026以既定LF/CF/RF三錨點<1ft作來源准入；gap角度未知不加入門檻，也不為擴到30場放寬誤差。19/30個主場可用來源輪廓。缺口：Chase、Camden Yards、Wrigley、Comerica、Kauffman、Citi、Oracle、Truist、loanDepot為來源錨點不符，Sutter Health及Globe Life缺可准入path。特殊場缺口另列manifest；2021–25沒有年度輪廓依據，使用generic，不因牆距相似就宣稱歷史版本已認證。每個球場人工狀態均pending。

本次明確收集2026本地有BBE的658位球員，官方full_spray原始檔含生涯紀錄，raw按SHA保存；normalized只發布2021至當前來源日期上限，每球員獨立snapshot/current，避免一個巨大manifest每次全讀。原658來源批次有兩個逾時，補跑只下載兩位、656成功者重用；另以本地raw完成normalizer版本升級，沒有重抓658份。最初將完整生涯的早期年份誤判為整份失敗已修正，保留失敗日誌與原始來源。

逐球對照2026母資料124620 BBE，121108顆通過year＋UUID/date/event/rawHC/count驗證。3512缺點＝官方同key缺點3387、rawXY不符50、date/event不符73、count不符2；不配最近點、不用hc仿造，不補零。取得的官方2026點共121428顆，並非全都能與母資料相配；其他年份點亦只代表這658位的生涯來源，非2021–25全聯盟收集或母資料join完成。證據`data/sample/petehub_ballpark_d3_d4_v1.json`含658位逐人coverage、30隊主場缺口、來源版本與時間量測。

### 30.2 D4既有流程整合

`daily_update.py --year 2026 --step ...`新增五階段：ballpark_sources、batter_spray_sources、batter_supplement_sources、batter_direction_labels、batter_research_artifacts。沿原lock、heartbeat、UTF-8 durable log、依賴阻擋、重試與freshness；未新建排程。source失敗raise、保留上一成功atomic pointer，選中的依賴artifact不繼續發布。2026五來源／彙總階段及freshness均已實跑完成；未重跑pitch_data、Plus模型或其他專案。

靜態geometry最多每週檢查、schedule每日；玩家local BBE／最後日期相同且七日內直接沿用，七日後檢查上游修訂。失敗玩家再跑可刷新，raw完整保留。方向partition新增start/end一致性，避免新的結束日沿用舊截短檔；歷史按明確year分批續跑，不自動六年全跑。freshness新增ballpark_geometry=partial、batter_spray_points及research=unverified，取資料時間不冒充官方source-through。

Spray新增32項LRU、16條同請求鎖及player/year磁碟快取，BBE補同來源signature磁碟快取與請求合併；cache含DB/WAL、direction、player pointer、geometry／失敗狀態與builder/code。API／離線job寫衍生快取使用各自唯一tmp再replace，避免跨process互搶同一tmp。Regression沿既有版本化磁碟cache。前端球場／條件篩選不HTTP、同版本刷新不清選球、失敗保留當前資料；換球員年份abort且排除晚到結果。影片仍只載入選球。

四位來源服務首次讀約0.271–0.409秒、暖讀0.006–0.009秒（首次可命中磁碟），不是HTTP／瀏覽器效能承諾。26項精準pytest涵蓋來源准入、歷史／缺點／0、早期生涯範圍、失敗保留、快取跨重啟與換版、freshness與pipeline既有契約；Node圖點／頁面／Treemap來源檢查與必要Vue型別通過。未開瀏覽器或視覺檢查。後端既有8000重啟，launcher29212／worker13552，logs=`backend/uvicorn-ballpark-expansion.*.log`；frontend3000維持原服務。

### 30.3 Zone Treemap與人工交接

新增`PitchCountTreemap.vue`＋`pitchTreemap.ts`，在Zone大圖下用球種顏色及矩形面積呈現篩選後球數，包含沒有plate座標的球；未知球種獨立保留。每格／圖例提供球種、球數、占比，無球有empty state。A/B各自使用filtered[side]，不互相混合，固定圖高；subgrid增加第八列安放Treemap，維持原上方圖框對齊。無圖表套件追加、無新API請求，只對當前資料做一次小型聚合／佈局。來源檢查驗證球數總和、面積比例、無重疊、順序穩定及獨立子樣本；這不是畫面驗收。

人工網址：`/batter-personal?year=2026&batter_id=680779`，另可切Judge592450／Soto665742等。

1. Overview桌面1:1:1、既有Standard／WPA順序與三項alignment保留。
2. 換球員及實際球場，確認只顯示所選場次；整季與Hits-only切換不混場。
3. 缺輪廓球場及2025等歷史年明示通用參考，沒有套錯牆。
4. 圖點影片／圖下資訊、Personal／Lab共用及快切不殘留。
5. Zone一般與A/B下方Treemap各自隨篩選，總球數等於上方投球數；空條件、窄視窗和原比較對齊由使用者確認。

## 31. 通用底圖缺口修復與官方示意政策（2026-12-04）

使用者要求盤點並能補則補，且明確選擇「顯示官方示意輪廓，標明誤差與未精準校準」。因此不悄悄放寬1ft門檻，而是把通過來源檢查與未校準官方示意分成兩層，無示意來源才generic。未變更任何擊球坐標、球場ID或影片。

### 31.1 來源與修正

先前只解析native helper的部分絕對M/L頂點，漏掉相對／隱含重複指令，Citi的helper又不是統一feet frame；另有38組官方oZ SVG artwork，包含Globe Life、Sutter等先前未接者。新增純靜態SVG parser與來源aZ固定轉換，不執行外部JavaScript、不擬合牆距、不使用被拒絕的legacy hc轉換。支援M/L/H/V/C/S/Q/T/Z、相對及連寫數字、分離子路徑；曲線用控制多邊形距離分段且有點數／深度上限，不支援者拒收。

Citi新來源三錨點差約+0.849/−0.556/+0.879ft，通過原1ft規則；2026 strict20/30。其餘10個主場明示official reference，SVG示意三錨點最大差如下（不是全牆精度）：

| 球場 | 最大差ft |
| --- | ---: |
| Camden Yards | 2.236 |
| Kauffman | 5.109 |
| Chase | 3.618 |
| Wrigley | 2.940 |
| Comerica | 13.450 |
| Oracle | 1.783 |
| Sutter Health | 2.468 |
| loanDepot | 1.239 |
| Truist | 1.068 |
| Globe Life | 2.235 |

未校準示意始終顯示最大三錨點差／年份未認證，歷史年另標「現行示意，未驗證該年牆線」。此層不在牆上套當年精準距離字樣。原20個來源合格輪廓仍使用自身checked path，不能拿上表reference誤差說成其checked path誤差。2026另有Las Vegas及Field of Dreams示意，實際資料是否有場次仍由schedule決定。

### 31.2 仍缺來源的實際場地

| venue ID | 場地（舊名同ID） | 母資料／schedule中仍generic的年份 |
| --- | --- | --- |
| 2735 | Journey Bank Ballpark／Muncy Bank Ballpark／BB&T Ballpark，Williamsport | 2021–2026 |
| 2536 | TD Ballpark，Dunedin | 2021 |
| 2756 | Sahlen Field，Buffalo | 2021 |
| 5340 | Estadio Alfredo Harp Helu，Mexico City | 2023、2024、2026 |
| 5381 | London Stadium | 2023、2024 |
| 3949 | Rickwood Field | 2024 |
| 5150 | Gocheok Sky Dome，Seoul | 2024 |
| 2397 | Tokyo Dome | 2025 |

以上可取得MLB fieldInfo距離，但本次未取得可對位輪廓，不用幾個距離畫成假的精確牆線。已保存官方venues批次查詢身份證據，確認2536 TD不等於SVG有的2523 Steinbrenner Field，2756 Sahlen也不等於2535 Hiram Bithorn；不因畫形或距離類似換venue ID。2026實際場次尚需generic者只有2735、5340；整季跨球場模式本就應保留通用圖，不是缺漏。

證據`data/sample/petehub_ballpark_geometry_repair_v1.json`含逐年checked/reference/generic表、來源及點座標hash parity；舊D3/D4 audit保留不覆寫。18項SVG／幾何准入／失敗保留／逐球快取pytest、Node來源檢查與Vue型別通過；只執行既有ballpark_sources及freshness stages，不重抓玩家或重跑模型。後端正常服務載入新helper，前端既有HMR；無瀏覽器／截圖或人工通過宣稱。

人工網址沿Personal／Batted Ball／Lab：①Citi為已核對輪廓；②Chase／Globe Life等顯示示意、誤差與未校準標示；③2025等歷史年明示未認證年份；④Williamsport／Mexico City仍generic；⑤切場與點球影片保持原事件。D3仍active待人工。

## 32. Zone Treemap四分類與情境連動（2026-12-04）

依新需求擴充既有共用PitchCountTreemap，不另建資料API：球種、投球前Count、GB/FB/LD/PU×官方逐球方向、Statcast品質六分類四種切換。擊球兩模式只以BBE計面積，缺分類留未追蹤區塊；不補假方向、不以Soft/Medium/Hard代換官方品質。側欄篩選母體保持，點區塊／圖例選單一情境，再點清除；切模式或所選類別變空時清除。A/B選取各自獨立，首次比較複製A，既有獨立側欄及Choice預設保留。

上方六卡改隨情境；Treemap下新增35欄可用逐球衍生表，分基礎11、擊球型態8、本壘板紀律10、品質6。點表頭加入／移出上方，最多六項，兩側欄位一致以利比較；偏好只存欄位keys至localStorage，可恢復預設／清空，不存逐球資料。打席數據限所選終結球，OBP/SLG/OPS及分母見API契約；HH與六分類標示量測支持量，無分母／無量測用缺值。

Zone圖點保留側欄全部投球：選中類別明亮、其他淡化、亮點最後繪製。熱圖只算所選類別；固定母體座標框架，原逐球影片事件不變。共用Scatter新prop為選用，未提供者維持既有顯示；修正缺plate_x/z經Number(null)變0的假點，真實0不刪。四模式、選取與選欄均用記憶體rows，不重查HTTP或預載影片。

來源檢查：`node frontend/scripts/check-zone-context.mjs`（需在frontend工作目錄執行相對scripts路徑）確認35欄、Henry Davis2026的1,121球／198 BBE、原六卡數值一致、終結PA去重及OBP/SF/HBP、Unknown分母、A/B獨立、六欄上限與儲存、零次額外請求、亮點raw身份與subset熱圖。既有filter-dataset 7組parity、treemap面積／無重疊及Vue型別檢查通過。Node情境計算平均約0.2ms僅為本機純計算，不是瀏覽器繪圖／點擊延遲承諾。無瀏覽器或人工通過宣稱；D3仍active，D4維持done，未開E。

人工網址 `/batter-personal?year=2026&batter_id=680779` → 進壘區域Zone：①四模式及缺分類區塊；②點變速球、再點清除，上下數值及亮點同步；③點表頭置頂最多六項、重整保留；④A/B可選不同類別且版面對齊；⑤側欄篩選後分布／球數正確、逐球影片仍可開。這些操作與畫面待使用者驗收。

版面回報修正：情境表格父層grid改minmax(0,1fr)，逐層限制可用寬度與box-sizing，長表只在各組table-scroll內捲動，不能侵入右側篩選區。Zone／Discipline共用工作區標頭新增三角收合按鈕，展開時▶收起、收起時◀展開；側欄隱藏時主圖取得釋放寬度。各頁獨立保存收合狀態，既有條件不清除、不重新讀資料；A/B按鈕仍可使用。僅SFC/CSS來源編譯檢查，實際寬度與操作仍待使用者驗收。

Treemap追加投手左右手勾選：預設RHP/LHP都含，若有p_throws缺值則另顯示「手別缺值」且預設保留；全部取消為0球。此為A/B各自的局部情境條件，與側欄條件取交集；改勾選同步Treemap分布、上方卡及下方情境表，Zone保留側欄全圖並突顯該手別×所選類別。首次比較深複製手別陣列，重設球員年度恢復不限；不改側欄投手手別、不重新請求API。來源檢查涵蓋LHP交集、空選0球、缺手別不補入L/R及A/B隔離，畫面仍待使用者。

## 33. 截至D4人工驗收完成與後續順序（2026-12-05）

使用者對上一答列出的截至D4未結項明確回報「全數通過」，要求說明E之後規劃。C3分布頁、D2 PNC先導、D3多球場及最新Overview／Zone／Discipline延伸均完成本次人工驗收；A1–D4共15個Slice done。第32節及更早的pending敘述保留為歷史，由本節覆蓋。D4技術完成及此次人工接受分開記錄，不新增裝置／瀏覽器量測數字。

已接受的資料限制持續有效：主場20個來源三錨點檢查通過、10個官方示意未精準校準，8個特殊／歷史場地ID仍generic；歷史年份未全面補跑、缺圖點／分類保留；沒有可靠逐球Timing或精確守備量測來源。驗收完成不等於取得原本沒有的來源，也不表示30場或每個歷史configuration精準認證。

後續仍依第5／9／10節既有順序，全部保持planned，本輪不開始E：

| 階段 | 工作與可交付成果 |
| --- | --- |
| E1 | 盤點投手現有35欄及可新增家族：結果／工作量、球威／位置／出手、被打AVG/OBP/SLG/OPS/wOBA、expected allowed、EV/LA/HH/Barrel、方向×型態、手別／球種split等。每欄確認來源、年份、粒度、分母、支持量、SP/RP與模型版本；只把相容者列可用，不承諾全部候選皆可算。 |
| E2 | 擴充原`/lab/pitcher-metrics`並接已完成的共用RegressionWorkbench與投手adapter，保留舊入口；搜尋／選軸、球員篩選、照片散點、回歸結果與來源／coverage一致。需適配的資料與UI，不另寫一份數學核心。 |
| F1 | 多元OLS：一個Y、多個X，係數／單位、adjusted R²、殘差與明訂區間，先限單季球員列；檢查缺值、共線性與代數重複，不把關聯係數當因果。 |
| F2 | Ridge優先、Elastic Net其次，處理多個相關特徵；區分同季描述與預測，預處理／調參只用development資料，保存可重現設定。 |
| F3 | 依實際target與分母逐項支援Binomial／計數GLM、Spline／GAM；逐球或重複觀測需先補粒度／群組／誤差契約，不能當一般獨立球員列。 |
| G1 | ML先定研究問題、目標、預測時點／未來窗、資料快照與時間切分／baseline，防止未來資料混入；不挪用其他研究封存年份。 |
| G2 | 受控背景job：提交／進度／取消、資源上限、seed／版本／artifact；有限比較線性baseline、RF、HGB，不在選軸或同步請求時訓練。 |
| G3 | 打者／投手Lab設獨立ML流程，與Regression共用欄位目錄與來源；顯示驗證誤差、適用時的校準與重要度，不自動替換正式Plus／排行。 |
| H1 | 整合各階段資料、API、型別、可重現結果、限制與人工驗收，完成交接。 |

當時下一項為E1；其後使用者另明確授權一次實作到G3，以下第34節是新授權，並非由本節的驗收自行推進。

## 34. E1–G3核心工具批次交付（2026-12-05）

使用者要求投手／打者持續完善、先實作到G3，並另規劃E3之後雕琢投手內容。本輪依研究展示／評估技能，共用資料／數學／圖表，保留先前已接受頁面；只改研究入口及必要接線。所有畫面及互動仍由使用者驗收。

### 34.1 E1–E2：投手資料與共用入口

`research_season_features.py`以各年本地regular-season逐球重建，明確限定game_date年度、去重game/PA/pitch、分開完整終結打席與追蹤BBE分母，缺欄／無量測保留null。被打結果是該投手實際面對事件，沒有平均對手的打者整季數字；方向沿既有官方逐球membership。expected local完整貢獻不足則null，IBB／犧牲觸擊按已知0分母處理，不能把未知有效打席補0。Bat speed新增的tracked mean明示不是官方competitive bat speed。

`pitcher_regression_service.py`保留原35欄、加入62項本地結果／樣本／紀律／品質／方向／追蹤欄、4個未准入候選，共101個目錄項目，包含樣本數及同概念不同來源版本，不等於101個獨立進階數據。每欄有公式／單位／來源／支持量／缺值原因；legacy與本地同概念使用不同來源key，不靜默改原Explorer數值。IP在新adapter改為outs/3；舊API保留。legacy按basic、外部dashboard、Plus、Stamina分來源，模型值不冒充官方測量；沒有認證原始樣本量的legacy值只標1份來源紀錄。全來源DB/WAL、方向／state、game lines、dashboard、Plus與Stamina summary/audit/meta及builder均參與版本失效。

E1六年盤點保存`data/research/research_workbench_eg_v1/pitcher_inventory_YEAR.json`，逐年868等球員實際coverage與所有raw columns分類；列物理欄不等於獨立進階軸。初版可用概念2021/22為67、2023/24/25為68、2026為95，其他保留未收／缺值原因，不能宣稱每人都有95項。未准入的EV50官方口徑、對手competitive bat speed、守備調整、逐球Pop Time等理由留目錄，更多raw候選留E3+審查。

新`GET /api/pitchers/lab/regression`輸出research_workbench_v1。`/lab/pitcher-metrics`保留URL，改用與打者同一RegressionWorkbench，支援年份／SP主導／RP主導／Mixed／隊伍／最低IP／搜尋、query還原、取消及晚到保護、來源目錄與兩軸數據表。轉隊整季合併，SP/RP依GS/G的50%門檻，Mixed指GS>0且GS<G子集，不另複製球員列。舊單變量照片散點／OLS工具沿用。

### 34.2 F1–F3：描述模型

共用Workbench中的「多元回歸與其他模型」提供單一Y、多X（最多8）、OLS HC3、Ridge、Elastic Net、固定四結點cubic spline+Ridge，以及有合法success/trials或count/exposure配對的Binomial／Poisson／固定alpha=1 Negative Binomial。Spline並非宣稱已實作完整GAM推論。首版單季player列、最多2000人，完整案例至少max(30,10×(p+1))；server依版本和ID重讀資料，不接受客戶端任意數值／公式／模型檔。

回應列候選／完整／排除數、rank／VIF／condition number、係數／原單位、HC3或GLM HC0條件區間、適用時adjusted R²、殘差與照片診斷圖；正則化／spline不捏造OLS p-value。已知OPS組成與K−BB代數重複拒絕；模型輸出與target lineage關聯另揭露。GLM僅准入登記計數配對，不把xwOBA當機率，列Pearson dispersion與offset。多次選軸不等於因果。來源／參數／樣本變更取消並清除晚到結果。

同季Ridge/Elastic Net為固定alpha描述，沒有用同季隨機CV聲稱未來預測；G2提供另一條凍結時間驗證的調參流程。只在真正整季server dataset上開新模型面板，Stuff／Timing條件adapter保留已接受工具，不錯送成無條件整季fit。

### 34.3 G1–G3：獨立ML流程

新增`/batters/lab/ml`與`/lab/pitcher-ml`，兩角色共用MLExperimentWorkbench，Lab及Regression均有按鈕入口。首個明確任務是以前一整季本地欄位預測次季local wOBA／allowed；12個past-only候選按歷史支持量開放，最多選8個，並非把所有官方summary當成當年可得特徵。目標／feature／出賽門檻及年份先固定：2021→2022 train、2022→2023 validation、2023→2024 exploratory test，2025/26不供此ML workflow。兩季各≥100PA，分開列低出賽、未回歸／不足次季、目標／前季目標及feature缺值，所有候選用共同完整案例。

協定`protocol.json`初版v1以平均值為baseline完成兩角色smoke；隨後方法覆核補前季本人wOBA persistence baseline，改版v2，原協定留`protocol_attempt0.json`、原job產物不刪。此變更在v1診斷曝光後發生，不聲稱2024是新盲測，也未因test名次重調目標／年度／超參數。v2先固定validation MAE選取紀錄並落盤，再看test；比較平均值、persistence、Ridge三alpha、Elastic Net三alpha、RF、HGB共10候選。標準化只fit train、HGB不做隨機early-stopping切分。列MAE/RMSE/R²、固定模型player-bootstrap差值、五次permutation importance（非因果或效果CI）；不自動換Plus、grade或榜單。

G2為登入者隔離的SQLite研究queue／受監督子程序，延用既有本地cache與原子寫檔方式，不另建每日排程。全域最多1 running＋2 queued、每人2 live、20筆可見歷史、全域200份保留目錄，55秒硬deadline（supervisor與worker雙層）、單執行緒與每split2000列。可提交／查進度／取消／匯出／移出清單；artifact跨使用者不可讀，移出清單仍保留來源證據。重啟後超過heartbeat時限標interrupted，不冒稱完成。每job存請求、協定、程式碼副本與hash、資料／runtime版本、split實際X/Y、development選取、逐列test預測、manifest；code在提交後變動就拒跑。Windows讀進度造成replace共享鎖的實際失敗保留，新增unique tmp與有界重試；非關鍵progress最終寫不入不使模型失敗，selection/result寫不入仍拒絕完成。

既有研究JSON是事後修訂快照，各年也已有網站描述曝光，沒有certified as-of vintages；同球員跨年度延續是任務設計，非新球員泛化。缺完整wOBA的球員會排除，結果只適用明示共同子群。不是針對未回歸球員或全聯盟的保證。

### 34.4 檢查與交接

本批最終來源證據總表：`data/sample/petehub_research_eg_core_v1.json`。36項精準pytest通過、兩角色各七種實際fit及兩個v2真實worker完成；Vue型別與兩組Node來源檢查通過。這些均不等於使用者畫面驗收。

精準pytest核對OLS已知係數、HC3、七種模型、count/exposure、缺值／rank／版本與身份、時間切分／train-only scaler／test更動不影響選取、owner隔離／限額／取消／重啟、Windows原子寫重試、來源年度篩選、IP outs/3、舊Explorer及共用schema。兩角色實際2026資料各跑七種F模型；兩角色真實獨立worker都完成v2研究並保存結果，失敗attempt保留。Node以記憶體執行Vue setup核對八欄上限、非法GLM配對、晚到結果、編輯不訓練、輪詢與卸載；既有Regression／頭像來源檢查保留，必要Vue型別檢查通過。沒有瀏覽器／登入fixture／新frontend server／視覺通過宣稱。

人工網址：投手`/lab/pitcher-metrics?year=2026`、打者`/batters/lab/regression?year=2026`、投手ML`/lab/pitcher-ml`、打者ML`/batters/lab/ml`。最多五項：①投手資料／角色／IP／來源目錄與照片；②兩角色多X模型／結果／換條件失效；③有合法分母的GLM及空樣本提示；④兩角色ML提交／進度／取消／紀錄／匯出；⑤比較表／排除／預測散點及窄版不越界。E2／F1–F3／G3留active待使用者；E1／G1／G2來源工作done。

參考官方API文件：[statsmodels GLM](https://www.statsmodels.org/stable/generated/statsmodels.genmod.generalized_linear_model.GLM.html)、[scikit-learn Pipeline](https://scikit-learn.org/stable/modules/generated/sklearn.pipeline.Pipeline)。實際runtime版本另存artifact，不因線上文件更新就宣稱已更新本地依賴。

## 35. E3–E6：投手內容深化保留區（planned）

依使用者想像打者一樣細雕投手區，新增以下規劃；本輪核心先交到G3，未替使用者決定投手版面細節或開始以下頁面重排。

| Slice | 後續內容 |
| --- | --- |
| E3 | 投手Personal Overview：年度Standard、核心結果／球質／預期表現的資訊配置、趨勢、原有逐年／球種內容與資料源對帳；先確認需保留及重排的現有內容。 |
| E4 | 被打擊品質與方向頁：allowed結果／expected／EV-LA-HH-Barrel／14分布、球種／左右打支持量、實際球場擊球圖與共用逐球資訊／影片；補來源後逐項准入。 |
| E5 | 投手Zone／Discipline深化：共用篩選器與身份契約、各自獨立條件、A/B、Treemap／情境數據、來源粒度與效能；保留Game/Personal共用消費者。 |
| E6 | 投手榜單與Lab／Personal一致性：共用密度／頭像／PR與中性欄位分類、公式與跨頁數字對帳、人工驗收及必要資料刷新整理。 |

E3–E6不改F/G既有編號；H1仍是後續整合交接。下一步先讓使用者驗收本次核心工具，再依其對投手內容的指示開始E3。

## 36. 相似度獨立搬遷規劃（2026-12-05）

使用者要求先規劃舊站球員相似度搬遷，新增獨立專案`player-similarity-migration`，主文件`docs/PLAYER_SIMILARITY_ROADMAP.md`，18個planned Slice A1–F3。該編號不取代本專案E3–E6／F／G／H；本輪不開始Similarity A1或Research E3。投手既有搜尋／球形配對／旋轉／手動輸入優先，再擴充打者與Personal／Comparison。未來網站內3D園區依使用者指示留目前規劃完成後另排，不動Ballpark場景／人物或引擎。

使用者先前「看起來沒啥問題」接受的是投手Regression球員跳轉修正；記錄該操作通過，不擴大成所有E2／F1–F3／G3或Ballpark已驗收。
