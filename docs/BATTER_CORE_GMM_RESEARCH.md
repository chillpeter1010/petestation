# Batter Core GMM Research

更新日期：2026-12-11（Asia/Taipei）
專案：`batter-core-gmm-research`；版本：`batter_core_gmm_v1`。
狀態：A1來源與A2原型實作完成，A3研究頁待本人驗收。2026-12-11已完成EDA、v2三方向／九組比較，以及參考論文方法的v3面向內PCA→GMM／19組離線比較；未接新網站入口、不替換舊模型。現有結果尚不足以發布固定球員類型。不是Similarity E/F，也不覆寫舊Tag Lab。

## 授權與範圍

使用者要求先做力量／輸出潛力、觸球與對位、出棒決策、擊球方向與型態四項GMM，偏向客觀呈現原始觀測，不因20球樣本少就隱藏。本批先以2026完整球季各做獨立GMM，662位有逐球觀測的打者一人一列，轉隊合併，沒有最低PA展示限制。六種對戰情境、Stuff校正、能力雷達、預測模型與跨年研究不在本批。

各必要欄位至少20筆支持的完整球員作擬合參考；數值完整但有分母1–19的球員仍投影到同一模型，顯示小樣本與原始分母。必要欄位缺失者仍出現在名單和原值明細，只不虛構群別。20是本次操作設定，不是統計可靠性認證，也不是排除觀測的門檻。

## A1：來源與輸入

| 面向 | GMM輸入 | 分母／口徑 |
| --- | --- | --- |
| 力量／輸出潛力 | Max EV、官方競爭平均Bat Speed | 本地非觸擊追蹤BBE、官方競爭揮棒；不同分母各列 |
| 觸球與對位 | Contact%、Centered%、On Time%、Lined Up% | 本地全揮棒、官方Timing摘要揮棒；不把摘要當逐球 |
| 出棒決策 | Zone Swing%、Chase%、First-Pitch Swing% | 幾何區內／區外有位置投球、首球投球；沒有把K−BB混合作純決策 |
| 擊球方向與型態 | Pull/Straight/Oppo × GB/AIR六格向量 | 方向及型態皆已知的BBE；屬風格，無高低能力序 |

本地公式沿現有`research_season_features`及`batter_metric_contract`，zone使用既有±0.83ft與每球sz_top/sz_bot。Timing及競爭棒速沿已核對的來源摘要；官方資料截止未提供則保留null，擷取時間與本地截止分開。非觸擊EV90、Sweet-Spot%、K−BB僅留完整離線觀測檔作參照，不參與本輪距離。

型態原始六格count、不明分類數、占全部BBE比例均保存。GMM的ILR轉換以有分類六格counts加0.5後計log-ratio，得五個座標；0.5只用於轉換，不修改原始counts，也不把未知分類填入任何方向。畫面均值是「有分類BBE」條件分布，球員明細另列占全部BBE比例，與既有Similarity的all-BBE＋unknown距離契約分開。

四個面向共享來源支援工具，不修改原Tag Lab的固定prototype／發布門檻。來源變動時可明確離線建新run；HTTP只讀研究快照，不執行訓練或掃母表。

## A2：預定方法與實際結果

模型前凍結protocol：k=1–5、covariance=full/diag，固定seed20261207、n_init5、max_iter300、reg_covar0.001。StandardScaler只在本面向完整且各欄20筆的參考列擬合，投影列不改尺度或模型。選收斂且無空硬群的最低BIC候選，允許單一高斯，不強分群。三個額外seed只是同資料重現檢查，沒有bootstrap或跨年／預測驗證。

| 面向 | 參考人數 | 小樣本投影 | 欄位不足 | 選定群數 | Silhouette |
| --- | ---: | ---: | ---: | ---: | ---: |
| 力量 | 572 | 84 | 6 | 2 | 0.3312 |
| 觸球對位 | 628 | 29 | 5 | 2 | 0.2457 |
| 決策 | 602 | 57 | 3 | 1 | 不適用 |
| 型態 | 575 | 83 | 4 | 2 | 0.2719 |

四面向均選full covariance；每面向名單仍662人。總計2648個球員×面向觀測，2377列用於參考、253列小樣本投影、18列缺欄位。所有換seed檢查ARI1.0是本資料本設定重現，不代表未來穩定或群別真實正確率。歸屬比例只描述此GMM相對組成，不能當能力／正確率／信賴度。

有兩個需要直觀呈現的結果：決策三欄此次由BIC選一群；型態兩群中心均值接近，主要分散／樣本背景不同，不能急於命名成兩種固定球員類型。型態群1的參考BBE中位數240，群2為48.5；力量兩群也有樣本背景差異，PA中位數107／330，Max EV的觀測極值受機會數影響。這些觀測公開保留，未用重跑參數掩飾。

群號依模型轉換座標中心穩定排序，不是能力排序。代表球員是最接近群中心的實際球員，不按明星名單或高分挑選。可從均值、分母與散點自行觀察，沒有事後發明能力總分或強制棒球類型名稱。

## 產物與重跑

命令（backend目錄）：`.venv/Scripts/python.exe scripts/build_batter_core_gmm.py --year 2026`。

- 主程式：`backend/app/services/batter_core_gmm_service.py`及`backend/scripts/build_batter_core_gmm.py`。
- `data/research/batter_core_gmm_v1/2026/runs/RUN_ID/`：protocol.json先於fit保存；inputs.json、assignments.csv（UTF-8 BOM）、完整result.json及數值模型參數。
- current.json只在完整結果生成後原子發布；run identity含來源、輸入、程式與numpy/scipy/scikit-learn/duckdb/pandas版本。同條件重跑使用既有run，不覆寫舊run。沒有pickle不安全載入。
- 精簡證據：`data/sample/petehub_batter_core_gmm_2026_v1.json`，含各群均值、樣本背景、候選比較及Henry Davis四面向例子。
- 最終run：`16f859e83d360a79d9500c2d8aaf59a0acd9aef55b0bfea730c20a7cd9ef4fe8`。

## A3：研究頁與API

### 2026-12-11：跨面向散點調整（待本人驗收）

依使用者要求，頁首新增橫軸 Contact%／縱軸官方平均 Bat Speed 的跨面向散點，縱軸可切換 Max EV。以 player_id 配對兩面向觀測，沿同一研究年度及快照；數值缺失或分母非正者不繪圖，不補零。兩軸分母皆至少20以圓點表示，任一1–19以菱形表示，這是本圖樣本標記，不沿用原單面向的 fit_reference 或群別。選球員可用圖點或原生選單，顯示兩軸原值／分母與 Personal 連結。切換只讀既有資料，不新增請求、能力合成分數或重訓。

原四套 GMM 保留作探索原型。相關欄位的共同高低與樣本背景差異尚不足以支持球員類型解讀；本次跨面向圖沒有 GMM 群別，不能套用舊面向群色。後續模型定義另行處理，不因散點調整視為研究或人工驗收通過。

網址：`http://127.0.0.1:3000/batters/lab/gmm`，Batter Lab已有按鈕。`?facet=power|execution|decision|style`可還原面向；沒有建立球員能力雷達。

GET `/api/similarity/batters/core-gmm?year=2026`沿現有登入，只讀有hash核對的已發布結果，缺研究503、無效年度422、無效產物422。研究快照與即時排行榜分開，來源時間與版本揭露。精簡API不傳重複完整模型／不相關面向欄位，約2.18MB未壓縮；這不是HTTP或畫面秒數量測。

四面向切換、群／姓名／隊伍／樣本顯示及50人分頁純本機，不重新請求或fit。用共用DataTable／頭像／Personal身份；散點顏色表示群號，圓點與菱形區分參考與小樣本投影。兩欄投影不取代完整模型距離。EChart等待ClientOnly容器nextTick後初始化，卸載前保護晚到初始化。

群表列參考／全部人數、PA／BBE／分母中位數、輸入原值均值及實際代表球員。球員明細保留每欄分母／覆蓋，型態另列未知及all-BBE shares。模型比較及研究文字放可展開區；可以匯出本面向結果JSON。

## 2026-12-11：EDA與後續分群方向

使用者認為目前二維呈現仍不理想，要求先EDA再建議方向。本次不改網站、不訓練新GMM、不發布新群別。沿凍結run `16f859e83d360a79d9500c2d8aaf59a0acd9aef55b0bfea730c20a7cd9ef4fe8` 的 `inputs.json`：2026例行賽662打者，轉隊合併，來源本地截止2026-09-27；各官方摘要時間仍以原run的sources為準。沒有把已曝光2026稱盲測。

重現命令：`backend/.venv/Scripts/python.exe backend/scripts/explore_batter_core.py`。最終產物位於 [`682b72d7b94516b3`](../data/research/batter_core_gmm_v1/2026/eda_v1/682b72d7b94516b3/)：

- `eda.json`：來源／程式hash、套件版本、各欄分位數、覆蓋、樣本敏感度、所有成對相關及其N、描述性PCA、既有群的均值／SD／樣本背景。
- `observations.csv`：原始觀測與每欄分母；`coverage.csv`、`support_bands.csv`、`correlations.csv`供自行檢查。
- [特徵配對](../data/research/batter_core_gmm_v1/2026/eda_v1/682b72d7b94516b3/feature_pairs.png)、[相關矩陣](../data/research/batter_core_gmm_v1/2026/eda_v1/682b72d7b94516b3/correlation.png)、[樣本分布](../data/research/batter_core_gmm_v1/2026/eda_v1/682b72d7b94516b3/support_distributions.png)：Python科學圖，非網站截圖或UI驗收。

### 母體與缺值

所有662人保留；每欄缺值不補零，不刪除極端球員。另比較每對分母>=20、以及PA>=100且兩欄分母>=20的子集。PA100子集465人；以下主要相關表皆N465。這些是觀察敏感度的操作分組，不是可靠性認證或隱藏小樣本的門檻。全體、n20及PA100子集的每一對Pearson／Spearman及精確N均另存。

| 欄位 | 有觀測 | 分母>=20 | 分母>=100 |
| --- | ---: | ---: | ---: |
| Bat Speed | 660 | 624 | 519 |
| Max EV／EV90 | 656 | 572 | 398 |
| Contact% | 661 | 631 | 529 |
| Centered／On Time／Lined Up | 657 | 628 | 524 |
| Sweet-Spot% | 658 | 574 | 406 |
| Zone Swing% | 660 | 624 | 519 |
| Chase% | 661 | 631 | 540 |
| First-Pitch Swing% | 662 | 602 | 465 |
| 已知型態AIR／方向摘要 | 658 | 575 | 406 |

### 主要發現

| 配對 | Pearson r，N465 | 判讀 |
| --- | ---: | --- |
| Bat Speed／EV90 | 0.882 | 高重疊；兩者均放入會重複強調輸出面向 |
| Bat Speed／Max EV | 0.777 | 同方向關係明顯，Max EV仍另有樣本機會問題 |
| Bat Speed／Contact% | -0.573 | 有取捨方向，不能據此認定存在離散類型或因果關係 |
| EV90／Contact% | -0.525 | 同樣主要是一條連續取捨軸；散點沒有明顯分開的島狀結構，僅是視覺診斷 |
| Contact%／Lined Up% | 0.714 | 重疊不少，不宜當成完全獨立的兩份觸球能力證據 |
| Contact%／Sweet-Spot% | -0.041 | 線性相關低，較適合分開描述碰球與碰球後角度分布；不等於統計獨立 |
| Centered%／Sweet-Spot% | -0.011 | Sweet-Spot並非官方Timing對位的替代欄位 |
| Zone Swing%／First-Pitch Swing% | 0.800 | 首球出棒先作群後描述，避免再次加重積極程度 |
| Zone Swing%／Chase% | 0.510 | 有共同積極程度，也仍可描述區內／區外選擇差異 |
| AIR%／Pull−Oppo百分點差 | 0.350 | 可解釋的型態與方向摘要，彼此非完全重複 |
| Sweet-Spot%／AIR% | 0.462 | 仍有中度關聯；加入Sweet-Spot也須觀察與型態的權重重疊 |

全體各欄對log(1+該欄支持量)的Spearman：MaxEV0.587、EV900.348、BatSpeed0.141。MaxEV在追蹤BBE1–19／20–99／100+的中位數102.3／108.2／110.2mph，EV90則100.04／102.87／103.93mph。這是不同球員的比較，不能把差異全歸因於球數，也不是EV90穩定性驗證；但支持先避免用MaxEV當主要分群軸。小樣本Contact%有20%落在0或100，Sweet-Spot%有19%落在邊界；100+支持組均為0%。原始值保留，不能把少量球的極端比例直接命名成極端球風。

舊型態兩群的六格平均值相差皆不到2百分點，群2各欄SD約為群1的1.47–2.32倍，BBE中位數48.5對240。這與模型區分分散程度及樣本背景相容，不能稱為已證實的兩種打法。舊觸球群亦四項均值一起高低、PA中位數59對330，需同樣處理。

描述性PCA只在相應完整n20子集標準化，未進行新GMM。七欄「棒速、Contact、Sweet-Spot、ZoneSwing、Chase、AIR、Pull−Oppo」有574人、PA100子集465人；後者PC1解釋30.0%、前兩軸合計51.7%。因此一張二維圖只能呈現部分變化；這不是群數或分群可行性的證明。PCA各候選／載荷／與PA相關另存，不把PC自動稱能力。

### 建議優先順序（尚未擬合）

1. **先研究打法輪廓**：Contact%、ZoneSwing%、Chase%、AIR%、Pull−Oppo共五欄，575人各欄支持>=20。回答「如何出棒、如何把球打出去」，群後再展示棒速／EV90／Timing／K−BB／樣本量，而非全當距離輸入。使用五欄摘要會丟掉六格方向×型態互動，須明說。這是首選試驗方向，不預設五群或聲稱已存在某種群。
2. **再研究含輸出的整體輪廓**：上述五欄加BatSpeed及Sweet-Spot，共七欄、574人；EV90替代BatSpeed作敏感度比較，兩者不一起重複加權。不是能力總分，先不用MaxEV、FirstPitchSwing、K−BB，也不把三個Timing比例全部疊上去。
3. **專注擊球配置**：六格Pull/Straight/Oppo×GB/AIR，沿既有composition/ILR處理。先處理各球員BBE差異造成的分散程度，保留低N觀測，檢查群是否仍主要分出樣本量。也可先用AIR、GB內拉打、AIR內拉打三個可讀摘要；後兩者必須各用GB/AIR自己的分母，不能假設已知BBE總數就是分母。

後續若開始GMM，先固定研究問題／特徵與權重，保留單一高斯基準，對照較多樣本子集與群內原始差異；若只分出程度或寬窄，維持連續輪廓／近鄰，不為了畫出漂亮群而反覆換演算法。上述建議都不需要先把四面向壓成主觀能力分數。20球依使用者偏好仍可展示，但不得稱為已辨認的穩定球員類型。

方法參照：[PCA官方說明](https://scikit-learn.org/stable/modules/decomposition.html#pca)、[GMM官方說明](https://scikit-learn.org/stable/modules/mixture.html)。PCA描述變異，GMM擬合機率分布；兩者皆不自動保證自然類型存在。本輪來源hash、唯一球員ID、型態count對帳及JSON有限數值已核對；來源／current模型pointer未改，UI驗收狀態不變。

## 2026-12-11：三方向GMM比較已完成（v2）

使用者授權開始跑EDA提出的三個方向。先凍結protocol，再擬合；沿同一2026、662位打者凍結觀測，不下載、不查即時母表、不改v1／Tag Lab／HTTP／UI。主run：`4631624779289c44df5bc8ff1c3dcca4d1a7648d0b5f8e40cf291bc7d0b168a9`。

### 方法與比較邊界

- 五欄打法輪廓：Contact、ZoneSwing、Chase、AIR、Pull−Oppo。七欄整體輪廓：加BatSpeed、Sweet-Spot；EV90替代棒速另跑對照，沒有兩者重複加權。六格擊球配置：五維正交ILR，保留原counts／真0／all-BBE分布與未知。
- 各欄分母>=20作參考；完整但不在參考者投影，缺值保留不指派。每欄原始單位在參考母體內z標準化；等座標權重，沒有宣稱四面向等權。七欄中決策／型態各佔多個座標，權重仍是研究設計選擇。
- 每組固定k=1–5、full/tied/diag三種covariance，共15候選，n_init5、max_iter300、reg0.001、seed20261211。選收斂且硬群非空的最低BIC，保留k1；未依結果另找漂亮群數。BIC只在同一輸入、轉換、參考母體內比較，不用不同配方的BIC互排名。
- 六格主設定用參考列合併counts作Dirichlet先驗比例，總權重alpha20先行固定；計算`(count+20*prior)/(known_BBE+20)`後ILR。這是探索性樣本平滑，**不是已驗證的完整樣本誤差校正**。平滑值與原始觀測分開，低N不被當成實測先驗值。未平滑對照沿count+0.5的原ILR。先驗／scaler都只從該次參考列估計。
- 每套PA>=100參考重跑；整體另EV90替代；型態另known-BBE>=100與未平滑對照。每組三個額外seed；20次player-row bootstrap重做先驗／scaler並固定選定k/covariance重擬合，回原參考球員計ARI。這不包含逐球量測誤差、跨年或重新選k的不確定性。一群的ARI1／membership1是必然結果，不是穩定球風證據。

### 結果

下表ΔBIC＝最佳多群候選BIC−最佳k1 BIC；正數偏好k1。各組Δ只解讀自身，不能當跨配方勝負分數。

| 設定 | 參考 | 投影 | 缺欄 | 選定k | ΔBIC |
| --- | ---: | ---: | ---: | ---: | ---: |
| 五欄打法主模型 | 575 | 81 | 6 | 1 | +9.64 |
| 五欄打法PA100 | 465 | 191 | 6 | 1 | +30.66 |
| 七欄整體主模型 | 574 | 81 | 7 | 1 | +41.36 |
| 七欄整體PA100 | 465 | 190 | 7 | 1 | +42.25 |
| 七欄整體EV90替代 | 572 | 82 | 8 | 1 | +33.69 |
| 六格型態平滑主模型 | 575 | 83 | 4 | 1 | +37.63 |
| 六格型態平滑PA100 | 465 | 193 | 4 | 1 | +37.07 |
| 六格型態平滑BBE100 | 406 | 252 | 4 | 1 | +36.97 |
| 六格型態未平滑對照 | 575 | 83 | 4 | 2 | −271.23 |

三個主方向在既定候選／轉換下皆選單一高斯；較多PA及EV90替代並未讓前兩方向分出多群。**這不是所有球員相同，也不是數學上證明不存在其他分群結構**，而是本次設定不支持命名離散類型。原始差異仍可作連續輪廓及近鄰研究。

型態未平滑兩群Silhouette0.2719，20次bootstrap均收斂且非空，ARI中位數0.811、10%分位數0.341；該分位數只是這20次固定k抽樣的描述，不是跨年保留率或信賴界限。原六格群均值近、分散與球數背景差異仍可查。平滑主模型及未平滑控制的變換不同，不能用BIC判定哪個更「真」；結果只能支持對處理敏感、暫不當固定球風。沒有追加原協定外的alpha／群數搜尋以追逐分群結果。

### 交付與核對

- 主程式：`backend/scripts/build_batter_profile_gmm.py`；先`--freeze`，再依protocol的recipe/scenario逐組執行。三方向為`behavior`、`overall`、`style`；主模型`main`，共通對照`pa100`，另外`overall/ev90`、`style/bbe100`、`style/unshrunk`。
- 彙整：`backend/.venv/Scripts/python.exe backend/scripts/export_batter_profile_gmm.py`。
- [比較報告](../data/research/batter_profile_gmm_v2/2026/runs/4631624779289c44df5bc8ff1c3dcca4d1a7648d0b5f8e40cf291bc7d0b168a9/comparison.md)、[BIC圖](../data/research/batter_profile_gmm_v2/2026/runs/4631624779289c44df5bc8ff1c3dcca4d1a7648d0b5f8e40cf291bc7d0b168a9/bic_comparison.png)、[完整群後原值比較CSV](../data/research/batter_profile_gmm_v2/2026/runs/4631624779289c44df5bc8ff1c3dcca4d1a7648d0b5f8e40cf291bc7d0b168a9/group_profiles.csv)；摘要`data/sample/petehub_batter_profile_gmm_2026_v2.json`。
- run目錄保留凍結protocol、原builder_source、inputs.csv、9組候選／群後原值／模型權重及全covariance／各球員機率JSON、9份UTF8-BOM assignment CSV、比較CSV、summary、manifest。沒有unsafe pickle。
- 3項pytest涵蓋先驗僅用參考／原始0不變／儲存轉換重建、低N與缺值不改scaler／模型但仍投影或保留、EV90替代及六格5維。PA100遮罩也納入實際回歸檢查。9組實際輸出皆核對662唯一身份、參考／投影／缺值對帳、候選最低BIC、機率和與membership；全部完整觀測的機率以獨立Gaussian logpdf重建，誤差<1e-8。來源與v1 pointer hash不變，科學圖不是UI驗收。
- 初次attempt `ba91ad...`在PA100遇到pandas唯讀遮罩in-place操作錯誤；原主模型／協定／原始程式與attempt_note保留。修成非原地遮罩後以新code hash完整重跑上列9組，沒有把兩次run混用。

離線研究已完成，不代表A3畫面驗收或獲得新群型的研究支持。下一步應先解讀本次連續結構及敏感性結果，不自動換演算法或把群別上線。

### 使用者提供論文的對照（2026-12-11）

[Oda與Hirotsu（2026）原文](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2026.1612463/full)使用NPB2020資料，115指標分八類，從327野手取WAR>=1的72人，各類z標準化、PCA約保留70%變異，再分別GMM；Plate discipline亦選一群。[勘誤](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2026.1823801/full)僅更正參考書出版地。

對我們的啟示：可另立「面向內PCA→GMM」作方法對照，將相關量測整合成可查載荷的共同成分，而非一律刪除相關欄位。原v2是挑選少量原值後GMM，並未做這個PCA分群試驗。保留舊結果，不宣稱PCA一定能分群；只旋轉座標與實際截掉資訊是不同處理。低相關不保證獨立，正交也不等於獨立能力。

若後續執行，應事先固定面向、PCA保留規則、樣本參考及k1基準；各面向可以保留不只一個成分。不能只依最大變異抹掉區內積極／區外克制等研究上重要的差異，也不能照搬WAR門檻，改變本專案保留低N觀測的目標。PCA載荷、原值、群後分布與樣本敏感度均需保留。本文的不同聯盟／特徵／篩選與案例式討論，不能替代我們的驗證；正文BIC最高／最低措辭也需確認定義，不能猜其R套件或候選covariance來聲稱已復現。本次僅閱讀對照，沒有因論文再改動已凍結v2協定或模型。

## 2026-12-11：參考論文方法重跑（v3，19組完成）

使用者明確授權依該文方法重跑。主run `39d6b4c4843655a8c18dfa8acf3f797af42156d73c1fb8d8abc457c9ac60b294`；另存於`data/research/batter_pca_gmm_v3/2026/runs/`，不動v1／v2／Tag Lab／HTTP／UI。這是以現有MLB欄位改作「各面向標準化→PCA→GMM」的方法對照，不是重現論文的115個NPB指標、WAR篩選或未完整公開的R設定。

### 預先凍結的設計

| 面向 | 原始輸入 | 原始單位／分母 |
| --- | --- | --- |
| 力量／輸出 | BatSpeed、EV90、MaxEV | mph；官方競爭揮棒、追蹤非觸擊BBE各自保留 |
| 觸球對位 | Contact、Centered、OnTime、LinedUp、Sweet-Spot | %；全揮棒、官方Timing摘要、追蹤LA BBE，分母不同不混作逐球 |
| 出棒決策 | ZoneSwing、Chase、FirstPitchSwing | %；區內／區外有位置投球、首球投球 |
| 擊球配置 | Pull/Straight/Oppo×GB/AIR六格 | %；方向與型態皆已知的BBE，未知及all-BBE觀測仍保留 |

每面向原始必要分母皆>=20作參考，不用WAR或PA當主設定篩選。全部662人仍保留；完整低N投影，缺值不補0／不指派。標準化及PCA只在該次參考擬合，PC不whiten、不再次z標準化。係數以最大絕對係數為正定向；正向不是好壞方向。主設定保留累積變異至少70%的最少PC，另固定85%、95%、PA>=100且70%各面向對照；型態再加未平滑ILR、alpha20參考先驗平滑ILR、knownBBE>=100三個70%對照，共19組，未按結果臨時找漂亮群。

型態主設定沿原文方式對原始比例做PCA；比例總和100導致秩至多5，數值零特徵值不作有效PC。這不等同log-ratio幾何，故另保留ILR控制；alpha20同v2仍是探索設定，非驗證過的完整誤差校正。所有原始0/count/分布不改。

每組k1–5×full/tied/diag共15候選，沿v2凍結搜尋器，最低BIC且收斂／硬群非空；不跨不同PC數／變換／母體比較BIC。多群才額外跑3seed及20次player bootstrap；bootstrap重擬合scaler、PCA和保留規則，但固定原選k/covariance，回原參考球員計ARI。沒有逐球量測誤差／重新選k／跨年驗證；一群ARI屬必然值，不重跑也不當穩定度證據。

### 主設定結果與可解讀成分

| 面向 | 參考／投影／缺欄 | 保留PC | 實際保留變異 | GMM群數 | 最佳多群−k1 BIC |
| --- | --- | ---: | ---: | ---: | ---: |
| 力量 | 572／84／6 | 1 | 85.7% | 1 | +15.77 |
| 觸球對位 | 574／80／8 | 3 | 87.3% | 1 | +19.56 |
| 決策 | 602／57／3 | 1 | 71.9% | 1 | +5.77 |
| 型態 | 575／83／4 | 3 | 74.3% | 2 | −81.14 |

觸球前兩PC累積69.54%，依事前「至少70%」規則才取第三個並達87.3%；不是把每面向硬截成二維或恰好70%。原論文用約70%，本次明定最少達標規則以可重現；這個邊界本身也是方法選擇。

- 力量PC1與棒速／EV90／MaxEV的相關載荷為+0.904／+0.957／+0.915，可描述共同輸出量測。不是獨立力量真值，MaxEV仍受觀測機會與球員背景影響。
- 觸球PC1主要是Contact(+0.902)與Timing共同變化，Sweet-Spot只有+0.040；PC2主要Sweet-Spot(+0.938)。PC3對比LinedUp(+0.583)與Centered(−0.499)等對位差異，沒有直接取名為獨立能力。此結果支持碰球／對位與擊球角度分布不能全部當成同一個指標。
- 決策PC1對ZoneSwing／Chase／FirstSwing載荷皆正(+0.880／+0.758／+0.898)，更接近一般出棒積極度，不是「越高越好」的選球分數。85%對照保留PC2，對Chase+0.651、ZoneSwing−0.324；保留該區內外對比後仍k1。
- 型態PC1主要對比PullAIR(+0.826)、StraightGB(−0.781)、OppoGB(−0.684)；PC2對比PullGB(+0.865)與OppoAIR(−0.638)。這些是有分類BBE的分布對比，沒有高低能力順序。

以上載荷是原始欄位與PC分數的相關係數，不是PCA線性組合係數；兩種表均另存，不能互相冒用。PC彼此不相關也不表示獨立能力。主圖只畫參考球員，所有低N投影／缺值仍在逐人CSV／JSON。

### 敏感性與研究判斷

- 決策在70／85／95%與PA100皆k1，分別保留1／2／3／1 PC，沒有強制分成選球好壞。
- 力量與觸球在85%及PA100仍k1；到95%才各k2。力量k2的bootstrap ARI中位0.604、10%分位0.224，群PA中位65對304；觸球k2中位0.627、10%分位0.217，群PA中位138.5對384。結果依截斷方式改變，不能因出現兩群就發布能力類型。
- 型態70／85／95%皆k2，但與70%結果共同參考ARI分別為0.706（85%）、0.508（95%）；只保留相同群數不等於球員分法相同。70% bootstrap ARI中位0.747、10%分位0.540，Silhouette0.2785。
- 型態70%兩群參考123／452人，BBE中位68／231.5、PA中位105／347.5；平均PullAIR15.40／18.92%，亦有明顯球數背景差異。未平滑ILR70%仍k2，但與原比例PCA分法ARI0.431；平滑ILR、PA100、BBE100皆k1。這支持對幾何／處理／族群敏感，**不能斷言哪一套是真實球風或所有差異都由球數造成**。

結論是先保留可解釋的連續PC與原始輪廓，現階段沒有足夠跨設定支持將多群發布為固定球員類型。不以變更保留比例、協方差或樣本條件追求必然多群；也不因本次一群就斷言所有可能特徵都無法分群。

### 產物、重現及核對

- `backend/scripts/build_batter_pca_gmm.py --freeze`後逐facet/scenario執行；`backend/scripts/export_batter_pca_gmm.py`核對並彙整。保留完整builder及v2 helper原始碼、來源日期／SHA、庫版本、原始inputs.csv、每組scaler／PCA係數／載荷／模型參數／候選／群後原值／seed／bootstrap，以及19份逐人assignment CSV。
- [完整比較報告](../data/research/batter_pca_gmm_v3/2026/runs/39d6b4c4843655a8c18dfa8acf3f797af42156d73c1fb8d8abc457c9ac60b294/comparison.md)、[PCA與BIC圖](../data/research/batter_pca_gmm_v3/2026/runs/39d6b4c4843655a8c18dfa8acf3f797af42156d73c1fb8d8abc457c9ac60b294/pca_and_bic.png)、[主模型成分圖](../data/research/batter_pca_gmm_v3/2026/runs/39d6b4c4843655a8c18dfa8acf3f797af42156d73c1fb8d8abc457c9ac60b294/primary_scores.png)。摘要`data/sample/petehub_batter_pca_gmm_2026_v3.json`，完整hash manifest在run內。
- `pca_loadings.csv`／`pca_coefficients.csv`分開保存原始欄位相關載荷及轉換座標係數；另存`pc_sample_associations.csv`、`group_profiles.csv`、`candidate_comparison.csv`。含ILR設定的係數座標是ILR，不冒稱六個原欄位係數。
- 3項pytest核對參考限定／PCA最少達標及正負定向／保存轉換重建與載荷定義、六格秩與原始0保留、缺值／低N不改參考PCA或模型但保留投影。19組各662唯一球員、支持量對帳、最低候選BIC與機率和均通過；保存參數獨立重建12482個完整球員×設定的PCA分數及機率，max概率誤差1.78e-15。來源、v1 pointer與v2 manifest不變；沒有瀏覽器、網站截圖或UI驗收。

### 原A1–A3檢查紀錄

4項精準pytest：真0計數不被改、ILR缺資料拒絕、小樣本不進尺度且仍投影、缺欄位仍呈現、最低BIC及k1基準、以獨立Gaussian logpdf重建歸屬、快照hash／身份與GET不fit。四套實際產物已核對人數／樣本／比例；12個實際球員以保存參數獨立重建probabilities。TypeScript檢查通過，畫面仍由本人驗收。

最多五組人工驗收：四面向及決策一群提示；各群原值與樣本中位數；小樣本／缺欄名單可見與50人分頁；散點選人及頭像／姓名Personal身份；facet網址還原／本機篩選／JSON匯出與整體排版。未執行瀏覽器、DOM、截圖或代驗。
