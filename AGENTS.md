# AGENTS.md — MatchLiveRoom

## 1. 專案範圍與目錄邊界
- **專案類型**：純靜態 HTML5 / ES2020 / CSS 全球運動與電競賽事即時直播間（零後端、部署於 GitHub Pages）
- **核心檔案**：
  - `index.html`：轉播台主看板、聯賽分頁、即時文字動態、技術統計、投票／聊天室與數據中心 Modal
  - `app.js`：ESPN 與 Riot LoL Esports API 聚合、LRU 回應快取、分頁隱藏暫停輪詢、事件委派與互動區邏輯
  - `style.css`：轉播室深色版面與響應式樣式
- **單一真相來源（SSOT）**：`index.html`、`app.js`、`.github/workflows/deploy.yml`
- **嚴禁提交檔案**：`_dist/`、`smoke-evidence/`、`.env`、`cookies.txt`、`allcookie.txt`

## 2. 架構約定
- 維持 `cachedFetchJson` 的 LRU 快取與 `AbortController` 頻道中止機制，勿在渲染迴圈直接裸呼叫 `fetch`。
- 賽事列（`.ticker-card`）維持事件委派（`onTickerClick`），避免每次重繪重複綁定事件監聽器。
- 介面結構、關鍵 ID 或外部 API 欄位異動時，須同步更新 [docs/feature-map/live-room.md](docs/feature-map/live-room.md) 與 `scripts/smoke_e2e.py` 的模擬資料。

## 3. 跨平台一鍵驗收指令
- **JS 語法檢查**：
  `node --check app.js`
- **Playwright 無頭瀏覽器實機 Smoke 驗證**：
  `python3 scripts/smoke_e2e.py --dir . --out-dir smoke-evidence`
  （壓縮產物驗證改傳 `--dir _dist`；通過門檻為 `console.error == 0`、`pageerror == 0`、本機 HTTP 與請求錯誤 == 0，且截圖與 `report.json` 完整寫入磁碟。）

## 4. 已知踩坑與回歸清單
- CI 環境不依賴外部即時賽事 API，`smoke_e2e.py` 透過 `page.route` 攔截 ESPN／Riot 公開 API 網域並回傳確定性 fixture。
- `.github/workflows/deploy.yml` 與 `.github/workflows/ci-smoke.yml` 的 `esbuild@0.25.0` 壓縮清單須保持一致。

## 5. 人機權責邊界
- **Agent 可自主執行**：JS 語法檢查、Playwright 實機 Smoke 驗證、於 feature 分支修復與本機 commit、產出證據卡。
- **必須由老闆決策**：合併進 `main`、變更 GitHub Pages 部署設定、修改外部 API 來源或新增付費代理服務。
