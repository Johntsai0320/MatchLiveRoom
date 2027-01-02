# Feature Map: MatchLiveRoom

## 1. 功能定義（User Perspective）
- 24H 全球運動與電競賽事即時直播間，純前端直連 ESPN 與 Riot LoL Esports 公開 API，包含：
  1. 頂部聯賽篩選列與 24H 自動輪播控制
  2. 橫向賽事即時佇列（Ticker Strip）
  3. 即時比分看板（Jumbotron、單局/節數列、Linescore、氣勢條）
  4. Play-by-Play 現場文字動態與關鍵/得分篩選
  5. 技術統計面板（球員數據 / 團隊對比 / 表現焦點）與完整數據中心 Modal
  6. 球迷互動區（勝負投票、應援快捷語、彈幕開關、即時聊天室）
- 對應程式碼：`index.html`、`app.js`、`style.css`

## 2. 環境前提（Preconditions）
- 靜態網頁免建置即可用 `python3 -m http.server` 啟動；正式部署經 `esbuild@0.25.0` 壓縮至 `_dist/`。
- 自動化健康檢查：`python3 scripts/smoke_e2e.py --dir . --out-dir smoke-evidence`
- 外部 API 隔離：CI Smoke 以 Playwright `page.route` 攔截 `site.api.espn.com`、`esports-api.lolesports.com`、`feed.lolesports.com` 與 `ddragon.leagueoflegends.com`，提供符合 `app.js` schema 的確定性 fixture。

## 3. 進入路徑與穩定選取器（Selectors）

| 功能區域 | 穩定選取器 | 主要操作與預期狀態 |
| :--- | :--- | :--- |
| 聯賽篩選導覽 | `#league-nav`、`#tab-all`、`#tab-live`、`#tab-nba` | 顯示場數徽章 `#count-ALL` > 0 |
| 賽事即時佇列 | `#match-ticker-strip .ticker-card` | 載入後 ≥ 1 張；點擊切換主看板賽事 |
| 即時比分看板 | `#jumbotron-card`、`#away-team-name`、`#home-team-name`、`#linescore-wrapper`、`#momentum-bar-wrap` | 顯示隊名、比分與優勢條 |
| 文字轉播與篩選 | `#pbp-feed-list`、`#pbp-filter-all`、`#pbp-filter-scoring` | 預設載入全部動態；切換得分篩選後僅顯示關鍵事件 |
| 技術統計分頁 | `#stats-content-area`、`#stat-tab-boxscore`、`#stat-tab-team`、`#stat-tab-leaders` | 切換顯示球員表、雙向團隊對比條與焦點卡片 |
| 完整數據中心 Modal | `#btn-open-datacenter`、`#datacenter-modal`、`#btn-close-datacenter` | 開啟後移除 `hidden` 屬性並渲染明細 |
| 勝負投票 | `#btn-vote-away`、`#btn-vote-home`、`#poll-total-votes` | 投票後 `#poll-total-votes` 票數 +1 |
| 應援語與聊天室 | `.cheer-chip`、`#chat-input-form`、`#chat-text-input`、`#chat-send-btn`、`#chat-messages-list` | 送出後新訊息出現於聊天室列表 |

## 4. 完成判準與診斷訊號（Observability）
- **完成訊號（Poll until）**：`#match-ticker-strip .ticker-card` ≥ 1、`#pbp-feed-list` 非空、`#stats-content-area` 非空。
- **錯誤監控**：`consoleErrors == []`、`pageErrors == []`、`localHttpErrors == []`（僅依解析後網域將 Google Fonts 離線憑證錯誤記於 `externalWarnings`，含完整 URL）。
- **留存證據**：`desktop-main.png`、`desktop-stats.png`、`mobile-main.png` 與 `report.json`（失敗時亦於 `finally` 強制寫出）。
