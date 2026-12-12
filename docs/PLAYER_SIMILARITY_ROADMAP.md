# Player Similarity Migration

更新日期：2026-12-06（Asia/Taipei）
專案 ID：`player-similarity-migration`
狀態：A1–B4及D1–D3共10/18完成，使用者2026-12-06明確接受B1–B4及修復後D3；C1–C3已實作、待明確本人驗收。C3模型換算因無准入產物保留不可用；Similarity E／F未開始。雷達圖僅盤點，見第11節。

## 1. 授權與範圍

使用者要求規劃舊站球員相似度功能搬遷與改善。獨立於Research Workbench A1–H1及Ballpark遊戲A–I編號；以下A1等均指本專案。既有Research E3–E6內容細修及未結驗收照原tracker，不自動完成、改號或代替執行。

未來網站內3D園區／球館與球員互動，依使用者指示留到目前規劃完成後另排；本專案不新增引擎、角色、場景、動畫或Ballpark互動。只保留能由一般網站或未來園區開啟的URL與API邊界。未實作的Similarity入口不預先對外宣稱可用。

## 2. 已查明的來源與缺口

舊站來源：`C:\Users\郭睿承\Desktop\實習個案\abs2025\claude\pages\27_pitcher_similarity.py`及其`pitch_movement_shared.py`、`pitch_shape_subtypes.py`、`pitch_movement_models.py`、`active_spin_model.py`、`interactive_pitch_picker`依賴。24雙投手比較、25期間比較為相關流程，不等於自動相似搜尋。

舊27包含：真實投手搜尋、手動球路／旋轉輸入、球形最佳一對一配對、旋轉與姿態特徵、球路子類型Explorer、位移／旋轉方向圖與差異表。固定2026、總球數120／單球種20為舊版門檻，須先凍結成舊基準，不能直接宣稱適合所有年份。舊loader在空快取時可能呼叫update；盤點不直接import執行整支Streamlit頁，避免下載／訓練／UI副作用。

搬遷前`frontend/pages/pitcher-similarity.vue`只有標題／FiltersPanel，GET search為空回應；B1–B4已接實際API／工作台。C1已接POST `/api/similarity/manual-shape`及比較明細。A1保留的空殼盤點與當時設計契約屬歷史，不能覆蓋第8／9節。

## 3. 整合原則

- 保留`/pitcher-similarity`舊入口；Pitcher Lab連到同一頁。打者候選入口`/batters/lab/similarity`，於A1凍結，不先增設重複頁。
- 共用資料目錄、來源型別、頭像、DataTable、MovementChart、Comparison元件、逐球影片及身份契約；新Similarity工作台依需要共用控制與結果區，不強塞進Regression或另算一套既有棒球公式。
- FastAPI/Python擁有摘要、標準化、距離與配對；Nuxt/Vue/TypeScript擁有條件、圖表、選取與URL。既有ResearchDataset僅重用語意相容部分；投手×球種粒度不得冒充整季球員一列。
- 先單季同年搜尋；2021–2026按來源逐年准入，缺年代／欄位顯示原因。跨年搜尋、任意日期／Count／左右手split只在逐球資料與母體可重建後另列擴充，不以整季summary套假split。
- 球形、配球組合、被打表現與打者各輪廓分模式；不同問題不混成預設總分。相似度是中性距離，不套能力PR或好壞紅藍熱圖。
- 同候選榜使用固定特徵集合與權重。不能對缺旋轉／姿態的個別候選悄悄少算項目；採固定核心或獨立完整特徵模式，資格／fallback須明示。
- 同球員排除以MLBAM ID；轉隊聚合、隊伍顯示、年份與SP/RP語意明訂。展示搜尋／隊伍不得靜默重算參考尺度；母體變更要明示。
- 保留舊算法v1基準與修正版v2；保存來源／摘要／特徵／尺度／權重／配對／程式版本。分數不是機率；不新增未驗證能力Plus。
- 無瀏覽器、截圖、新UI server或登入fixture。來源檢查及使用者畫面驗收分開；實作批次人工清單最多五項。

## 4. Slice清單

| Slice | 交付內容 | 依賴與驗收條件 |
| --- | --- | --- |
| A1 舊功能凍結與搬遷對照 | 凍結舊程式／依賴hash、模式與現站入口對照，選代表性左右投／混合角色／缺資料／轉隊／不同球種數的基準案例，定API與URL ownership。 | 不改舊站；不執行含副作用的頁面。記錄舊分數／排序語意及已知缺陷，區分相同模式parity與刻意修正；新端點先設計不冒充已發布。 |
| A2 六年資料與特徵契約 | 2021–2026投手×球種摘要與候選欄位盤點，定義逐球去重／賽事範圍、分母、usage、HB/IVB單位／視角、投手手別、arm angle／extension、旋轉及模型來源。 | A1。逐年欄位與實際樣本支持量、缺值原因；同年轉隊不拆成不同人。已測量與估計／模型版本分開，缺檔不自動下載。 |
| A3 共用相似度核心與缺值規則 | 版本化距離／特徵家族權重、固定參考尺度、固定特徵資格、樣本門檻、手別標準化、角度環形差、解釋欄與分數語意。 | A2。真0與缺值分開、零變異拒用、角度跨0正確、顯示篩選不變尺度、資料少不因跳項占便宜；家族避免大量相關欄重複加權。明訂query-directed與對稱距離用途。 |
| B1 真實投手基礎搜尋 | 保留GET搜尋邊界，接本地預建摘要，按HB／IVB／球速等已准入核心搜尋，列前N名及球數／覆蓋率，排除本人。 | A3。明確year／mode／hands／候選資格；同條件可重現，沒有完整樣本時回不可用，不從空殼回應推斷有結果。每一筆保留原ID。 |
| B2 球種組合與最佳球形配對 | 明確分開「同球種匹配」與「純球形配對」，處理不同球種數、未配對球路、usage權重與組合差異，提供逐對解釋。 | B1。保留舊named/manual／少於4與至少4球種基準對照，v2不暗中以exact arsenal插隊；dummy／未配對成本及雙側coverage先凍結再比，防止少一種球路假接近。 |
| B3 姿態、旋轉與子類型 | 加入完整來源支持的arm angle／extension、RPM、方向、ML Active Spin／deviation模式；恢復子類型Explorer與方向圖。 | A2、B2。缺特徵模式明示；跨手比較與視覺／距離一致。Active Spin標示估計及既有模型版本，GET不訓練；子類型是描述，不悄悄加進距離。 |
| B4 投手Similarity工作台 | 搜尋／模式／條件、共用排行頭像、選定對象、位移對照、分數拆解／支持量／差異表、loading／empty／error與結果匯出。 | B1–B3。網址可還原、跨球員／年度晚到保護；選中姓名／照片／目的ID一致；表格寬度、鍵盤與窄版交使用者。分析偏好不成第二份全域選人state。 |
| C1 手動球路與姿態輸入 | HB、IVB、球速、旋轉軸／RPM及可用姿態輸入，保留in／cm、mph／kmh，標記synthetic query，重用同一搜尋核心。 | A3、B2。單位來回、手別／負值／角度／邊界驗證，不製造真實球員ID或測量值；未提供usage採明示等權，不自動猜配球比例。 |
| C2 手動互動圖與即時查詢 | 圖上調整球形、表格與輸入雙向同步、重設與分享設定；沿用可解釋的一對一配對結果。 | C1、B4。快速操作合併／取消請求，舊結果不覆蓋新設定；不每次掃整季或預載影片。拖曳精度／鍵盤與手感由使用者驗收。 |
| C3 旋轉與位移估計工具 | 盤點舊movement↔spin模型、來源及訓練適用範圍，再恢復有證據的估計方向；與直接輸入分開。 | B3、C1。反推非唯一解、區間與域外提示、measured/estimated分明；需重訓時另凍結development／共同比較案例／允許年份／seed，不動Decision封存或正式Plus。來源不足保留不可用，手動搜尋不被阻塞。 |
| D1 打者輪廓與資料准入 | 定義擊球品質、紀律、揮棒、方向型態等分組；表現型可另選，先整季同年，盤點逐年支持量。 | A2、A3。大量相關比率／同分母不重複放大權重；2021–22棒速與Timing等來源限制保留。summary不能被當逐球／左右投split，無可靠欄位不硬補。 |
| D2 打者相似搜尋API | 以已准入輪廓共用距離／coverage規則，提供模式、候選、差異與排除原因，分開各問題的榜單。 | D1、B1。自我排除、轉隊合併、null／0、固定尺度及模式版本可重現；不能只換role就套投手球形配對或姿態公式。 |
| D3 打者共用工作台 | Batter Lab入口、球員搜尋與相似排名、輪廓／差異對照；沿用投手共用控制／來源／表格，角色專用圖分adapter。 | D2、B4。可還原條件、照片／ID／年度正確、過期回應保護及人工視覺驗收；不複製整個投手頁。 |
| E1 個人頁相似球員摘要 | 投手／打者Personal顯示前幾名與主要相似原因，一鍵帶原球員／年份／模式進完整頁。 | B4；打者部分需D3。重用相同摘要／分數，不在每張Personal額外跑全季聚合；新區塊局部懶載入，不拖慢Overview。現有選人與使用者已接受配置保留。 |
| E2 Comparison雙人接線 | 選相似對象後帶兩個ID／年度／角色／模式至現有對照；重用位移、數據、影片與回程條件，粒度不相容則明示。 | E1、D3。Comparison可直接開啟、返回還原來源條件；結果／年份／手別對齊，不混用另一球員的資料。未提供逐球來源不出假影片或日期split。 |
| F1 算法與穩定性覆核 | 完成舊新基準差異帳、極端／缺值／未配對案例、依場次重抽樣檢查排名穩定性，記錄有效樣本與可用域。 | A–D；各Slice自身檢查先做，此項為整體覆核。新權重以事先聲明目的／可用資料評估，不用漂亮名單倒調；分數不解讀為因果或未來成績保證。 |
| F2 快取、刷新與效能 | 年度摘要／來源與模型hash失效、按年度可恢復建置、選定條件cache、失敗保留舊有效產物、前端切換與卸載檢查。 | B4、D3、E1–E2。GET不回填／訓練、不逐人重掃母表；冷暖計算／payload記錄真值，使用者操作量測另記。超過10分鐘的建置先拆小批告知，不承諾未測秒數。 |
| F3 人工驗收與交接 | 同步API／來源／算法／限制、舊入口、Lab／Personal／Comparison與可重現匯出，交付人工清單。 | F1–F2。投手真實搜尋、球形／旋轉、手動輸入、打者、跨頁／效能五組分批驗收；使用者明示通過才結案，未支援來源保留原因。 |

## 5. 首批與後續執行順序

1. 首批A1–A3：先交舊新對照、來源coverage及核心契約，避免同時改介面和算法而無法定位差異。
2. B1–B4：先讓真實投手相似搜尋完整可用，再進手動工具。B4是第一個主要畫面驗收點。
3. C1–C3：恢復手動球路、互動調整及有來源支持的模型估計；C3若缺證據可以保留不可用，不拖垮核心。
4. D1–D3：擴充打者，重用基礎但另定棒球語意；D3是另一主要畫面驗收點。
5. E1–E2：整合Personal／Comparison；不把尚未完成的Similarity掛進Ballpark互動工程。
6. F1–F3：整體算法／效能／人工驗收與交接。來源／合約測試隨各Slice實作，不留到最後才開始。

上段為最初規劃順序；其後A1–B4完成，使用者授權C1–C3，實際交付見第7–9節。不自動推進Similarity D、既有Research E3或Ballpark後續。

## 6. 首版以外

跨年相似、任意條件split、全逐球分布距離、學習式embedding／權重、相似度預測成績／選秀用途與3D NPC入口均留後續獨立評估。先保留資料粒度與版本擴充點，不將它們混進18個Slice的完成宣稱。

## 7. A1–A3實際交付（2026-12-05）

### 7.1 執行前檢查點

依使用者順序，先將既有網站／研究／文件更新提交為`cfff505`，成功push到`origin/main`（`chillpeter1010/petestation`），才開始本批。沿既有ignore排除母資料／本地帳號與快取，另將兩份小型Research ML協定納入該提交。該檢查點不包含後續A1–A3新程式；本批新檔與文件留工作樹，未自動再push。

### 7.2 A1：舊版凍結與契約

`freeze_similarity_legacy.py`只解析／複製來源，不import舊Streamlit頁。保存15份舊頁／本地依賴／互動元件來源與SHA256，從原碼精確抽出11個純數值函式至`similarity_legacy_v1.py`；AST逐函式相同。保留named/manual、少球種exact-arsenal優先、至少4球種最佳配對、缺旋轉少算項與未配對形狀無成本等舊語意，不拿此凍結模組當v2產品排行。

建立8組基準：左右投、至多3／至少4球種、轉隊、混合出賽、低出手角度、合成manual。候選採64個ID間隔抽樣加代表球員，共68人；參考尺度來自完整A2可用資料。另以合成case明確重現缺RPM距離折扣。這是「凍結舊數值函式＋新共用A2輸入」基準，不是原舊loader完整全聯盟畫面排名parity；舊loader的全季範圍、轉隊分組與模型訓練未重跑，缺ML Active Spin維持缺值。

`data/sample/petehub_similarity_contract_v2.json`凍結ownership及設計：保留投手`/pitcher-similarity`、打者預留`/batters/lab/similarity`；GET搜尋仍空殼，B1才接；POST manual-shape目前沒有handler，C1才實作。未將設計文件當成可呼叫的新API。

來源包／完整基準在`data/research/player_similarity_v1/legacy_v1/`，精簡證據為`data/sample/petehub_similarity_a1_v1.json`。舊站未修改，無下載或模型訓練。

### 7.3 A2：六年本地盤點

`similarity_data.py`以read-only DuckDB讀各年本機母表，只取同年度regular season。正整數game／PA／pitch身份必須完整；分析欄完全相同的重複去除，衝突身份整組隔離，不任選一筆。以pitcher×pitch_type聚合整季，轉隊合併，latest known team僅為展示；Personal角色沿GS/G>0.3定義，不借用Regression的50%研究分組。未知／衝突手別不補成R/L。

HB=`-12*pfx_x`、IVB=`12*pfx_z`，單位in；臂側標準化只翻L的HB。spin-based方向由`spin_axis-180`環形聚合，觀察方向由HB／IVB計算，零向量或無唯一方向保留缺值。源數值Arm Angle及其負值保留，不重建人體。HB／IVB／正球速／已知手別同時存在才計core；其他特徵各列支持量，旋轉／姿態另列共同追蹤量。

暫定描述性門檻：球員120 core球、單球種20 core球、core追蹤率至少80%。120／20沿舊尺度起步，80%是本批先宣告的支持量限制，均不是已實證校準的可靠性門檻。usage分母是所有去重regular球，不能直接把稀少球種刪除後當100%；B2再定義完整query mass與缺球路成本。

| 年份 | 去重regular球 | 投手 | 達球員core門檻 | 可用投手×球種 |
| --- | ---: | ---: | ---: | ---: |
| 2021 | 712,320 | 909 | 719 | 2,639 |
| 2022 | 710,210 | 871 | 693 | 2,593 |
| 2023 | 720,684 | 863 | 698 | 2,734 |
| 2024 | 711,899 | 855 | 693 | 2,782 |
| 2025 | 712,528 | 873 | 706 | 2,901 |
| 2026 | 716,792 | 868 | 706 | 3,033 |

各年RPM、spin axis、Arm Angle、Extension均有實際非空來源，惟需逐球種檢查追蹤支持，不能說每人每項都有。官方active-spin CSV只盤點本機存在／欄位／列數／hash，未加入距離；它不等於舊Extra Trees估計的ML Active Spin，後者留B3來源／版本准入。

原始schema、數值／支持量、缺值／未准入來源、身份稽核與版本見`inventory/YEAR.json`及`coverage/YEAR.json`。DB/WAL的size+mtime是變更指紋，不冒稱完整原始檔不可變hash；聚合產物另有內容SHA256，讀取前後指紋變動即不覆寫舊產物。所有年份是事後修訂快照，不宣稱當年即時可得。

### 7.4 A3：固定特徵距離核心

`similarity_core.py`提供固定特徵參考尺度、單位轉換、環形角度、同手／臂側標準化、支持量驗證與逐項解釋。預設HB／IVB／velocity；12個已准入向量欄位以shape／velocity／spin／pose家族分組。ML Active Spin未註冊，不能用任意非空數字假裝來源已准入。

參考尺度在展示篩選前，以同年／指定手別範圍的完整合格投手×球種等權計算，因此多球種球員在尺度母體中有多列，並非球員等權。一般欄取sample std，角度取circular std，再套已宣告的原單位floor；無變異／無唯一環形中心拒絕使用。參考列排序固定、保存輸入pool／dataset／程式hash，篩選或排序畫面不改尺度，版本不符拒算。

距離為各家族內標準化平方差平均、再以家族權重加權平均後開根號。初版family權重shape=1、velocity=.15、spin=.35、pose=.35；是描述性設計，未用漂亮排名調參。`100*exp(-.6*d)`僅為未校準距離轉換，不是概率、能力PR或未來成績。向量層在同一reference下對稱；usage加權的整套球路搜尋屬B2另定的query-directed問題。

同模式固定特徵必須完整，不能對個別候選跳過缺項；20筆／80%支持及旋轉／姿態共同追蹤不足即拒絕。真0位移／角度保留，非正球速及負RPM／extension不准入。完整query權重必須合計1；缺配對不能丟掉後重正規化，需B2提供明示成本。最佳配對的產品算法未在本批實作。

六年各建立右投核心、左投核心、臂側核心、觀察旋轉、右投姿態五個reference，共30組；每組用三個實際合格profile檢查數值與分解。這不是球員榜單／穩定度／瀏覽器效能驗證；單季轉換尺度不涉及ML或Decision封存訓練。manual合成輸入的獨立驗證留C1，不假造觀測支持量。

### 7.5 驗證與下一步

21項精準pytest通過：單位往返、左右手／角度跨0、固定尺度對稱性與排序重現、缺值／支持量／共同量測、零變異／重複身份／版本、舊缺旋轉與未配對缺陷、原始year/game_type／去重／衝突隔離／轉隊／缺欄／read-only及快取失敗保留。15份原來源hash、11函式AST及六年30組實際reference均有證據。

總表`data/sample/petehub_similarity_a1_a3_v1.json`，契約`petehub_similarity_contract_v2.json`，可重跑scripts：`freeze_similarity_legacy.py`、`audit_similarity_inventory.py --year YEAR`、`check_similarity_references.py --year YEAR`、`export_similarity_foundation.py`。完整本地摘要保留於data/research，Git僅納入來源程式／契約與精簡證據。

A1–A3來源／核心done；當批沒有新介面。後續使用者授權B1–B4，已交付下節；不啟動Research E3、Ballpark或任何其他Slice。

## 8. B1–B4：真實投手搜尋與工作台（2026-12-05）

本批限Player Similarity B1–B4。B1／B2來源與數值檢查完成；B3／B4程式接線完成、人工驗收pending。保留`/pitcher-similarity`，從Pitcher Lab按鈕進入。沒有開始手動C、打者D或Personal摘要E，沒有Git commit／push、資料下載或模型訓練。

### B1：本地資料搜尋

`similarity_service.py`只讀A2年度JSON，核對資料內容hash與母資料DB／WAL／來源程式指紋；過期／未建摘要回409，不在GET掃母表或偷偷建立。reference、pool及排名LRU以來源指紋與模式做key。options含投手ID／隊伍／角色／手別及每種特徵可用性；search排除本人，固定原rank，再套展示條件。角色沿Personal的GS/G>0.3，Mixed是曾先發也後援的重疊子集。

### B2：雙側使用比例與未配對成本

`similarity_matching.py`的`similarity_arsenal_v2b`先凍結GAP=2.75、保留球路原始mass至少80%。同球種named僅允許相同pitch_type；最佳shape不限制名稱。兩者以Hungarian做一對一最小成本，允許任一球路不配對；無少球種exact-arsenal插隊，也不硬湊高距離配對。

每對成本=`min(q,c)*d + 0.5*abs(q-c)*2.75`；每側未配對mass成本=`0.5*mass*2.75`。不達球種門檻／未追蹤的剩餘mass同樣計入。配對coverage為每側有配對的完整原始usage，另報共同mass=`sum(min(q,c))`，不混用。總距離拆成shape／usage／unmatched，分數=`100*exp(-.6*distance)`未校準；相同全支持向量可100，含未知剩餘mass時不假裝完美。固定reference下整套匹配對稱；此規則取代A3階段尚未定義的query-directed整套用途。

### B3：觀察特徵與規則細分類

四模式：core HB／IVB／velocity；spin再加RPM／spin direction／direction deviation；pose再加arm angle／extension；spin_pose合併。任何保留球路缺同模式特徵或joint支持不足，整位候選排除，不丟掉缺項球路減少距離。source資料的RPM／方向不是ML Active Spin。ML模式因缺可重現既有模型產物停用，不下載／訓練或代入官方Active Spin摘要。

`similarity_subtypes.py`獨立版本`shape_subtypes_v2b`提供來源Sweeper、Sweeper-like／Hard／Depth Slider及12–6／Short／Arm-Side／Slurve-like／Glove-Side Curve；定義／優先順序在程式及API。這是有明示閾值的物理規則描述，不是舊完整模型分類parity，亦不加入距離。未准入ML時不判Gyro／Traditional；Hard／Depth不排除可能與Gyro重疊。Explorer提供手別／隊伍／搜尋／細分類／每頁100列、頭像與Personal連結。

### B4：共用與獨立責任

`SimilarityWorkbench`／`useSimilarityWorkspace`負責獨立查詢條件、排名與細分類頁；DataTable與MlbPlayerHeadshot沿現站共用，Personal ID／年度連結沿既有路由。候選展示篩選與Top N純前端，不重新請求。scope、detail、Explorer各有abort與generation，選人／切年／離頁舊回應不能覆蓋新結果，URL保存原ID，不繼承全域team／role偷偷換人。可匯出當前query／排名／比較明細JSON。

`SimilarityPairPlot`是可重用的雙套球路平均圖，因既有MovementChart含其他互動與hard domain，未強改既有圖；共用pitchColors，雙側合併domain、配對線、鍵盤選線、球種平均tooltip、可切spin／observed direction方向圖。標明平均而非逐球軌跡；arm_side下圖與距離同樣鏡射L的HB／環形方向。配對差異表保留原單位、支持量與尺度。沒有把平均球路冒充逐球或添加假影片。

### 來源檢查與人工交接

32項pytest通過（含原A1–A3的21項），涵蓋獨立枚舉最佳部分配對、固定reference下對稱／順序不變、完整mass、dummy／缺值、跨0角度、跨手、NumPy與核心逐項結果一致、scope／版本／身份、來源過期拒讀及分類邊界。`check_similarity_search.py`完成六年×兩手查詢×四模式×兩配對×兩手別處理=192組實際搜尋；2021代表投手pose支持不足明確unavailable，其餘案例available，不改門檻造值。`check-similarity.mjs`驗URL／本機展示篩選不請求／query及candidate晚到／離頁身份／匯出及SFC編譯；vue-tsc通過。證據`data/sample/petehub_similarity_b1_b4_v1.json`。

實際direct-service計時1.67–437.32ms、同條件warm 0.77–9.45ms；非HTTP或畫面效能承諾。全候選JSON約1.5–446.5KB（含unavailable），不載影片。所有數據均為本機事後快照；score、支持量門檻、子類型未認證預測／因果或生理機制。

人工網址：`http://127.0.0.1:3000/pitcher-similarity?year=2026&pitcher_id=694973`。最多五組：選投手／切年及Personal姓名照片ID；named與shape配對及未配對／coverage；spin／pose與跨手方向／缺值提示；Explorer分類與分頁；候選本地展示篩選／網址還原／JSON／排版與鍵盤。只有使用者回報後才記B3／B4人工通過，不自行開始下一Slice。

執行環境：既有8000後端沒有autoreload，本批受控重啟被自動核准檢查拒絕（`blocked by policy`），指令未執行；原launcher35556／worker48844與前端3000 PID45340仍在。新Python API需要使用者重啟原後端終端才生效：於backend目錄執行`.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`。未宣稱runtime／HTTP新功能已驗證；沒有另開server或登入fixture。

2026-12-06 runtime更新：使用者明確授權自行重啟後，已核對並停止上述原8000程序，重啟同一環境為launcher15136／worker36788。startup完成，8000與3000代理health均200；未登入Similarity options回401，未繞過驗證。上段重啟待辦已完成，UI仍待本人驗收。前端45340未重啟，沒有開始新Slice。

## 9. C1–C3：手動假想球路與有來源的換算邊界（2026-12-06）

使用者明確表示「B1-B4感覺還行 通過 開始C1-3」，B3／B4記人工done。以下限Similarity C1–C3；D及其他專案未開始，沒有本批commit／push。

### C1：合成查詢與共用數值核心

新增`similarity_manual.py` schema／service與`/pitcher-similarity-manual`。從已接受的真實投手工作台按「手動假想球路」進入。1–8種不重複球種；HB／IVB、速度、RPM、Savant旋轉方向或原始Statcast spin_axis、方向差、arm angle及extension輸入。支援in／cm、mph／kmh、ft／cm往返，旋轉格式切換保留同一物理方向。API以in／mph／ft及Savant方向canonical化；原始spin_axis先減180再模360。

輸入邊界：HB／IVB ±60in、velocity20–120mph、RPM0–6000、arm angle−90至180°、extension0–12ft、輸入旋轉方向−720至720°再正規化、方向差0–180°；是操作限制，並非驗證過的模型適用域。拒絕bool／NaN／Inf／未知球種／重複球種／多餘欄位／空或超過8種球路。進階模式缺任何必要特徵即拒絕，不少算項目。

等權模式明示1/N且不得夾帶個別usage；explicit模式每項>0且合計100%（容許浮點誤差1e−6），不偷偷重正規化。沒有提供假MLBAM ID、pitch count、core count或tracking支持；`query_identity.kind=synthetic`／content hash，profiles支持量為null及空supports。假想查詢不加入reference、無「本人」要排除。

沿B1的同年固定reference／候選資格與B2的`pair_distances`／`match_arsenals`，不重寫另一套球形排名。單位化後的完整向量套相同環形／臂側變換，配對差異A支持量null、B保留實測支持量。GET不掃母資料；POST也只讀預建摘要與LRU，不下載、訓練或回填。

### C2：雙向編輯、節流與還原

`SimilarityManualEditor`的圖／數字雙向同步。原始捕手視角HB／IVB圖支援選球種、拖曳、方向鍵0.25in／Shift方向鍵1in；比較圖才按hand_mode做臂側鏡射。共用既有pitchColors、DataTable、MlbPlayerHeadshot與`SimilarityPairPlot`，A沒有頭像或球員頁連結，真實B保持Personal ID／年度連結。

自動模式等停止輸入350ms；拖曳期間只改本機，既不送搜尋API也不逐frame改URL，放開後合併一次；可關閉自動並按立即比對。每次草稿修改即invalidate、abort與generation失效，連350ms等待中的舊回應也不能寫入。候選、幾何與目錄各自控制；換選定球種會清除舊幾何結果，防止套到另一球路。離頁不改寫目的URL。

獨立URL保存manual JSON、year、candidate_id、pitch、展示team／role／search／top_n；最多12000字元／8種，未知欄或不完整設定明示錯誤、不偷偷改成另一組有效條件。分享按鈕複製URL，JSON匯出包含原單位request、canonical結果、配對與換算狀態。展示篩選用已載入候選，不重請求／改尺度。

### C3：舊模型盤點與可用幾何工具

`audit_similarity_conversion.py`只AST解析凍結來源、列出artifact，不import舊Streamlit、deserialize pickle或跑fit。舊`pitch_movement_models.py`於`cache_resource`操作時用2021–2025訓練4個ExtraTrees：forward依RPM／physics-active-spin proxy／出手特徵與旋轉sin/cos，inverse另依HB／IVB估sin/cos，再靠參考方向選軸。舊專案0份保存的模型檔；本專案870份可辨模型產物中，無movement／active-spin／conversion對應產物。未將官方Active Spin CSV、Stuff／Location／Pitching模型當替代。

因此spin→movement／movement→spin／ML Active Spin未准入，介面禁用並列缺口；不自動重訓，也不宣稱舊反推唯一或有已驗證區間。未來需另凍結前處理／模型hash、開發與驗證時段／診斷暴露、球種／手別／單位／域外與不確定性。此項依原C3「來源不足保留不可用」完成盤點與邊界交付，模型本身沒有恢復為可用。

可用工具為假想單球幾何：`atan2(HB,IVB)`、raw axis→Savant方向與最短環形差；零位移向量方向／差為null。可明確點「套用此假想單球差」寫入該球路，沒有默認幫使用者補方向差。這不是物理旋轉反推，也不等於真實整季逐球方向差平均。

### 來源檢查、執行環境與人工交接

57項pytest通過（原32＋新25案例）；確認單位／環形／零值、輸入邊界、缺欄、完整mass、synthetic無假ID／支持、與既有觀測搜尋距離一致、同reference不受假想值污染、版本拒絕。`check_similarity_manual.py`完成六年×四特徵共24組實際資料比對、明細與來源檔不變；direct-service約99.34–553.05ms，排名payload約412–436KB，不是HTTP／UI效能承諾。`check-similarity-manual.mjs`通過單位反覆往返、pointer純數值座標、拖曳不請求／不改路由、debounce等待期／candidate／geometry晚到、分享／匯出／展示篩選／離頁及SFC來源編譯；原B檢查亦通過，vue-tsc通過。證據`petehub_similarity_c1_c3_v1.json`與`petehub_similarity_conversion_audit_v1.json`。

已重啟原8000環境載入新API，launcher37156／worker27224，logs `backend/uvicorn-similarity-c1-c3-final-20261206.stdout.log`／`.stderr.log`。8000與3000代理health200、未登入conversion-options401；未繞過驗證／建登入fixture。前端45340未重啟。沒有瀏覽器／DOM／截圖或人工通過宣稱。

人工網址：`http://127.0.0.1:3000/pitcher-similarity-manual?year=2026`。最多五組：輸入／單位與錯誤提示；圖拖曳／鍵盤與自動／手動比對；named／shape及完整比例／未配對明細；分享網址／JSON／候選與Personal身份；幾何零向量／方向格式／明確套用與模型禁用說明。C1–C3維持active待本人。後續使用者另授權D1–D3，見下節。

## 10. D1–D3：打者整季輪廓相似度（2026-12-06）

使用者授權「那開始繼續D1-3」。D1來源與D2數值/API完成；D3接線完成、人工待本人。C1–C3尚無明確通過回報，保持active；未開始Similarity E/F、Research E或Ballpark，沒有下載／模型訓練或Git push。

### D1：來源與七種分開的輪廓

`batter_similarity_data.py`離線讀既有同年度regular season研究特徵，轉隊合併為一位打者一列。六年逐球身份檢查均0無效／0衝突／0重複。年度Standard CSV僅補姓名，不將其數值混入本地公式；2021–2023仍有41／44／29個低資訊身份無姓名，保留ID及缺名提示，2024–2026無缺名。官方Timing取既有2023–2026彙總快取；官方Direction及Bat Tracking只有2026已准入摘要。沒有把摘要當逐球、左右投或球種split。官方截止未提供時為null，擷取時間另列；本地日期不冒充官方資料時間。

`batter_similarity_contract.py`版本`batter_similarity_v1`；既有117項目錄中，本批距離使用33個唯一欄位（含未知bucket及模式重用，非33個獨立能力指標）：

| 模式 | 固定比較內容 |
| --- | --- |
| Discipline | Swing%、Chase%、Whiff%、BB%；分決策／執行／PA結果家族 |
| Contact | 非觸擊平均EV、Barrel%、平均LA；傷害與角度家族 |
| Trajectory | GB／FB／LD／PU／未知，占全部BBE |
| Direction | Pull／Straight／Oppo／未知，占來源全部BBE |
| Bat Tracking | 官方競爭揮棒Bat Speed、Swing Length |
| Timing | 水平／時間／垂直三組，各三分類＋未知；三組等權 |
| Performance | AVG、ISO、K%、BB%；產出與PA結果家族 |

沒有把Contact與Whiff、AIR與FB/LD/PU、OPS與其組成重複加權。完整wOBA權重貢獻在本地並非人人都有，Performance採有完整支持的AVG/ISO，不補造wOBA。門檻預設100PA、可調50–700，另有固定分母支持及80%覆蓋；均為描述性初版設計，非可靠性認證。真0保留，任何固定特徵缺失／支持不足即排除整個候選，不個別少算維度。

| 年份 | 紀律 | 品質 | 型態 | 方向 | 揮棒 | Timing | 表現 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 463 | 462 | 462 | 0 | 0 | 0 | 450 |
| 2022 | 469 | 469 | 469 | 0 | 0 | 0 | 457 |
| 2023 | 461 | 461 | 461 | 0 | 0 | 399 | 449 |
| 2024 | 455 | 455 | 455 | 0 | 0 | 455 | 439 |
| 2025 | 461 | 460 | 460 | 0 | 0 | 461 | 443 |
| 2026 | 465 | 465 | 465 | 465 | 465 | 465 | 455 |

上表是最低100PA下的實際合格人數。0表示本地沒有准入來源，不表示該年度在全世界不存在資料。可恢復建置命令`backend/.venv/Scripts/python.exe backend/scripts/build_batter_similarity.py --year YEAR`，產物`data/research/player_similarity_v1/batters/YEAR.json`；來源／程式指紋變更失效，原子寫入保留舊有效產物。

### D2：固定參考尺度與解釋

`batter_similarity_service.py`只讀預建摘要，GET不掃母表／下載／建置。scalar模式沿共用`similarity_profile_math.standardized_distance`，先算家族內標準化平方差平均，再家族等權平均開根號。尺度為同年、同模式、達Minimum PA的完整球員等權sample SD加固定原單位floor；至少3人，無變異拒算。投手B2僅抽取相同純數值運算，保留原環形／權重／配對契約。

分布模式用含未知mass的Hellinger距離；Timing三組等權。不刪未知再重縮成100%，不將官方比例重建為逐球。分數`100*exp(-.6*d)`未校準，不是機率、PR、預測或跨模式可比的尺度。排除本人，距離／ID穩定排序；逐項差值、原值、支持／覆蓋／來源／分母及平方距離貢獻可解釋。版本不符409、未知當年ID404、不合格明確unavailable，不偷偷換球員。

### D3：共用表格，獨立工作台狀態

新增`/batters/lab/similarity`及Batter Lab／全域Lab入口。`SimilarityResultTable`與投手共用DataTable／頭像／Personal連結／選取；打者另有`useBatterSimilarity`與`SimilarityMetricComparison`，沒有複製投手球種配對語意或繼承全域篩選。成對圖用A橘／B藍表示身份，scalar為參考尺度z位置，分布為0–100原比例，沒有能力好壞熱色。

Minimum PA改變母體並重查；隊伍／當季觀測打擊側／姓名／Top N只篩已載候選，不重請求或改原排名。S只代表當季觀測兩側，非生涯登錄Bats。年度切換保留指定ID、不誤換人；查詢與候選各有abort/generation、離頁URL guard。可還原URL、匯出當前query／ranking／comparison JSON。未做E1 Personal嵌入摘要或E2 Comparison整合。

### 來源檢查與人工交接

67項pytest通過（原57＋打者10）；獨立scalar／Hellinger公式、未知mass、支持／NaN／缺維度、對稱、分解、固定母體、hash／重複ID／stale拒讀均有測試。六年72組實際案例含60組可用、12組來源不足；source-only direct-service搜尋8.41–56.13ms、payload112714–133890 bytes，非HTTP或操作效能承諾。證據`data/sample/petehub_batter_similarity_d1_d3_v1.json`，可重跑`check_batter_similarity.py`。前端`check-batter-similarity.mjs`通過URL／身份、query／candidate／minPA晚到保護、本機展示不請求、匯出／離頁、共用排行及SFC編譯；vue-tsc通過。沒有瀏覽器、截圖、DOM或人工通過宣稱。

人工網址：`http://127.0.0.1:3000/batters/lab/similarity?year=2026&batter_id=680779`。五組：球員／年度／照片及Personal身份；七模式與舊年度不可用原因；Minimum PA與本地展示條件；A/B圖與逐項數值／支持量；URL還原／JSON匯出／鍵盤與排版。D3待本人回報，不自行續E。

### D3快取修復（2026-12-06，本人回報失敗後）

根因不是全站快取損毀：2026 direction/events.csv.gz在摘要建置後重新發布，而每日管線漏了Similarity的下游重建，source guard因此回409；同次球場及兩個打者補充來源因DNS解析失敗保留舊快照。已透過既有daily CLI只重試`ballpark_sources`／`batter_supplement_sources`，均completed，未掃全站或重新收集全部球員。球場與Henry Davis圖點source_state均available；184/198顆有相符官方英尺點，缺座標不是本次cache故障。

新增離線`batter_similarity_artifacts`每日stage，排在來源之後、僅依賴pitch_data成功，避免optional下載失敗阻止必要重建。指定來源stage及retry-failed也會追加Similarity刷新；僅刷新已發布年份、不偷偷新增歷史年度，來源未變重用。GET仍不建置、不放寬source/hash檢查。下載失敗時，可使用current pointer指向的最後成功摘要，但必須核對kind/year/regular/grain/scope、raw SHA256及CSV重新解析結果與JSON一致；維持stale標記與擷取時間提示，不冒充最新資料。

六年摘要已重建；23項針對Similarity／pipeline／supplement測試及72組實際資料案例、前端來源檢查通過。新測試重現optional DNS失敗後仍執行下游、改來源只重建一次、未發布年度不建立、last-good可用而竄改raw／JSON拒絕。2026七模式合格人數不變，Henry Davis available。D3仍待本人重新整理驗收，未開始E。

使用者其後明確回報「驗收通過」，修復後D3記done；這不代替C1–C3工具的另行驗收。

## 11. 雷達圖面向盤點（2026-12-06，尚未實作）

後續使用者取消雷達圖方向，改詢問K-means分群與既有Tag Lab成效；本節保留為盤點歷史，不執行雷達UI。Tag Lab以`docs/PLAYER_ARCHETYPES_PITCH_STRATEGY.md`及2026-10-14 slice2／slice3 JSON為準：實際主方法是規則prototype與GMM，而非已完成K-means對照。新分群僅討論，未訓練或改動既有封存標籤。

依使用者參考圖，盤點投打A/B輪廓對比。現有EChart封裝只註冊Scatter／Line／Pie，無現成Radar元件；可新增共用雷達呈現與role/facet adapter，沿既有PR／頭像／身份及支持量契約，不新增套件、網路抓取或修改Similarity距離。Similarity現有payload與其他Personal/Research payload範圍必須分清：後者有欄位不代表已接Similarity，也不代表所有年份、球員達門檻。

打者候選：擊球品質（EV／Barrel／HardHit／xwOBAcon）、紀律（K／BB／Chase／Whiff）、產出（AVG／OBP／ISO／xwOBA，完整權重才用wOBA）、揮棒追蹤（BatSpeed／FastSwing／SquaredUp／Blast／IdealAttackAngle）、擊球型態（GB／FB／LD／PU）、方向×型態六分類、Timing三組九分類、站位六欄。捕手另可分Framing／Blocking／Throwing，FRV合計不再當獨立軸；跑速／其他野手防守不可冒充已齊。

投手候選：壓制結果（ERA／FIP／xERA／WHIP／K／BB）、製造揮空與追打、被擊球品質（allowed EV／HardHit／Barrel／xwOBAcon）、被擊球型態／方向、單球種物理輪廓（velocity／RPM／HB／IVB／extension／arm angle）、球種使用比例、耐力／球質保持。Plus只有Stuff／Location／Pitching三項，維持模型關係、不任意補成獨立綜合六角分數；耐力欄另檢查合格人數與來源狀態，不將reliability當能力軸。

表現雷達以同年同角色固定合格母體PR0–100、低為佳反轉，PR50參考線；搜尋／展示隊伍不改母體。風格圖用共同分母原百分比，或明確標示的中性標準化位置；不叫能力PR、不宣稱越外圈越佳。角度環形量不用一般大小排序，HB等有符號座標不能取絕對值冒充球質。原值／分母／coverage／時間在tooltip及表格保留；缺值不補0、未達完整軸資格不閉合多邊形。固定4–6軸優先、A/B兩人及可選參考線，面積不作總分。圖純展示，不重新計算相似排名。

先行候選為打者品質／紀律、投手壓制／被擊球品質；物理圖在已匹配球種層，不將整套球種均值混成單球。Timing／成分分布保留堆疊條或現有圖供精確閱讀。先共用圖元件與尺度契約，再按使用者選定面向實作；不自動進E/F。

## 12. 打者十面向與GMM可行性初查（2026-12-06，未訓練）

使用者提出力量、擊球技巧、選球、擊球型態，以及同／異側投手×速球／變化球／offspeed六種情境，共十個面向，詢問先量化再雷達／GMM的可行性。這是十個特徵面向，不預設十群；目前只完成來源／樣本／初步相關盤點，不發布能力分數或新分群、不覆寫Tag Lab封存產物，也不代表授權Similarity E/F。

可重跑唯讀腳本`backend/scripts/audit_batter_profile_feasibility.py --year 2026`，輸出`data/sample/petehub_batter_profile_feasibility_2026_v1.json`。用現有整季regular至少100PA的465位打者（轉隊合併），讀母表與read-only Stuff SQLite，核對逐球鍵無重複、PA總數與既有摘要一致、六格加其他／未知等於全部球數；不在API掃表、不抓資料、不訓練。球種分類沿既有Timing：FF/SI/FC速球，SL/ST/CU/KC/SV變化，CH/FS/FO offspeed；其他不硬塞三類。同／異側按每球stand和p_throws，比較不是生涯登錄Bats。

初查465人共685,935球，683,296球可接指定版本Stuff（約99.6%）。以下50非觸擊揮棒＋20非觸擊BBE只是本次樣本篩查，並非已驗證的可靠性或發布門檻：

| 情境 | 同時達兩項樣本的人數 |
| --- | ---: |
| 同側速球 | 344 |
| 同側變化 | 278 |
| 同側offspeed | 30 |
| 異側速球 | 428 |
| 異側變化 | 275 |
| 異側offspeed | 280 |

六格皆達者僅25/465；57位當季觀測兩側打擊者中只有1位六格皆達。若只要求每格50次有效官方Timing summary swings，完整六格也僅45人。缺對戰機會不等於低能力；不可用聯盟均值補齊後假裝實測，再把不確定點估計當精確資料投入一般GMM。左右開弓可另以RHP/LHP×球種家族呈現，或維持缺格，不能捏造同側表現。

來源准入：本地母表可算EV／LA／出棒／追打／揮空／結果及六種情境；2023–2026已有左右投×打擊側×球種×隊伍的官方Timing CSV，以及Swing Path hand/side/type摘要，2021–2022無Timing、Swing Path空表。Timing九項屬官方摘要，能加權聚合成六格，但不能連到每球Stuff或再切任意日期／Stuff bin；原始有intercept X/Y、沒有相應完整Z與官方逐球九分類。可用逐球表現與Stuff作情境校正，Timing作平行解釋，不捏造joint資料。

初步pairwise相關取既有2026 Regression快照與同465人，未校正、不是群內相關或獨立性證明：Max EV/Bat Speed Pearson .778，Bat Speed/Fast Swing .939，HardHit/Barrel .782；LA Sweet-Spot/Centered −.010、LA Sweet-Spot/On Time −.023。來源版本與原值支持存artifact。前者要避免重複權重；後者表示兩種量測不可直接互代，不代表已證明獨立。

研究建議：力量保留Max EV作觀測極值，另比較可由原始BBE計算的高分位EV與競爭棒速，處理樣本極值效應；技巧分觸球／對位／出球角度，Sweet-Spot並不等於完整技巧；選球主要看情境下zone swing/chase，K−BB屬混合結果且受觸球與投手影響；型態是中性成分向量，無天然單一能力序，Pull/Straight/Oppo與GB/AIR有封閉和，不全部並列作獨立欄位。

六格情境以有支持的每球或每次揮棒指標為基礎，PA結果只屬終結球情境，不把整個打席算到出現過的每個球種。需要處理Stuff、位置、球數等難度及部分池化／不確定性；不能把表現除以Stuff，更不能把本來同源的整體力量／技巧與六格表現當獨立能力。優先比較核心特徵GMM及核心＋情境增量challenger；分群與雷達顯示層分開，十面向不必壓成十個能力分數。GMM full/tied可描述相關，diagonal不描述群內相關；正則化不能替代去重特徵與樣本支持。群數、協方差、尺度及降維需事前定義並在開發資料比較，既有已曝光2026不可重新宣稱盲測。
