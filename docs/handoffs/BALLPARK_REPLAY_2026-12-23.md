# 2026-12-23　Ballpark 美術升級 B1–B18 全數通過與共用回放交接

[美術進度](../BALLPARK_ART_UPGRADE.md) · [逐場成本與來源](../BALLPARK_VENUE_REFERENCES.md#b16-b18) · [上次入口排錯](BALLPARK_REPLAY_2026-12-22.md)

**美術升級 25／50（50%）**。A1–A6 已完成。使用者先確認 B16–B18 通過，後確認餘下 B4–B6 和投手正背面褲型、後拉節奏均通過。B1–B18 共 18／18 已驗收，無待驗 B 項。D11 已由使用者確認通過。主球場進場、看板偏移修正、投手 Personal 共用回放與工具收合均已確認。原 Enter 語法錯誤的根因尚未證實，沒有新回報不重開。

## 接手須知與讀檔順序

1. 在 `C:\intern\project_transfer` 先執行 `git status --short`。保留既有變更與未追蹤檔，禁止 reset、checkout、restore、clean。用 PowerShell 與 UTF-8 分批讀取 `AGENTS.md`、本檔、`.codex/skills/petehub-game-art-pipeline/SKILL.md` 和 `.codex/skills/petehub-ingame-integration/SKILL.md`。長檔先用 rg 找行號，再以 Get-Content 搭配 Select-Object 分段讀取。
2. 核對 [美術進度](../BALLPARK_ART_UPGRADE.md) 的階段表、B12 決策、C1、D11 與 [tracker](../PROJECT_TRACKER.json) 的 `ballpark-art-upgrade`。沿用專案名稱、字母與 Slice 編號。D11 滾地球落點、彈跳與滾速已由使用者確認通過。靜態地圖至 3D 廣場入口另待驗，與已恢復的廣場光圈進場分開。A3／B11 實機數據仍待補。
3. C 人物模型 V2 尚未啟動。B12 建議保留原骨架與動作，若使用者另行授權 C1，才做單人試接。D 為個人化動作與比賽完整性，E 回到園區主線。全站排錯系統僅討論過，未立項。未收到新指示前只整理現況。
4. 所有畫面、互動與碰撞由使用者驗收。禁止操作瀏覽器、截圖、DOM 視覺檢查、另開前端或登入環境。不可代驗、擅自重啟、使用子代理或沿用臨時授權。同一故障連續兩輪仍重現、入口混淆或上下文不足時，提醒開新對話並更新交接。
5. 共用功能須查程式。從 `frontend/composables/usePlazaSession.ts` 的 enter 進入 `frontend/components/ballpark/PlazaExperience.client.vue` → `StadiumWatch.vue`。Classic 走 `BallparkGamePanel.vue`。投手 Personal 走 `frontend/components/pitcher-personal/PitcherInGameTab.vue`。兩個 3D 入口在 `frontend/components/charts/` 共用 `PitchReplayPanel.vue` → `PitchReplayChart.vue` → `PitchReplayScene3D.client.vue` → `replay3d/createReplayScene.ts`。

## 進場回報（使用者確認已恢復）

### 最新定位與修正

使用者從廣場光圈進場，截圖顯示「球場回放（StadiumWatch）載入失敗 · StadiumHeader.vue · Unexpected token ':'」。已執行到 StadiumWatch 載入工具列。原 StadiumHeader 的靜態相依另含 MlbTeamLogo、其樣式和 BallparkToolLink。當時服務回傳的 JS 可解析，未證實究竟是哪份回應或哪個冒號出錯。無證據指向 UTF-8。

- StadiumHeader.vue 保留頂列。隊徽改為獨立載入，失敗仍顯示隊碼。StadiumSchedule.vue 和 StadiumRoster.vue 分別開啟才載入。面板錯誤在工具列內處理。StadiumWatch.vue 接住工具列本身的匯入失敗，改顯示當前場次和投手的簡易選單，保留回放。簡易選單不含完整賽程、打線與分析室，出現時仍屬待修。
- check-stadium-replay-entry.cjs 以記憶體測試刻意讓工具列匯入拋出同一語法錯誤，正常與故障兩條進場路徑均送出預期回放資料，Classic 和 Personal 同樣通過。Node 檢查現有 Nuxt 的 164 個模組，工具列靜態載入只新增自身。vue-tsc 未報 components/ballpark 錯誤，其他目錄仍有 TS7006。未操作瀏覽器。
- 使用者於工具列拆分後回報「改好了」，確認光圈進場已恢復。未單獨回報記分板切場、名冊選投手或是否曾進入簡易選單。若再出現「工具列載入失敗，使用簡易選單」，查 Console 的 [Ballpark] StadiumHeader.vue 及當次 Network 的實際回應。B 區後續已全數通過。

### 前輪紀錄

從[廣場光圈](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game)按「進入 · Enter」後出現「主球場載入失敗 · Unexpected token ':'」。路徑為 usePlazaSession.enter → PlazaExperience 的 StadiumPanel → BallparkGamePanel。先前通過的回放層錯誤訊息不同。現有 Nuxt 回傳的入口與靜態相依均能解析，沒有第一個失敗檔案的證據，不能斷定是頭像、快取或某行冒號。

使用者確認延遲名冊頭像、重取入口仍然失敗。PlazaExperience.client.vue:174 及 BallparkOverlay.vue:26 是印出警告及捕捉錯誤的位置，不能據此定位語法錯誤。另一次紅框為編輯中引用不存在的 recoverStadium，已移除該引用與無效重試。這個缺檔發生在原始錯誤之後。

目前光圈走 PlazaExperience → StadiumWatch.vue → PitchReplayPanel。Classic 仍走 BallparkGamePanel.vue。共用 useBallparkGame.ts 負責選場與投手，BallparkAnalysis.vue 在 3D 開分析室才載入。runtime/plaza/stadiumLoader.ts 標記載入分支，開發環境若觀賽入口解析失敗，會檢查主要靜態相依。分支名稱不一定是出錯的最底層檔案。

現有 Nuxt 回傳的入口、各分支和靜態相依共 160 個模組由 Node 解析與連結。check-stadium-replay-entry.cjs 新增相對匯入缺檔檢查，光圈、Classic、Personal 的記憶體測試通過。vue-tsc 未報 components/ballpark 錯誤，其他目錄仍有 TS7006。未操作瀏覽器，原始冒號錯誤的根因未證實。下一步先看使用者光圈進場結果，若仍錯按最新分支與錯誤定位。當時 B16–B18 尚待驗收，最新狀態見頁首。

## 重現入口與案例

連結指定年度、場次與投手。進入後在 Pitch 選單選對 PA 與球號。逐格可以跳到牆面與落球事件。時間從推估觸球起算。

| 球場與場次 | 打席／球號 | 入口 | 模型推估 |
|---|---|---|---|
| Petco 823248 | PA 24 P2 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=SD&date=2026-09-25&game=823248&player=663554) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=663554&game_pk=823248) | 3.795 秒越牆，3.936 秒碰到倉庫 |
| Petco 823250 | PA 10 P4 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=SD&date=2026-09-08&game=823250&player=663554) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=663554&game_pk=823250) | 3.799 秒越牆，3.945 秒碰到屋頂 |
| Petco 823256 | PA 20 P2 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=SD&date=2026-09-04&game=823256&player=621111) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=621111&game_pk=823256) | 3.825 秒越牆，3.870 秒碰到看板 |
| Petco 823270 | PA 38 P6 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=SD&date=2026-08-02&game=823270&player=656288) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=656288&game_pk=823270) | 4.250 秒擦牆頂，保留官方全壘打 |
| Fenway 824786 | PA 35 P6 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=BOS&date=2026-04-03&game=824786&player=543243) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=543243&game_pk=824786) | 3.780 秒撞牆反彈，官方二壘安打 |
| Chase 825063 | PA 35 P1 | [主球場](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=AZ&date=2026-07-04&game=825063&player=518876) · [Personal](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=518876&game_pk=825063) | 4.053 秒越牆，4.337 秒落入泳池 |

## B16–B18 驗收案例（使用者已確認通過）

1. Petco 從本壘及外野看左線樓角、陽台與屋頂，追球核對首次接觸。
2. Fenway 檢查綠色怪物、手動計分板、反彈方向及守備止步。
3. Chase 檢查右中外野泳池、球入水後的水紋與繞壘時間。
4. Petco 看板碰撞與擦頂案例，核對反向拖動、重播、估算提示及官方比分。
5. 同球在主球場及 Personal 比對，切日夜、精簡與精細，換場確認無殘留。

## 程式檢查與限制

- B16 由 replayContract.ts 的共用牆段、parkContact.ts 的逐段交點、diamond.ts 的反彈和守備、defense.ts 的邊界共同處理。battedFlight.ts 移除全壘打最低抬高，改為有條件的圖點水平距離校正。原始投球軌跡與官方結果保留。模型可能與實際落點不同。
- B17 由 parkGeometry.ts 產生場館示意，buildReplayWorld.ts 依年度及場地切換。B18 由 parkContact.ts 求座席、看台、屋頂、看板及池區等首次接觸，createReplayScene.ts 與 PitchReplayChart.vue 接上鏡頭、時間軸及差異提示。地標尺寸、牆段轉折與反彈速度都是估算。沒有可用接觸面時會標記超出場景。
- 已執行局部 vue-tsc、check-replay-parks.mjs、check-pitch-delivery.mjs、check-pitch-replay-3d.mjs、check-ballpark-replay-art.mjs、check-pitch-scout.mjs、check-stadium-replay-entry.cjs。34 場地 × 361 方位的高低球與 13 球回放數值樣本屬來源檢查，無瀏覽器、截圖、另開前端或人工驗收。
- B 區已結案，固定案例保留供回歸定位。下一步等使用者指示，舊的臨時排錯授權不沿用。

## 新對話開場

請接手 C:\intern\project_transfer 的 Petehub Ballpark 美術升級。先用 PowerShell 執行 git status --short，再用 UTF-8 讀 AGENTS.md 與 docs/handoffs/BALLPARK_REPLAY_2026-12-23.md，依「接手須知與讀檔順序」核對文件和程式。A1–A6 完成，B1–B18 全部通過，D11 已驗收通過，整體 25／50。請用繁體中文整理現況、另待驗收項目和 C、D、E 選項，等我指定下一步。不得自行改檔、啟動新 Slice、重製人物或操作瀏覽器。
