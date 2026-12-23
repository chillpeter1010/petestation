# API Contracts

## Shared research models E–G（2026-12-05，先行契約）

協定v2在v1 smoke診斷後補前季本人wOBA的persistence baseline，v1另存attempt0，明示test已曝光。所有10候選均限同一complete cohort，另列前季目標缺值；主要paired MAE差對比persistence，也保留平均值比較。每job凍結code/protocol副本並檢查提交後未改版；Windows原子替換遇reader lock有界重試。`DELETE /api/research/jobs/{id}`只移出本人可見清單，保留來源artifact，不能移除活躍工作。

沿research_workbench_v1加入`GET /api/pitchers/lab/regression?year=...`，投手與打者整季研究共用metadata／observation／Workbench，舊metric-explorer API保留。投手新欄為真實面對事件聚合；IP用outs/3，未收齊expected來源不補平均，來源支持量／缺欄明列。角色與樣本篩選只改研究母體，不改既有排行榜。

`POST /api/research/fit`只收role/year、dataset_version、observation_ids、feature_keys≤8、target_key、白名單method及有界alpha／trials_key；服務端重讀同版本，不能提交任意數值、檔案或公式。單季player列、最多2000列、complete cases≥max(30,10*(p+1))。OLS固定HC3／95%區間、rank/VIF檢查；Ridge/Elastic Net固定alpha屬同季描述，Spline為固定結點平滑。Binomial僅相容成功數／試驗數、計數GLM固定log exposure offset；不把任意比例或xwOBA當二項事件。結果有版本、排除、係數／預測／殘差及方法限制。

ML與Regression分流程。`GET /api/research/tasks?role=...`列凍結任務；`POST /api/research/jobs`、`GET /api/research/jobs`、`GET /api/research/jobs/{id}`、`POST /api/research/jobs/{id}/cancel`、`GET /api/research/jobs/{id}/artifact`沿登入身份隔離。固定協定`data/research/research_workbench_eg_v1/protocol.json`：2021→22 train、2022→23 validation、2023→24 test；2025/26不供ML。只用前季本地事件白名單預測次季wOBA，兩季均≥100PA，列未回歸／缺值排除；不是當年可得來源或未曝光holdout。調參只看development、選取紀錄先於test診斷落盤。

背景worker一個、queue最多2、每人活躍最多2、55秒deadline、8欄／每split2000列／單執行緒，支援進度／取消／失敗／重啟中斷；預處理train-only，所有模型同complete cases，固定seed／參數，保存協定／程式與資料hash、split、選取、逐列預測和baseline。瀏覽器只提交與輪詢，不在切軸／同步HTTP訓練。實驗不替換正式模型；source checks與人工驗收分開。

## Official reference geometry opt-in（2026-12-04，使用者明確同意）

使用者同意「顯示官方示意輪廓，標明誤差與未精準校準」。geometry的`enabled`仍只表示年度及LF/CF/RF三錨點<1ft的原准入狀態，不放寬門檻。新增`source_family`、`reference_outline_path`、`reference_anchor_residuals_ft`、`reference_max_anchor_error_ft`、`reference_scope`、`reference_transform`。未通過或未有歷史版本者可顯示獨立官方reference path，UI必須標「官方示意輪廓，未精準校準，年份版本未認證」與三錨點最大差；歷史年另明示沿用現行示意。只有沒有reference來源時維持generic。generic整季跨場模式維持不套單場圍牆。

示意取自既有版號化官方player asset的oZ stadium artwork／hasTransform資料及作者aZ座標契約：有flag先(x*.98+250,-y*.98+420)，再((x-125)*2.42,(y-202)*-2.42)。這是官方球場SVG→feet轉換，不是先前被拒絕的原始擊球hc仿射換算；不以三個距離反推／拉伸輪廓。靜態解析SVG的相對、隱含重複、H/V、C/S/Q/T及閉合路徑，曲線依0.001來源單位誤差上限自適應取樣；未知命令拒收、M子路徑不相接。Citi經此來源轉換通過原門檻，2026 strict由19變20；另外10主場為有標示的官方示意。reference_max_anchor_error_ft不是全牆誤差上界。示意不把當年實測距離標成已對準的牆上數字；該層wall labels停用，原官方年度dimensions仍在來源說明。

新核對證據`data/sample/petehub_ballpark_geometry_repair_v1.json`列逐年場地狀態／實際特殊場缺口，並驗證Davis與Judge的event/venue/x_ft/y_ft hash在改圖前後相同。以下D3/D4歷史配置一律generic的文字，由此次使用者授權的明示reference政策取代；不得因此宣稱歷史牆線或人工畫面驗收通過。

## D3/D4 multi-venue spray and resumable updates（2026-12-04）

`GET /api/batters/personal/spray`保留`batter_spray_v1`及既有rows／pilot，新增`geometries`（venue_id/name/year/enabled/state/outline_path/dimensions/geometry_year/source/anchor_residuals_ft）、`venues`與`default_venue_id`（本人實際在下半局打擊最多的球場，只作選場預設，不填補事件球場），及`source_state`。歷史／缺輪廓／年度尺寸與錨點不符者enabled=false、outline_path=null；前端可選該場但明示通用參考圖，仍只篩該場venue_id的球。generic模式保留整季且不套主場牆線。三錨點門檻沿D2的1ft，未為擴場放寬；gap角度未知不納入。2026版本官方asset沒有歷史年份配置依據，不將同尺寸等同歷史輪廓已認證。

2026以本地有BBE的658位打者為明確收集範圍。官方`full_spray`原始JSON按SHA留版；normalized只發布2021起至來源日期上限的生涯點，每位球員獨立不可變snapshot＋atomic current。year＋UUID再驗證date/event/rawXY/count，沒有UUID或不符仍缺點、不用nearest或hc仿造；0合法、非有限座標保留null。`data/Batter/spray/players/<id>/current.json`為新入口，舊Davis先導仍可回退。這不表示2021–25全聯盟退休球員均已另行收集，也不補造早期母資料play_id。

讀取端不連外。bounded LRU32＋16條等價請求鎖、按player/year的磁碟快取，signature含DB/WAL、direction、player pointer、來源版本及失敗狀態；換版不沿用舊payload，JSON回傳隔離。BBE彙總新增signature相符的磁碟快取，Regression沿原有磁碟快取。前端換球員／年份abort及generation guard，刷新同版本不清選球，失敗保留當前已載入資料；球場／條件切換只處理本地rows，影片只載入點選球。

既有daily_update新增`ballpark_sources`、`batter_spray_sources`、`batter_supplement_sources`、`batter_direction_labels`、`batter_research_artifacts`，沿原lock／heartbeat／durable log／`--step`／`--retry-failed`，不另建排程。來源stages失敗raise且保留前次成功snapshot，後續選中的artifact stage受dependency阻擋。靜態球場asset最多每週檢查，年度schedule每日可更新；球員本地BBE/日期不變且快照七日內直接重用，七日後做修訂檢查。歷史由明確`--year`分批，方向partition只在start/end/hash相符時續用，當週end延長不得沿用截短檔。freshness新增geometry／points／research三組並保留unverified／partial／stale，不將fetched_at或local_through當官方source-through。以下D1/D2僅Davis／PNC敘述為歷史範圍。

## Overview Standard table / direct spray video（2026-12-04）

`GET /api/batters/personal/standard?year=2026&batter_id=680779`（2021–2026，正整數ID）回`batter_standard_v1`：player_id、through_year、rows、total、seasons、total_method、state、source及version。Standard欄位為G/PA/AB/R/H/2B/3B/HR/RBI/BB/SO/SB/CS/HBP/SF/SH/TB/AVG/OBP/SLG/OPS；前端預設Savant式十欄，完整欄可展開。只讀`data/Batter/standard/current.json`指向的本地快照；缺來源回unavailable、rows空、total=null，不在GET連外。

`collect_batter_standard.py`批次收集本地2021–2026母資料全部1667位打者的MLB StatsAPI yearByYear/career、group=hitting、sportId=1、gameType=R。raw來源檔以檔案bytes SHA存不可變檔；normalized player的sha/version依canonical JSON內容建立；manifest原子發布並保留下載時間／來源URL。請求時不掃母DuckDB、不下載、不重建所有球員。這是MLB官方Standard資料，並非把本地Statcast聚合冒稱Savant整季資料；Davis四年及career合計90個欄值已與Savant官方表對帳。

rows只含year<=through_year，並保留早於2021的可取得MLB生涯年度。來源有同季轉隊各隊列及numTeams合併列時，只取官方合併列一次；無合併列才加總計數欄。若所選年已涵蓋來源全部球季，total採官方career；較早年則從截至該年的計數重算，AVG=H/AB、OBP=(H+BB+HBP)/(AB+BB+HBP+SF)、SLG=TB/AB、OPS加未四捨五入OBP與SLG。計數缺值不補0，派生率缺分母留null；派生值Decimal half-up至三位，官方率字串保留。不得平均各季AVG/OPS，也不能把轉隊總列重複加總。回傳物件深複製，避免修改cache污染其他請求。

BatterSprayPanel新增compact opt-in用於Overview右欄，逐球簡要資訊在圖下；既有Personal Batted Ball及Lab同用的select事件現在會在有video_url時直接開共用PitchVideoDialog，沒有來源只選取資訊、不開舊球影片。hover只預覽，首次資料載入不開影片、不預載全部片段。換年度／球員取消舊請求並關閉彈窗，晚到回應受既有generation guard排除。

Overview重排為三欄：左十項既有數據→Standard→WPA，中原PR元件，右共用Spray及簡要資訊。桌面每欄有有界捲動，1179px以下兩欄、760px以下單欄；使用實際CSS欄寬／字級及compact元件幾何，不設定browser zoom或scale整頁。BatterTrendChart compact只改viewBox與座標映射，原WPA／rolling wOBA計算與PR母體不變。

## D1–D2 venue manifest and spray pilot（2026-12-04）

`GET /api/batters/personal/spray?year=2026&batter_id=680779`（year2021–2026、batter_id正整數）只讀母資料與`data/venues/current.json`指向的不可變manifest；不在GET爬網。回`schema/version/year/batter_id/data_through/rows/coverage/venues/pilot/calibration/warnings`。BBE以game_pk＋at_bat_number＋pitch_number＋batter去重，regular-season且沿既有IN_PLAY_DESCRIPTIONS；保留缺圖點球在rows及分母中。每列帶實際事件鍵、date／inning／投打／count／pitch／result、EV/LA/projected distance、可用逐BBE expected欄位、raw hc_x/hc_y、官方方向、play_id/video_url與actual venue。

Game 與投手 Personal 共用的逐球回放 pitch_trajectory_statcast_v1 追加可選欄位 des（官方事件文字）、launch_speed（mph）、launch_angle（度）、hit_distance_sc（ft）、hc_x、hc_y（原始圖座標）。場內球帶 spray_state，僅 official_feet 提供 spray_x_ft、spray_y_ft。核對打者、年份、唯一 play_id、日期、事件、原始座標與兩側可用球數。以本壘為原點，X 正值往右外野，Y 正值往中外野。圖點只供方向和距離參考，未提供首次觸地或觸球時間。前端估計段與 trajectory_points 分開。

回放另含可選的 bases_before（一至三壘布林陣列）、fielder_3 至 fielder_9、if_fielding_alignment、of_fielding_alignment 及 defense_ft（守位編號對應 [X, Y]，英呎）。守備資料由本機球季、守隊、球員與守位配對，為球季平均值。僅有 events 的球帶 play_result。依本機官方 gamePk、最後事件 playId、打席、投打 ID、事件、局及上下半核對後，提供 home、away、outs、bases、description、rbi、source=game_feed。三出局清空壘包。無法核對時 source=pitch，保留可用的該球投後比分，出局及壘況為 null。此結果僅供歷史回放，未覆寫任何投球前欄位。

核對成功時 play_result.movements 只含 details.playIndex 符合末球 index 的跑者。start 為起點（0 打者，1 至 3 為壘位），end 為到達或出局壘位（4 本壘），out 為是否出局，order 為該半局出局序或 null。credits 列出守位 position（1 至 9）及 type（f_fielded_ball、f_assist 或 f_putout）。缺失時不推斷傳球、跑者身分或逐格位置。

actual venue僅由官方年度schedule的game_pk對照；衝突／缺值保留null，絕不從home_team推定。官方full_spray用year＋play_id對照，並檢查同日／事件／raw hc座標，只有驗證相符且有限的hc_x_ft/hc_y_ft用於繪圖。舊hc_x/hc_y若不通過affine對帳不得自動轉feet，hit_distance_sc也不得當作實際落點半徑。沒有來源的球保留unavailable及coverage；其他球員未收集full_spray時顯示明確狀態。

D1同時把已映射的venue_id/name接入既有pitch-dataset，共用場地篩選使用同一來源，signature新增venues/current.json。2021三個跨球場續賽（632208/633224/633246）維持缺值，不把game feed最後venue套給全場逐球。PNC官方英尺圖點目前先導只收集680779；其他球員不得在GET即時下載或用legacy hc假冒feet。gap角度不明的對照只作診斷，LF/CF/RF三錨點才採1ft來源檢查門檻。

PNC pilot只啟用官方來源已盤點的2026 configuration；historical geometry與其他球場留D3。整季generic與實際PNC場次為不同展示模式，PNC只能呈現venue_id=31的球；不能把客場球套PNC牆體。SVG與點、壘包、方向參考線及縮放使用相同feet座標框架。方向線是視覺參考，篩選與資料標籤仍用官方event-level direction。圖點並非保證物理落地位置，HR距離另標projected。來源／校準／缺值是source checks，球場對位與操作由使用者人工驗收。

## Batter Personal shared pitch dataset / independent filters（2026-12-04）

`GET /api/batters/personal/pitch-dataset?year=2026&batter_id=680779`（year 2021–2026，batter_id正整數，沿既有登入保護）回`batter-pitch-filter-v1`：`source_version/year/batter_id/data_through/columns/rows/panel_specs/availability`。rows為與columns對齊的columnar矩陣，每個原始regular-season pitch只傳一次；有缺座標的球仍保留在分母。身份為game_pk＋at_bat_number＋pitch_number＋batter，selected_key供圖點選取。panel_specs定義32種既有分組，每球panel_tags只存所屬tag，不複製完整點資料。判決、揮棒／揮空及zone flags沿既有batter_metric_contract／discipline_service計算；原`/personal/discipline`端點保留給其他消費者。

讀取器只讀本地母資料、評分及官方逐球方向，不在GET下載；16-entry LRU只存不可變JSON，回傳獨立解析物件。來源版本含母DuckDB、官方direction、Stuff／Location快取及WAL、Stuff模型metadata的mtime/size與公式版本。母資料不存在404，無該球員出賽回空rows＋32項specs。on_1b/2b/3b全有欄位時，null runner ID表示壘空；欄位不存在時base_state=null，不能假造壘空。沒有venue_id時availability=false，不拿home_team代替真實球場。

BatterPitchWorkspace在同一球員年度首次進Zone或Discipline時載入一次，兩頁及各自A/B直接共用記憶體rows；改篩選不再HTTP查詢。兩頁各自保留條件，首次比對把A深複製至B，修改B不更動A；關閉／重開比較保留B。換球員／年份重設條件、取消舊請求，generation guard排除晚到回應；5分鐘既有auto-refresh取得版本，失敗保留舊資料並顯示錯誤。離開頁面清理請求，無全域使用者資料快取。

同組OR、跨組AND，未選不限，日期含首尾；任意條件組比對按鈕開啟B編輯，再顯示A/B圖與摘要，不代表統計／因果檢定。共用DisciplineFiltersBar新增groups＋filters模式；其他既有消費者保留原props/v-model模式，尚未全面搬成新資料集。新組包含壘包、對戰投手（Batter語境）、捕手ID、場地、投手手別、打擊側、球數、Statcast zone、description判決、擊球型態、官方方向／交叉、launch_speed_angle六分類品質、球種及打席結果。場地與沒有官方逐球Timing標籤的功能顯示未接入；不以彙總比例當逐球標籤。

前端小圖指標沿既有panel分母，明細沿原表格分母（兩者既有NON_AB_EVENTS差異保留）；僅當前panel group建圖，明細展開才建立表格。表格使用與Python一致的binary float ties-to-even四捨五入；EV平均以補償加總降低誤差，與pandas未四捨五入值一致至浮點精度，但半位數邊界的最後0.1 mph可能不同，不能宣稱所有顯示字串逐字一致。影片只在選球後沿既有共用Dialog／Player解析，不預載全部影片。

### Zone Treemap context selection（2026-12-04）

Treemap可另選pitchHands R/L（有缺值時另列Unknown）；初始全含，空陣列明確為0球。以p_throws比對，不能用打擊側或缺值推定。這層與側欄母體AND，再與所選區塊AND；同步卡片／情境表／亮點與熱圖，圖上側欄母體保持。A/B手別陣列獨立，首次比較複製；四dimension切換保留手別，換球員年度重設。未傳pitchHands的共用Treemap消費者預設全含。

此為既有pitch-dataset上的前端互動，不新增API。四種dimension為pitch、count（投球前壞球－好球）、batted_direction（GB/FB/LD/PU × 官方Pull/Straight/Oppo）、quality（launch_speed_angle 1–6）。前兩者分母為全部側欄篩選投球，後兩者只計is_in_play BBE，未追蹤／缺分類保留Unknown區塊；不能把整季summary或圖上幾何角度冒充逐球官方方向。點選區塊或圖例再次點選清除，換dimension清除；側欄使該類歸零也清除。Treemap本身保留側欄母體，不因點選自我縮成單一區塊。

A/B各自保存dimension/key；首次比較複製A至B，後續互不更動。所選rows同步上方資訊卡與下方四組35欄情境表。上方欄位順序兩側共用，點表頭加入／移除，白名單去重最多6項，localStorage `petehub.zone.metrics.v1`只存欄位偏好，不存球員資料或篩選結果。儲存不可用時仍可操作；換球員／年度重設區塊選取但保留欄位偏好。原預設六項數值與既有pitchSummary一致。

AVG/OBP/SLG/OPS/BB%/K%只計選中投球內的終結打席（排除truncated_pa，按game/PA去重），不回填曾出現該類球的整打席。OBP=(H+BB+HBP)/(AB+BB+HBP+SF)，SLG=TB/AB。型態／品質率分母全部所選BBE；Hard-Hit沿is_hard_hit，完全無EV量測則缺值；六分類完全無來源則缺值。紀律延用共同flags；缺座標不當區外。沒有Medium/Soft閾值代理或官方進階summary反推。

StrikeZoneScatter的highlightedRows為可選raw-row identity Set；未傳入維持其他消費者行為。選中點後畫且明亮，其他點淡化，熱圖只使用所選subset；座標範圍與好球帶仍沿側欄母體。缺座標不畫在(0,0)，真實0保留；點球仍傳原始row給既有影片流程。無逐類影片預載或篩選HTTP。source-only Node計算／TypeScript檢查不等於瀏覽器速度或使用者操作驗收。

## Swing Path source replacement / Personal embedded profile（2026-12-03）

`GET /api/batters/lab/swing-path?year=2026&pitcher_hand=R`只讀本地分手別CSV，回球員×實際打擊側×球種列，competitive_swings為支持量。來源groupBy=api_pitch_type_group03必須產生api_pitch_type；CSV缺分組欄或身份重複拒絕。ideal_attack_angle_rate從0–1轉0–100，其餘角度/距離/棒速保留原單位。2021/22官方空檔顯示unavailable，不用其他年替代。先前新建stance入口/API已撤下，原始CSV留存。

Personal Batted Ball按鈕改頁內activeTab，不再以NuxtLink跳Lab；BatterBattedBallProfile為共享展示元件，embedded模式跟隨Personal的year/player且不改寫路由為Lab。Personal篩選改明確import以避免新增元件未載入；資料限制沿既有discipline契約，不把官方summary當逐球標籤。

## Batter Personal discipline filters（2026-12-03）

同日B2 v4再准入ISO/BABIP（本地terminal計數、不以rounded AVG/SLG求ISO、零分母null）、EV50（非短打BBE有限EV最高ceil(n/2)）、原始Hyper Speed及batter-relative Intercept X/Y均值。官方Squared-Up%/Blast%讀per_swing×100，先驗證competitiveSW=contact+whiffs及per_contact同分子；支持量為官方competitiveSW，不混本地SW。新增`swords`原生count，支持量1筆官方record；既有`swords_pct`保持未驗證分母停用。官方來源stale留數值但不可fit。2026為94/117可用概念，117增加1項Swords count，不是117個獨立進階量。來源與本地標籤在metric metadata明列，保留缺值及各自支持量。

2026-12-04 B2收尾：Regression v3新增六個整季local軸：swings／batted_balls（包含短打、事件分類支持量為pitches）、zone_swing_pct（本地幾何zone，支持量為該zone可定位球數）、rv_per_100_seen（known delta_run_exp球）、adjusted_rv_per_100_seen（observed RV減同context均值後加league均值，僅known-RV配對樣本）、avg_attack_direction（非短打出棒、已追蹤棒頭水平方向，native signed deg，並非擊球spray方向）。無Stuff+門檻；原Stuff/Timing篩選值不搬入整季。season_bat_speed保留alias_of:avg_bat_speed原因並不重複開軸，bat_speed_delta只允許player_window/player_pitch_type粒度，現player_season回incompatible_scope；不發布固定0。2026可用85／116概念，並非每年每人皆85欄。Bat Tracking參考snapshot與last_attempt加入來源fingerprint；已收但未准入的Squared-Up／Blast／Swords顯示missing＋明確理由，不再誤稱未收集。

同日修正Profile來源失效：batted_ball_signature納入current pointer、last_attempt及normalized snapshot；來源失敗後保留值並即時更新stale狀態。direction collector成功發布同步最後嘗試狀態；`--repair-state`只驗證既有manifest/hash/筆數/事件唯一及方向標籤後修正狀態，不下載、不改原始觀測或fetch time。

`GET /api/batters/personal/discipline`新增`pitcher_hand=All|R|L|R,L`及`batted_ball=All|GB|AIR|FB|LD|PU`（多值comma-separated）。同組OR、跨組AND，AIR展開FB+LD+PU，並與is_in_play交集；缺bb_type不假裝已分類。unsupported token422。預設All保留原行為，summary/location_points/panel_groups/detail tables同用filtered frame。既有stand/count/pitch/pitch_result/date繼續有效，共用DisciplineFiltersBar只增加extra-filters slot，不改其他消費者。

方向篩選另接受`Pull|Straight|Oppo`及`Pull GB|Straight GB|Oppo GB|Pull AIR|Straight AIR|Oppo AIR`，同組OR、Type／Direction／Cross三組之間AND。官方`statcast_search/csv`的`hfPull=Pull|Straightaway|Opposite`篩選匯出逐球集合，以game_pk＋at_bat_number＋pitch_number＋batter連回本地母資料，與本地bb_type交叉；不使用未校準hc分箱。來源保留分週raw gzip、hash、URL及date/year驗證，整年全部分段成功且無事件重疊才發布events.csv.gz。GET只讀本地，不下載。`charts.direction_available`告知UI是否已發布該年來源；未收集年份方向停用，切年清除方向選取；無標籤／無bb_type不硬補。2026已收集，2021–2025未收集。方向條件下meta.warnings附本地BBE標籤覆蓋數；整季Profile及Regression仍使用原官方整季比例，不因Personal篩選改寫。

Timing九類歷史版本f78390a即讀官方swing-timing-miss-distance彙總CSV，比例按n_swings加權，條件平均按n_swings×class rate加權。逐球matchup service計算棒速／whiff／角度等，沒有產生九類標籤；hc是擊球位置，intercept X/Y也不能在缺完整定義／時序下直接當作官方九類。Timing三組九選項仍disabled並說明來源限制。

## C2/C3 Batted Ball Profile（2026-12-03）

`GET /api/batters/lab/batted-ball?year=2026`只接受year2021–2026，未知條件422。每球員一列，含官方BBE／14個0–100比例、來源與本地BBE分類coverage；全部比例以ALL BBE為分母。正式方向用官方整季摘要，未校準hc方向只在local.research_direction_values作研究診斷，不冒充官方。無摘要年份僅發布完整local type比例，方向null。Regression的14個新軸同樣用官方BBE與source kind，缺值／stale不進fit，不下載或在切軸時重建來源。新表格是中性分布，不給好壞PR／熱圖；source-through未知仍null。

## Batter Regression B1–B4（2026-12-02，實作契約）

v2載入修復：聚合持久化至`data/Batter/regression_cache/{year}.json`，source signature及builder/上游程式內容fingerprint吻合才讀取，含schema驗證、原子發布與同process重建鎖。2026已預建，其餘年度首次／來源更新後仍可能重建。116目錄有65個軸有值，其餘8個既有其他scope欄位未接、20個計算未實作、7個官方來源未收集、16個spatial-cell不適用；B2未全數交付。UI預設只列可用欄位，可查看未開放原因。

`GET /api/batters/lab/regression?year=2026&mode=player_season`回`ResearchDataset`（research_workbench_v1）。只開2021–2026本地可用年度的player_season；未知參數、日期／對手／球種條件、其他mode回422。每位球員一列、轉隊合計；response帶全候選metric definitions、來源／scope／版本、支持量、所有canonical cells（含明示null），不回逐球列。候選但未收集／未實作欄位列出原因，不能進fit。來源fingerprint包含DB/WAL identity、官方expected摘要與Timing CSV內容hash及builder版本；快取有界、來源改變失效，切軸只用已載入資料。

父層負責資料載入、球員／隊伍／Minimum PA與搜尋研究樣本、Personal連結及query還原；共用`RegressionWorkbench.vue`接A1 dataset／loading／error／namespace／選取身份，發出run/select/invalidate/axes事件，不自行fetch或硬編碼打者／投手URL。fit沿用linearRegression.ts與Spearman，使用全部共同有效觀測，不使用PR、不取top200；只接受available有限值及非metadata欄位、至少3個完整案例且X/Y不同／非零變異。回報X/Y各有效N、共同N、排除狀態、r/ρ/R²/slope/intercept/雙尾p與單位，CI未實作即明示。選軸、範圍／研究樣本、資料版本或loading/error改變後舊fit失效。

Stuff與Timing保留現有API及研究問題；前端adapter只包裝原數字／支持量成相同ResearchDataset，不用新整季端點替代其篩選結果。Stuff保留分數band／反應曲線／個人連結；Timing保留原篩選與3D／球種矩陣。各消費者提供唯一chartNamespace，圖表另以Vue useId隔離實例。首版不開多元模型、ML或跨年度pooling。

## Batter expected stats repair（2026-12-02，覆蓋下方local-only缺值規則）

整季`GET /api/batters/leaderboard`及Personal Overview的xBA／xSLG／xwOBA優先使用Savant Expected Statistics整季摘要`est_ba/est_slg/est_woba`，以同year＋MLBAM player_id配對，正式保留官方修訂數字。其餘PA／actual stats維持本地統計；不能把舊季初CSV或逐球欄位不完整誤當球員沒有整季預期數據。無官方snapshot時才用原complete-local fallback，不補0或實際擊球值。

`BatterLeaderboardRow.expected_stats_source`為可null metadata object，含`kind=official_season_summary`、本次使用fields、year、source_url、snapshot_id、fetched_at、source_through（未提供則null）、official_pa、official_bbe、local_pa及pa_difference。此欄不是數值研究軸，不算新增進階數據。排行榜Contact顯示來源說明；Overview顯示來源警示。相同本地PA不保證官方修訂樣本相同；例如2026 Yordan官方691 PA、本地692 PA，差異明列，不偷偷改actual PA。

快取為`data/Batter/expected_stats/{year}.json`，同檔原子發布數值與manifest；原CSV按SHA256另存不可變檔。新stage=`batter_expected_stats`，沿既有daily pipeline的lock／heartbeat／retry／logs；官方請求`type=batter, year, min=1, csv=true`，只接受正確年度／身份／欄位，錯誤保留舊snapshot。讀頁、切軸不下載；檔案mtime/size讓reader與Overview快取失效。Freshness明列summary source-through未知，fetch time不當資料截點。這份整季來源不接任意日期／球種／對手split。

2026修復前465位Minimum PA=100打者中，xBA/xSLG各265位空值、xwOBA 8位；修復後三欄都0空值。真實來源／樣本差異／前後對帳見`data/sample/petehub_batter_expected_stats_repair_v1.json`。未將本次targeted來源修復標作C1完整收集完成。

## Batter A2–A4 · definition and payload repair（2026-12-02）

`GET /api/batters/leaderboard`補回服務早已計算、但response_model先前會濾掉的`avg_bat_speed`（mph）、`batting_run_value`（local RE24 runs，非官方BRV）、`sweet_spot_rate`（0–1，本地tracked-LA口徑）、`chase_rate`（0–1，Statcast zone口徑）。前端既有型別已有此四欄；沒有新增Regression HTTP端點。

打者事件分類共用`batter_metric_contract.py`。Whiff含foul_tip、missed_bunt、bunt_foul_tip與swinging_pitchout；Contact在此契約為Swings−Whiffs。短打辨識包含description、sac-bunt events與play text，競爭棒速門檻以完整球員球季非短打tracking swings的p10決定，再套球種／左右投打／Stuff條件。正式投手panel預設分類不變，打者panel透過明示flag builder套此契約。

Avg EV／Avg LA與球棒追蹤平均排除短打；Hard-Hit／Barrel以全部BBE為分母，source-supported EV／class數另留在axis_samples與盤點；完全沒有量測來源時為null。保留local tracked-LA SweetSpot口徑，不為對上截圖更改分子。xBA／xSLG遇必要BBE估計缺值、xwOBA遇eligible PA預期貢獻缺值時回null，不補0或改用實際擊球結果。xwOBAcon仍是接觸支持樣本的平均，不能冒充全PA xwOBA。

Timing官方3D summary維持官方支持母體；其Whiff與本地all-event Whiff分別登記，不能在不同swings支持量間硬對齊。A3離線產物在`data/research/batter_metric_inventory_v1/`：catalog、2021–2026 coverage與2026實際球員對帳；未把候選自動開放為Regression軸。完整限制與人工驗收見主文件第12–14節。

## Research Workbench v1 · A1（2026-12-02，契約已建立，端點尚未發布）

權威設計與範例見 `RESEARCH_WORKBENCH_ROADMAP.md` 第11節。後端 `app/api/schemas/research_workbench.py`、前端 `types/researchWorkbench.ts`；資料契約版本 `research_workbench_v1`。本段不代表新增可用路由；現有API消費者不變。

擬定 Batter endpoint：`GET /api/batters/lab/regression?year=2026&mode=player_season`。`year`映射`scope.season`，`mode`映射`scope.grain`。首版只開整季；未來`player_window`要求同年有序`start_date/end_date`，`player_pitch_type`要求每列pitch_type及相容來源。額外條件須由adapter白名單映射到canonical `scope.filters`；未知條件、非法日期、未實作模式回422，不靜默忽略。合法模式下不相容summary欄位回`incompatible_scope/null`與原因。B2實作服務／快取，不能在切軸或GET中下載來源、訓練或回傳全季逐球列。

Response為`ResearchDataset`：`contract_version/purpose/dataset_version/scope_id/scope/sources/metrics/rows/warnings`。scope固定role、season、grain、日期與條件；來源scope必須吻合非null數值。metrics帶canonical key、aliases、單位scale、公式／分子分母、aggregation、grain、filter capability、sample門檻、來源／版本與lineage。rows以球員／模式唯一，轉隊合計；每個key都回`{value,status,supported_n,reason}`，不漏欄、不補零。

單位：百分比明列`percent_100`或`fraction_1`；xwOBA用native，不當機率；IP數值為outs/3。available必須有足夠已知支持；limited/stale只作首版參考，missing/not_collected/incompatible_scope必須null。所有非available需reason；NaN/Infinity不合法。空資料回rows=[]與原因，不偽造觀測。

Pitcher保留現有`GET /api/pitchers/metric-explorer?year=2026`及其舊response；E2透過adapter轉成共用型別，若需wire升版須另明列兼容方式。A1沒有把舊服務直接改成新response。

Workbench只接資料與狀態，不自行fetch。`run`事件帶`ResearchFitRequest`（dataset_version、scope_id、x_key、y_key、完整observation_ids、ols、equal_observation）；`select`帶observationId，父層負責Personal路由；`invalidate`清除失效結果。B1實作complete-case／全樣本fit與結果顯示；F區擴多元，G區另定預測task/job API。本版run事件不是HTTP訓練端點。

## Pitcher feature study v1（2026-11-25，最新實驗結果）

`frontend/data/pitcherDecisionPlan.json.featureStudy`由`data/sample/petehub_pitcher_feature_study_v1.json`匯出，非新增HTTP API。包含protocol、lineage、funnel、representation_selection、representations、analysis、learning、development、adoption、fit_counts及資格旗標。權威tracker為113/134，workflow_replan.planning_only=false、execution_started=true、execution_stage=21_completed、next=22.1；21父項與21.1–21.6 done，22+未執行。下方planning-only／106/134為原規劃歷史。

funnel為21.1歷史拆帳，兩角色都讀原S2 replay，RP不等於當前S0基準；其captured不能與analysis.primary的REG_P0 early_captured混接。實際21.4／21.5政策對照為SP S2／RP S0，2024全stream原P0重現測試通過。凍結歷史artifact保留，發布時明列此來源限制。

任務保持原20.5同案例未來SP20／RP5顆實體球研究球質水準，未來窗至少80%有效量測，low_event≤−5；缺窗、換下、量測不足為unknown，非負例。SP全群／RP short_profile全phase為主要母體，模型訓練仍全角色。此代理量預測不等生理疲勞、下一PA失分或換投收益。原始B雖不輸入學得分數，標籤及過去支持仍依凍結研究量測，不能聲稱已脫離教師分數。

表示共同13數值（球數／BF、休息／三日／賽季負荷／年齡、局／分差、量測數／來源年齡／coverage）＋5類別；A加8摘要共21，B加30量測共43，C共51，完整ARCH SP87／RP75＋9類別。十量測是球速、轉速、pfx_x/z、延伸、release_pos_x/z、arm_angle、plate_x、plate_z_norm；當下／固定開場／嚴格過去年底exact type reference，invalid／不足支持保留缺值。原始type權重以開場配球固定，只在已量測type內正規化並獨立保留coverage；與舊Plus合成規則的差異見protocol，不把這一有限B等同所有物理表示。A不把Q=observed−expected三者同時輸入。

預處理／fit／校準沿過去段，原監測及標籤身份保持；三表示固定HGB容量。2022／23為已用開發，選擇guard先於2024新診斷，2024早有歷史暴露，2025未讀。精簡採用需兩開發折RMSE≤ARCH×1.005、98.75%比賽×投手Poisson1000次相對MSE差上界≤0.010025、斜率0.8–1.2與支持；C另需對A改善≥1%且區間上界<0。區間不含全部模型／上游重擬合。兩角色選ARCH，原SP S2／RP S0與19 R0保留。

固定表示後政策只改一個因素：P0連續兩次／once-per-appearance／解除需兩低／冷卻>2teamPA；P1只在有效解除後可rearm，未知／跨半局不算解除；P2只改current-high且最近三次取二，仍once。各分支／政策只在過去cal從q=.02/.05/.1選最大合格值，提醒率預算為原P0 q=.1的每百登板數＋0.5，不代表未來提醒數完全一致。CLF只一個L2 logistic C=.1，同表示，train-only中位補值／missing indicators／標準化／OHE，cal sigmoid，fallback明列。REG機率校準用於Brier，AP基線使用原生負回歸分數，避免constant校準改變排序比較。

analysis.primary：alerts／unknown_alerts為次數，PPV僅observed_alerts分母；early_captured／clean_low_events為未先低球質的提前捕捉事件。八主要比較採99.375%固定模型群聚區間，兩開發折提前捕捉增量≥2pp且下界>0，PPV不降超2pp、每百登板誤報及提醒不增超0.5、未知比例不增超5pp、可觀測提醒≥30及事件支持。分類另需提前子集AP相對增益≥5%且下界>0、Brier不劣及ECE≤.03，不得用單年較高PPV取代。全部新政策與分類未採用；automatic_alerts、recommendation_allowed、independent_holdout與causal_efficacy_passed等為false。

learning為選擇後固定ARCH容量25／50／100%原fitrows、同較晚cal的未校準RMSE描述，selection_used=false。18表示＋6分類＋8學習擬合，probability_calibration另12。data/research/pitcher_feature_study_v1/包含來源442hash、協定／fit前增補／guard、模型／逐PA ledger／audit／manifest；稽核546,880列身份、標籤與raw時點。封存後禁止原地覆寫。handoff22只給契約，尚非22推論套件：下一完整血緣、同一as-of builder、批次／逐球一致、新投手／缺量測與年度更新；不能以21 done開產品預警或跳過23驗證。

## Pitcher feature-review planning revision（2026-11-25，最新）

`pitcherDecisionPlan.json.project.workflow_replan.version=pitcher_feature_review_plan_v1`，新增feature_review規劃metadata：representations、comparisons、source_layers、rollback_if與stop。previous_version保留pitcher_next_route_plan_v1，stages／編號／106/134／全部status維持；planning_only=true、execution_started=false、next=21.1。本輪不是新分數、重訓或採用結果，不更動原staminaBridge／staminaReview或正式Plus。

未執行21的順序改為21.1特徵血緣／代數重複／同源燈與漏斗，21.2時間／年度／表示比較協定，21.3固定任務與共同基準比較A摘要／B原始／C混合，21.4先固定表示再有限比較規則與一種風險分類，21.5裁決，21.6分層保留／停止。21.4改依賴21.3，避免一次更動表示／規則／目標。原完整模型僅凍結參照，不以相關／VIF／分裂次數自動刪欄，未知／支持旗標不可隨意省略。

若稽核確認上游洩漏、定義或尺度錯誤，才阻斷受影響新分支、另版修復最早來源（可能是Slice7或20.2／20.3）並重驗；相關及衍生重複不自動等於錯誤，不授權重訓正式Plus。本輪0新fit／回測，2025不開封，警示與推薦仍關閉。

22.1與22.3補血緣、上游版本及推論／標籤依賴分離；23.1與23.2補特徵選擇凍結及研究代理量限制。22.5／23.2／23.3里程碑及24–28範圍維持。source-only規劃更新由plan_pitcher_feature_review.py發布，舊規劃留版；UI文字同步不代表人工驗收。

## Pitcher next-route planning contract（2026-11-23，最新）

新增`pitcherDecisionPlan.json.project.workflow_replan`規劃metadata，version=`pitcher_next_route_plan_v1`：planning_only=true、execution_started=false、next=21.1，stages／previous_to_current／staged_gates／rollback／test_policy明列。不新增分數、HTTP API或模型採用結果；原staminaBridge／staminaReview凍結不改，其handoff21／22等編號是當時語意，現行映射以workflow_replan為準。

新21問題拆解／有限規則及同特徵風險比較；22完整推論鏈與批次／逐球一致性，22.5交可套新資料研究套件；23.2同入口validation，23.3合資格一次test或明示未執行；原21畫面移24，原22收益移25，原24歷史移26、原25前瞻移27、原26其他移28。原23擴為四子項的預測validation/test，移除對收益實驗完成的依賴，預測驗證不必等收益成功。

完成106/134，新增拆分17項不增加完成數；完成至20.7的slice物件及429個凍結研究／來源檔原樣保留，其他專案不變。這是流程退回問題拆解，未退回舊模型權重或低SMD版；原19 R0、SP S2／RP S0有限研究候選、Q／Physical觀測、Command灰燈、警示／推薦關閉都維持。2025未開封，21–27未執行，28deferred。

規劃器plan_pitcher_next_route.py只在舊117版且新項未執行時遷移；重複執行當版為唯讀，已開新項拒絕覆寫。權威tracker再由export_pitcher_decision_plan.py與sync_project_tracker.py產生文件／前端快照。新metadata僅驅動`/lab/decision-support#next-roadmap`規劃展示，UI pending_user，不代表模型或畫面驗證。

## Pitcher Stamina review20.6–20.7 snapshot（2026-11-23，最新）

新增build-time `pitcherDecisionPlan.json.staminaReview`，來源`petehub_pitcher_stamina_bridge_review_v1.json`，完整研究`data/research/pitcher_stamina_bridge_review_v1/`。原staminaBridge凍結不變，內部pending保留20.5歷史語意；目前狀態以review.adoption為準。入口`/lab/decision-support#stamina-review`，UI pending_user。不新增HTTP API／訓練或產品警示，20.6–7研究交付完成不等於正式晉升。

同端點：未來SP20／RP5實投完整窗口、≥80%有效、未來開始嚴格晚於anchor、完成在game close／8h內，沿20.5基準且水準≤−5作事件。主要AP／捕捉使用原不重疊monitor與domain；all-PA labels僅為提醒自己anchor的PPV重建，不把重疊PA當獨立樣本。提前子集current bridge_observed已知且>−5；early capture另外要求activation_clean。future_known=false時future_level與future_low保持null；離場／短登板不是負例。

閾值：原晚校準partition、全部合格PA模型預測最低10%，含未來未知，逐年／角色／variant凍結；O/Q/P/C只用已知觀測分位，其eligible_n與all_calibration_pa不同，不能假裝相同全PA預算。兩相鄰同半局高訊號啟動／兩有效非高解除、最多一登板一次、隊伍冷卻>2PA；先完整角色回放再篩short_profile等群組，早局保留。源缺失／domain／半局／身份／PA不相鄰重置，unknown_reset與released分開，重置不推定恢復。

replay以decision_id對回labels原game_pk／team_id／appearance_id／outgoing_pitcher_id／anchor_at；列high／eligible／emitted／active／released／structural_reset／unknown_reset／activation_at／activation_clean。active與emitted不可混用；事件捕捉在同一monitor anchor看active，不以較早警示配不同預測終點。啟動到未來窗第一球、monitor到第一球、到完成的等待時間分列描述；秒數不等於已驗證提前價值或實際生理起點。

folds.primary為SP全體／短RP全phase的提醒、未知、可觀測PPV、同端點事件／提前捕捉、解除／重置與延遲分布；diagnostics另列全角色、早局、短prefix、長RP、局中／跨局。early_comparison為原S2對S0的AP／提前捕捉率差，四主要指標98.75%比賽×投手Poisson500次固定模型區間；不是完整重擬合、獨立測試或因果區間。quality_increment另列S2對S1，避免把組合增益都算在當下Quality。

adoption.roles：SP research_predictor=S2、RP=S0；兩角色early_warning_supported=false、alert_product_enabled=false、independent_holdout_passed=false。channels：SP trait_expected_bundle僅有限研究預測；RP trait及兩角色Quality／Physical僅觀測監測；Command預設實驗灰燈。獨立trait貢獻未證，任何缺支持仍null／灰燈，不用100，不做合成體力。old19_run_predictor=R0；formal_stamina_replaced／physiological_calibration_passed／causal_efficacy_passed／recommendation_allowed／test2025_outcomes_examined均false。

handoff_contract.json為21的版本／身份／尺度／known／source age／不確定性契約：measurement_version與review version分開，Q/C是偏離研究點、P是研究100尺度幾何穩定，不是正式Plus／生理體力；SE與reliability仍有原20.5限制。下一步只允許研究展示，未執行21或22；收益要另外滿足可用性與因果支持，2025仍封存。本輪0新模型fit，334個既有凍結檔案未改。

## Pitcher Stamina bridge20.1–20.5 snapshot（2026-11-23）

新增build-time `pitcherDecisionPlan.json.staminaBridge`，來源`data/sample/petehub_pitcher_stamina_bridge_v1.json`；完整研究在`data/research/pitcher_stamina_bridge_v1/`，入口`/lab/decision-support#stamina-bridge`。不新增HTTP訓練端點；原batteryIntegration／Clarification與正式Stamina服務保持凍結。20.1–5交付，20.6預警與20.7採用尚未開始。

時間：當年研究量測模型與最多兩過去季已結束登板reference；2021 H2使用7/1前模型，2022–24以開季前模型重測過去／當年同版本。EB、trait／spline、Physical robust尺度只fit reference。2021以前履歷無來源，單／部分季trait=`one_or_partial_season_provisional`，兩過去季另標。研究Plus、精確球種固定mix及RP5球擴充與正式成品不同，不稱正式Stamina數值重現。

逐PA保留原decision_id／appearance_id／outgoing_pitcher_id／anchor_at及原y_run。新`bridge_*`白名單在`pitcher_stamina_bridge.py`：CURVE預期球質水準／population／trait slope（SP每20／RP每5球的研究Plus變化）、trait支持與known；QUALITY為當窗觀測減個人預期（研究Plus點）；PHYSICAL為六幾何漂移按過去同workload固定mix尺度標準化後的研究100尺度及分量；COMMAND為當窗Location值減其獨立預期（研究Plus點），不是捕手目標誤差。三者不可直接平均為體力或正式綜合Plus。各有known、coverage、條件近似SE與heuristic reliability；未知值null，known=0。缺球種不重新正規化mix，最低mix .8、Physical組件權重覆蓋 .75；SE沒有包含估計曲線／trait／early baseline不確定性，不能當經校準的機率。

`available_at_bridge`嚴格早於anchor，`bridge_prefix_pos`記錄同時點最後可用實投，`bridge_age_minutes`為來源年齡；新的reference cutoff另列`bridge_reference_at`。SP前20球／晚窗至少15、RP前5／晚窗至少5才有prefix，最少精確球種開局3／2球供Physical；當前窗口是固定workload bucket中最近合格prefix，非全場最後成品。來源無效量測排除，整體原始實投位置不刪。Primary評估另限開場8h與曲線支持：SP當前35–80球／RP10–55球。

未來目標`bridge_target`為接下來SP20／RP5顆實投的研究Stuff減開季前同人精確球種平均（歷史≥20有效球），完整物理窗且≥80%有效、future_start>anchor、future_end<=game_closed與anchor+8h。不是後窗減前窗。`bridge_monitor`依過去球數每增加一窗取首PA；是否有未來標籤不參與監測選擇。未來／target／預測欄位禁止作模型輸入。模型fit全角色；主要SP全體、RP固定short_profile全phase，extended／全RP僅描述。所有缺未來、被換下及量測不足保持未知，不是負例或反事實。

摘要measurement含各年／角色／主要與全體分母、Q/P/C與trait coverage、條件SE／權重、獨立窗口重複性。folds為S0／S1／S2／S2P／S2C／S2PC同案例RMSE（研究Plus點，低為佳）、校準斜率、配對相對MSE／RMSE及區間；六主要比較Bonferroni99.1667%，診斷95%，固定模型比賽×投手Poisson500次，非全重擬合或因果不確定性。development先凍結，再看已暴露2024，不能據診斷回頭採用。36新回歸模型，不將原19失分Brier與新任務RMSE直接相比。

本輪SP S2對S0通過兩開發折，RP未過；Physical／Command額外比較均未過。改善主要來自trait／預期曲線，沒有證明當場疲勞偵測。`adoption_pending=20.7`、`warning_evaluation_pending=20.6`、old19_retained=R0；formal_stamina_replaced／physiological_calibration_passed／causal_efficacy_passed／recommendation_allowed／test2025_outcomes_examined均false。UI pending_user。

## Pitcher Battery19.7–19.9 clarification snapshot（2026-11-23）

新增build-time `pitcherDecisionPlan.json.batteryClarification`，來源`petehub_pitcher_battery_clarification_v1.json`，完整資料`pitcher_battery_clarification_v1/`。不是替換原batteryIntegration、不是HTTP訓練端點或正式預警模型。研究頁`#battery-integration`下展開`#battery-clarification`，UI pending_user。

19.7資料在原decision_id／appearance_id／anchor保留opening_level／opening_ceiling、opening_fast_fraction／opening_chronic_units、inherited_fast_fraction／ingame_fast_fraction、inherited_chronic_units／ingame_chronic_units、net_level_change／elapsed_appearance_hours。承接與本場分量採原18相同時間衰減與每球1單位，總量符合原19；未知整組null，不以0表示沒疲勞。模型百分比不是生理百分比。

19.8品質任務與19失分任務分開。監測只依過去球數、至少10顆後每增加>=10顆取首PA截點；前／後各10顆實際球、各>=8有效、進場前相同精確球種與量測模型>=20球參考，研究量測訓練截止早於entry。future_started_at>anchor、prior_available_at<anchor、future_available_at<=game_closed_at且<=anchor+8h。標籤為後窗減前窗<=−5研究Plus點，Stuff與Location各自固定；缺前窗／不完整未來窗／量測不足皆未知。未來窗與y_*不可作特徵。前窗共用會混入回歸均值，Location+代理變化不可直接當疲勞真值。

摘要run提供顯式分解對原19 R2相同失分母體的差異；quality涵蓋原全部角色監測（不只舊局中short RP）、B負荷、O觀測、OB觀測＋體力的Brier、固定模型群聚區間、可觀測性與研究訊號負擔。四個角色×品質主要比較98.75%區間，兩失分比較97.5%，非獨立新測試或完整重擬合不確定性。forecast_to_measurement_seconds只是正確已觀測訊號到未來窗口完成的延遲，不等於實證提前價值。

roles為原18首十球Stuff目標的同投手年內置中描述關聯，不是年齡／容量／恢復速率估計；measurement_coupling為事後代數／回歸均值描述，未拿來重新選目標。42次固定HGB、全部development_support=false；old19_selection_unchanged=true、physiological_calibration_passed=false、recommendation_allowed=false、test2025_outcomes_examined=false，20／21未開始。

## Pitcher Battery19 prediction integration snapshot（2026-11-23）

Build-time `pitcherDecisionPlan.json.batteryIntegration`來自`petehub_pitcher_battery_integration_v1.json`；完整資料在`pitcher_battery_integration_v1/`。不新增HTTP API、瀏覽器訓練或即時推薦。研究入口`/lab/decision-support#battery-integration`，原batteryPrototype／batteryRevision保持各自版本。

19主任務是原15.5實際續投可觀測下一PA是否失分；SP原主要母體、RP局中short_profile，未知結果不補0，不能當所有後援／被換下者反事實。新前綴帳本以decision_id／game_pk／appearance_id／outgoing_pitcher_id／anchor_at識別；battery_feature_at等於錨點，battery_latest_input_at及battery_capacity_at嚴格早於錨點。每球成本與容量規則沿18倍率1；RAW／CAP／STATE白名單見`app/services/pitcher_battery_integration.py`。容量entry-frozen，逐PA負荷只含嚴格過去實際投球，暖機／來源不明保持null並標reason。

摘要coverage提供各年度／角色全部、主要、可觀測及體力已知分母；folds提供R0／R1／Rcap／R2 Brier、ECE與配對相對誤差區間，負值較好，百分比不是勝率收益。閾值來自過去晚校準全部截點90分位，相同10%高風險截點預算不等於相同持續警示數。警示ledger保留anchor、prediction、threshold、emitted、primary、狀態、觀測／未知；PPV僅該PA可觀測標籤。比賽×投手Poisson500次為固定模型區間，主要兩角色97.5%、描述分解95%，不含重新擬合或因果不確定性。

decisions兩角色均adopted=R0，predictive_battery_passed=false、independent_holdout_passed=false、causal_efficacy_passed=false、recommendation_allowed=false、test2025_outcomes_examined=false；研究交付完成不覆寫增益旗標。model_fits=18為新HGB，24組舊base/full PA/run預測及6個R0警示回放重現。UI仍pending_user，20／21未執行。structural_feature_usage僅樹節點分裂次數，不是特徵重要性或因果效應。

## Pitcher Battery18.6–18.8 versioned research snapshot（2026-11-23）

Build-time `frontend/data/pitcherDecisionPlan.json.batteryRevision`來自`data/sample/petehub_pitcher_battery_revision_v1.json`，不新增API或瀏覽器訓練。保留原`batteryPrototype`及`batteryFoundation`；v0／foundation凍結資料不改版。完整玩家資產`/research/pitcher-battery-v2/2024/{pitcher_id}.json`，version=`pitcher_battery_revision_v1`，需同時核對year／pitcher_id／version，request ticket阻擋過期回覆；相同6固定ID示例內嵌，其餘855人名單資產可由builder重建，不視為摘要repo內全量已提交。

BatteryRow身分／時間／nullable開場退場延續v0；新增capacity_units／capacity_source／capacity_support、usage_proxy、long_SP_n_observed、career_evidence_status、opening_readiness等。v1每顆記錄投球固定1負荷單位，fast／chronic為負荷記憶，budget欄僅相容傳輸容量緩衝，不能顯示為真實最大球數；v0舊欄仍為原點數。未知沿用同案例遮罩而非0，不能跨未知連曲線；前場退場v0值不混入v1。

calibration提供選定倍率、24次固定投影、2021–23候選選擇與2024已暴露描述診斷；倍率1未變，calibrated=false，predictive_validation_passed／strategy_efficacy_passed／recommendation_allowed均false，test2025_outcomes_examined=false、ui_acceptance=pending_user。比較表共同樣本及分母固定，MSE單位研究Plus點平方，群聚區間為固定投影比賽×投手Poisson重加權，非生理／因果區間。19未執行，xWPA/xRE24與實戰收益不可由此推論。

## Decision Support16.4–16.7名義策略診斷（2026-11-21）

Build-time新增`formalEvaluation`，來源`petehub_pitcher_decision_formal_evaluation_v1.json`。包含四年`coverage`、三年前推`fits/folds`、既有HGB風險強基準`strong_baseline_comparison`、單次換投價值偏移`replacement_sensitivity`及資格旗標。16.4–16.7與16主項研究工作完成56/62，17–21planned。`formal_efficacy_passed/slice17_entry_allowed/recommendation_allowed=false`，2025封存。原`formalReviewStart`和`exploratoryReplay`保留各自交付快照。

主要母體為SP全部及RP局中short_profile；共同支持依過去cell、e∈[.05,.95]、觀測機率>=.1及至少2個支持人選。比較單個index干預後沿自然歷史調度到半局末，非16.3留局末模擬或整場反事實部署。聯合行動機率包含續投、e*m*c池內及e*(1-m)池外殘餘。候選Q用自身能力／負荷與休息；原確認實際可用性／多燈價值策略未識別。

`policy_values`按policy／metric存Direct、SNIPS、DR對續投之差，200次game×outgoing-pitcher固定nuisance百分位95%區間、權重分布及caps10/20/50。WPA為勝率原單位、UI乘100顯示pp，RE24為分。`coach_comparison`為風險策略減歷史調度機制，`balance`有相同目標母體的overlap/IPW SMD、ESS及門檻。權重與原始模型估計異同是診斷，不以Direct窄區間作效益晉升。

風險／球數／LI的`warnings`使用同可觀測原投手PA的AUC、各自提醒負擔、早局與未知。`strong_baseline_comparison`另外比較原HGBbase/full的完整角色已知母體，附精確n及配對Brier區間。共同殘差平移和replacement差值情境均非正式未觀測混雜界。HTTP API未新增，畫面使用者驗收。

## Decision Support正式16主項啟動（2026-11-21，歷史版本）

Build-time snapshot新增`formalReviewStart`，來源`petehub_pitcher_decision_formal_start_v1.json`。包含2024共同截點、可觀測半局結果、留第一投手actor相容與後續actor變動的計數、role／phase分組及先前範圍診斷。16.4為in_progress，16.5–16.7為planned，進度51/62。實際半局結果存在`decision_formal_review_v1/actual_half_endpoints_2024.parquet`，只能在`half_end_at`後用作標籤。其後續策略為實際教練行為，正式效益估計仍在準備。沒有新增HTTP endpoint。

## Decision Support16.1–16.3探索回測（2026-11-21，歷史版本）

Build-time新增`exploratoryReplay`，來源`petehub_pitcher_decision_exploratory_v1.json`。不新增HTTP API。`replay`列2022–24同隊跨SP／RP冷卻回放、各角色提醒／早局／未知／同邊界與提前對應；不是正式多燈換投建議或正確率。`caseFlow`為固定MD5前32場全部共同截點，不依實際行動／收益挑場；`candidateCoverage`含名義人選列、自身歷史及逐欄coverage，當場候補live欄位NaN。`bridgeValidation/selection`六個共同截點actual-actor前推模型（base/rich），排序只2022/23，2024重用診斷。

`scenarios`下一完整organic PA／固定半局兩終點獨立：兩方案選定投手留半局、均勻名義RP池、256共同路徑、MAX32PA。`pa/half_supported`要求own-history／訓練人選群支持、無外推／截尾且最大缺轉移機率<=.01；灰點數值仍可診斷，不視為支持。第三出局後殘壘必須轉終止post_base=0。首PA可用現任live／自身候補近期閉合歷史，後續base清live，更新模擬球數及訓練局中休息；前三棒過去棒次預測後回過去聯盟先驗。未含IBB／獨立跑者事件／後續換投／長期成本，非原15.4後續行為策略。點`*_mc95_*`只含配對模擬誤差，`scenarios.*.wpa.interval`為支持案例均值的比賽群聚描述區間，不是因果收益。`sensitivity`在兩側共同支持案例計方向改變，分母不可混用或加總重疊點。

`timeline`32場沿官方歷史的凍結WE／WPA；`phase=anchor`為共同截點（重算WE、預定打者），`before/after`為事後實際局面。新增`shadowWarnings`與`scenarios`，舊`researchPoints`契約留版。黃色提醒與藍色實際換投分軌；提醒以decisionId選anchor，避免與上一PA after同x誤選。元件SVG clip／title ID每實例唯一，未知曲線保留缺口。

正式效益`formal_efficacy_passed=false`、`recommendation_allowed=false`、`individual_ranking_allowed=false`、`test2025_outcomes_examined=false`；原15.4資格與SMD未變、SNIPS／DR未估。進度51/58、16父項in_progress、16.1–3done、17–21planned。UI驗收使用者本人執行。

## Decision Support 15.5.1–15.5.4 PE與有限預測修訂（2026-11-21，最新）

新增build-time `peRevision`，來源`petehub_pitcher_decision_pe_revision_v1.json`，獨立於`entryReview`、`rpTargetResearch`及舊模型／燈號。`coverage`四年角色分母／欄位支持／打線預測身分吻合盤點，`folds`三年×兩角色的`pa/run/warnings/paired_binary_reference`，`selection`、`primary2024`、`balance_reference`及`methodNotes`留版。新增15.5.1–4四子項，完成48/55；16加15.5.4依賴但仍planned，2025封存。0正式推薦、未估策略收益、不新增HTTP API或線上訓練。

`decision_pe_features_v1`從原546880共同截點取得特徵。PA版PE代理採固定事件權重single-.88/double-1.25/triple-1.58/HR-2.03/walk-.69/HBP-.72，出局+.5（sac_fly例外），最後一球前count貢獻.5*sign(S-B)、已知EV≥95為-.5／≤80為+.5。揮空獨立特徵，不把逐球與打席分數重複加總；這是PA適配，不是論文精確重現或生理疲勞。無接觸EV貢獻0，接觸缺EV未知。最近1/2/3完整PA、3PA分數斜率，缺值打斷窗口；部分累積附known coverage。近期強擊球率以PA為分母、無接觸0／接觸缺EV未知；好球份額只計明列的strike/ball描述，不把fair inplay當好球。所有prefix嚴格早於anchor。

FF只取四縫線，最後已完成PA FF均值減已觀測prefix均值，未用全場最後平均。個人PE及FF參考各取同pitcher/role進場前最近50筆合格PA，至少10才有均值，保留entry reference time及支持量；新PE參考未宣稱為BF條件生理模型，既有球數／角色正常過程殘差仍在共同基準。

預定下一至三棒由全部已完成官方PA依九棒次循環、各slot最近已出現球員推估，零球及IBB同樣占棒次；首輪未看過的棒次身分未知。未讀事後首發表、實際下一PA打者或未來代打；forecast id只作歷史先驗查詢及事後吻合盤點，不直接作類別predictor、不按吻合篩樣本。打者九結果歷史只在anchor前ASOF，收縮20到前一UTC日已完成PA的聯盟先驗；沒有日參考時Laplace1均勻未資訊先驗，不能叫觀測值。未知身分／無自身歷史有獨立lineup_status。D是負荷／恢復，預定下一打者／相性另列，舊15.4字典錯誤不改其hash。

主要標籤`y_pa`為原投手下一完整自然PA的九類結果；輔助`y_run`為該PA開始到結束期間是否失分，不是anchor至半局終點。需要actual single physical actor=outgoing、未當下換投、PA start≥anchor、完整結束≤game close、organic及有效比分增量；當下換下／時鐘或actor不合仍NaN，不接接任結果。實際下一打者及future score只用於標籤／診斷，不入predictor。

`decision_pe_models_v1/protocol.json`在擬合前凍結資料hash、特徵群、五個主設定與兩個輔助設定、模型／切分／排名／提醒規則。每role/year都由全部共同邊界按整場game-close前80%／late20%切分，跨界場排除，再取有標籤的fit/cal；fit超過60000時固定自然抽樣，同fold所有設定／任務用相同fit。補值、缺值旗標及尺度只fit學習資料；HGB原生缺值。晚期校準只用disjoint observed cal的溫度[.5,3]，沒有oversampling。

固定模型：HGB 7葉60迭代minleaf200/L2=10/lr.05；正則化線性SGD log_loss/L2 alpha.001/100iter/average；RF100棵depth8/minleaf100/maxfeatures.7。主PA：hgb_base、hgb_pe、hgb_full、linear_full、rf_full；HGB為特徵消融，三種完整設定同完整特徵比較演算法。輔助run僅hgb_base/full。兩角色×三年×(5+2)=42個擬合，非42個獨立驗證。完整群同時增加個人參考與預定打線，無法只憑總增益歸因單一欄位。

主要驗證母體固定SP全部及RP局中short_profile。2022/23按預測失敗fold數→平均九類LL→固定設定順序排序，該fold條件為對hgb_base配對LL之game×pitcher300次探索性95%區間upper<0、非出局ECE≤.03且無fit警告；排名可有winner但沒有支持。selection/confirmation_guard凍結後才產生2024模型／機率。2024已用過，僅診斷，2025維持封存。區間條件於固定模型及已觀測結果，不含重訓、不解MNAR或反事實、不保多重比較。九類LL、非出局Brier／AUC與輔助run Brier／AP各用同任務比較，不能跨標籤評輸贏。

研究風險提醒只用輔助run模型：過去全部late-cal邊界（包括標籤未知者）的已校準風險90百分位當cut；同半局／同登板連續兩個完整PA邊界、一登板最多一次、角色流內同隊2PA冷卻。這是SP/RP各自回放，未整合跨角色全域策略。首三局保留盤點，不用最終登板長度或五局門檻篩掉早期案例。所有score先出再對actual change／future labels盤點；未知後續不算誤報。提醒母體為角色全部邊界，RP主要預測母體為局中短型，分母不同。配對只涵蓋既有合法母體的實際換投，same-boundary與提前1–2PA且600秒內分開，吻合不代表正確、全事件召回或策略收益。

RP`paired_binary_reference`另在新舊均有原投手標籤的同一paired monitoring案例，比較原15.3二元機率與新九類推導的非出局機率；驗證樣本相同，訓練樣本／任務不同，不是純learner消融。原十球任務保留原產物，不入新排名。沒有重訓行動傾向／重算權重，`balance_reference`逐值承接15.4，預測支持不代表SMD改善或取得16資格。

## Decision Support 15.4 凍結前推與16資格（2026-11-21，歷史版本）

欄位勘誤（競賽PDF參考評估時補記）：既有四群D是負荷／恢復壓力，並非下一打者；相性與預定下一打者為另一資訊群。以下及凍結15.4 source／protocol內「下一打者D」文字對應有誤，原研究產物留版不改hash。共同截點已有load_relative等負荷特徵，待補的是四群顏色／持續性／價值的整合覆核及獨立的下一打者時點安全重建；9項SMD未通過的固定數值結果不變。

新增build-time `entryReview`，來源`petehub_pitcher_decision_entry_review_v1.json`／`decision_entry_review_v1/`。包含flow、9個primary_folds、72個balance_results、6個targets、12個flows、qualifications、barriers、strategy_contract、methodNotes。72是固定3年×(SP兩phase×2scheme＋RP兩phase×5subset×2scheme)的診斷列，不是新模型；new_models=0。44/51研究交付，16–21仍planned，slice16_entry_allowed=false；2025封存，不改原PA／xWPA／候選／燈號／推薦，不新增API／線上訓練。

協定在本輪重算前凍結source與17個既有manifest，1546份既有產物核對保留。SP固定15.2 hgb_full、全部SP，局間／局中分開；RP固定15.3 history_enriched、主要局中short_profile，其他既定subset敏感度。主要overlap及次要IPW(.05,.95)分開，豐富平衡基準不刪欄；沿既有SMD≤.1、兩臂ESS≥500、ECE≤.03且無fit warning，各主要phase的2022/23開發與2024診斷都須過。9個主要phase/year門檻全未過SMD，不能按2024挑一個較好的subset救援。2024早已看過、15.3亦曾修正事件映射，這輪不是獨立確認。

review_ledger逐點保存決策身分、固定母體、past_cell_support、initial_support、annual/development comparison資格、review_eligible及互斥review_rejection。initial_support只用當時母體、過去分格及有效機率；實際行動、未來Y／是否觀測不入選取。年度資格與review_rejection是事後研究稽核，不能作歷史時點可知訊號、觸發器或宣稱歷史預警回放。414962個前推邊界有318669個初步支持，研究／實作資格通過0；不是318669個可用建議。

RP主要兩任務×三年，各自對同一已觀測案例與自己的過去訓練常數比較Brier差，300次獨立抽game與pitcher再相乘權重的pigeonhole探索性95%百分位區間。六個區間均跨0。僅條件於已觀測結果、固定模型，不含重訓不確定性、不解決MNAR或反事實識別，不作多重比較保證。缺失原因、覆蓋、g≥.1加權／最壞界限／odds情境另列，未知Y仍NaN。方法參考：[Owen, The pigeonhole bootstrap (2007)](https://arxiv.org/abs/0712.1111)；本專案使用比賽與投手作兩個重抽維度，是研究應用，非策略有效保證。

16五項barriers分別為comparison_balance、multilight_predictive_support、common_clock_four_reason_value_replay、candidate_joint_support_availability、aligned_half_endpoint_followup；未過及尚未就緒分開。共同截點僅重建A/B/C，未來打者D不能借用；原較晚時點四群／價值／人選行為與半局label未宣稱已對齊。名義池快照非active／熱身／醫療可用名單。完成15.4不代表實作已齊或可以估收益。

strategy_contract明定未執行的16候選研究：同一合法index boundary，reference續投；research在原四群兩紅含A/B、成熟度／fresh-block持續性、原14.2價值／合法／可用性／支持全過時換投。接任採當時確認可用且有自身歷史／joint支持的名義RP等機率抽樣，未知／無可用支持則abstain；屬時機與池層級，不作最佳人選排名。原.005 delta、unsupported mass≤.01、MC95 lower>0、model-bootstrap80 lower>0及冷卻／去重保留。兩臂後續使用相同版本調度策略，需在共同時點重建／凍結，原舊時點版本不可代入。

主要策略終點為守方WE(同當前／即將開始半局自然終點)−WE(common anchor)；次要RE(anchor)−中間失分−RE(同終點)。包括所有中間play／IBB／跑壘與吸收終局、同WE/RE模型版本。下一PA nonout及future_ten偏離不能替代WPA／RE24策略終點。16須在資格過後凍結direct／SNIPS／DR相同joint支持、群聚區間與敏感度及推論最小支持；本輪沒有估任何策略收益，也沒有執行候選策略。後續先另立修訂協定補拒絕清單，禁止放寬門檻／用2024重選母體或開封2025。

## Decision Support 15.3 RP目標與受限母體（2026-11-21，歷史版本）

新增build-time `rpTargetResearch`，來源`petehub_pitcher_decision_rp_targets_v1.json`及`decision_rp_targets_v1/`。`flow`、四年`preparation.coverage`、`primary2024`、120個`balance_results`、60個`task_results`、20個`sensitivity2024`、`fit_tasks`與`methodNotes`獨立保存；`balance_results`是3年×2phase×5subset×2模型×2權重，非120個獨立模型。30任務產物包含明示的HGB或稀少任務常數退路。43/51工作完成，15.4及16–21仍planned，2025封存；不新增API／線上訓練，不改原xWPA、燈號或推薦。

共同截點與原RP可比cohort沿15.1，不是部署全集。進場前最近10次已結束RP登板，至少5次，歷史BF中位≤4且球數中位≤20為`short_profile`，其餘`extended_profile`，不足`history_unknown`；個人參考必須嚴格早於進場。固定all、known_history、short_profile、extended_profile及short_load（短型且當前球數／歷史球數及BF／歷史BF皆≤1.5）五母體，主要局中short_profile擬合前指定，不能按2024或本場最後登板長度挑選。short_load排除高負荷局面，不代表全部疲勞情境。

`next_pa`是原投手下一完整自然PA的既有canonical「非K／非other_out」二元結果：strikeout／strikeout_double_play為0、安打／HR／walk／HBP為1，其餘若出局數增加為0，否則1；與preparation的eligible_history一致，不等同純OBP、安打率或xWPA。同單一實體投手、開始≥anchor且完整結束後才有標籤。`future_ten`取第一個完全在anchor後的固定十球塊，編號ceil(同session已投球數/10)，相同當前session、開始≤8h、三個研究殘差皆可量測；Stuff≤-5或速度≤-.5或Location≤-5為1。不能跳過壞塊選較晚好塊，也不能直接稱生理疲勞。當下換下者兩任務皆未知，不接接任投手的結果。未知Y保留NaN。

paired_monitoring為每個已知完成球塊的第一個決策機會，無完整球塊時每登板留一個起始機會，選取只用當時資訊；另報全部邊界覆蓋、登板及唯一未來球塊數，重複球塊／同場／同投手不是獨立樣本。固定HGB7葉60迭代minleaf200、L2=10及late-time Platt；整場80/20 fit/cal、跨界場排除，所有label早於次年前推anchor。action用全部RP邊界，observation用全部有／無標籤監測，outcome只用已觀測監測。fit<300／cal<100、fit任一類<20／cal任一類<5或單類時，保存training-only Laplace常數退路，不稱擬合改善。每任務僅與自身過去常數基準比較，不能跨目標Brier評輸贏。

新舊15.2行動機率在相同固定母體、同一豐富平衡基準含新增歷史欄位檢查，overlap主要、IPW(.05,.95)次要；過去cell兩行動各≥10、兩臂ESS≥500、maxSMD≤.1及ECE≤.03是診斷門檻。`primary2024`未取得策略資格，不能挑其他2024subset事後改主要目標。缺失敏感度報g≥.1的逆觀測加權及caps、最壞界限、未知者預測odds×.5／1／2之總體情境；這些是假設敏感度，不補Y、不回饋模型、不識別換下後反事實。caps≥10在g≥.1時相同是預期結果，不是額外穩健性證據。

revision2明示修正：首次將來源raw事件錯當分組名稱，已知nextPA標籤全為1；原source／protocol／資料／30任務產物及2024診斷完整封`attempt0_label_mapping`。新增原始事件映射測試後按既有preparation規則修正並全重跑，未改特徵、模型、母體或門檻。新protocol及內層產物guard在修正版2024前保存，但2024已看過，始終只稱診斷，非獨立確認。source audit及使用者畫面驗收分開。

## Decision Support 15.1–15.2 共同截點與平衡修訂（2026-11-19，歷史版本）

新增build-time `overlapRevision`，來源 `petehub_pitcher_decision_overlap_revision_v1.json`（`decision_balance_revision_v1`）。flow、foundation、clock2024、missing2024、selection、selected、primary2024、all_results與methodNotes獨立於原 `overlapResearch`；不改原快照／模型／xWPA／signalLights／alertResearch，不新增API或線上訓練。新增15.1–15.4四規劃子項，42/51工作完成，16增加15.4依賴；15.3–15.4與16–21仍planned。

15.1共同觀測截點＝前一個全場已完成play結束+1ms，嚴格早於原官方事件／第一球、現任已進場且局面可重建才納入。546930個原邊界排除50個不能嚴格確認者，留546880；2024留138074。原事件時鐘與完整audit保留。共同風險集仍繼承原回溯合法／身分／完整play篩選，不保證早於未記錄的教練意圖，非部署母體。

新特徵不沿用較晚row：以截點ASOF重取所有實投球數、BF、72/120h其他場用球、投手同角色歷史能力及原因區段；總／同場累積時鐘相減，量測可灰。個人負荷中位數固定進場前，避免現任出賽整段誤作已閉合歷史。局中取前play已知出局／壘包／比分，局間依已知例行賽規則重設出局及自動跑者壘包，不推斷跑者／下一打者身分；下一打者能力與舊時點WE/LI不回填。牛棚僅截點前名義RP快照，扣除已登板者，保留snapshot age與unknown，非完整active／熱身／健康可調度集合。

2024 RP局間舊時點落後共同截點中位續投132.6秒／換投91.9秒，局中27.9／61.5秒。差異方向依情境變動，不直接當作疲勞或估計其造成多少舊失衡。原15缺失原因屬事後標籤audit，永不入模型：RP缺16630中，當下換投4641、後續投球機會不足10553、量測／參考不足1267、支持範圍外142、區段／session缺口27。有量測2485。固定完整未來塊可能需要10–19球，機會不足包含後續換下；未觀測future_bad仍null。沒有開始15.3的新RP目標或觀測模型。

15.2預定4設定×2離場角色×2情境×3前推年度＝48模型。HGB固定7葉60迭代＋late-time Platt；核心／完整樣條logit固定C=.1、4節點二次曲線及onehot；矩條件平衡logit為固定受限研究實作，最小化IPW平衡矩與L2，150迭代及係數限制，非官方CBPS或精確平衡保證。數值中位補值／缺值旗標、尺度與曲線只fit學習分段；同phase整場80/20時間分學習／校準，跨界場剔除，所有label早於次年前驗證anchor。無class balancing或未來標籤特徵。

每模型都以相同豐富數值、缺值、類別基準檢查，核心消融不能省略移除欄位；兩組內常數但均值不同視完全分離並以有限尺度下限1e-8阻擋，不略過。過去cell兩行動各>=10為共同支持；主要overlap權重A=1用1-e、A=0用e，目標為可比較情境母體。次要IPW保留e∈[.05,.95]，權重1/e或1/(1-e)，不同目標分開，不依結果挑母體或直接與舊15點數／SMD宣稱改善百分比。門檻每role/phase兩組ESS>=500、最大絕對SMD<=.1、ECE<=.03、無收斂警告，僅研究診斷。

只讀2022/23前推排序：依失敗phase/year數、平均最大SMD、LL及固定次序，每角色一設定且兩情境共用。selection／confirmation_guard在2024輸出之前凍結；兩角色HGB最穩定，但內層4個phase/year完整門檻均未過，沒有晉升資格。2024主要overlap最大SMD為SP局間.195／局中.148、RP.255／.108，仍未過.1；部分2024 logit較好也不改選。2024已用診斷，不稱新獨立測試；2025結果封存。模型比較不估計疲勞／策略因果效應。

首次兩個2022 HGB fit後的IPW診斷遇pandas唯讀mask錯誤，原source/protocol/模型／機率／split封attempt0_readonly_mask；revision2只複製mask後篩選，不改模型、門檻、母體或排序，2024前完成修正。保留矩條件模型收斂警告，不反覆加迭代到2024過關。

完整 `decision_common_clock_v1/` 與 `decision_balance_revision_v1/` 各有protocol／manifest／source hashes、逐點重取特徵／時點排除／缺失原因、splits／48模型／機率／所有96個scheme結果及選擇guard。Lab#overlap-revision展示最新研究，原15收合保留#overlap-research；所有推薦／排名開關仍關閉，原11／0及多燈0有效研究候選未變。後續15.3→15.4→16，不能由研究工作完成宣稱可操作。source-only audit不等於平衡／策略或畫面通過，畫面使用者驗收。

## Decision Support Slice15 選擇偏差／重疊研究（2026-11-19）

build-time `overlapResearch` 讀 `petehub_pitcher_decision_overlap_v1.json`；版本 `decision_overlap_v1` 加顯式 `pool_probability_revision=explicit_outside_pool_mass_v2`。新增flow、逐年roles、weight_sensitivity、candidate_support、combination_observation_sensitivity2024及fixed32。完整balance欄位留研究檔，小型快照只留主要統計與最失衡欄位。這不新增HTTP API、不改原signalLights／alertResearch／xWPA，不觸發線上訓練。

546,930個2021–24回溯合法／身分／已完成play邊界、54,669換投，恢復38個原池外實際接替案例。仍有回溯cohort限制與強制換投排除，不是部署coverage。只用離場者／候選自己的決策前資訊；incoming ID、changed及chosen只當標籤；不依一般PA結果或轉移標籤可用性再選母體。game_closed_at作保守label available。2021→22、21–22→23、21–23→24，各學習段先80%整場時間fit、後段cal，跨界場剔除；所有訓練label均早於驗證首決策。2025結果不開啟。

調度e=P(change|X)、觀測g=P(全未來量測有效|X)用固定HGB7/60＋late-time Platt，分離場SP/RP。監測每完整block只取第一個合法邊界，目標anchor>=decision且編號最多來源+2，Stuff／球速／Location三量測全有才R=1；R=0為未觀測，future_bad仍null，不填正常。2021監測只有晚季凍結分塊分數，不以全年率直接比較年度。

候選池為nominal_eligible且previous_role=RP、過去relief>0；池內人選用固定L2條件softmax＋late-time溫度，僅採候選過去負荷／角色與出賽歷史，未涵蓋完整投打相性或真實熱身／健康。原二階段分數條件於RP池，原18模型／96檔core_manifest保存；診斷後另凍結pool_mass_v2加6模型估計s=P(in RP pool|change,X)。最終人選機率e*s*conditional_actor，池外e*(1-s)、續投1-e，總和1；RP池為空時s=0，不硬把池外動作攤入池內。這是顯式估計對象補正，非新的獨立2024驗證。

主要重疊e∈[.05,.95]且過去角色×局數×球數×LI分格兩行動各>=10；另列.01/.1與cap10/20/50。IP行動權重1/e或1/(1-e)，ESS=(sum w)^2/sum(w²)各行動另列，非比賽數。平衡含數值、缺值及類別均值，最大絕對SMD<=.1且每行動ESS>=500才過研究診斷。2024SP保留14691/96630（15.2%），ESS1943／8769、SMD.209；RP31196/41457（75.2%）、ESS4062／15948、SMD.296；兩角色均未過。AUC只衡量歷史選擇可預測性，不能當換投正確率或權重可用證據。

每候選初篩：條件機率>=.02、修正聯合機率>=.005、自身過去被選>=20、RP登板>=5及過去分格支持。`statistical_support` 只是初篩，不保證全域平衡或真實可調度；active／熱身／醫療／人工確認未知，operationally_available=0不表示實際無人可投。

觀測加權另以四群已知且g>=.1之母體作1/g。SP缺未來16828/38087，RP16630/19115；缺失不直接當疲勞或誤報。g>=.1使權重<=10，所以cap10/20/50相同屬範圍的必然，非穩健性證明。SP兩紅加權偏離率差29.1pp、比賽×投手200次重抽樣重算比率的描述95區間[-4.94,50.69]pp；RP此範圍無兩紅例，不硬算。`supported` 僅最低例數／有效draws門檻，非預測效度；稀疏例數不給區間。觀測權重依賴不可由資料證明的MAR／可交換條件，不能補出未觀測反事實或證明策略收益。

固定32場2376原始、1791有分數、633過初步重疊；1737可算值中604過初步重疊，但全域平衡仍未過，不能稱604則有效建議。原11／0、多燈0有效候選及recommendation_allowed=false／individual_ranking_allowed=false保留。40/47僅研究工作完成，下一步另立傾向平衡修訂或限定母體協定，過關後才安排16策略與終點；不自動進16或開封2025。

完整兩研究目錄 `decision_overlap_v1/`、`decision_overlap_pool_revision_v2/` 保存protocol／core_manifest／manifest、split、模型、機率、逐點／候選／monitoring、平衡與截斷敏感度。首次nullable dtype在transformer即拒、無模型／預測，原稿封存，revision2只修float/NaN後才擬合。來源／時鐘／機率質量audit另存；Lab#overlap-research畫面由使用者驗收，source檢查不等於模型效益或畫面通過。

## Decision Support 14.2.2–14.2.4 正常進程／分燈／事件契約（2026-11-19，現行研究版）

`signalLights` 優先讀 `petehub_pitcher_decision_signal_lights_v2.json`（`decision_signal_lights_calibrated_tails_v2`），缺新版才回v1。`calibrationSummary` 含 `blocks`、`actorRows`、`normal2024`、`outcomeModels`、`replay`，證據另存 `petehub_pitcher_decision_signal_calibration_v1.json`。仍是build-time研究快照，不新增HTTP API或線上預測。v1資料、969份先前凍結研究產物及原14.2的11預警／0配對保留；舊三份顯示源碼按原SHA存入新研究目錄 `previous_display_contract/`。

四季244,179個完整非重疊10球塊，545,204個有機PA actor特徵。球塊須10個有效且相鄰的session位置，移除身分衝突PA；個人參考以進場前同人／角色／球種／Plus模型版本至少20球為準。SP滿35球且本場<=100、RP滿10球且<=60，A需Stuff與球速各>=8筆、B位置>=8、C至少4次出棒且有接觸紀錄，混合量測版本灰。這是研究支持範圍，非疲勞門檻或全面OOD保證。

正常進程固定Ridge100＋球數／局間時間splines，控制累積／單局用球、局間時間、局數、球種配比、嚴格過去打者K能力及個人參考；C再條件於該已觀測塊球質／位置／球速，只作描述性殘差。4個時間窗各角色先80%已閉合比賽時鐘擬合、後段校準，跨界比賽剔除，所有label在評估窗前。正常MSE未勝個人參考者保留零預期差（C用fit均值）；保存預期差及額外殘差，非直接把正常下降當雜訊刪除。EWMA=.3只用已完成區段，缺區段重設濾波，跨局保留累積負荷。

A為Stuff／球速負向標準化殘差最大值（同群一票），B為位置負向、C為條件接觸率正向。分燈黃／紅以過去校準90／97.5百分位且超過半／完整實務幅度：Stuff及Location 5 Plus點、球速0.5mph、接觸率0.15。D對每方案自己的同角色最近10次已閉合登板中位用球（至少5次），由當日相對負荷、其他場72／120h負荷、進場連續登板與休息計算midrank CDF的聯合尾端，再用過去校準百分位及預先指定實務比值／連投日門檻。14日觀測不完整、個人參考不足則灰；跨局不抹掉D，D不等於疲勞真值。

當前A/B/C只連精確outgoing actor的已完成球塊，`available_at < decision_at`；incoming A/B/C未知，不繼承離場者狀態。個人參考 `personal_reference_at < entry_at`，D參考在現任進場或incoming假設決策前；資料年齡及缺值mask共同加入control／A／B／C／D／all，預處理只fit學習分段。先2022／2023前推固定排序，再2024同分母比較；SP92,013與RP45,686。所有新增方案均未通過相對共同control及實際保留模型的LL群聚區間／Brier／ECE／子群／穩定性門檻，因此保留SP原global與RP原rich tree+temperature，不改第一PA或原值模擬。不能稱疲勞特徵已提升換投效益。

區段末的平滑風險目標為「下一相鄰完整10球塊」超過實務幅度的額外偏離；無未來塊設限，非0。PA邊界的組合目標不同：下一編號塊可能已開始，必須ASOF FORWARD第一個 `target_anchor >= decision_at` 的全未來塊，最多比來源block晚兩個編號，A/B三項量測全有才給label。C當下代理不等於下個打者掌握度，後續真實球質／球種絕不回填成預測特徵。僅觀測續投者，仍有存活／缺失選擇偏差。2024六組平滑比較皆未通過同時勝不平滑與常數的群聚區間門檻。

多燈事件：四群皆支持、至少兩紅且含A或B，兩個新的相鄰10球block ID確認；重複PA讀同block不能當獨立證據。灰重設入場連續數、暫停活躍事件但不算恢復；兩個新塊A/B綠、C非紅才解除，D可仍高，解除後同登板可再成事件。session或登板結束仍活躍者設限，不稱已恢復。兩紅／三紅候選只用2022／23的全未來量測風險選支持（至少20旗標塊／10登板、正向群聚97.5區間與逐年非負提升），不依官方換投配對選參數；兩角色皆未通過，兩紅保留為探索狀態規則，三紅SP僅3例、RP0不能推論。

`SignalGates.validation?: unknown|pass|fail` 新增獨立預測支持條件，缺欄位視unknown，與 `value/legal/availability/statePersistence` 分開；實際資料validation=fail、availability=unknown。顏色的 `calibrated=true` 僅代表過去尾端校準，並非預測／生理／策略效度。0–8等權總分仍展示；任一灰使score=null，灰不補0。全部條件通過也僅是研究展示候選，`recommendationAllowed=false` 固定；demo手動假設通過須明示示範。

固定32場2,376邊界、1,737可算、842四群可判讀（SP591/1242、RP251/495），1次SP描述性持續事件、0觀測解除／新增研究候選／對應／操作推薦、208官方換投。新候選另外要求組合預測支持與原收益門檻、名義合法、每事件一次及同隊2已完成PA冷卻；可用性仍未知。官方匹配保留原同邊界或提前1–2守備PA且600秒、同場／隊／離場登板的一對一窗口，沒有為配對調寬。導航36例＝原11＋固定MD5前24＋明示狀態事件，不作統計分母；原11／0不能與新結果相加。本32場無觀測恢復，解除重啟只有規則測試，不能宣稱早期錯警降低已驗證。

39/47研究工作完成，15–20仍planned，2024已用診斷、2025結果封存；下一步15檢查調度／續投選擇偏差、重疊／有效樣本及稀疏區間，需另行開始。`data/research/decision_signal_calibration_v1/` 保留四份協定、fit/cal時鐘、模型、機率、逐塊／actor／事件與拒絕原因、manifest及audit。首次序列化guard在fit前失敗，原稿封存在attempt0，revision2才擬合；不得靜默修改凍結方法。畫面由使用者驗收，source檢查不等於畫面通過。

## Decision Support 14.2.1 多原因燈／景氣式綜合狀態展示契約（2026-11-19，歷史v1）

build-time `signalLights` 來自 `petehub_pitcher_decision_signal_lights_v1.json`，目前只是研究展示契約，不新增API、重訓、預警或正式推薦。A球質、B位置／控球代理、C對手掌握、D負荷／恢復每群一票；gmLI／相性另作脈絡，球速與Stuff等同群不重複加票。綠0、黃1、紅2，0–8分：0綠、1–2黃綠、3–4黃、5–6橙、7–8紅。分數與門檻尚未校準，不是官方景氣分數或風險機率。

任何灰、支持不足或真實未校準輸入都使該群灰，`score=null`／總燈灰；仍保留已知分數／異常群，不把灰補0或縮小分母。綠只指目前未見異常，不能當健康證明；紅不直接觸發換投。展示候選暫定四群皆可判讀、至少兩紅且含A或B、原因持續，並通過收益／名義合法／實際可用；高總分不能略過任何條件，`recommendationAllowed`永遠false。

原11則實際研究快照只讀來源轉接，A–D全部校準pending而維持灰，7則16–33球未達現行35球觀測支持。35是SP觀測支持門檻，不是疲勞切點；現任SP基準尚未採用已驗證的當日下滑特徵。實際收益通過原14.2門檻只顯示戰術比較，不能當原因持續；active／熱身／醫療未知，不能由名義合法推出可調度。`demo`模式允許手動指定燈與條件，須始終標記示範，不能混入實際研究結果或改寫模型。

14.2.1只完成顯示與規則契約；新增14.2.2正常進程／局間與去雜訊、14.2.3分燈／相關及SP／RP增益驗證、14.2.4解除／重啟與固定時序覆核。15新增14.2.4依賴，20消費已驗證契約作正式雙層燈號。新進度36/47，14.2.2–4及15–20尚未開始，2025封存；原14.2的11預警／0配對及969份舊凍結產物保留。畫面驗收由使用者執行。

## Decision Support Slice14.2 連續時序／研究預警／官方對應契約（2026-11-19）

版本 `decision_alerts_v1`；新增build-time `alertResearch`，小型完整摘要 `petehub_pitcher_decision_alert_research_v1.json`。不新增API、即時訓練或操作推薦。固定2024 prepared母體按MD5(game_pk)前32場，不按官方換投、模型收益或賽果選場；不作全季或獨立測試推論。原2,376個PA/play原始邊界全留，1,791個既有cohort邊界、1,737個具可算選項；既有cohort含回溯身分／實際接替者核對，不能當部署母體coverage。2025結果不開啟。

新core `build_decision_alert_research.py`／`decision_alert_rules.py`，protocol在正式模擬／配對前凍結自身源碼、規則、選場、原始時序／事件／輸入與模型SHA。沿14.1.1選定角色：SP無通過候選時為13.1修訂global，RP tree_rich_7＋溫度；僅第一PA使用新RP特徵，全部後續global／訓練期聯盟打者回退。角色名義池均勻抽人，不新增最佳類型或個別排名。原256路徑、8份共同比賽refit、轉移／WE／RE／用球參考不改；新時序每場SHA(seed:game)亂數在兩方案及9模型共用，沒有用原484點的亂數直接宣稱逐點版本差。

固定工程研究規則：中央ΔxWPA>=0.005（+0.5pp），配對MC95及模型中央80下界>0；全部9模型無截尾／外推，最差模型的平均缺轉移機率<=.01。RE24另報不作調參。這不是訓練出的最優門檻。相同登板、同守備半局、相鄰原始邊界連續2點成立才發，缺資料／不合法／支持不足都中斷；發出後同隊2個已完成守備PA冷卻、每登板最多1則。原始邊界序號用於相鄰／缺口；提前及冷卻用嚴格之前已完成且batter-faced的PA計數，零球IBB計PA、非打者／未完成play不增加PA。

純預警狀態機不接官方換投事件或未來結果；官方events只供後段回溯對應。同game／team／離場appearance；官方身分及event_index正好對上boundary prelude才稱同邊界，不冒充提前預測。另允許提前1–2個已完成守備PA、0<秒差<=600。依預警時序先同邊界、否則最早合格未用事件；每預警／事件最多一對，不事後挑最近或調窗口。

原始 `point_ledger` 保存全部邊界的cohort／選項／估值／模擬支持／門檻及run_length、冷卻、去重原因；`alerts`為實際發出的獨立研究預警，保留未配對；`matches`只有一對一成功對應；`event_ledger`保存32場全部官方pitching substitution，包括mid-PA／未知身分／不可算，另存同邊界與固定窗口的可算機會、matched alert及未配對原因。`flow`分開原始、prepared、modeled、simulation-supported、qualifying、persistent點、unique alert、官方event、同邊界／提前／未配對；persistent點數仍可能被去重／冷卻壓下，不等於預警數。

`recommendation_allowed=false`、`individual_ranking_allowed=false`、操作推薦數0。active／熱身／醫療／人工可用性、未觀測續投、後續打線時點及長期成本限制延續。對應率不代表合理率／因果收益，未配對預警不直接當錯誤；教練行動不是最優真值。點區間不是序列整體錯警控制。15–16才做選擇偏差／重疊與策略評估，17才開凍結後2025測試；本輪止於14.2，所有畫面由使用者本人驗收。

## Decision Support 13.6.1–13.6.3／14.1.1 補丁契約（2026-11-19）

此輪止於14.1.1；14.2／15仍待開始。新增build-time `modelPatchRevision`，由 `data/sample/petehub_pitcher_decision_model_patch_v3.json` 產生；不新增API或線上訓練。舊 `matchupRevision`、模型、協定及單場時間軸保留其版本，不將歷史頁面換成新版本卻沿用舊數字。

研究協定 `decision_model_diagnostics_v3`：2021→2022及2021–22→2023選設定，固定整場SHA pilot fit約30,000／cal至多約10,000，全年同分母驗證；線性四群×三L2及淺層HGB兩群×兩葉數，共16 learner設定／角色，每個比較raw／溫度模式。學習與校準依時間嚴格分開、跨界比賽排除；補值／尺度／編碼只fit學習段。每角色依內層log loss凍結六族候選，再移除pilot上限、用完整2021–23的時間切分fit／cal確認。2024已使用過，只能稱診斷；2025結果封存且沒有新調參回流。

`live_*_dev`為現任當場分數減100，替代者一律缺值；候補的同角色已閉合近期歷史保留在recent群，前次SP轉RP不當RP先驗。`option_plus_n`在現任是有效球數，在閉合歷史是有效登板數，禁止同單位收縮。current、recent、batter獨立加到共同基準；共同支持／年齡／scope控制相同，family高維分數不納入此精簡候選。這些界線不證明熱身或健康。

研究門檻同時要求相對舊角色基準的配對比賽×投手200次重抽樣、角色內多候選同時97.5%帶上界<0、Brier改善、ECE惡化<=.01、>=500列分群LL傷害<=.005、兩個內層年度相對同演算法基準傷害<=.005、無收斂警告。新增特徵另需勝過同演算法調整基準的LL同時帶及Brier，避免把更換演算法的增益歸給特徵。依凍結內層排序取第一個通過者，無通過則保留原版；這不是獨立最終確認。

訓練誤差為apparent error；逐類校準與年度／量測版本／scope分布只作診斷。固定模型群組置換在同月、現任／歷史及過去角色內聯合打亂，保留基準控制；是有限次模型依賴檢查，非條件重要性或疲勞／熟悉度因果。

14.1.1另版 `decision_action_sensitivity_v3` 僅對有通過候選的角色更動第一PA，後續維持原修訂global matchup。固定原484點、3880有支持選項、1556比較池、每方案256共同路徑及8個共同比賽重抽樣；沿原全訓練排序game的多項重抽樣計數，新增角色模型固定中央前處理／先驗，重訓learner，選用溫度時只在原校準段按同計數重校準。first PA預先快取並以重複列直接推論核對，原始與新產物各自manifest保存，不覆寫v2。原可用性／後續打線回退／狀態演化／長期成本限制繼續有效，支持範圍外與設限阻擋方向判定。`recommendationAllowed=false`、`individualRankingAllowed=false`；研究方向不等於預警數、正確率或實際換投配對。

本補丁僅建立2024診斷與敏感度；原2025／2026凍結機率檔仍屬v2，沒有冒充新候選已上線或完成最終測試。前端畫面由使用者本人驗收，source-only檢查不算畫面通過。

## Decision Support Slices 13.5／13.6／14.1 修訂契約（2026-11-18）

新增離線 `decision_batter_matchup_v1`（protocol revision2）、`decision_role_ablation_v2`（revision3）與 `decision_action_values_v2`，原v1及13.1–13.4不覆寫。`pitcherDecisionPlan.json.matchupRevision` 是build-time摘要：`coverage2024`、`roles`的同分母設定／LL／Brier／區間、`action`的484點方向對照、條件池、固定12例及用球；入口 `/lab/decision-support#matchup-revision`，無新增HTTP API、線上掃描／下載／訓練或正式推薦。

13.5 `observed_attack_YEAR` 以唯一 `request_id=decision_id` 對位實際被選actor；泛用 `attack_features` 亦可接 `decision_id:option_pitcher_id` 名義候選。只取已完成且 `available_at < decision_at` 的PA，零球IBB占PA窗、不製造投球。`game1/2/3`、`pair_game3`、`other_game3`、`team3` 與歷史pair／type／family分開；family收到占比的分母是收到球數，出棒率用該family有效描述球數，出棒組成用全部出棒，揮空／接觸／界外用出棒，EV／HardHit用有效場內EV，缺分母null。原始n、觀測時點、回退與粗類型支持保留。110個多打者或官方／實投身分衝突PA另存 `identity_exclusions_YEAR`，不進新歷史；來源未篩選初輪完整保留。

粗類型為過去同觀測角色last3閉合登板的手別×主導family×速球速度band，至少50球，無同季整季tag；這是廣義描述，不是已驗證最佳相性。BvP20PA→同打者type50PA→嚴格過去打者手別能力；family行為以有效分母20（EV10 BBE）收縮到過去手別／family聯盟參考。候選的過去SP球路描述可明示來源角色，但其SP三狀態／Plus不能冒充RP進場先驗。

13.5描述診斷獨立 `familiarity_identity_clean_v2` 協定，以原凍結curve cohort與乾淨PA統計的交集重算；保留初步描述。2021–2023 fit、2024驗證，接觸／揮空／EV對交手次數及此前實投曝光共12面板，200次比賽×投手重抽樣、面板內同時95%帶。反應期球數／位置／Plus／球類配比僅作描述調整，禁止當預測特徵；保留者選擇、多面板探索與心理鎖定／熟悉度因果限制。

13.6 `features_YEAR` 保留原 `option_role`（當時現任／候選過去觀測角色），新增 `forecast_role = is_current ? option_role : RP` 作本次角色分層。2024有285個接任者過去為SP；不能分到本次SP，跨角色三狀態／Plus及近期窗分數缺值。`observed_action`／PA結果不進設計矩陣；接任者不能使用被換下者prefix。前推risk以原決策cutoff重算，不能接較晚PA-anchor分數，候選entry risk仍缺值。原role分組／來源未清理的兩輪部分訓練、資料、源碼、協定另存，不依其分數調整門檻。

各角色25設定共用同一missing-aware有機PA／合法轉移分母；完整訊號baseline/all敏感度另報。共同基準控制支持n／年齡／scope；派生risk／交互項隨來源移除，去type時BvP先驗回打者能力。純負荷72／120小時、連投、季內序號對照不含後續複合risk。補值／尺度／編碼只fit2021–2023，固定L2=.001、能力收縮20。200次比賽×投手配對Poisson bootstrap，角色內全部設定LL同時97.5%帶及兩角色校正；晉級需上界<0、Brier改善、>=500PA分群無LL惡化>.005且無收斂警告。僅預定累加設定可選，all另須完整支持敏感度改善；2024是診斷選擇，2025仍是封存最終測試，2026僅評分。

14.1重跑原484研究點，角色池及至少兩位有支持的手別／粗類型池分開。已知第一打者使用選定角色模型（未通過則13.1修訂基準）；後續全部回修訂global matchup，不把未知未來狀態固定到半局末。事後存檔打序缺乏獨立的當時公開證明，後續全部明示原2023年底聯盟打者池回退，不讀實際未來打序／代打。game名單、active名單時點、名義法定合法、熱身／醫療／人工確認分列，不推出個別可調度。

九類PA結果接原合法runner轉移／凍結WE與RE，同一半局終點或再見，Δ為替代池減續投。每方案256共同亂數路徑、8次共同比賽分類器重訓；MC95與中央80模型範圍分開，後者固定前處理／轉移／WE／RE，無隱藏混雜校正。截尾、球數／首PA特徵外推阻擋方向，稀有轉移缺失機率另報。`old_new_comparison.parquet`保存逐點舊／新差值與區間；固定前12個decision ID呈現案例，不挑有利結果。預計新增用球／BF及剩餘名義RP另列；負荷在決策時鐘固定並累加新球，無投球時間長度或完整長期預算模型，不任意加扣WPA／RE。條件池多次探索沒有選最佳池；研究點不是去重預警或合理性驗證，14.2及15未開始。所有 `recommendation_allowed=false`、`individual_ranking_allowed=false`。

## Decision Support Slices 13.1–13.4 修訂觀測與條件下降（2026-11-18）

離線版本 `decision_role_observation_v2` 保留全部舊v1模型、協定與產物；新增四份 `data/sample/petehub_pitcher_decision_slice13_1_v2.json` 至 `slice13_4_v2.json`。`frontend/data/pitcherDecisionPlan.json.roleObservationRevision` 是小型 build-time 摘要，不新增HTTP路由、不在請求時掃描原始資料或訓練。Lab新增 `#role-revision`，兩幅SVG在 `/research/decision-role-observation-v2/decline_SP_2024.svg` 與 `decline_RP_2024.svg`。畫面與操作待使用者人工驗收。

13.1以完成時間嚴格早於決策重建24／72／120／168／336小時負荷；窗口不足／來源時鐘異常保留缺值及原始計數。`consecutive_days` 統一為實際現任／假定候選進場前的連續紐約登板日，不把當日或前次session的streak混入；決策日投球／登板streak、零球進場、同日其他登板、季內序號、本場／其他場負荷、進場休息與live idle分欄。824,462邊界的現任／候選合計10,415,470列；原固定白名單基準另版重訓，五日窗未提前加入選模。

13.2 `current_features_YEAR` 是原決策前現任actor；`pa_features_YEAR` 是實際單一actor首顆實投前的觀測，不能互換。prefix／最近十球球質、位置價值、物理量、CSW／揮空／接觸／界外／場內及有效擊球品質、已完成PA結果、同球種變化／個人歷史參考均附n與來源時間。三項狀態保存原35／10球暖機、100／60上限、>8h session重啟與模型相容限制，缺值不填正常。Location不是已知目標下的控球精準度。

13.3 `recent_history`、`recent_profiles_YEAR`、`recent_links_YEAR` 保存同角色已閉合登板，272,905去重profile連到全部選項。last1／3／5與近72／120小時「已閉合且可用」摘要和實投完成時間負荷窗不同；Plus／三狀態須版本相容。每指標保留有效登板n，原始有效球數在history，n<2不給均值描述性80%範圍；觀測時間是登板／狀態終點，不宣稱每項有效量測都在該瞬間。沒有近期資料不等於狀態正常或今日準備完成。

13.4曲線限2021–2023建立、2024驗證，SP／RP×7指標×4曝光軸共56面板，使用名冊投手、可確認actor／時間與實際slot。BF代理、打序slot交手、同打者交手及投球曝光分開；反應期球種配比僅作描述調整，禁止作風險預測特徵。200次比賽×投手重抽樣的面板內同時95%帶，附200PA／50登板／30投手支持門檻、實務下降幅度與相鄰兩區段及2024同區段重現要求；目前0面板重現。個人歷史曲線有部分收縮，尚無已驗證個人切點。

下一十球風險目標為同session未來十顆實投均值較前十顆下降至少5個研究Plus點，各窗至少8筆有效測量。時間前推L2模型只在訓練內末20%比賽校準；不足未來球／測量者為設限，不補負類。2024四項模型的Brier較球數基準改善，但目標含抽樣波動／回歸均值，僅適用已觀測續投，不是低於個人基準、疲勞、失分或換投價值。2025／2026只有凍結機率，未檢視結果。13.5／13.6／14.1／14.2未開始，舊半局55／12方向未重跑；`recommendation_allowed=false`、`individual_ranking_allowed=false`。

協定revision3、原序列化guard及漏名冊篩選的初輪模型／源碼另存；門檻與白名單未按2024調整。`data/research/decision_role_observation_v2/manifest.json` 遞迴保存263份產物SHA；兩個正式Plus metadata不改寫。完整重現步驟見主文件新增13.1–13.4節。

## Decision Support Slices 13–14 研究結果與時間軸（2026-11-18，原v1歷史）

`decision_ablation_v1` 保存 `features_YEAR`、完整支持 cohort 十個基準／Plus／三項狀態／leave-one-out 模型及全分母 missing-aware baseline/all。實際換投特徵對位接任者；Plus 必須為同 fold、嚴格早於決策的已結束登板摘要，現任才使用本次 prefix。各比較控制相同支持年齡、n、可靠度、scope、缺值及分母；僅 fit 2021–2023，2024 作設定診斷，2025／2026 僅保存預測。完整支持176,027／77,794：Plus小幅增益，三項單獨／合併未通過。全分母All對自身支持基準改善，不代表優於原Slice12的所有指標；正式模型不晉升。

`decision_action_values_v1` 在2024固定分層與兩場hash選取範例上建立 `cases`／`options`／`supported_cases`、訓練期打者／用球參考、8個比賽群聚分類器、9組情境結果及 `action_values_2024`。比較現任續投至半局結束 vs 從至少兩位有過去RP角色與足夠自身歷史的名義池均勻選一人投至半局結束。沒有後續換人，遵守最低打者與局末例外；熱身、醫療與精確當日異動未知。第一打者當時已知，後續以2023年底聯盟打者池的相同身分抽樣配對，不讀實際未來打序或投球。

每列提供 `wpa_continue/pool/delta`（勝率單位，顯示pp乘100）、`re24_continue/pool/delta`（分、守方正向）、差值的 `*_mc_se/mc95_low/mc95_high`、`*_bootstrap80_low/high`、`censored_paths`、`extrapolated_fraction`、`unsupported_mass`、`simulation_supported`、`research_direction`。256條配對模擬的MC95衡量抽樣誤差；8次分類器重抽樣的中央80%僅為固定前處理／轉移／WE／RE下的描述性範圍，沒有完整模型與隱藏混雜涵蓋。任何模型的路徑截尾或球數範圍外推均阻擋受支持方向；`research_direction=pool_higher|continue_higher|uncertain_or_unsupported` 是研究比較，`recommendation_allowed=false`／`individual_ranking_allowed=false`。499邊界中484個可建池，439個無截尾／外推，方向55／12／417；不可當作聯盟平均效果。

`traces.json` 與小型證據的 `timeline.games` 含兩場完整官方PA前／後研究WE點、官方換投事件及研究比較列。點以 `decisionId`、官方 `atBat`、`phase=before|after`、事件順序 `x`、`homeWe`、事後 `homeWpa`、比分／出局／壘包與投打身分對位。缺可靠局面留null斷線；不以平滑插值改寫WE。實際換投保存 `eventId`、事件時間、incoming/outgoing IDs與x；上軌實際事件、下軌決策前研究點。事後WPA／描述只作回溯展示，不進預測。只讀參考 `C:/intern/data_fixed/wpa_fixed__peter_0821/stats-master/frontend/src/components/GameWinProbabilityChart.tsx` 的Momentum結構，保存參考源碼SHA，未沿用CPBL WE表。

`frontend/data/pitcherDecisionPlan.json` 新增 build-time `signalAblation`／`actionResearch` 精簡摘要；Lab使用 `DecisionResearchTimeline.vue`，沒有新增API或線上訓練副作用。In game尚未接線：未來由year/game_pk、pitcher_id、decision_id與官方PA/event_id對位，pitch_uid須沿既有驗證映射，禁止直接把eventIndex當pitch_number。精確同步留Slice19，正式建議仍須15–18與20驗證。新圖、hover／點選／鍵盤與窄螢幕皆待使用者人工驗收。

## Decision Support Slices 12.5–12.7 候選與基準（2026-11-18）

離線研究版本 `decision_baseline_v1.2` 存於 `data/research/decision_baseline_v1/`。`option_features_YEAR` 主鍵為 `(decision_id, option_pitcher_id)`，包含現任與名義候選，統一投打歷史率／n／回退、角色與角色已知旗標、用球／休息、歷史可用時間、三項狀態與 scope。現任使用當次 prefix，候選使用此前已結束登板；後者不是準備度。候選角色為此前觀測角色，未知時 RP 參考回退；`warmup_available`／`body_available` 保留 null，`individual_ranking_allowed=false`。逐欄 coverage 按年度、現任／候選與角色提供非空分子及分母，決策層另提供至少一位／全部候選有能力或三項狀態的計數。能力率的非空涵蓋 frozen-reference 回退，不等於個人歷史充分。

`observed_features_YEAR` 依實際接任者 ID 對位當時可知的選項特徵。ID、觀測結果、後續實測球質及三項狀態不在本批三層基準白名單。局面 → 加用球／負荷 → 加投打能力，預測九類一般打席結果及合法 `(runs, final_outs, final_bases)` 聯合轉移；故意四壞另分流。補值、missing indicator、標準化、類別編碼與轉移參考僅 fit 2021–2023，2024 選 L2／收縮並列 log loss、Brier、逐類校準與按比賽群聚的不確定性。2025／2026 僅凍結評分，不檢視結果指標，最終測試仍在 Slice 17。

`validation_2024_LEVEL`／`predictions_YEAR_LEVEL` 保存原始九類機率、合法轉移預期失分、下一打席預期 WPA／RE24、未支持類別質量；機率和為 1，合法轉移內重新正規化，包含再見時非全壘打得分不得超過致勝分的約束。WPA 使用勝率單位，顯示百分點時乘 100；RE24 為守方正向的分數。未到 Slice 14 固定半局策略，不能作換投因果效益或個別候選排名。`protocol.json` 凍結白名單、時間切分與實作／輸入 SHA；`validation.json` 保存設定、收斂、有效分母及診斷。兩次中止的協定及部分模型保存在 `attempt1_nullable_category_failure/`、`attempt2_terminal_constraint_revision/`；v1.2 明列原協定 SHA，修正 nullable boolean 編碼及再見限制，未變更時間切分、特徵或選模規則。

`frontend/data/pitcherDecisionPlan.json.baselineResearch` 為 build-time 精簡摘要（逐年 coverage、樣本流向、三層驗證、保留層與協定 SHA）；頁面無新 HTTP API、下載或訓練副作用。完整證據為 `data/sample/petehub_pitcher_decision_slice12_5_v1.json` 至 `slice12_7_v1.json`；視覺驗收由使用者執行。

## Decision Support Slices 12.1–12.4 離線特徵（2026-11-18）

離線版本 `decision_preparation_v1` 保留原 Slice 11 資料，依 `decision_id` 新增 `boundary_review_YEAR`、`clean_labels_YEAR`、`decision_matchup_YEAR`、`player_ability_features_YEAR`、`signal_features_YEAR`、`prepared_features_YEAR` 及 `field_coverage_YEAR`。清洗後標籤保存一般打席適用旗標、從決策點起算的得分／出局／壘包及凍結研究 WE／RE 定價；故意四壞另有標記，缺可靠終點時保留空值。

投打能力分為投手 SP／RP 與打者 BAT，依此前已完成打席建立九類結果次數／比率。可用時間為打席完成與最後投球完成時間的較晚者，ASOF 使用嚴格小於決策點的歷史；同時刻資料先合併再累計。結果類別互斥且比率和為 1。先用自身手別拆分，再用自身 All，最後使用訓練參考期的整體分布。回退狀態、原始自身樣本、截止時間皆保存；2021 暖機內無歷史／參考者留空。中途換投、身分歧義、非名冊投手與故意四壞等排除原因逐列保存。

手別取已保存官方比賽快照，gameData 的列冊屬性可能事後修訂。左右開弓的預期站側採選項投手反側假設，原始 listed_bats 與歷史打席實際站側各自保存。當前決策不能讀稍後才投出的球；Stuff／Location 摘要只聚合該登板嚴格更早、通過來源對位的已完成投球，附有效 n、模型版本與 cutoff。三項狀態及原近似 80% 區間／收縮權重沿用已發布值。

Coverage 以年度×SP/RP×續投/換投及逐欄分母保存非空、有效支持、真零；候選另列決策×候選分母及至少一位有值的決策數。此段記錄準備階段契約，後續候選整合與前處理見上節。前端僅取得產生的精簡研究快照，無新增訓練／預警 HTTP API。

## RE24 Lab 球隊換投／代打觀測結果（2026-11-18）

`GET /api/leverage/overview?year=2025|2026` 增加球員 `entry_wpa_low/mid/high` 及 `team_pitching_rows`／`team_pinch_hit_rows`。球員新欄以每段後援接手第一筆可見投球的本機 gmLI 分為 <1、1 至 2（含端點）、>2；整段 WPA 按接手分組。原收集參考表只有球季統計，這三欄回 null。

球隊換投以同場實投投手身分切換辨識接手段，排除開場先發，按實際出賽隊伍加總接任段結果。每段 WPA 使用現有校正式；RE24 採逐球 `delta_pitcher_run_exp` 加總。指標缺局部來源時整段該指標留空；`wpa_n`／`re24_n` 是各指標分母。gmLI 分組不補缺值，來源為同季描述性 Leverage Lab 局面表。零球換投不在逐球辨識範圍。

代打只計官方事件明列的 pinch hitter 開始前換入且同一球員完成該打席；排除打席中換投及未完成／未對位的情形。WPA／RE24 取進攻方方向，公告數獨立揭露。資料來自 `export_leverage_pinch_hits.py` 產生的兩季離線快照，回應附 `pinch_hit_data_as_of`。每次平均各用自身有效數。這些是觀測結果，未校正教練選擇偏差；未來建模需另定固定範圍及時間切分。

## Pitcher Decision Slice 11 決策樣本（2026-11-18）

無新增 HTTP API。Lab 快照增加逐年續投／換投數、原始與納入分母及半局 WPA 覆蓋。離線 `pitcher_decision_sample_v1` 以 `decision_id` 對齊合法名義選擇邊界、前置特徵、候選和實際行動標籤。半局結果依官方事件順序取得最後可靠局面；終點時間異常或結果缺漏維持空值。原始排除原因保留，候選名義集合不視為已證實當場可用。

## Swing Timing 回歸研究區（2026-11-15）

既有 `GET /api/batters/lab/swing-timing` 新增可選 `include_regression=false`；一般排行榜不執行額外回歸軸聚合。使用者展開「指標散點圖與回歸分析」時才傳 true，原查詢條件與最低 PA／Swing 門檻完整保留。回應 leaderboard 新增 `axis_metrics`／`axis_samples`（一般查詢為空），filters 新增 `axis_options`：保留 Stuff Attack 原 20 軸，加 21 項 K／BB 與三維對位軸，再加 Age／Season PA／Filtered Swings／Filtered Terminal PA 共 45 個不重複選項。此區不套用 Stuff Attack 的 Stuff+ 分箱門檻，原 Stuff Attack 功能不改。

事件軸依同年度正式 regular-season DB 精確鍵去重、球種／左右投打／打者球隊／投手球隊篩選；competitive 棒速門檻來自全季，再於選定條件內聚合。共用原 `_add_metric_flags` 情境定義（球種、球數、站側、投手手別、粗位置）與相同 Adjusted 置中公式；以向量化群組統計避免逐球員重複掃描。對位、Whiff、棒速、Ideal、K／BB 等重疊軸直接沿用本排行榜數值；距離／時間偏差以表格相同的絕對幅度供回歸，Attack Angle／RV／K−BB 等有方向的值保留符號。無法取得的軸維持缺值，指定對方球隊時 X／Y／Z 對位仍依既有契約缺值。

前端共用 `linearRegression.ts` 之單變量 OLS／Pearson r／R²／斜率／Student-t 雙尾 p；使用實際值、所有符合條件與姓名搜尋且 X／Y 有限的球員，不截前 200 名、不以缺值填零、不按 PA 加權。顯示合格／有效／排除樣本數；同軸或少於三人停用、無變異提示不能估計。換條件或軸清除舊結果，使用 request ID 拒絕過期回應，關閉折疊區卸載。原排行榜 PR／上色不改回歸資料尺度。16 項相關 Python 測試與 JS 數學檢查完成；正式 DB 首次聚合約 2.575 秒、同條件快取約 0.004 秒，不含瀏覽器。無畫面驗收。

## Swing Timing 五項篩選統計（2026-11-15）

`/batters/lab/swing-timing` 的 Horizontal／Timing／Vertical 共用主欄位在 Swing 後、Avg Miss Dist. 前加入 Avg Bat Speed、Ideal Bat Angle%、K%、BB%、K−BB%。沿用實際值／PR／Heatmap 與欄頭排序，表格使用可水平捲動的 1572px 最小寬度並填滿較寬容器；畫面待使用者驗收。

既有 timing API 的 leaderboard 新增 nullable `ideal_attack_angle_pct`／`k_pct`／`bb_pct`／`k_bb_pct`，填入既有 `avg_bat_speed`，並提供 `context_pa`／`bat_speed_swings`／`attack_angle_swings`。資料來自正式球季逐球 DB，以球種群／球種、投手手別、打者站側、打者球隊、投手球隊精確篩選；不使用整季排行榜 K／BB 替代條件結果。原 PA 欄與最低 PA 篩選仍是整季樣本，欄位提示另顯示新增數據的實際分母。

Avg Bat Speed 沿用 competitive swings 棒速口徑：門檻為球員整季非觸擊揮棒棒速第 10 百分位，或棒速≥60 mph 且擊球初速≥90 mph，再於當前條件內取合格棒速平均。Ideal Bat Angle% 沿用專案 Stuff Attack 的 Attack Angle 5°–20°（含邊界），分母為條件內有該欄位的非觸擊揮棒，並非 launch angle 或整季比例。K／BB 分母為條件內終結 PA（球種依最後一球），保留沒有追蹤的 PA，排除 truncated_pa；BB 含 intent_walk、不含 HBP，K 含 strikeout_double_play，K−BB 為百分點差。精確投球鍵去重，未知來源／零分母留 null，不從 summary 對位比例推算。新增 SQL 聚合依來源 DB mtime／size／WAL 版本快取；summary model 用 copy 合併，避免污染 Savant 既有快取。

實際 DB 2026 李灝宇：全條件棒速 71.348、Ideal 51.033%、K 23.901%、BB 8.242%、K−BB 15.659%（364 PA）；FF＋R 棒速 70.450、Ideal 30.275%、K 27.119%、BB 22.034%、K−BB 5.085%（59 PA）。指定 NYY 同樣精確篩選，但原 X／Y／Z summary 指標仍遵循既有 event 模式缺值契約。

## Batter Period 篩選、逐球分數與影片（2026-11-15）

`pitch_result=Hit` 僅保留該球形成 single／double／triple／home_run 的終結球；`pa_result=Hit` 先依日期窗內終結結果選出安打 PA，再與球種／球數／左右手等逐球條件取交集，保留該 PA 中符合條件的球。AVG 仍僅由面板內終結打數 H／AB 計算，不能把最終 PA 結果回填到前面的每一球；無終結 AB 顯示缺值而非零。

比較頁讀取正式逐球 Stuff／Location 快取，依既有精確投球鍵對位，未覆蓋仍留缺值，不訓練或補造分數。Discipline rows 保留影片識別／URL、投球鍵、balls／strikes／is_swing／zone，點選事件由 ZonePanel → Section → Board 傳到 PeriodDiscipline，使用既有 ComparisonPeriodVideos 解析播放器；換篩選清空選球。這不代表遠端影片保證可播放。Null 進階分數不轉成 0。

同球員年度來源快取最多 8 組、120 秒時間桶，依來源 DB／WAL、分數快取／WAL 與 Stuff metadata 的路徑、mtime、size 失效；回傳 copy 防止篩選污染。面板 flags 每次資料集只計一次，不變更統計口徑。2026 李灝宇（701678）6/12 前 0-0：87 球，終結 AB 8／H 0；PA Hit 保留 17 顆 0-0 球，Pitch Hit 為 0。該 87 球皆有正式 Stuff／Location／影片映射。量測同一服務查詢原約 1.713 秒，修改後冷載 1.610 秒、重複 0.703 秒；不含 HTTP／瀏覽器渲染。人工畫面驗收待使用者。

## In game 熱圖改用 Batter Personal 逐球平滑（2026-11-15）

使用者指定直接共用 Batter Personal 熱圖，預設 Swing%／Heatmap Blend=100%。Game／Pitcher Personal In game 改讀既有 `GET /api/batters/personal/discipline` 的 `tables.location_points`；該表新增 `p_throws`／`stand` 供前端正確篩選，既有列與統計不變。使用所選年度整季打者資料，按投手手別及當前打擊側篩選，可選僅看當前球數；這是整季描述圖，不宣稱當時已知的情蒐預測。

`StrikeZoneScatter` 與 In game 共用 `pitchLocationHeatmap.ts` 的原有 64×52 逐球高斯平滑、bandwidth、密度淡出及 Personal 配色。Swing% 是局部加權揮棒比例，另可選 Density／Bat speed，不讀取舊九宮格／17 區 PR 基準。3D 依原 plate_x／plate_z 投影，僅反轉一次 Personal 的顯示 X，熱圖延伸範圍依實際平滑區域建立，保留真實好球帶邊界。原始投球、球路、影片與 Pitch Scout API 不變；舊分區 API 保留但不再供此圖上色。未做畫面／瀏覽器驗收。

## Pitcher Decision 歷史特徵 Slices 6–10（2026-11-14）

無新增 HTTP API。Lab 快照新增 `temporalResearch`，由 `data/sample/petehub_pitcher_decision_slice6_v1.json` 至 `slice10_v1.json` 摘要產生，包含凍結參考期、研究方法、各年覆蓋、2024 固定驗證與限制。頁面不執行補抓／訓練，不提供行動建議；新增畫面只由使用者驗收。

獨立離線研究根目錄為 `data/research/decision_support_temporal_20261114/`；正式 Plus／Stamina／Performance State 保留。`observations`、`features`、`scored` 是訓練／稽核用倉儲，含結果欄位，不可整列傳入決策模型。下游只能明列選用以下契約：

- `pitch_features_YEAR.parquet`：官方 event ID、投手／打者 ID、投球完成時間、物理／位置前置欄位、獨立研究 Plus、模型與 cutoff、來源／角色／打者身分一致性、暖機或缺值原因；不含全場結束、失分或下一狀態。
- `decision_states_YEAR.parquet`：每個決策僅接嚴格早於當下的已觀測 prefix；Quality／Physical／Command 各有分數、近似 80% 抽樣區間、收縮權重、模型與支援狀態。SP 至少 35 球、RP 至少 10 球，>8h 中斷須重新暖機；本版 SP 評到 100 球、RP 評到 60 球，超出範圍決策保留缺值。`reliability` 是 n/(n+20) 收縮權重，非校準正確機率。三項分開，沒有生理電量百分比。
- `context_features_YEAR.parquet`：每個官方決策一列，包括暖機列；研究中性 WE、收縮 RE、PA-LI、參考樣本／回退旗標及模型 cutoff。不可靠壘包或時間保留缺值，缺 LI 不補 1。研究 PA-LI 是過去完成打者轉移下的預期絕對 WE 波動，非 FanGraphs 精確復刻。
- `candidate_state_priors_YEAR.parquet`：候選在本次登板前已結束登板的最後觀測狀態；`prior_state_available_at=max(退出事件時間, 納入投球的完成時間)` 必須嚴格小於 cutoff。不是本場前五球、準備度預測或實際可用性證明；`individual_ranking_allowed=false`。
- `pitch_labels_YEAR.parquet`／`context_labels_YEAR.parquet`：另存實現結果及標籤可用時間。模型參考下的 WPA／守方 RE24 不等於換人因果效果；原始來源 WPA 保留在既有 play 表。

2021 上半年無可用研究 Plus／參考模型；prefix 模型另以 7–8 月暖機至 9 月。2024–2026 均使用截至 2023 年底的凍結模型，2025／2026 僅評分與覆蓋，未以其結果挑選模型。研究分數 100 是過去參考中心，當年中位數不保證 100；110 不代表改善 10%。狀態收縮後的當年標準差仍可不同。

`validation.json` 與 `manifest.json` 保存時間／唯一性／正式 metadata 保留檢查及產物 SHA。2024 驗證僅為參考模型與已觀測 prefix 的描述；下一段預測、xWPA／xRE24 行動模型、因果效果、個別牛棚排名與預警晉升仍關閉。Slice 6 另修正代跑誤改當下打者的 parser，僅更新事件／決策 `batter_id`；剩餘來源身分歧異另列，後續對戰研究須確認或排除。

## Pitcher Decision 資料層 Slices 2–5（2026-11-14）

無新增 HTTP API。Lab build-time 快照新增 `dataFoundation`，由 `data/sample/petehub_pitcher_decision_slice2_v1.json` 至 `slice5_v1.json` 產生；只包含修復摘要、逐年事件／負荷／名義候選覆蓋與限制，不載入大型 Parquet 或執行下載／訓練。

離線資料在 `data/research/decision_support_pipeline_20261114/`：`events_YEAR` 是官方 eventIndex 鍵（實投與非投球事件分開）；`plays_YEAR` 是單一結果歸屬；`decisions_YEAR` 是前置局面與規則狀態；`appearances_YEAR` 保留零球登板；`roster_YEAR` 是完整比賽名單，非事後出賽名單；`runners_YEAR` 保留官方 runner movement／responsible pitcher（僅結果用途）。結果 WPA／RE 不複製到每球或前置特徵；無法定價的相鄰 WE／RE 邊界保留 null。時鐘與來源修訂造成的 Statcast／官方逐球對位不得僅依 pitch_number 假定相同。

`workload_YEAR` 以 UTC 決策時點只計 t'<t 的全隊全角色實投；1／3／7／14 日為滾動小時窗。`workload_sessions`／`closed_role_history` 處理同日多場、>8h 中斷、連續日及封閉後才可知的登板總用球／角色歷史。早期資料、未知時間／壘包與 3 場來源時鐘異常保留旗標。

`bullpen_sets_YEAR`／`bullpen_candidates_YEAR` 是名義候選及其過去負荷。72 組 active-roster 指定日期來源覆核不等於全日期驗證；其餘為 `official_game_roster_date_unverified`，衝突／不足與非法／已使用／被換下者拒絕。熱身、醫療及精確同日異動均未知；`warmup_available`／`body_available` 保留 null，`individual_ranking_allowed=false`。這些資料不能宣稱完整的當下可用牛棚或最佳決策。

## Pitcher Decision Lab 規劃快照（2026-11-12）

Slice 1 更新：快照新增 `sourceAudit`，來源為版本化 `data/sample/petehub_pitcher_decision_slice1_audit_v1.json`，展示逐年完成賽程／本機 IDs／既有 feed／實投鍵差異／官方換投事件及兩場待查清單。此區是資料核對結果，不提供下載或修復動作；六份公開 schedule GET 不使用 API key／cookie。完整逐場問題、逐日覆蓋與來源 SHA 保存在 `data/research/decision_support_slice1_20261112/`，不由頁面讀取本機任意檔案。

`/lab/decision-support` 是研究規劃與離線結果摘要頁，由 `/lab?area=pitcher` 的 Pitcher Decision Lab 入口進入。頁面沒有新增 API、下載、模型訓練或預警執行功能；離線研究進度見上述 Slices 契約，不修改既有授權。

唯一 Slice 狀態來源為 `PROJECT_TRACKER.json` 的 `pitcher-decision-support`。執行 `backend/scripts/export_pitcher_decision_plan.py` 會驗證依賴順序，產生 `frontend/data/pitcherDecisionPlan.json` 的 build-time 規劃／覆蓋快照及 `docs/PITCHER_DECISION_SUPPORT.md`。資料是 2026-11-12 本機例行賽盤點；WPA／RE24／LI、逐球快取與合格先發場次有各自分母，不代表正式因果訓練資料。缺年度單場成績檔保留 null。未來模型 API 於相應 Slice 先定義契約再實作。

## In game prior-date context / Pitch scout v1（2026-11-09）

`GET /api/batters/personal/pitch-scout` 沿既有 batters API 授權。必要 query：`year,batter_id,pitcher_hand=L|R|All,stand=L|R,before_date=YYYY-MM-DD,balls=0..3,strikes=0..2`；選填 `previous_type,previous_result`，首球兩者為 `__first__`，相鄰前球不在未篩選來源中則 `__missing__`。**不接收當球球種、結果或落點。**

回應 `pitch_scout_context_v1`／`mode=historical_conditional_reference`，只讀所選年度正規賽、`game_date < before_date`（整個當日排除）。固定打者／投手手別／打者站側，先以 game／PA／pitcher／pitch_number 精確相鄰建立前球，缺號不跳接；排除 PO／IN、automatic penalties 與未知描述。打者過去完成 PA>30，採樣至少30球：exact count＋previous type/result → exact count＋previous family → exact count → broad count（兩好球優先、打者領先、投手領先、平手／淺球數）。每層樣本不足才退；全不足明示 insufficient_history，不補聯盟或假球員資料。

`heatmap` 只含 Swing／HardHit／Whiff／Contact／Called Strike 五率，沿原 Discipline flags／分母；HardHit只計有終局事件且有效EV的fair BBE。17區、17吋與逐球高度正規化、缺位置與高度fallback數保留。`benchmark_status=context_rates`：**絕對比率，不是PR**；每格分母至少5才上色，Whiff／Called Strike反向，缺格中性灰。原整季PR API不改，前端可切回。

Scout 回傳條件樣本數、Swing／Take百分比、歷史揮棒球種family分布、集中區標靶（該區至少3次揮棒及分母）。標靶是zone/group中心，非實測瞄準點；位置不隨當球落點移動，環的收縮僅由原球路progress驅動。未訓練或驗證預測模型，不輸出個人意圖、最佳配球、早晚／切球上下緣。回應包含 cutoff、tier、source_version；後端來源DB／WAL版本鍵LRU，前端64項／120秒、同請求合併、有限下一球預讀與late-response guard。冷情境未就緒時Play等待；Pause／切球／離頁取消待播，不修改歷史球路。原側欄Sequence仍是全季描述性branch，非此prior-date預測器。

## In game exact-count season context（2026-11-05）

`GET /api/games/matchup-context?year=2026&pitcher_id=...&batter_id=...&batter_side=L&pitcher_hand=R&balls=1&strikes=2` 沿用現有 API 授權。year 2021–2100、正球員 ID、side／hand `L|R|unknown`、balls 0–3、strikes 0–2；固定路徑先於 game_pk 動態路徑宣告。

回應 `in_game_count_matchup_v1`，scope 為 `regular_season_exact_pre_pitch_count`。包含年／投打 ID／本機解析姓名／手別／球數、source_status，以及 pitcher／batter 的 status、summary、pitch-type rows。投手統計為全季同球數對該側打者；打者為全季同球數對該手投手，不是 head-to-head，也不是目前比賽樣本。未知手別 `unknown_hand`，缺 split `no_data`，缺季資料 `unavailable`；零分母值 null，不偽造零。

每列有 pitches、usage_pct、有效球速均值、Strike／Zone／Swing／Contact／Whiff、AVG、wOBA、HardHit。AVG 使用唯一 PA 最後有結果球之 H/AB，先確定 terminal 再篩球數／手別，排除既有 NON_AB events；wOBA 只用來源 woba_value／正 woba_denom，無年度權重補值；HardHit 是 ≥95mph／有效初速 fair BBE。Contact／Whiff 分母為 swings；denominators 回 pitches、swings、ab、woba、tracked_bbe。列 pitches<30 標 limited，非可信度認證。非有限數值不入有效數據。

來源只讀 regular-season 必要欄位與本機 player lookup／master，姓名缺漏使用既有本機 timing map，不從網路批抓。Server LRU 128 以 DB／WAL mtime+size、季／球員／手別／球數失效；client 生命週期快取最多48組且 latest-request guard 防換球／換人舊回應覆蓋。既有 replay rows 同步補 batter_name／pitcher_name，不修改軌跡及影片契約。

## Shared Query Parameters

Most pitcher analysis endpoints should share these parameters where possible:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Season year |
| `pitcher_id` | integer | MLBAM player id |
| `team` | string | Optional team filter |
| `start_date` | string | ISO date |
| `end_date` | string | ISO date |
| `pitch_types` | string[] | Repeated query param |
| `stand` | string | `All`, `L`, `R` |
| `counts` | string[] | Count buckets or exact counts |
| `results` | string[] | Pitch or PA result buckets |

## Authentication and Ballpark profile

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`
- `PATCH /api/auth/profile`
- `PATCH /api/auth/avatar` for a single pixel or 3D appearance

Registration accepts the existing `username` and `password` fields plus optional `favorite_team_id`. The value is either `null` or one of the 30 official MLB team IDs; unsupported IDs return validation error `422`. Authentication responses add `favorite_team_id`, derived `favorite_team_code`, and `avatar_setup_status` (`pending` or `default`).

`PATCH /api/auth/profile` is authenticated and partial. Sending `favorite_team_id: null` clears the home-team preference; omitting it preserves the current value. Sending `avatar_setup_status: "default"` records completion of the C1 neutral-avatar bootstrap, while omitting it preserves the current state. Full avatar appearance remains a D4 concern and is not stored by this contract.

## Official active roster

- `GET /api/teams/{team_code}/active-roster?year=2026`
- Optional `refresh=true` bypasses a fresh cache and attempts an official refresh.

Contract `official_active_roster_v1` reads only MLB StatsAPI `rosterType=active`; season participants, leaderboards and local pitch tables are never roster fallbacks. Each player exposes MLBAM ID, name, jersey number, position code/name/type and official status code/description. The response includes `retrieved_at`, nullable `source_as_of`, `cache_age_seconds`, a 30-minute `stale_after_seconds` threshold and explicit `fresh`, `stale` or `unavailable` freshness.

MLB StatsAPI does not publish a roster revision timestamp in this response, so `source_as_of` remains `null`; Petehub reports the honest retrieval time instead. A failed refresh returns a version-compatible disk cache as `stale` with a warning. With no valid cache it returns `unavailable` and an empty player list, never a reconstructed season roster.

## Recommended Endpoints

### Pitchers

- `GET /api/pitchers`
- `GET /api/pitchers/metric-explorer`
- `GET /api/pitchers/{pitcher_id}`

#### `GET /api/pitchers`

Query:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Defaults to `2026` |
| `role` | string | `SP` or `RP`; any non-`RP` value is treated as `SP` |

Response:

```json
[
  {
    "value": 650644,
    "label": "Aaron Civale (ATH)",
    "name": "Aaron Civale",
    "team": "ATH",
    "role": "SP",
    "games": 14,
    "starts": 14,
    "start_rate": 1.0
  }
]
```

#### `GET /api/pitchers/metric-explorer`

Returns one row per pitcher-season for the Pitcher Metric Explorer. Query parameter `year` selects the season. The response keeps only season-level fields and exposes a metric catalog with `key`, category, unit, direction and description so the client can safely populate arbitrary X/Y axes.

The first release joins traditional results/workload, standard estimator fields, season Stuff+／Location+／Pitching+, and the separately published 2026 Stamina signals by MLBAM ID. Missing joins remain `null`; they are never converted to zero. `source_status` reports whether the basic, Plus, advanced and Stamina sources were available. Regression is computed interactively by the client over the filtered complete-case pitcher sample and is descriptive rather than causal.

### Pitcher Personal

- `GET /api/personal/overview`
- `GET /api/personal/pitches`
- `GET /api/personal/discipline`
- `GET /api/personal/sequence`
- `GET /api/personal/movement`
- `GET /api/personal/rotation`
- `GET /api/personal/videos`
- `GET /api/personal/timing`

### Game Center

- `GET /api/games`
- `GET /api/games/{game_pk}/pitching`
- `GET /api/games/{game_pk}/pitchers/{pitcher_id}/location`
- `GET /api/games/{game_pk}/pitchers/{pitcher_id}/sequence`
- `GET /api/games/{game_pk}/pitchers/{pitcher_id}/shape`
- `GET /api/games/{game_pk}/pitchers/{pitcher_id}/replay`
- `GET /api/games/{game_pk}/pitchers/{pitcher_id}/tags`

The game-detail response returns the line score, plate-appearance feed, batting box and pitching box for one local Statcast game. Batting rows use the official MLB boxscore `battingOrder` when available: the hundreds digit is the lineup slot and the remainder is the substitution sequence, so a `401` player is displayed under the `400` starter and a zero-PA defensive replacement is retained. `AVG` and `ERA` use the official boxscore `seasonStats` snapshot, which represents the cumulative season through that game; PA／AB／H／HR and the remaining box-score counting fields stay game-only. Official boxscores are cached atomically under the year-scoped local data directory. If that source is temporarily unavailable, the service falls back to completed-PA batting rotation and local through-date ERA; the batting fallback preserves lineup-slot grouping for players with a plate appearance but cannot invent a zero-PA substitute.

Location and Sequence are loaded from top-level Game Center tabs beside Feed and Box Score; both use a dropdown limited to pitchers who appeared in the selected game. They are restricted to the requested `game_pk` and pitcher and reuse the Personal analysis payload shapes and filters without allowing filtered rows to create artificial pitch adjacency. Requests are prefetched for the initially selected pitcher and deduplicated/cached briefly in the browser. The Tags endpoint is loaded only when a pitcher name receives hover or keyboard focus. It adapts the released Slice 3 season-role roster and may append versioned `practical_v1` Lab-first profiles (`Pronation`, `Supination`, and LHB/RHB More Breaking Balls or More Offspeed). Primary Pair remains in the frozen research artifact but is omitted from the read view and hover card. Every displayed item remains a full-season descriptive snapshot, not a through-game-date view; if the requested season has no assigned tag, the endpoint may return a separately labeled most-recent prior same-role reference and never presents that reference as current. Practical profiles do not alter the frozen Slice 3 data or downstream research artifacts. Pitch Out is excluded from Location and Sequence analysis.

`shape` is the lazy-loaded read path for the top-level Movement tab. One response contains game-only HB／IVB, compatible release X／Z fields, pitch/result/count/batter-side/catcher filter fields, Plus/Stamina context when cached, and the existing PA/pitch/video identity. The browser caches this unfiltered pitcher-game payload and applies Movement filters locally. Movement values are inches using the existing Petehub convention (`-pfx_x * 12`, `pfx_z * 12`); release position remains in the payload for compatibility, but Game Center no longer exposes a standalone Release Point tab. Pitch Out remains excluded.

`replay` is a separate lazy-loaded game/pitcher payload using contract `pitch_trajectory_statcast_v1`. It returns the same local filter fields and pitch/video identity plus a 31-point release-to-plate path for each valid pitch: `progress`, `time_seconds`, `x_ft`, `y_ft`, and `z_ft`. The backend first reconciles Statcast's actual `release_pos_*` with the velocity/acceleration state defined at 50 feet, then integrates to the front of home plate (`y = 17/12 ft`). Each pitch is explicitly labeled `supported`, `limited_trajectory`, or `unavailable`; a closure difference greater than three inches stays visible as limited data and is never pulled artificially to `plate_x/z`, while missing release/velocity/acceleration fields produce no path. Pitch Out and pitchless events are excluded. Optional inning, inning_topbot, outs_when_up, home_score and away_score describe the situation before each pitch. Missing fields stay unknown. The replay Server-Timing metric measures service computation in milliseconds, excluding response serialization and transfer. The browser caches the unfiltered response for five minutes per API base, account, contract, year, game and pitcher and applies Replay filters locally. Consumers share in-flight requests. The final cancellation aborts the transport. This is a ball-path reconstruction only—not body motion capture or full fluid-physics simulation.

### Batter Lab

- `GET /api/batters/lab/swing-timing`

#### `GET /api/batters/lab/swing-timing`

Query:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Available cached season; currently `2023`–`2026` |
| `pitch_group` | string | `all`, `fastball`, `breaking`, `offspeed`, `other` |
| `pitch_type` | string | Optional Statcast pitch code such as `FF`, `SL`, `CH` |
| `pitcher_hand` | string | `All`, `L`, `R` |
| `batter_side` | string | `All`, `L`, `R` |
| `batter_team` | string | Batter's season team code or `All` |
| `pitcher_team` | string | `All` 使用 Savant summary；球隊代碼使用本機精確逐球 matchup mode |
| `minimum_swings` | integer | Qualification threshold after filters |
| `minimum_plate_appearances` | integer | Season PA qualification threshold; `5`–`700`, normalized to steps of `5` |

Returns `league`, `leaderboard`, `data_mode`, filter options and sample metadata. All percentage fields use the `0–100` scale. Distances remain in inches and timing offsets in milliseconds. Rate fields are aggregated by swings; average miss distance is weighted by estimated whiffs, and conditional directional distances are weighted by their corresponding category counts.

The request path only reads local Savant summary caches under `data/MissDistance`; refreshing those caches is an explicit offline operation and does not occur during page requests.

`batter_team` is exact in summary mode. Selecting `pitcher_team` switches to exact local pitch-level matchups (`data_mode=matchup_event`). This mode returns exact tracked swings, Whiff, Competitive Rate, Bat Speed, Swing Length and attack metrics; X/Y/Z alignment and Flawed/Perfect remain null because those event-level fields are absent locally. Current pitch-level `miss_distance` coverage is 2026 only.

#### `GET /api/batters/lab/swing-timing/player`

Lazy-loaded V2 player detail endpoint. Accepts the same pitch, hand, side and pitcher-team filters plus `batter_id`. Returns player/league summary, pitch-type matrix and Bat-Speed Gear Change fields. The Lab calls it only when a leaderboard row is expanded.

#### `GET /api/personal/overview`

Query:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Season year |
| `role` | string | `SP` or `RP`; defaults to `SP` |
| `pitcher_id` | integer | MLBAM player id |

Response includes:

- `selected_pitcher`: pitcher option metadata from `/api/pitchers`
- `summary`: cards for `Team`, `GS`, `IP`, `ERA`, `Stuff+`, `WAR`
- `tables.dashboard`: the source dashboard row
- `tables.br`: the source BR / rotation row when available
- `tables.pitch_type_matrix`: pitch-level `Stuff+`, `Location+`, `Pitching+` matrix when available

#### `GET /api/personal/pitches`

Query:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Season year |
| `pitcher_id` | integer | MLBAM player id |
| `start_date` | string | Optional ISO date |
| `end_date` | string | Optional ISO date |
| `limit` | integer | Sample table row limit, capped at `1000` |

Response includes:

- `summary`: pitch count, game count, first game date, last game date
- `charts.pitch_type_distribution`: pitch type counts and rates
- `tables.sample_pitches`: limited pitch-level sample rows for debugging and downstream UI wiring

#### `GET /api/personal/movement`

Returns:

- `summary`: pitch count, pitcher hand, pitch type count
- `charts.movement_scatter`: horizontal/vertical break points for all valid filtered rows
- `tables.movement_summary`: pitch-level usage, movement, and velocity summary

#### `GET /api/personal/discipline`

Returns:

- `summary`: discipline metrics including swing, whiff, CSW, zone, chase, first-pitch strike
- `tables.discipline_summary`: one-row summary table
- `tables.stand_split`: L/R batter split table

#### `GET /api/personal/sequence`

2026-11-07: optional `previous_pitch` conditions anchor pitches on the immediately preceding `pitch_number` in the same game/PA, annotated before side/count/result filters. `__first__` selects pitch number 1 (no previous pitch); omitted/`All` preserves existing behavior. Gaps remain unavailable and do not borrow an earlier pitch. In game uses the pitcher's season scope plus current `stand`, exact `count` and this previous-pitch condition; `condition_count` is the current count and `condition_pitch=All`. `conditioned_count_pitch_mix` uses the existing Conditioned branch rule: retain matched anchors and their actual downstream PA rows/count descendants, without re-applying the previous-pitch predicate to those descendants. It does not filter on the currently selected pitch type or treat the distribution as a prediction.

Query:

| Param | Type | Notes |
| --- | --- | --- |
| `year` | integer | Season year |
| `pitcher_id` | integer | MLBAM player id |
| `start_date` | string | Optional ISO date |
| `end_date` | string | Optional ISO date |
| `current_pitch` | string | Optional pitch filter; defaults to `All` |

Returns:

- `summary`: filtered pitch snapshot
- `tables.shallow_sequences`: shallow-count sequence outcomes
- `tables.two_strike_sequences`: two-strike sequence outcomes

#### `GET /api/personal/rotation`

Returns:

- `summary`: game count, pitch count, total WPA
- `charts.wpa_games`: game-level WPA and cumulative WPA rows
- `tables.game_log`: game-level pitch/velo/spin/batter counts
- `tables.fatigue_by_inning`: inning-level fatigue proxy for selected or latest game

#### `GET /api/personal/videos`

Returns cached video links from DuckDB columns:

- `play_id`
- `video_url`

The endpoint does not call StatsAPI or Baseball Savant at request time.

#### Admin pitch-video backfill

- `POST /api/admin/jobs/backfill-video-lookup?year=2026&batch_size=50` queues the existing missing-game lookup worker only; it does not refresh pitches or recompute models. A queued/running video job is returned instead of queuing another (single backend process, including other seasons).
- `GET /api/admin/video-lookup-status?year=2026` adds `complete_games` / `missing_games` against that season's `games` table. A cached game counts as complete only when both pitch and player lookup rows exist, matching the worker's skip rule; this is not a per-pitch playback guarantee. `active_job` is global, `latest_job` is season-scoped, and `coverage_error` indicates a temporarily unreadable database, not zero coverage.
- `/admin/updates` exposes a dedicated start/resume button, persisted coverage refreshed every five seconds, partial-failure counts and retry guidance. Coverage updates after each 50-game save, not after every request. Job results remain available via `/api/admin/jobs/{job_id}` during the backend process lifetime.
- Closing/reloading the page does not cancel the backend job. The backend must stay running; after a restart the in-memory job status is lost, but saved CSV/DuckDB mappings are reused on the next explicit click. There is no automatic restart or durable queue claim.
- Both endpoints retain the router's server-side admin-role **and** exact `peter1010` username requirement. No backfill runs simply by opening the page. Play IDs/links come from official StatsAPI; missing or unplayable source videos are not fabricated.

#### `GET /api/personal/timing`

Returns Swing Timing / Miss Distance payloads when a yearly CSV exists under `data/MissDistance`.

- `summary`: swings, whiff rate, pitch type count
- `charts.x_timing_points`: tied-up / centered / flail points
- `charts.y_timing_points`: late / on-time / early points
- `charts.z_timing_points`: over / lined-up / under points
- `tables.timing_by_pitch`: pitch-level timing summary

### Starter Stuff

- `GET /api/stuff/leaderboard`
- `GET /api/stuff/pitch-shapes`
- `GET /api/stuff/pitcher-detail`

#### `GET /api/stuff/leaderboard`

Query parameters are `year`, `role=All|SP|RP`, `team`, and `minimum_ip`. The endpoint reads the atomic daily snapshot and never runs model inference during an HTTP request. It returns per-pitch-type Stuff+, Location+, and source-gated Pitching+ maps (`FA/SI/FC/FS/SL/CU/CH/KC/FO`), each season-level Plus score, `data_as_of`, model versions, warnings, and per-metric `source_status`.

Pitching+ overall and pitch-type values use the newest complete-feature export available. When its date trails the current pitch source, the response keeps the values, reports `source_status.pitching_plus=stale`, exposes `pitching_data_as_of`, and returns an explicit warning so the UI never implies that different metric cutoffs match.

### Pitching+ Lab

- `GET /api/pitching/overview`
- `GET /api/pitching/pitcher`

Both responses include `data_as_of`, `cache_status`, and warnings. The overview additionally reports `source_data_as_of`, so an incomplete newest tracking date is visible instead of silently presenting the export as current.

### RE24 & Leverage Lab

- `GET /api/leverage/overview?year=2025|2026`
- `POST /api/leverage/calculator`

The overview returns two explicitly separated reliever leaderboards: `estimated_rows` from the local regular-season pitch store and `reference_rows` from `data/Reliever/<year>_reliever_wpa.csv`. Local WPA is measured once per plate appearance from consecutive PA-boundary `home_win_exp` states; raw pitch-level `delta_home_win_exp` is never season-summed. A fixed 2025 component calibration (`+WPA × 0.936080`, `-WPA × 1.030875`) is applied to 2025 and 2026 and identified in `model_version`; it was stable under an MLBAM-ID parity holdout. Reference players without a local relief appearance are excluded, with a warning when mixed-role reference scope may still differ. The response also returns per-metric linear validation diagnostics (`correlation`, `r_squared`, `mae`, `rmse`, `bias`, `slope`, and `intercept`), local and reference timestamps, model version, warnings, and the empirically derived runs-per-win value.

The calculator accepts entry and exit inning, half, score, outs, and base occupancy. It estimates endpoint WPA, RE24, REW, gmLI, exLI, an endpoint span-LI proxy, WPA/LI proxy, and SD/MD result. `inLI` and Clutch remain unavailable because two endpoints do not contain the complete plate-appearance sequence required by those metrics. LI is an empirical Statcast state estimate and is not represented as an exact FanGraphs value.

### Stamina Lab

- `GET /api/stamina/overview?year=2026`
- `GET /api/stamina/research-curves?year=2026&pitcher_id=<mlbam_id>`
- `GET /api/stamina/game-states?year=2026&pitcher_id=<mlbam_id>`
- `GET /api/stamina/physical-stability?year=2026&pitcher_id=<mlbam_id>`
- `GET /api/stamina/command-retention?year=2026&pitcher_id=<mlbam_id>`
- `GET /api/stamina/incremental-validation?year=2026`
- `GET /api/stamina/season-summaries?year=2026`
- `GET /api/stamina/external-validation?year=2026`
- `GET /api/stamina/season-bias-repair?year=2026`
- `GET /api/stamina/leaderboard?year=2026`

The overview reads the generated `data/derived/stamina_lab_<year>.json` audit. Slice 11 retains league multi-signal family curves and exact-pitch-type early-reference diagnostics. `slice11_game_state` exposes observed-state v1.1: prior-season empirical-Bayes exact-type opening baselines, exact-pitch-type workload splines, fixed first-20-pitch family weights, inning-clustered uncertainty, single-game Overall/family Stamina+ and season-level diagnostics.

`research-curves` reads `stamina_v2_multisignal_<year>.parquet` and returns all game/window family rows for one starter so the client can select a game locally. Values are within-appearance deviations from at least three early pitches of the same exact pitch type; movement and release-point fields are unsigned distances from the early centroid. The response is descriptive, not a leaderboard or next-start forecast.

`game-states` reads `stamina_game_states_<year>.parquet` and `stamina_game_state_windows_<year>.parquet`. It returns each eligible start's Overall/Fastball/Breaking/Offspeed Game Stamina+, 80% interval, reliability, rolling 3/5-start state and 20-pitch-window retention. Overall requires 15 supported pitches after pitch 20 and at least 80% fixed opening-family coverage; each family requires 5 late pitches. An unobserved family keeps its opening weight, uses the league family-retention prior and adds uncertainty instead of being renormalized away. Unsupported values remain null.

`physical-stability` reads `stamina_physical_games_<year>.parquet` and `stamina_physical_windows_<year>.parquet`. Contract `stamina_physical_signal_contract_v1` compares every later pitch with at least three first-20 pitches of the same exact pitch type. Velocity, spin-vector, movement-vector, release-point, extension and arm-angle drift remain separate components; contract `stamina_physical_stability_v1` robustly standardizes them on 2023, uses fixed weights, partial pooling and an 80% interval. Missing fixed weight receives a league-neutral contribution and lowers reliability instead of becoming zero or being silently renormalized. The endpoint is research-only and describes public tracking stability, not injury risk, intent or physiology. Rebuild Slice 15–16 with `python backend/scripts/build_stamina_lab.py --year 2026 --physical-stability-only`.

`command-retention` reads `stamina_command_games_<year>.parquet` and `stamina_command_windows_<year>.parquet`. Contract `stamina_command_retention_contract_v1` uses at least three same-game first-20 exact-type pitches, a frozen 2023 early-Location/pitch-count/pitch-type Ridge expectation, and the fixed first-20 family mix. It returns Overall and family 20-pitch windows plus game-level Command Retention+, reliability and 80% intervals. Higher means Location+ held up better than expected; it is research-only and is not an injury, physiology or future-start prediction.

`incremental-validation` reads `stamina_incremental_validation_<year>.json`. Contract `stamina_incremental_validation_v1` fits on 2025 and evaluates on 2026: a 21–40 early-Quality baseline is compared with a challenger adding Physical Stability+ and Command Retention+ to explain 61–80 Quality retention. The response exposes matched coverage, RMSE, rank correlation, calibration, distinctness gates and `composite_release_eligible`. The current challenger did not improve RMSE, so no composite score is released.

The overview additionally exposes Slice 19 from `stamina_product_integration_<year>.json`. Contract `stamina_product_integration_v1` freezes the `keep_separate` product decision, representative-pitcher audit and personal-page rules. Pitcher Personal requests the existing game-state, physical-stability and command-retention endpoints in parallel, aligns them by game and preserves each signal's own interval and reliability. This does not create a new score or alter the leaderboard response.

`season-summaries` reads `stamina_season_summaries_<year>.parquet`. It reliability-weights the observed game scores, carries both measurement and between-game uncertainty into an 80% interval, and applies scope-level empirical-Bayes partial pooling. Contract `stamina_observed_season_state_v1_1` qualifies Overall with at least 10 eligible starts, 150 supported late pitches and season-level reliability of 0.70; family scopes require 8 eligible starts, 50 supported late pitches and the same season-level reliability floor. Mean single-game reliability remains diagnostic but is no longer a hard season-ranking veto because repeated starts can yield a precise season estimate even when individual games are noisy. Only qualified rows receive an unadjusted diagnostic rank.

`external-validation` reads the frozen game-state and season-summary artifacts for the requested year and its prior year. Contract `stamina_observed_external_validation_v1_1` checks coverage, pitch RMSE gain, game-level and season-level ceiling neutrality, within-game consistency, qualified support, season precision and weighting sensitivity under the v1.1 season gate. Cross-season pitcher rank is descriptive only and is not a release gate because the score measures season state rather than a permanent trait. The unadjusted season ceiling gate still fails as expected; the downstream frozen 2025 correction must pass its separate untouched-2026 audit before publication.

`season-bias-repair` exposes contract `stamina_observed_season_bias_repair_v1_1`. It fits separate Overall/Fastball/Breaking/Offspeed low-degree early-Stuff+/velocity splines with Ridge alpha 10 on v1.1-qualified 2025 summaries only, adds correction uncertainty from 100 bootstrap refits, and evaluates the frozen correction once on 2026. Adjusted rows are written to `stamina_adjusted_season_summaries_<year>.parquet`; official ranks additionally require row-level adjusted reliability of at least 0.70. The revised 2026 audit passed every gate: maximum ceiling correlation 0.114, minimum median reliability 0.814, maximum median 80% interval width 4.052, at least 132 qualified pitchers per scope, minimum weighted-vs-unweighted rho 0.983 and minimum retained score spread 0.615. Therefore `leaderboard_release_eligible=true`, with the explicit limitation that 2026 is the only untouched external season for this correction version.

`leaderboard` is the release-gated Slice 14 read path. It refuses a season unless its bias-repair audit is eligible and identifies that season as the untouched test year. Rows are Starter-only qualified Overall adjusted scores, ordered by the persisted official adjusted rank. The response also exposes starts, eligible Stamina games, average pitches, 80% interval, adjusted reliability, and separately qualified Fastball/Breaking/Offspeed scores; a family remains null when it fails its own support or adjusted-reliability gate. Research-only `quality_game_stamina_plus`, `physical_stability_plus` and `command_retention_plus` are separately calculated means that each require at least 10 eligible games; they remain null below that threshold and never change the official rank. Contract `stamina_observed_season_leaderboard_v1_1` currently publishes 149 Overall rows for 2026 and explicitly describes observed in-season retention rather than physiology or next-start prediction.

Game Stamina+ is an observed performance-retention index with league average 100. It describes only the pitches seen in that appearance, does not predict the next start, and is not presented as a permanent trait or direct physiological measurement. Depth and other physical signals remain separate explanatory fields.

The full artifact set is rebuilt outside HTTP requests with `python backend/scripts/build_stamina_lab.py --year <year>`. Slice 11 diagnostics use `--slice11-only`; the observed single-game and season timeline artifacts use `--game-state-only`; Slice 15–16 use `--physical-stability-only`; Slice 17–18 use `--command-validation-only`; Slice 19 uses `--product-integration-only`. If the season DuckDB changes after generation, the overview reports `dataset_status=stale` and warns that the research dataset must be rebuilt before modeling.

### Starter Discipline

- `GET /api/discipline/leaderboard`
- `GET /api/discipline/swing-map`
- `GET /api/discipline/pitcher-detail`

### Pitcher Similarity

2026-12-05 B1–B4已接本機預建摘要。canonical URL `/pitcher-similarity`，Pitcher Lab有入口；打者`/batters/lab/similarity`仍為D3預留。沿既有身份驗證，不提供公開繞過。UI待本人驗收。

- `GET /api/similarity/options?year=2026`：2021–2026年度投手目錄、可用特徵組、細分類定義、來源截止日／版本／門檻。ML Active Spin明示disabled，不以官方彙總替代。
- `GET /api/similarity/search?year=2026&pitcher_id=694973&feature_set=core&match_mode=shape&hand_mode=same&limit=30`：`feature_set=core|spin|pose|spin_pose`、`match_mode=shape|named`、`hand_mode=same|arm_side`。`limit` 1–1000；`team`／`role=All|SP|RP|Mixed`／`find`只篩展示，不重算reference或排名。本人排除。response有`state`、`reason`、query身份、dataset／algorithm／result版本、reference尺度／權重、排除原因、候選原rank／score／distance／雙側coverage／共同usage／分項成本／未配對球種、warnings及門檻。
- `GET /api/similarity/comparison`：同scope query再加`candidate_id`與可選`expected_version`。回兩人合格profiles、支持球數、配對indices、逐項原值／單位／環形或線性差／參考尺度／家族差異、未配對與來源剩餘mass。candidate必須在該scope母體；不自動換人。版本不符409。
- `GET /api/similarity/subtypes?year=2026&subtype=All&hand=All&team=All&find=&offset=0&limit=100`：單位為投手×球種，`hand=All|L|R`，offset 0–5000、limit 1–100。物理規則細分、總列數及定義；Gyro／Traditional待模型准入。
- `POST /api/similarity/manual-shape`：C1已實作，見下方手動契約。

GET只讀來源指紋及預建JSON；不聚合母逐球、不下載、不訓練／回填。缺摘要、來源更新或內容校驗不合409；不存在年度球員404，模式／候選不合法422，讀檔失敗503。query支持不足回200 `state=unavailable`／reason／空候選；null不補0。reference固定同年scope、先於展示篩選。球路以雙側完整usage做一對一配對，未配對及不達支持球路皆保留成本；見主文件第8節。`compute_ms`為首次server計算，非每次HTTP或UI載入時間。

工作台URL保存`year,pitcher_id,candidate_id,feature_set,match_mode,hand_mode,team,role,search,top_n,tab,subtype,subtype_hand,subtype_team,subtype_search,offset`；不是舊設計的`mode`／`top_n` API參數。URL還原與離頁request guard獨立於全域Personal選人state。

#### C1–C3 手動假想球路（2026-12-06）

- `POST /api/similarity/manual-shape` body：`year,hand,feature_set,match_mode,hand_mode,length_unit=in|cm,speed_unit=mph|kmh,extension_unit=ft|cm,spin_convention=savant|statcast_axis,usage_mode=equal|explicit,pitches`。1–8種不重複球種；每項`pitch_type,hb,ivb,velocity`與可選`usage_pct,rpm,spin_direction,direction_deviation,arm_angle,extension`。欄位有限且拒額外key／bool／非有限值；進階模式要求完整值。equal必須省略或null個別usage；explicit每項>0且合計100%（浮點容差1e−6）。邊界見主文件第9節及Pydantic schema。
- response：`query_identity.kind=synthetic`／hash（無MLBAM ID）、`manual_version`、canonical query（in／mph／ft／Savant方向）、年度／reference／dataset／result版本、完整候選／原rank／score／配對coverage／共同mass／成本／排除與warnings。無本人排除，假想不進reference。來源支持不可造值：query profiles的pitch_count／core_n為null、supports為空。
- `POST /api/similarity/manual-comparison?candidate_id=...&expected_version=...`：相同body，版本不符409、候選不合422；回真實B身份、兩側profiles、一對一匹配、原值／尺度／差異，A支持量null、B支持量實測。新輸入或源資料版本不得套用舊結果。
- `GET /api/similarity/conversion-options`：幾何available、模型conversion／ML Active Spin disabled，附來源盤點hash／日期／缺口。沒有可呼叫的訓練端點，未deserialize舊模型。
- `POST /api/similarity/shape-geometry` body：`hb,ivb,length_unit,spin_direction?,spin_convention`。回`kind=synthetic_geometry`、Savant方向、atan2位移方向及最短絕對方向差；零向量方向／差null。不是物理逆解或整季方向差。

手動工作台`/pitcher-similarity-manual`與真實查詢分開state，URL以`manual` JSON保存條件（最多12000字元／8球種），另存`year,candidate_id,pitch,team,role,search,top_n`。字串錯誤／不完整或未知key明示錯誤，原A1設計JSON保留作歷史凍結，不再當作端點尚未實作的依據。所有API沿既有登入；不掃母表、下載、訓練、回填或造支持量。

### Pitcher Comparison

- `GET /api/comparison/period/options`
- `GET /api/comparison/period/date-range`
- `GET /api/comparison/period/overview`

Pitcher labels in `period/options` use the latest regular-season team found in the yearly pitch store; an older team value in the annual comparison CSV is only a fallback. Pitcher roles are also derived from regular-season appearances using the shared `GS / G > 0.3` rule, so a stale CSV role cannot classify a starter as a reliever. The cached comparison pool is keyed by both the comparison CSV and pitch-store modification times, so a daily data refresh invalidates stale team or role labels without requiring a service restart.

`period/date-range` additionally returns `current_team`, `transfer_count`, and chronological `team_stints`. A stint is a contiguous run of games for one team, so A → B → A is represented as three stints and two changes. Each stint includes `stint_index`, team, first/last appearance date, pitch count, game count, and a display label. The Period Comparison UI offers a one-click before/after comparison for two stints and explicit Period A／B stint selectors when more than two stints are detected.

Period overview player cards derive their team from pitches inside each requested window. A single-team window displays that team; a manual window spanning multiple teams displays `N Tms` and exposes the ordered team list in player metadata.

### Models

- `GET /api/models/movement`
- `GET /api/models/spin-breakdown`

### Pitcher Performance State Research

- `GET /api/performance-state/overview`
- `GET /api/performance-state/leaderboard?year=2026&role=SP|RP&target=process_collapse|result_collapse|return_to_baseline|strong_rebound&minimum_forecasts=5`
- `GET /api/performance-state/player?year=2026&pitcher_id=<id>&role=SP|RP`
- `GET /api/performance-state/shadow`
- `GET /api/performance-state/v2-audit`
- `GET /api/performance-state/v2-slice14-audit`
- `GET /api/performance-state/v2-slice15-audit`
- `GET /api/performance-state/v2-slice16-audit`
- `GET /api/performance-state/v2-slice17-audit`
- `GET /api/performance-state/v2-slice18-20-audit`
- `GET /api/performance-state/v2-slice21-22-audit`
- `GET /api/performance-state/v2-strict-2026-replay`
- `GET /api/performance-state/v2-lab?year=2026&role=SP|RP&target=process_collapse|result_collapse|return_to_baseline|strong_rebound&minimum_forecasts=5`

`overview` reads the precomputed Slices 0–9 audits. It exposes the frozen collapse/rebound label contract, appearance-level coverage, leakage-safe 2025 development, 2026 external diagnostics, role-pooled state-space diagnostics, Markov regimes, GAS+HAR volatility, the GJR-GARCH challenger, POT-EVT/CAViaR tail diagnostics, and separate collapse/rebound forecast validation. Slice 3A records actual pitcher-role calendar gaps, 2025-only timing-policy comparisons, explicit 60-day reset behavior, corrected five-day/calendar-day half-life units and the expanded low-persistence grid. HTTP requests never fit a model.

`player` returns the selected pitcher's role-specific appearance timeline with the actual days since the prior same-role appearance, observed process/result scores, single-game WPA／RE24／WPA-LI and per-PA forms, mean Stuff+／Location+, collapse/rebound labels, one-step state forecasts, filtered Stuff/Command/Result states, HMM prior/filtered regime probabilities, EWMA/GAS/GAS+HAR/GJR variance forecasts, EVT extreme probability/supported severity, CAViaR 95% loss quantile, and Slice 8 probabilities/alerts for each separate target. SP and RP histories remain separate for dual-role pitchers. These states are research-only performance estimates and do not overwrite Stamina+, diagnose fatigue or predict injury.

`leaderboard` is the Slice 10 research-board payload. It reads the frozen forecast and filtered-state Parquet files, never trains a model, and returns one row per pitcher-role with the latest evaluated pre-appearance probability, season mean probability, event count/rate and last evaluated date. It also returns the selected feature layer, amended-2026 validation metrics and release gate. The ranking is retrospective over completed appearances; it is explicitly not the next-game forecast planned for Slice 11. Conditional rebound boards contain only appearances following a same-role process collapse and do not pad missing opportunities.

`shadow` reads the Slice 11 immutable long-format ledger and monitoring audit. The ledger key is year／pitcher／role／game／target; an existing key's probability is never overwritten, and a later source mismatch is counted as a preserved conflict. The initial 2026 population is labeled `historical_backfill`; only newly observed keys in later rebuilds can be labeled `prospective_append`. Monitoring reports calibration and confusion counts separately for every role-target pair. The integration gate remains closed until untouched 2027 data and at least 250 truly prospective rows per role-target are available. This endpoint does not produce a scheduled-next-game forecast.

`v2-audit` reads the independent Slices 11A–13 audit. It exposes yearly eligibility/exclusion counts, opener／traditional-starter／bulk-reliever classifications, harmonized 2023–2026 warehouse coverage, and the strict expanding-window folds 2023→2024, 2023–24→2025 and diagnostic-only 2023–25→2026. Raw and cleaned cohorts remain separate; onset and persistent collapse are separate targets. Historical Plus values were retrospectively generated with the current frozen Plus models, so this endpoint validates the Performance State layer rather than claiming pristine out-of-sample Plus-model validation.

`v2-slice14-audit` reads the independent Slice 14A/B artifact. Slice 14A reports pitcher-cluster bootstrap intervals, calibration slope/intercept/ECE and evidence status for each fold, role and target. Slice 14B fits the advanced state/regime/volatility/tail/forecast stack on 2023–2025 and evaluates once on diagnostic-only 2026; it does not touch v1 artifacts or the 2027 prospective holdout.

`v2-slice15-audit` is the 2027 prospective-shadow readiness and monitoring contract. It fingerprints every Slice 14 input, locks training years/thresholds/calibration, reports whether an untouched 2027 source exists, and keeps the integration gate closed until append-only predictions and post-game observations reach at least 250 rows per role-target. When the source is absent it returns `awaiting_untouched_2027_source` with zero predictions; it never trains during an HTTP request.

`v2-slice16-audit` is a research-only optimization challenger. It develops on 2023–2024, selects between stable EWMA/MA5 and workload/context features on 2025, refits on 2023–2025, and evaluates once on the fixed 2026 diagnostic. It reports prevalence baselines, frozen Slice 14 metrics, pitcher-cluster bootstrap intervals, and a repaired release gate that explicitly rejects zero-variance baseline-only predictions. It never overwrites Slice 14/15 and keeps production integration closed.

`v2-slice17-audit` calibrates only the Slice 16 challenger. It selects raw, Platt or isotonic calibration on the 2025 window, applies the selected calibrator to a 2023–2025 refit, and reports raw-versus-calibrated Brier/log-loss on fixed 2026 diagnostics. A calibration is retained only when both Brier and log-loss are not worse; it does not replace Slice 14/15 automatically.

`v2-slice18-20-audit` contains three research-only diagnostics: Slice 18 empirical-Bayes pitcher partial pooling, Slice 19 residualized-workload selection-bias sensitivity, and Slice 20 SP/RP plus dominant-arsenal subgroup calibration. All use 2023–2024 development, 2025 selection and 2026 fixed diagnostics; none claims causal workload effects or retunes production probabilities.

`v2-slice21-22-audit` contains strict forward rolling-origin folds (2023→2024, 2023–2024→2025, 2023–2025→2026) for global, partial-pooling and residualized-workload challengers, followed by a research-only freeze decision. A retained challenger is never a formal model replacement; the response explicitly keeps production integration closed until untouched 2027 evidence exists.

`v2-strict-2026-replay` is a pre-registered retrospective holdout replay. Its role-target layer map, feature policy, 2025 Platt calibration rule and fixed false-alert threshold are fingerprinted before the 2026 state files are loaded for scoring. Because this project has previously inspected 2026, the response explicitly does not call it an untouched test; 2027 remains the only untouched prospective year.

`v2-lab` is the research-page synchronization contract. For the frozen 2026 diagnostic it aggregates Slice 14 role-target-specific probabilities as the Lab primary board, joins latest/season-mean deltas from Slice 18 partial-pooling and Slice 19 workload-bias challengers, and exposes the Slice 20 subgroup monitor, Slice 22 freeze decision and strict-replay status. It does not replace the formal `/leaderboards` model, overwrite v1 player timelines, or fit a model during an HTTP request; non-2026 requests should use the existing v1 Lab endpoint as fallback.

The Slice 10/11 player chart plots two same-scale performance series by appearance date, not a probability line. Process/rebound targets compare observed `process_score` (personal-baseline-adjusted Stuff+ and Location+ mean) with the mean of the available pre-appearance Stuff and Command state forecasts. Result collapse compares observed `result_score` (personal-baseline-adjusted RE24/PA and WPA/LI/PA mean) with the pre-appearance Result state forecast. Red solid circles/line are actual values, blue diamonds/dashed line are forecasts, and a light vertical dashed connector shows each game's forecast error; a purple ring marks a target event that was also alerted. Hover/focus exposes WPA, RE24, WPA/LI, Stuff+, Location+, both scores, all four target probabilities and the selected target's outcome. Forecast probabilities remain separate from forecast performance values.

Artifacts are rebuilt with `python backend/scripts/build_performance_state.py`; `--slice4-6-only` reuses the frozen v1.1 filtered states. Slice 4 compares 2–5 diagonal-Gaussian HMMs on 2025 and applies filtered, never smoothed, probabilities with elapsed-time transitions and 60-day stationary resets. Slice 5 fits Student-t GAS then a strictly lagged HAR correction with a 2025-only log-to-level smearing factor. Slice 6 uses `arch`'s Student-t likelihood with a constrained SciPy panel optimizer, resetting pitcher-role boundaries rather than concatenating unrelated players; per-pitcher GARCH fits are rejected for insufficient history. Outputs are `performance_state_slice4_6.json` and `performance_state_advanced_<year>.parquet`.

`--slice7-only` reads the frozen advanced artifacts and writes `performance_state_slice7.json` plus `performance_state_tail_<year>.parquet`. POT candidates compare 90%/92.5%/95% thresholds and declustering run lengths 0/1/2 using only the chronological 2025 fit/validation split; candidates use a comparable full-validation censored likelihood, with `log(1-q)` below the threshold and `log(q)+GPD density` above it. The final GPD is bootstrapped 100 times and audited with KS fit, support coverage, held-out alert recall and false-alert rate. EVT survival is used only when the requested raw extreme threshold lies above the fitted POT threshold; otherwise the frozen 2025 empirical survival is returned with `evt_tail_supported=false`, and expected severity remains null. CAViaR compares SAV and asymmetric-slope specifications on 2025 validation, then reports 2026 quantile loss and Kupiec unconditional coverage.

`--slice8-9-only` reads the frozen Slice 0–7 artifacts and writes `performance_state_slice8_9.json` plus `performance_state_forecasts_<year>.parquet`. For every SP/RP target, 2025 is divided chronologically into 60% training, 20% probability calibration and 20% validation. Five cumulative penalized-logistic layers are compared from lagged baseline through latent-state forecast, HMM prior, GAS+HAR and EVT; XGBoost with GJR/CAViaR is retained as a challenger. Current-appearance filtered states and innovations are forbidden predictors. Slice 9 applies the frozen choices to the amended 2026 external diagnostic and records PR-AUC, Brier/log loss, calibration bins, fixed false-alert metrics, pitcher-cluster bootstrap intervals, dominant-arsenal subgroups and explicit pass/fail gates. Targets remain separate and the overall decision is `keep_research_only`.

`--slice11-only` reads the existing frozen forecast and filtered-state artifacts; it does not refit any model. It atomically appends unseen keys to `performance_state_shadow_ledger.parquet` and writes `performance_state_slice11.json`. Performance State rebuilds are not currently part of the daily pipeline; the data-freshness report therefore labels this dataset `manual frozen-model rebuild · immutable append ledger` instead of implying automatic currency.

`--slice11a-13-only` builds only the independent v2 artifacts: `performance_state_v2_contract.json`, `performance_state_v2_slice11a_13.json`, `performance_state_v2_warehouse_<2023|2024|2025|2026>.parquet` and `performance_state_v2_predictions_<2024|2025|2026>.parquet`. It fixes the leverage reference to 2023, never rewrites v1 artifacts, and keeps 2027 untouched.

`--slice14-only` builds `performance_state_v2_slice14.json`, one advanced state Parquet per year, and `performance_state_v2_slice14_predictions_2026.parquet`. It requires the Slices 11A–13 warehouses and uses 2023–2025 for all fitting/model selection; 2026 is diagnostic-only.

`--slice15-only` writes the readiness artifact `performance_state_v2_slice15.json`. It fingerprints the frozen Slice 14 inputs and checks for `data/MLB2027/mlb_2027.duckdb`; it does not materialize, refit or retune a 2027 model. The source must be available before a future append-only materialization step can create prospective rows.

`--slice16-only` writes `performance_state_v2_slice16.json` and `performance_state_v2_slice16_predictions_2026.parquet`. It is a non-destructive challenger build using only frozen Slice 14 state inputs; 2026 remains diagnostic-only and no production artifact is changed.

`--slice17-only` writes `performance_state_v2_slice17.json` and `performance_state_v2_slice17_predictions_2026.parquet`. It calibrates the Slice 16 challenger using the temporally separate 2025 selection window; it never refits Slice 14/15 or opens production integration.

`--slice18-20-only` writes `performance_state_v2_slice18_20.json`, plus separate Slice 18 and Slice 19 2026 challenger prediction Parquets. It performs partial-pooling, workload-sensitivity and subgroup-calibration diagnostics without changing frozen production inputs.

`--slice21-22-only` writes `performance_state_v2_slice21_22.json` with forward-fold metrics and the non-production freeze decision. It does not rewrite Slice 14/15 or open any integration gate.

`--strict-2026-replay-only` writes `performance_state_v2_strict_2026_replay.json` and `performance_state_v2_strict_2026_replay_predictions.parquet`. It fits only on 2023–2024, calibrates on 2025, then loads 2026 after the model fingerprint is fixed; it does not tune on 2026 or open production integration.

The build uses 2025 to freeze empirical-Bayes personal baselines, thresholds, calendar-gap policy and all Slice 3A–6 parameters, then evaluates on 2026. Because Slice 3A was introduced after inspecting the first 2026 diagnostic, 2026 is labeled `test_with_documented_slice3a_amendment`, not pristine untouched validation; 2027 is reserved for prospective untouched validation. RE24 is pitcher-positive, WPA uses the shared plate-appearance boundary contract, and WPA/LI uses a shrunk 2025 empirical leverage table. `game_score_proxy` is explicitly a starter-only Bill James-style proxy, not an official earned-run Game Score.

### Catcher Station · ABS challenge snapshots

`GET /api/catchers/abs?year=2026` serves the read-only snapshot for `/fielders/catchers/abs`. Years 2025 and 2026 are separate competitions. An unsupported year returns 422 and an unavailable snapshot returns 503. The response is JSON with optional gzip transfer encoding.

| Year | Source in abs2025/data | Coverage | Challenges | Catcher overturned / total |
| --- | --- | --- | ---: | ---: |
| 2025 MiLB | 2025_milb_batter_c_c.csv, 2025_milb_batter_c_o.csv, catcher_c_c.csv, catcher_c_o.csv | 2025-03-28 through 2025-09-21 | 9,342 | 2,599 / 4,833 |
| 2026 MLB | abs/2026_abs_all_challenges_labeled.csv | 2026-03-25 through 2026-06-25 | 5,009 | 1,522 / 2,574 |

The importer follows `abs2025/claude/abs_v2.py` and `build_abs_challenge_labels.py`. It validates unique game/PA/pitch keys and result labels, excluding the duplicate batter-challenged perspective. A successful batter challenge ends in a ball. A successful defensive challenge ends in a called strike. Player IDs come from batter, fielder_2 or pitcher by role. The team follows the challenger's side of the inning. WPA is delta_home_win_exp signed for that team and displayed in percentage points. It describes recorded outcomes and does not isolate the effect of a challenge.

The payload includes year, start, end, rows and reference. Each row preserves the pre-pitch count, half, inning, outs and a three-bit bases mask (first = 1). Plate x/z and zone limits are feet, release speed is mph and missing measurements remain null. Zone panels share vertical medians and the legacy ±0.83 ft reference. Pitch mix uses known types only. The 2025 baseline contains 25,000 MiLB pitches from September 16–21 in 2025_milb_pitcher_all.csv. The 2026 baseline contains all challenges in the snapshot. Neither comparison estimates challenge probability. Player PR groups are role-specific player/team stints. Team PR separates offense and defense. Situation filters and the minimum challenge count set eligibility before display filters. Only overturn rate receives PR, higher is favorable.

Regenerate from a local export using `python backend/scripts/import_catcher_abs.py <abs2025/data>`. The script writes portable compressed snapshots to `backend/app/data/catcher_abs/`. There is no browser-triggered download or scheduled refresh. When replacing the source, update the coverage and expected counts in `frontend/scripts/check-catcher-abs.mjs` after reconciliation.

### Catcher Descriptive Metrics

- `GET /api/catchers/descriptive/leaderboard?year&minimum_outs=0`
- `GET /api/catchers/descriptive/pairs/leaderboard?year&minimum_outs=120`
- `GET /api/catchers/descriptive/{catcher_id}?year`
- `GET /api/catchers/descriptive/{catcher_id}/strategy-bridge?year`

The catcher leaderboard returns the reconciled Slice 2–3 raw counts, cERA/cRA9/cFIP, full-season pitcher-mix tERA/tRA9/tFIP, cSaveRun and cSaveRun/IP. When the Slice 4 artifact is present, catcher rows also include adjacent-season support, a transparent reliability tier, and a dominant-pair sensitivity calculation that removes the pitcher with the most paired outs before recomputing cRA9, tRA9 and cSaveRun/IP. A stable dominant-pair row does not override a failed project-wide cross-year gate. Values remain observed associations and are never annualized or labeled causal catcher value.

When the passed Slice 5 artifact is present, catcher rows additionally expose `cxera`, `txera`, `x_runs_vs_mix`, `x_runs_vs_mix_per_ip`, `xera_expected_runs`, `pitcher_mix_expected_runs`, `xera_source_coverage_pct`, `xera_status` and `xera_model_version`. The response-level `xera` object carries model/contract versions, definitions, source coverage, evaluation periods and warnings. Petehub xERA v1 is a chronological additive calibration of Statcast `estimated_woba_using_speedangle`; it is explicitly not MLB's published xERA formula. `x_runs_vs_mix = pitcher_mix_expected_runs - xera_expected_runs` is an expected-results association, not causal catcher value.

When the passed Slice 6 v2 artifact is present, catcher-season rows additionally expose primary product fields `frv`, `throwing`, `blocking`, `framing`, `frv_status`, `source_innings_status`, `source_display_ip` and `outs_difference`. FRV and each component are source-provided runs above the source-defined average, not absolute runs prevented. Rounded components may differ from total FRV by one run, so `frv` remains authoritative and components must not be added to it again. Comparison-only DRS fields remain in the API/artifact for audit compatibility but are not displayed as the primary defense scale. The response-level `defense` object carries both source fingerprints, cross-source and canonical reconciliation, definitions, cross-year/overlap diagnostics and release-gate status. Canonical catcher outs remain the qualification denominator; source innings are audit-only. Defense fields are not added to cSaveRun or x Runs vs Mix. Park factor is `deferred_by_user`, so no park-adjusted metric is returned.

Paired Duo remains one season-pitcher-catcher row and defaults to 120 outs (40 IP). Its pair cSaveRun uses the pair's shared outs; Slice 4 reliability tiers apply only to the aggregate catcher-season view. Slice 5 adds pair `xera`, full-season `pitcher_xera`, `x_runs_vs_mix`, `x_runs_vs_mix_per_ip`, `xera_expected_runs`, source coverage and status. All expected-run numerators and outs reconcile through PA → pitcher → pair → catcher → team. Slice 6 FRV and components are intentionally unavailable on Paired Duo because a season-catcher total cannot be defensibly allocated to individual pitchers.

The Slice 8 strategy-bridge endpoint is research-only and currently returns model-consistent diagnostics for 2026. A row contains the on-field catcher context, total decisions, supported-set and chosen-support coverage, normalized entropy, effective supported choices, top-choice probability, supported deviation, model-minimum-choice rate, noise-floor count and count-tier splits. For 2021–2025 it returns `status=unavailable` and does not impute. The endpoint never returns a rank, composite catcher score, factual best pitch, true exploitability or causal caller attribution.

### Batter Comparison

- `GET /api/batter-comparison/period/options`
- `GET /api/batter-comparison/period/date-range`
- `GET /api/batter-comparison/period/overview`
- `GET /api/batter-comparison/team-research`
- `GET /api/batter-comparison/team-research/lineup-scenarios?year&team&opponent_hand=L|R`

`period/overview` returns Period A／B values, `delta = B - A`, and separate denominators for production, discipline, Bat Tracking and Miss Distance metrics. Percentage deltas use percentage points (`pp`). Both zone maps share one heatmap color domain.

Arbitrary-date X/Y/Z timing is not available locally. `timing_reference` therefore contains explicitly labeled full-season Savant summaries and never enters the period delta. `source_audit` records unavailable exact-distribution, Squared-Up／Blast and batting-stance fields rather than returning fabricated zeroes.

`team-research` uses `data_mode=recent_observed_research`. Batting order is reconstructed from team PA sequence and defensive positions from fielder IDs. It returns descriptive order splits, observed pitcher-hand splits, recent starter/order probabilities and three empirical run-expectancy scenarios. Active roster, injuries, official DH／PH roles and probable starters are not available from the local tables and are listed in `coverage`／`limitations`.

`team-research/lineup-scenarios` is the read-only Team Dashboard path for the three lineup cards: recent consensus, latest observed and run-expectancy candidate. It never reconstructs positions or runs simulations during an HTTP request. The data refresh pipeline computes both vs RHP and vs LHP results for every team, then atomically replaces `data/derived/batter_lineup_scenarios_<year>.json`. Responses expose `cache_status=current|stale|unavailable`; when newer pitch data exists or a rebuild fails, the endpoint continues serving the last completed entry with a warning.

### Data Operations Observability

- `GET /api/admin/data-freshness?year=2026` reads the latest generated freshness manifest. If no manifest exists for the requested year, it builds a non-persisted local snapshot without an external coverage request.
- `POST /api/admin/data-freshness/refresh?year=2026` rebuilds official coverage, dataset cutoffs, automation state and page-impact mappings, then writes the latest JSON, Markdown and timestamped history snapshot under `data/admin_job_logs`.
- `GET /api/admin/project-tracker` reads the Git-tracked `docs/PROJECT_TRACKER.json`, calculates project and portfolio progress from slice statuses, and returns handoff-ready Markdown.
- `GET /api/admin/daily-update-settings` reads the atomic daily scheduler settings.
- `PUT /api/admin/daily-update-settings?game_updates_enabled=false` pauses or enables the heavy game-data stages for future scheduled runs. It never disables the scheduled task itself: the transaction refresh and freshness report continue every day. Explicit `daily_update.py --step ...` commands remain available for manual maintenance even while the automatic game stages are paused.

The freshness manifest is the runtime authority for data cutoff reporting. `docs/PROJECT_TRACKER.json` is the planning authority for project, slice, verification and next-step status.

- `POST /api/admin/jobs/backfill-historical-plus?year=2024` starts the resumable local historical Plus pipeline for exactly one selected season. That season runs Location+, per-pitch Stuff+, Stuff leaderboard, Pitching+ and Stamina in dependency order; downstream stages do not run while per-pitch Stuff+ remains partial. A resumed season skips stages already marked `completed` or `current`. Admin child processes force UTF-8 on stdin/stdout/stderr so Windows legacy console encodings cannot turn a successfully written artifact into a failed job response.
- `GET /api/admin/jobs/historical-plus-status` returns the persisted season/stage status and, while Stuff+ is running, its cached-row and pitcher progress. Re-running the POST resumes the per-pitch cache instead of discarding completed pitchers.

## Standard Response Shape

```json
{
  "meta": {
    "year": 2026,
    "data_updated_at": "2026-07-02T00:00:00Z",
    "warnings": []
  },
  "summary": [],
  "charts": {},
  "tables": {}
}
```

## Versioning Rule

### Batter In game zone rates · 2026-11-05

`GET /api/batters/personal/zone-rates?year=2026&batter_id=682998&pitcher_hand=R` uses the existing API authentication; `batter_id` must be positive and `pitcher_hand` is exactly `All|L|R`. It returns `batter_zone_rates_v1`: year/batter/hand identity, status (`ready|insufficient_pa|no_data|unavailable`), whole-season completed unique `season_pa`, `eligible` (`PA>30`), split/located/missing-location/height-fallback pitch counts, metric definitions and 17 cells (9 normalized strike-zone + 8 outside groups). Each cell has stable id/label/region, `[u0,v0,u1,v1]` normalized bounds, pitches and all metric `{numerator,denominator,value}` records. Values are percentages; zero denominator/not-applicable is null, never zero. The eligibility count is computed before handedness filtering and is not pitch count or batter-vs-pitcher history. Regular-season PA excludes truncated PA and deduplicates by game/at-bat using the existing batter service definition.

Swing/strike/CSW and other pitch-based rates use cell pitches; Contact/Whiff use swings; Z/O variants are only applicable inside/outside respectively. Event flags reuse Discipline; coordinates use the replay's 17-inch zone and per-pitch recorded height (fallback 1.5–3.5ft, counted), distinct from the unchanged legacy Discipline fixed box. Missing/nonfinite locations do not enter cells. All finite outside locations are grouped even beyond their finite display bounds. Read-only season DB queries use enriched table first, select only necessary columns and exclude other batters/postseason; no video/Plus cache side effects. Server cache is bounded and keyed by year/batter/hand plus DB/WAL revision. Replay response and trajectory contract are unchanged. The old `/batters/personal/discipline` route still has its original arguments; new hand filtering is provided by this compact endpoint.

Outcome metric extension (additive, 2026-11-05): 16 metrics now include AVG, wOBA and HardHit%. Metric definitions expose `format=decimal|percent`; AVG/wOBA values are native decimal ratios, not percentages. Numerator/denominator support floating weights. AVG=H/AB on completed PA-ending rows with the shared non-AB exclusions. wOBA=sum(finite recorded woba_value)/sum(finite positive woba_denom) on PA-ending rows with both fields available; no missing-weight zero fill or generated coefficients. HardHit%=100*95+mph fair BBE/finite-positive-EV fair BBE, so missing EV is excluded. One completed PA outcome is chosen globally by game/at-bat/final pitch before hand/location filtering; only its final location receives the outcome. Nonterminal foul/stray EV and duplicated PA metadata do not create extra BBE/AB. Percentage metrics remain unchanged; missing/zero denominators are null. The client uses explicit separate color scales (percent0–100, AVG0–1, wOBA0–2), while actual values above the display ceiling remain unchanged in the numeric table.

League/PR extension (additive, 2026-11-05, supersedes absolute display coloring): root `benchmark_status/version/min_denominator/min_peers`; each rate adds `league_average`, `raw_pr`, `color_pr`, `peer_count`, `benchmark_status`; metric definitions add `direction=higher|lower|frequency`. Only same year/hand/cell/metric peers with full-season PA>30 and cell denominator>=10 enter the reference group; the weighted pooled league mean is separate from equal-batter midrank PR. At least5 peers and target denominator>=10 are required for color PR. Lower-is-favorable batter metrics reverse100−rawPR; frequency metrics retain rawPR with no quality claim. All ties yieldPR50. Raw AVG/wOBA/% and numerators/denominators remain unchanged. The client uses vivid0/50/100 PR colors and display-only PR interpolation; no missing/stale-reference absolute-color fallback. Outside groups render a narrow feathered halo, not actual pitch-density geometry.

Offline command: `python backend/scripts/build_batter_zone_baseline.py --year 2026`. Cache is per-year `MLB{year}/batter_zone_baseline_v1.json`, atomically published with DB/WAL stat plus aggregation/event-code fingerprint; same raw aggregator used for all peers. Only2026 is built initially. HTTP only reads/enriches and never scans/builds the league; source mismatch gives stale status and noPR until explicit preprocessing. Raw per-batter LRU results are deep-copied before enrichment. The reference artifact contains distributions but API exposes only summary/PR, not the entire population.

## Decision Support16.8 research snapshot（2026-11-21）

`frontend/data/pitcherDecisionPlan.json.decisionRevision` adds the build-time `decision_revision_v1` evidence: fixed-panel `folds[].balance`, same-label `q_comparison` and paired MSE intervals, own-actor `coverage`, `selection`, historical `shadow` counts and fixed hash-selected `examples`. No HTTP training or new API. Prior `formalEvaluation` and `balanceExtension` stay unchanged.

`calibrated_overlap` is retrospective, outcome-blind entropy calibration of each historical action arm to a common overlap-pooled covariate-moment target. It uses current-year A/X and is not a forward behavior propensity. SMD includes all original propensity inputs, missingness, finite-only observed values and declared interactions. Its ESS/normalized-weight gates do not identify causal effects; these weights do not replace joint probabilities in the frozen OPE.

Candidate histories are actor-specific and strictly before `anchor_at`: recent closed-appearance quality, hand/repertoire and shrinkage matchup against the first forecast lineup slot. `actual_target_batter_id` is not a feature. Missing history remains missing, zero pair N means backoff. Coverage denominator is nominal option×decision rows. `conditional_delta_wpa` is a probability-unit Q contrast (display ×100 as pp), `conditional_delta_re24` is runs, MSE uses squared target units. These are not individual causal effects or additive season gains. Historical shadow prediction/version/coverage fields and retrospective endpoint/actual-action columns remain distinct; readiness=`unknown`, recommendation=false. Prospective append-only monitoring remains Slice21.

## Decision Support16.9 A/B/C research（2026-11-21）

Build-time `pitcherDecisionPlan.json.advantageStudy` adds `decision_advantage_v1`: immutable A source count, forward nuisance/B/core split metadata, DR flows, same-target policy estimates, balance, conditional diagnostics, qualification and shadow counts,12 fixed hash-selected examples and8 previously selected timelines. No new prediction API or runtime model fitting. `A` means the preserved risk under the shared research-support replay; original full-boundary alerts are separately labeled. `B` is a past-trained Ridge generalized DR-learner; `B_core` removes new pool-summary features on identical labels/splits; `C` is the predeclared `A_high && B_wpa > .005` rule plus common persistence/cooldown, not a trained feedback stack.

The target uses forward `h=e_new*(1-e_new)` once; candidate target `q` stays frozen uniform over original supported nominal candidates. Behavior `p0=1-e`, `pj=e*m*cj`, outside `e*(1-m)` sums to1. Observation correction `g` and candidate importance ratio are explicit. The16.8 retrospective entropy weights are not behavior probabilities. Policy effects are mean per eligible index under h, not per-trigger gains or summed season wins. WPA probabilities display×100 as pp, RE24 as runs. DR pseudo-outcomes can exceed physical effect bounds due to importance noise; pseudo-MSE and model coefficients are not individual effect accuracy, causal feature importance or true decision correctness.

`DecisionTimelineGame` optionally adds `advantageStudy:boolean` and `advantagePoints[]`: `decisionId,x,role,aRisk,aThreshold,bWpa,bRe24,aAlert,bAlert,cAlert,poolN,trainedThrough,anchorAt,decisionState`. These rows match `phase=anchor`, and `trainedThrough < anchorAt`; no individual causal interval. Historical WE/actual-change markers remain a separate retrospective layer.16.9 natural-followup half endpoints include all plays and differ from16.3 hold-pitcher simulation; old scenarios are cleared on16.9 timeline copies. Research lamps separate risk/value/support, operational decision remains gray. Recommendation/formal efficacy/17-entry false,2025 sealed, UI pending user acceptance. Historical support/cohort membership is not itself a live deployment filter.

## Decision Support16.10 factual baseline/D（2026-11-21）

Build-time `pitcherDecisionPlan.json.baselineImprovement` contains `decision_baseline_improvement_v1`: fixed protocol, flows, actual/model baseline reconciliation, paired policy increments, bridge, intervention-only balance, direction contributions, sensitivity and nominal17-entry gates. Existing A/B/C and previous samples remain immutable. No new model fitting or prediction API.

Actual baseline refers to observed official plays valued using the SAME frozen research WE/RE through the common half endpoint, not external official WPA or season wins. Publish known-only mean, observation HT/normalized means and modeled reference values separately. Primary paired contrast uses `mu_pi-mu_ref + R*(ratio_pi/g-1/g)*(Y-mu_actual)`, h once. Anchored policy value is normalized factual baseline plus this assumption-dependent increment. The unanchored DR-minus-factual-HT additionally contains the baseline bridge `E_h[mu_ref-R/g*mu_actual]`; it is never free intervention profit. D0 must have exact zero paired Direct/SNIPS/DR.

D is a fixed25% target/75% estimated historical-policy mixture only at supported persistent intervention points. B>+.005 targets the restricted c-weighted candidate pool; B<−.005 targets continue. Default follows estimated historical probabilities, never the current logged action as a feature. Candidate c-mass/joint constraints bound target/behavior ratios; they do not confirm actual readiness or create missing counterfactual observations. Active ESS/balance excludes fallback rows. 2023 development and2024 exposed diagnostic,2025 sealed.

`slice17_research_entry_allowed`/`slice17_entry_allowed` are the conjunction of prespecified per-year source/control, active support, baseline equivalence, meaningful paired gain/interval and sensitivity gates. Passing only permits planning one restricted nominal-pool research holdout; it does not authorize executing17 automatically or production recommendations. `original_confirmed_readiness_strategy_ready` and `recommendation_allowed` remain separate. WPA probability units display×100 as pp, RE24 runs, indices overlap and cannot be summed into seasonal wins. User owns visual acceptance.

## Decision Support16.11 feasibility snapshot（2026-11-22）

`frontend/data/pitcherDecisionPlan.json.feasibilityAudit` is an additive build-time snapshot from `petehub_pitcher_decision_feasibility_v1.json`; no new HTTP endpoint or training request. It contains frozen `protocol`, two `folds` of `funnel`, `ceilings`, replay exclusion reasons and empirical target hand/arsenal support holes. Only16.11.1 is completed;16.11.2–4 remain conditional planning. Previous A/B/C/D estimates and failed gates remain unchanged.

`ceilings[].n` counts positive observed target-arm weights; `ess` is Kish ESS, `equal_weight_ceiling=n`, and `interventions` counts frozen emitted points. Thus ESS≤n≤interventions; fixed D's211/213 pool interventions cannot satisfy its original active-armESS500 rule. The500 threshold is a study rule, not a statistical constant, and is not lowered retrospectively. This design/gate incompatibility does not establish a zero true effect. `weight_efficiency=ess/n` is not predictive accuracy. `matched_games/appearances/pitchers` disclose dependence; Kish ESS does not correct clustering.

Each funnel row's `actual_D_pool_matches` requires actual change, known endpoint and chosenq_D>0; `pool_weights` always describes that pool arm, including the separately listed continue-intervention row. `broader_pool_context_without_B_or_replay` retains frozen context/candidate constraints while removing B-sign and replay filters; it is a diagnostic count, not a new selected policy or evidence of balance/gain. `same_direction_persistence_opportunities` precedes appearance deduplication/cooldown. Final broad-context and continue rows are separate diagnostics, not sequential attrition steps. Empirical category holes are finite-sample zero matches with positive targeth*q_D mass, not proven population-level positivity violations.

`idealized_opportunities_for_ESS500` only scales current ESS-per-intervention yield; it is not power, required independentN, required seasons or a future guarantee. `whole_project_dead_end_established=false` means unresolved, not established viability. `slice17_entry_allowed`, `recommendation_allowed` and `test2025_outcomes_examined` remain false. This audit excludes reward-value columns, fits no model and selects no alternative policy.16.11.2 must evaluate practical effect/power/data cost; only go permits one predefined16.11.3 experiment, otherwise16.11.4 narrows/closes the route. User owns visual acceptance at `/lab/decision-support#feasibility-audit`.

## Pitcher battery prototype17.1–17.5（2026-11-23）

`frontend/data/pitcherDecisionPlan.json.batteryPrototype` adds a build-time `pitcher_battery_prototype_v1` snapshot: frozen rule parameters,2024 counts by role/game type,855 pitcher selectors,6 fixed MD5 pitcher examples and official All-Star coverage. `frontend/public/research/pitcher-battery-v1/2024/{pitcher_id}.json` is a generated public player shard with `{version,year,pitcher_id,name,rows}`; the client lazily fetches only a selected nonembedded pitcher and checks identity/version/year, with loading/empty/retry states. Full shards are reproducible ignored artifacts; six compact embedded examples remain available without full deployment data. No new backend endpoint, request-time calculation, model fit or production-score change.

Rows use `(appearance_id,pitcher_id,game_pk,year,role,game_type)` identity; `game_type=R|A`. Entry timestamps are epoch seconds; `opening` and `opening_ceiling` use strictly earlier physical events and closed role histories, whereas `exit` follows known current pitch charges. Numeric fields are null for warmup/source uncertainty; a zero score is a valid model floor, distinct from null. Scope is2021–24 regular-season physical history plus official All-Star pitch events, primary UI2024; no2025/26 data or WPA/RE outcomes read. DOB is an official descriptor snapshot retrieved2026-11-23, converted to age on each historical date; absent DOB uses explicitly flagged neutral age factor, never an invented age.

`battery=clip(100-slow_debt-fast_debt,0,100)` and `ceiling=clip(100-slow_debt,0,100)`. Underlying debt can exceed the display floor. Fast recovery is elapsed days×last-known-role rate×age factor; slow recovery is45-day exponential half-life adjusted by the same factor. Continuous clock recovery, including small intragame credit, is a declared v0 assumption. Each completed physical pitch adds one dose; first actual pitch adds a fixed appearance slow dose. Zero-pitch appearances do not invent warmup consumption; recent3/72h/120h/season summaries do not add duplicate doses. Role switches preserve both debts. SP normal-outing cost80/default90 pitches and20 points/day recovery; RP60/default20 pitches and24 points/day. At least5 prior positive closed same-role counts switch budget to last10 median, boundedSP60–110/RP12–40. These are assumed scaling parameters, not measured maximal endurance. Age factor `clip(1-.012*(age-28),.8,1.1)` changes recovery, not a hard-coded young95/old85 target.

`season_pitches_before/season_appearances_before/season_games_before` exclude the current appearance at opening and count regular-season history. `previous_pitches/recent3_pitches` refer to prior closed regular appearances; `pitches_3d/pitches_5d` include recorded All-Star events. `prior_consecutive_days` counts consecutive prior New York entry dates, not the current date. `gap_recovered_fast/slow` are nonnegative net debt reductions since the last exit, not a sum of gross physiologic recovery. First internal zero debt is an explicit boundary assumption; scores stay null until28 elapsed days and3 prior closed regular appearances. Unreconciled load propagates uncertainty for28 days. Omitted spring/minor/postseason/training/warmup/medical loads remain a scope limitation, including winter gaps.

All-Star2023 includes a mid-PA pitching substitution: parse pitching-substitution events sequentially, not the PA's final matchup actor. Each year's per-pitcher counts reconcile with official boxscore `numberOfPitches`; the initial wrong-identity attempt is retained under `attempt0_allstar_identity`, all folds rebuilt with unchanged battery parameters. No automatic holiday refill.

`exit_floor_count/opening_floor_count` disclose parameter saturation; RP v0 floors are frequent and must be calibrated in18, never used as true exhaustion labels. `predictive_validation_passed/strategy_efficacy_passed/recommendation_allowed/test2025_outcomes_examined=false`; source checks do not establish efficacy. UI acceptance is `pending_user`. `project.roadmap_migration.old_to_new` preserves legacy slice numbering: original17 holdout now22, unfinished16.11.2–4 now21.1–3; all completed tasks and old false strategy gates stay unchanged. New17 is prototype delivery,18–19 calibration/prediction,20 integration,21 causal feasibility,22 separate holdouts,23 historical deployment,24 prospective,25 deferred extensions.

## Pitcher battery18.1–18.5 foundation（2026-11-23）

`frontend/data/pitcherDecisionPlan.json.batteryFoundation` adds `petehub_pitcher_battery_foundation_v1.json`: protocol, field coverage, bounded older workload-source counts, capacity summaries, synthetic scenarios and a locked later-calibration target/candidate catalog. No new API or chart consumer; `batteryPrototype` and its v0 shards remain unchanged. `completed_slices=18.1…18.5`, `stop=18.5`, `calibrated=false`, `full_v1_battery_replay=false`, `model_fits=0`, holdout/recommendation flags false.

Full `capacity_features_<year>.parquet` preserves exactly the83836 v0 entry IDs across2021–24, including All-Star contexts, with pre-entry workload inputs and capacity evidence only. No current final pitches, exit or v0 battery are input columns. Historical role/capacity evidence uses completed load `available_at<entry_at`; recency/order separately use actual appearance/exposure dates. Earlier MLB2017–20 game logs are a bounded24-pitcher source sample chosen only from pre2021GS and fixed ID hashes, latest<=2 seasons each (39 requests/792 usable outings), conservative availability next Jan1; no future-participation eligibility or complete-career claim. Unknown career/entry-inning information remains explicit.

`capacity_units` is a fixed-rule exposure buffer, not maximum safe pitches or percent. `capacity_prior_units`, `capacity_source`, `capacity_support`, recent/total substantial-SP evidence, opener/usage proxies and latest source clocks remain separate. Physical pitch cost fixed1; base capacitySP110/RP35, one-sided shrunk repeated long-SP/multi-inning-RP upper-workload evidence in730 days with365-day weighting. This avoids equating normal one-inning usage with endurance; old SP evidence decays and no player name sets capacity. Proxies are not official team roles.

Candidate `RecoveryState` retains fast/chronic physical-load units through role changes; zero-pitch entry does not reset known dose. Base fast half-lifeSP24h/RP18h increases with previously known dose/capacity, age modifies recovery rate once; slow half-life45days. `ceiling=100*(1-min(.25,.00006*chronic_units))`, `readiness_fraction=max(0,1-fast_units/capacity)`, `battery=ceiling*readiness_fraction`. Underlying debt persists beyond display0. Continuous recovery is a declared assumption; holiday/winter gaps cannot prove complete rest. `snapshot(known=false)` returns nulls. Synthetic scenarios have explicit known starting conditions and are not real v1 replay outputs or physiological validation.

The18.6 catalog is limited to fast-time multipliers.8/1/1.25 with current primary1, fixed capacity/cost/chronic/age scales, no selection executed. Primary later calibration proxy: future first10 actual pitches' research Stuff+ deviation from pre-entry same-exact-type/reference-model baseline, >=8 valid and>=20 prior reference pitches; short/missing follow-up remains unknown. Secondary Location+/raw speed diagnostics do not replace the primary after inspection. Temporal2021–23 internal fit/cal,2024 exposed diagnostic,2025 sealed. Lack of identifiability/support permits keeping assumptions instead of fitting. Prediction improvement is19; causal benefit remains21–22. Initial source-selection and historical-clock corrections are retained under attempt0 paths, without parameter changes.

Keep URLs stable during MVP. If a breaking response change is needed, add a new field first, migrate frontend, then remove the old field later.
## Batter Similarity D1–D3 (2026-12-06)

### Independent four-facet GMM study (2026-12-07)

`GET /api/similarity/batters/core-gmm?year=2026` returns the published `batter_core_gmm_v1` snapshot under existing auth. Only2026 initially (other years422); missing artifact503, invalid/hash-mismatched artifact422. It never fits, downloads, scans the season DB or refreshes a model on GET. Frozen source timestamps and run identity distinguish this retrospective study from a live leaderboard.

Response: `version/run_id/year/generated_at/data_through/players/sources/warnings/facets`. Four facets (`power|execution|decision|style`) expose raw field definitions, fit/projection/missing counts, candidate BIC diagnostics, selected model summary, group means and PA/BBE/support medians, representatives and all player rows. Each row retains actual player identity/teams, PA/pitches/BBE, facet-specific `{value,n,denominator,coverage}`, group/membership/probabilities, `fit_reference`, reason and style unknown/all-BBE shares. No raw missing values become0. Complete support1–19 rows are projected without entering fit; missing-feature rows remain visible and unassigned. Group membership is not confidence/accuracy/ability. Public payload omits duplicated unrelated inputs and numeric model internals (full artifacts remain on disk).

Offline builder `backend/scripts/build_batter_core_gmm.py --year 2026` freezes protocol before fitting, compares k1–5/full/diag under fixed settings, uses the complete per-feature>=20 reference, then atomically publishes a content-verified run. ILR uses measured style counts plus0.5 only in transformation; raw and all-BBE counts remain unchanged. Existing Tag Lab and Similarity distance contracts are untouched. Canonical study and acceptance: `docs/BATTER_CORE_GMM_RESEARCH.md`. Page `/batters/lab/gmm?facet=power`; local filters do not call API/refit.

Authenticated read-only endpoints under `/api/similarity/batters`:

- `GET /options?year=2026&minimum_pa=100`: player directory with `available_modes`, seven mode definitions/eligibility reasons, source inventory and metadata.
- `GET /search?year=2026&batter_id=680779&mode=discipline&minimum_pa=100`: query identity, fixed reference, exclusion counts, sorted/self-excluded candidates with original rank, distance, uncalibrated score, PA/BBE/support/coverage, result version; `state=available|unavailable` with reason.
- `GET /comparison` with the same scope plus positive `candidate_id` and optional `expected_version` (max64 chars): selected identity, per-feature A/B/delta, source cells, reference center/scale/z and squared distance contributions summing to distance squared.

Years2021–2026; minimum PA integer50–700; modes exactly `discipline|contact|trajectory|direction|bat_tracking|timing|performance`. Whole regular player-season only; transfers combine. Unknown year/player404, invalid inputs/candidate422, missing/stale/hash/version mismatch409. Insufficient query/mode support returns explicit unavailable without changing ID. GET never builds/aggregates raw data. Builder is `build_batter_similarity.py --year YEAR`, with atomically published `data/research/player_similarity_v1/batters/YEAR.json` and source/code/content guards.

`batter_similarity_v1` uses fixed complete profiles: scalar family-standardized distance or composition group Hellinger including unknown mass, version `batter_profile_distance_v1`. Minimum PA changes the same-year equal-player reference; display team/observed bat side/name/Top N are client-only and retain reference/rank. Minimum3 peers, declared feature support and80% tracking, no candidate-specific dimension dropping. Score100*exp(-.6*d) is descriptive and uncalibrated, not PR/probability/prediction or cross-mode comparable. Performance uses AVG/ISO/K/BB, not incomplete-weight wOBA. Bat Tracking/Direction local admitted sources only2026; Timing2023–2026. Older missing modes remain unavailable. Official fetch time is separate from source-through (null if not provided), local cutoff is not substituted. S means both observed sides in that year, not registered career Bats. See roadmap section10 for all fields, denominators and counts.

Frontend canonical `/batters/lab/similarity`; URL keys year/batter_id/mode/minimum_pa/candidate_id/team/side/search/top_n. Own state and request generations preserve exact Personal `/batter-personal?year=YEAR&batter_id=ID` identity; no global analysis-filter mutation. Shared ranking wrapper with pitchers preserves existing avatar fallback and keyboard expansion. No predictive fit, downloads or browser acceptance in D1–D3.

Cache repair addendum: offline daily `batter_similarity_artifacts` refreshes already-published years after source stages, including source-only/retry CLI selections; optional fetch failure does not block it. Missing prior years are skipped. Unchanged source reuses artifact, changed source rebuilds atomically. A failed supplement fetch can retain current last-good data only after scope, raw SHA256 and parsed CSV/JSON consistency verification; `sources[kind].stale=true` and fetch timestamp remain disclosed. GET still refuses changed artifacts until offline refresh and never launches a rebuild. This does not certify snapshot freshness or make missing historical modes available.

# Chinese batter scouting · 情蒐 A1–A3

`GET /api/batters/lab/scouting?year=2026` returns a frozen `batter_scout_v1` index: `run_id/source_run/year/data_through/roster/facets/vocabulary/contexts/warnings`. Add positive `batter_id` to return one player's `cells` and `reports[context]`, containing at most six selected tags and three evidence-bound paragraphs. Cell IDs are `context:metric`; tags and sentences carry `evidence_ids`. Cells retain raw value, unit, PR meaning/direction, support, actual denominator, reference membership/count, coverage, source and source-specific cutoff. Missing values stay null. Official summary cutoff remains null where unknown rather than inheriting the local-pitch cutoff.

Only frozen whole-season year/player query parameters are supported. Unknown parameters return422; unavailable snapshot/player404; integrity/identity failure503. Existing application auth is unchanged. Read paths validate manifest-linked JSON hashes and player/year/run identity, use bounded stat/version-keyed caches, and never calculate rankings, fetch sources or rebuild on GET. Offline export: `backend/scripts/build_batter_scout.py`. Source is the immutable Chinese PR run, not a newly fitted model. Frontend route `/batters/lab/scouting`; source checks and manual UI acceptance are separate. Weekly reports and per-pitch video are future 情蒐 B slices.

# Batter weekly and monthly reports · 情蒐 B1–B5

`GET /api/batters/personal/period-report/options?year=2026` returns the season's available dates, source version, tracked-row counts, and 48 metric definitions with availability and source notes. `batter-period-report-v2` moves the ten season-only candidates out of period reports and adds nine event-derived metrics.

`GET /api/batters/personal/period-report` accepts `year`, positive `batter_id`, `period=week|month`, optional ISO `anchor`, `baseline=season_through|season_before|previous_period`, `hand=All|L|R`, `family=all|fastball|breaking|offspeed|other`, `count=all|first|pre2|two`, and optional `source_version`. Default period is the most recent complete week. A month request without an anchor selects the most recent complete calendar month. Dates use source MLB game dates. Windows are start-inclusive and end-exclusive. An explicitly selected unfinished period reports the effective observed end and `complete=false`.

The response includes player/year/context, observed cutoff, period and reference windows, sample totals, overlapping pitch count, left/right pitch mix, metric comparisons, automated observations with actual pitch keys, and current-period pitch details. Each metric keeps current and reference value, numerator, denominator, support, coverage and missing reason. Percent-rate differences use percentage points. Relative changes require a positive baseline. The `season_through` reference ends at the observed report cutoff. Dates after that cutoff cannot enter the comparison. Event identities are fixed before context filters.

`batter-period-report-v3` adds per-pitch `h_break = -12 × pfx_x` and `v_break = 12 × pfx_z` in inches, matching Game Center Movement. Missing or nonfinite components are null. The fields use the same pitch identity and scope as location and video. Week and month choices in the UI are built from the reported season dates. Existing ISO anchors still resolve to their containing period.

`batter-period-report-v4` adds `season_pitch_mix` with the same `all`, `L`, and `R` shape as `pitch_mix`. The season comparison uses the report filters from season start through the report's observed end. Changing the metric baseline does not change these pitch percentages.

## Pitcher Personal scouting

`GET /api/personal/pitcher-scout` accepts `year=2021..2026`, `pitcher_id`, optional `role=SP|RP`, `period=recent|week|month` and optional ISO `anchor` in the selected season. The default is the largest role by observed pitches and the latest available regular-season cutoff. The response includes the source version, role grain, raw metric supports, eligible reference counts, observed pitch usage and shapes, contextual comparisons, recent changes, and evidence keyed by `game_pk`, `pitcher`, `at_bat_number`, and `pitch_number`. Times use MLB game dates. The recent baseline ends before the selected window. The evidence links use the existing Outing Report API. Forecast evaluation is an offline artifact.

`GET /api/catchers/descriptive/pitch-choice/leaderboard?year=2026` reads the frozen D3 catcher diagnostic. Rows include matched pitches, games, pitchers, exact-code log loss and top-choice hit rate, and paired gain per 1,000 pitches with a pitcher-cluster interval where supported. The ablation removes only pair history at the same calibration temperature. Other seasons return `status=unavailable` and an empty row list.

Requests read local sources with the existing site authentication. Cache keys include the query scope and DB/WAL/direction-file version. Empty data for a valid player/window returns `200/no_pitches`. Missing season or player returns 404, an outdated source version returns 409, and invalid query values return 422. A temporary read failure returns 503. The client methods in `useApi.ts` accept an AbortSignal. Page interaction and matching video playback are B6–B7 deliverables.

## Ballpark 三維化 J2 國際音樂榜單與每月更新 · 2026-12-16

- 已登入 GET /api/ballpark/music-charts，無查詢參數。未登入 401。回傳 version=1、as_of（台北日期）、charts 陣列，依序 hot100（美國地區 100）、mandarin、japanese、korean（台灣市場語言分類各 20）。每榜有 id、status、rows，成功另有 period、start、end、updated。rows 只含 rank、title、artist。禁止傳遞音軌、授權文件、票證或自訂播放網址。
- 採每月快照。每次開榜按台北年月選取 data/ballpark/music/YYYY-MM/{id}.json。正式來源需有有效站內展示權後才供檔，以暫存檔寫完原子替換。以 UTF-8 存 version=1、id、source（billboard 或 kkbox-tw）、display_rights=true、license_ref（內部依據）、valid_until、updated（該月匯入日）、period（week 或 month）、start、end、rows。日期 YYYY-MM-DD，含首尾。週榜連續七日，月榜完整日曆月。更新與榜末相距最多 31 日。授權範圍由供檔者確認，展示權不含播放。
- 每榜獨立回報 current、stale（本月缺檔或異常，回退到上月仍有效快照）、unavailable（無檔）、invalid（日期、排行、來源、格式異常）、restricted（未授權或過期）。本月明確禁用或過期時禁止舊版回退。撤回時，當月檔案可僅含 `{"display_rights":false}`。榜內依正規化曲名與歌手去重，衝突整榜拒收。Cache-Control 為 private, no-store。

## Ballpark 美術升級　回放球場輪廓 · 2026-12-21

有逐球資料時，charts.replay_venue 每份回應只附一次。以球季和 game_pk 對應場地。只讀本機年度快照與封存來源，不寫回噴射圖，不更動球次或結果。

- sampled、estimated 均含 year、venue_id、name、radii_ft（本壘向左線 −45° 至右線 +45°，每 0.25° 一筆，361 筆英尺）、deepest_error_ft。sampled 另含 source_sha256、heights_ft（相同方向，每 1° 一筆，91 筆英尺），角度間的牆距與轉折為估計。來源須對應當季五向與極值。
- estimated 為獨立校正的 SVG，含 source_errors_ft、fallback_reason=unverified_samples，搭配通用牆高。generic 為 DaPeter PARK，radii_ft 為空，fallback_reason 為 missing_outline 或 unverified_year。缺欄、格式異常皆回退。

## Ballpark 三維化 B7 角色建立及外觀設定 · 2026-12-14

沿用已登入的 `PATCH /api/auth/avatar`，一次只送一種外觀。原像素版維持下方的 `{ "avatar": … }`。三維版送 `{ "account_id": 登入帳號 ID, "avatar_3d": 完整外觀 }`。目標帳號取自登入身分，ID 不符回 409。混送兩版、缺欄、未知欄位或值不符回 422。

- `BallparkLookV1` 的 `version` 固定為整數 1。`team` 是空字串（DaPeter）或站內 30 隊代碼。`away`、`stripes`、`cap`、`longPants` 為布林。`shoes` 取 team、black、white。
- `face`、`build`、`hairColor` 為 0–4，`hair` 為 0–6，`beard` 為 0–3，`tone` 為 0–5。索引對照 `runtime/plaza/look.ts`。`jaw`、`nose`、`eyes`、`mouth`、`brow`、`cheek` 為 −100 至 100 的 5 倍數整數。
- 登入、`GET /api/auth/me` 及更新皆回傳 `user.avatar_3d` 與 `user.avatar_3d_recovery_needed`。SQLite 初始化時補可空欄 `users.avatar_3d_json`，舊帳號預設 null。損壞或版本不支援時回 null 和 true，原值保留至使用者明確覆寫。三維寫入保留 `avatar_json`、`avatar_setup_status`、喜愛球隊與位置。像素寫入也保留三維設定。

# Ballpark D4 avatar profile (draft, not D5-released)

`PATCH /api/auth/avatar` requires the existing authenticated session and accepts `{ "avatar": { "avatar_version": 1, "body_id": "tone_2", "uniform_id": "neutral_home", "palette_id": "orange", "number": null, "bats": "R", "throws": "R" } }`. `body_id` is `tone_1`–`tone_4`; uniform is `neutral_home` or `neutral_away`; palette is `orange`, `teal` or `slate`; number is null or 0–99. Both bats and throws accept `R`/`L`/`S`; `unknown` remains accepted only for old-save compatibility. New defaults and legacy-unknown creator drafts use `R`; opening/cancelling does not overwrite the saved profile. Unknown versions and invalid values are rejected with 422. The response is the existing `AuthResponse`, whose `user.avatar` contains the saved v1 appearance and `user.avatar_recovery_needed` reports an unreadable stored payload. `GET /api/auth/me` and login return the same fields. Favorite-team identity colors are derived from `user.favorite_team_code` at render time in the creator and walk runtime, never from temporary Viewing team; no avatar-version migration or saved-team mutation is required. Uniform home/away remains the saved colorway selection; a chosen favorite team overrides the manual accent, retaining the saved palette for neutral fallback. These are pixel team-color uniforms, not official jersey/logo replicas. Invalid stored data is preserved server-side while the API shows a neutral fallback. The avatar has no MLB logo, player identity, or client-side authoritative game state. Auth responses remain `Cache-Control: no-store`.
