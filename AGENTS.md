# Petehub Agent Rules

## Slice 排程與溝通（2026-12-12）

- 使用者要求以 A、B、C 等字母分階段，階段內使用 A1、A2、B1、B2 等編號，搭配清楚中文名稱；排程、交接、tracker 與回覆必須一致。
- 不得再以 PR、BR、PT、CS、AI 等自創領域縮寫作對外 Slice 主編號。內部代碼若需追溯，只保留作映射，不要求使用者記憶。
- 不同專案的同字母編號須加中文專案名稱區分，例如「情蒐 D1」與「Ballpark D1」；不能因此跨專案啟動尚未授權的 Slice。
- 新規劃先列各字母階段目的，再列具體 Slice。已完成／凍結的歷史編號與驗收狀態不因重新排程而改寫。

## 長對話與交接提醒

- 同一故障連續兩輪修正仍重現、開始混淆不同入口的功能或驗收狀態，或對話壓縮後無法確定先前依據時，主動說明原因並提醒使用者適合開新對話。先核對程式與最新回報，繼續可做的修正，不強制中斷。
- 在 `docs/handoffs/` 建立或更新日期與專案明確的交接檔，提供檔案連結與可貼到新對話的開場句。列出重現路徑、已證實與未證實的原因、異動、測試範圍、待驗收和下一步。臨時排錯授權不自動沿用。
- 不假設能讀取精確的剩餘對話容量，也不以程式檢查代替人工驗收。

## 共用技能入口

- 排行榜／PR／研究表格與圖表採用 `.codex/skills/petehub-research-display/SKILL.md`。
- 時間前推、模型比較、離線決策評估與研究發布採用 `.codex/skills/petehub-research-evaluation/SKILL.md`。
- Game／Personal 共用逐球分析與資訊同步採用 `.codex/skills/petehub-ingame-integration/SKILL.md`。
- 每日更新、失敗重試、freshness 與年度補跑採用 `.codex/skills/petehub-data-operations/SKILL.md`。
- 技能使用範圍依當前任務判斷，數值門檻與工作狀態依各專案現行契約和 tracker。既有 Ballpark 人工驗收規則繼續適用。

## Ballpark 畫面驗收（2026-11-02，最高優先）

- Petehub Ballpark 的所有畫面、瀏覽器、碰撞手感與互動驗收一律由使用者本人執行。
- 不得替使用者開啟或控制瀏覽器；不得使用 Playwright、playwright-interactive、CUA、computer-use 或其他瀏覽器自動化。
- 不得自行截圖、圖片比較、視覺回歸或 DOM 視覺檢查。
- 不得為畫面驗證另開 frontend server、登入 fixture、替代帳號環境或隔離 UI server。
- 不得代替使用者點擊、hover、滾動、調整視窗、改 browser zoom、走角色或測試場景碰撞。
- 不得自行宣稱畫面、碰撞、穿模、互動、響應式、路由切換或操作手感通過。只有使用者明確回報通過，才能記錄人工驗收完成。
- UI 修改完成後只回報：改了什麼、檢查網址、最多五項人工測試清單。
- TypeScript、JSON、schema、hash、syntax 或資料契約等 source-only 檢查不等於畫面驗收。
- 小型視覺修正不要反覆執行 typecheck、build 或完整 audit；只有實際涉及契約或編譯風險時才執行必要的單一檢查。
- 使用者表示驗證由他處理時，立即停止所有驗證流程並交回；不得自行開始其他 Slice。

## 工作樹與執行邊界

- 開始前唯讀執行 `git status --short`。既有 dirty worktree 不得 reset、checkout、restore、clean、刪除不相關檔案或覆寫其他修改。
- 修改要小而精準，只碰直接相關檔案；小於 100 行的 UI／碰撞資料修正不得展開大型流程。
- 單一工具超過 60 秒無結果時立即止損並回報。預估超過 10 分鐘時先拆分 Slice 並向使用者說明。
- 未經使用者指示，不得開始 D2.5、D2.6、Section E 或重新製作角色。
- 不得使用 subagent，除非使用者明確要求平行代理工作。
