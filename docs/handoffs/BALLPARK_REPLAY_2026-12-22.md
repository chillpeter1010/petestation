# Ballpark 主球場進場與投手 Personal 回放交接

2026-12-22 · 使用者已回報[Ballpark 美術升級 B13–B15](../BALLPARK_ART_UPGRADE.md)、主球場進場與 Personal 共用回放整體驗收通過。進場的語法錯誤根因仍未確認。下方為當時排錯與複驗紀錄，保留原始證據及限制。

驗收後僅調整投手 Personal 的回放工具。以 [Aaron Ashby 823733，PA 58 P1](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&team=MIL&pitcher_id=676879&game_pk=823733) 為例，時間軸下的逐格、視角與情蒐、球場與美術、人物與守備預設收合，點同一組收回，切換時只展開一組。使用者已另行確認這項介面通過，並授權接續美術升級 B16–B18。

## 新對話開場

下方是給新對話的開場指令。已經讀到本檔時，跳過已讀的檔案，避免重複載入。

```text
請接手 C:\intern\project_transfer 的 Petehub「Ballpark 美術升級 B13–B15」及投手 Personal 共用 3D 回放。用 PowerShell 依序唯讀執行，分批看完，保留已修改和未追蹤檔。

Set-Location -LiteralPath 'C:\intern\project_transfer'
git status --short
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Get-Content -LiteralPath 'AGENTS.md' -Encoding UTF8 -Raw
Get-Content -LiteralPath 'docs/handoffs/BALLPARK_REPLAY_2026-12-22.md' -Encoding UTF8 -Raw
Get-Content -LiteralPath '.codex/skills/petehub-game-art-pipeline/SKILL.md' -Encoding UTF8 -Raw
Get-Content -LiteralPath '.codex/skills/petehub-ingame-integration/SKILL.md' -Encoding UTF8 -Raw
rg -n -C 2 'Personal 現況|B13|B14|B15' docs/BALLPARK_ART_UPGRADE.md
rg -n 'Petco|Angel Stadium|DaPeter|看板' docs/BALLPARK_VENUE_REFERENCES.md
$d = 'frontend/components/charts/replay3d'
rg -n -C 5 'boardPlacement|bowlPoint|fitBoard|boardFrame|stadiumEffects|scheduleHit' "$d/replayContract.ts" "$d/buildReplayWorld.ts" "$d/stadiumEffects.ts" "$d/createReplayScene.ts"

依交接檔的讀檔索引核對實際程式。先用繁中說明已修、待我驗收、下一步。若我附了新問題就接著處理，沒附就等我回報。禁止操作瀏覽器、截圖、另開前端或代驗收。不要自行開始 B16 或其他 Slice。
```

## 驗收前回報與修正　Ballpark 美術升級 B15 球場外牆、警戒區與看台

- 最新兩張截圖已顯示主球場及投手 Personal 的回放。使用者回報看板懸在內野上空，尚未確認進場、同步或 B13–B15 整體通過。沒有新的載入錯誤時，先處理看板回報。
- 主球場為 2026-09-27 AZ @ SD，Petco Park，823246，PA 5 P1，球場正面可見巨大賽程牌。Personal 為 MIN @ LAA，十局上 PA 83 P1，Brooks Lee 右外野接殺後一出局、三壘有人，側面可見懸空板身。823976 對應 Angel Stadium，投手及打席仍以使用者回報為準。
- 已定位座標換算錯誤。bowlPoint 回傳看台局部座標，牆面用 centreZ + p.z。舊看板以 centreZ - p.z 求深度再取負，centreZ 為 −49 公尺，造成有輪廓的看板向本壘偏移 98 公尺。現以板寬內最深牆段再後退 1.2 公尺定位板框，面板縮至 16 × 8 公尺，固定在板框上，支柱接地。主球場保留賽程熱區，Personal 顯示場名。尺寸與支架為示意，未改球場輪廓、攝影機或歷史球路。
- 本輪執行 `node frontend/scripts/check-pitch-replay-3d.mjs` 及 `node frontend/scripts/check-ballpark-replay-art.mjs` 通過。用本機 2026 年 34 個場地含通用回退，沿面板含框寬度每 1 公分以 fenceGap 檢查一次，最小徑向牆後距離約 0.93 公尺。板框中心 Z 分別為 Petco −122.04、Angel −123.75、DaPeter −121.20 公尺。僅限數值與材質程式檢查，視角、遮擋、點擊與進場均待本人驗收。

## 讀檔索引

長檔先用 `rg -n -C 4 '關鍵字' 路徑` 找行號，再用 `Get-Content -LiteralPath '實際路徑' -Encoding UTF8 | Select-Object -Skip 100 -First 60` 讀第 101–160 行，依行號調整。先看磁碟現況，git diff 不含未追蹤檔。按最新回報只追相應分支。

- 看板與輪廓依開場指令查四個檔案。材質另查同目錄 `replayFieldMaterials.ts` 的 createFieldMaterials。場地來源查 `backend/app/services/replay_venue.py` 的 replay_venue、_profile、_sampled。
- Enter 再現錯誤才追 `frontend/composables/usePlazaSession.ts` 的 enter、`frontend/components/ballpark/PlazaExperience.client.vue` 的 game-center 與 StadiumPanel、`frontend/components/ballpark/BallparkGamePanel.vue` 的 PitchReplayPanel。對照 `frontend/scripts/check-stadium-replay-entry.cjs` 的測試範圍。
- 共用回放從 `frontend/components/pitcher-personal/PitcherInGameTab.vue` 與 `frontend/components/ballpark/BallparkGamePanel.vue` 對照，往 `frontend/components/charts/PitchReplayPanel.vue`、`frontend/components/charts/PitchReplayChart.vue` 查場次、投手、打席、球號、venue、buildPlay、defense 與 park 條件。涉及逐球功能時依技能讀 `docs/GAME_CENTER_ANALYSIS_MODULES.md`、`docs/API_CONTRACTS.md` 的 replay 相關段落與 replayContract.ts 型別。歷史進度需要時才查 `docs/INGAME_SHARED_REBUILD.md` 和 `docs/BALLPARK_3D_REBUILD.md`，本輪驗收以美術升級 tracker 與使用者最新回報為準。

## 使用者回報與複驗

1. [3D 廣場主球場入口](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game) 走進光圈，按 Enter。舊版顯示「球場回放（BallparkGamePanel）載入失敗 · Invalid or unexpected token」。確認可看到投打回放並播放，退出再進一次。
2. [主球場同場直達](http://127.0.0.1:3000/ballpark/play-3d?view=walk&room=campus&spawn=game&object=game-center%2Freplay-screen&mode=replay&year=2026&team=AZ&date=2026-09-27&game=823246&player=647336) 與 [投手 Personal 同場](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&team=AZ&pitcher_id=647336&game_pk=823246) 比對相同打席、球號、外野看板、守備、跑壘與擊球後傳接。捕手視角會隱藏鏡頭前的捕手及主審，可改看一壘側。
3. 使用者另一張截圖為 MIN @ LAA 十局上 PA 83 P1，二壘有人。可從 [Personal 出賽紀錄](http://127.0.0.1:3000/pitcher-personal?tab=in-game&year=2026&pitcher_id=690829&game_pk=823976) 核對。此組 ID 取自同時段回放 API 紀錄，仍須確認是否正是截圖該球。

## 已確認的差異和異動

- 廣場進場經 `frontend/composables/usePlazaSession.ts` 的 `enter()`，進入 `PlazaExperience.client.vue` 的 game-center 分支，再由 `BallparkGamePanel.vue` 選場與投手。舊版主球場在回放模式先匯入 `GamePitcherAnalysisPanel.vue`，Personal 直接匯入 `PitchReplayPanel.vue`。本輪主球場和 2D 園區的回放改用同一直接入口。分析室才載入分析模組。主球場保留年度及場次的 key 以便跨投手換局。
- `frontend/components/charts/PitchReplayChart.vue` 曾以是否有主球場注入物件決定是否執行 buildPlay 和產生 defense。現在共用 3D 回放都提供守備、跑者、傳接、事件時間、守備開關與看台鏡頭。預設 1×、打席續播，等待人物載入完成或明確失敗後再播。
- `replay3d/createReplayScene.ts` 與 `stadiumEffects.ts` 共用場名看板，Personal 不顯示可點擊的賽程提示。Personal 保留單一投手出賽選單，主球場保留切賽程、跨投手全場連播及專屬介面。未更動歷史球路或個人化動作模型。
- 前輪已調整 Nuxt 的一般 TS 檔誤註冊、相依套件預處理和入口錯誤提示。曾觀察過冷啟動 504，但修正後 Enter 故障仍重現。不能將 504 或瀏覽器快取列作已證實的語法錯誤來源。

## 前輪入口與同步檢查的證據與限制

在專案根目錄執行以下指令。工作樹原有大量修改和未追蹤檔，禁止清理或覆蓋。

```powershell
git status --short
node frontend/scripts/check-stadium-replay-entry.cjs
node frontend/scripts/check-pitcher-in-game.mjs
node frontend/scripts/check-pitch-replay-3d.mjs
```

- 新增的 Vue 記憶體測試用合成資料呼叫實際 enter()、主球場與 Personal 元件，檢查相同的年度、場次、投手請求，以及 8 名守備球員（投手另外處理）、二壘跑者、好球、捕手視角、1×、打席續播。故意換回舊的分析模組分支時測試能攔截。測試替代路由和 API，不含實體鍵盤、Chrome、WebGL。
- 上述三項與局部 vue-tsc 通過。對運行中 Nuxt 的回放依賴查核有 179 個模組可解析並連結，兩入口的回放 URL 相同。瀏覽器工具當時沒有可用工作階段，未確認 Chrome 原始語法錯誤的實際檔案與行號，未完成人工驗收。
- 若仍重現，先確認是剛按 Enter、選場後、切分析室或開始播放才失敗，並核對當時是否已發出該場投手的 replay 請求。錯誤框括號內是父元件，不能據以斷言該檔語法有錯。以第一條失敗的模組 URL、狀態、回應內容與實際堆疊定位。不要只重啟或再加錯誤框。遵守當前 AGENTS.md，這輪使用者的臨時排錯授權不自動延伸至新對話。
