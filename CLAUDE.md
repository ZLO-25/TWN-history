# 中華民國、台灣史年表（網站標題：中華民國、台灣史）接手說明

單檔靜態網站（原生 JS/CSS，無框架），GitHub Pages 發布（https://github.com/ZLO-25/TWN-history，網站 https://zlo-25.github.io/TWN-history/）。
**範圍：中華民國史與台灣史（1624 → 今）。台灣史是主軸；中華民國在大陸時期（1912–1949）以「同期中國大陸」軌道／`ctx` 欄位呈現，用來對照台灣同時期的統治政權；李登輝（讀《餘生》的學習筆記）是可切換的深入視角。**
使用者是台灣的繁體中文讀者，**目的是拿來教別人**，所以內容要容易理解、可教學。

## 一定要遵守的使用者偏好
- 一律繁體中文。回答要讓人能拿去教別人，先用自己的話重述使用者的目標與問題。
- 解釋流程、層級、時間線、因果時用 ASCII 圖示畫出來。
- 不要把「同一年發生」寫成因果；有爭議就標示並並列各方說法；不確定就說不確定、不要編。

## 指令
```
python3 build.py              # src/ → index.html（發布檔，要一併提交）
python3 build.py --artifact   # 另產生 out/artifact.html（Claude Artifact 變體）
python3 build.py --check      # 檢查 index.html 是否與 src/ 一致（CI 會跑）
python3 tests/smoke.py        # Playwright 冒煙測試（桌機＋手機，需先 build）
```
**只改 `src/`，不要直接改 `index.html`**（它是建置產物）。改完一定 build → 跑測試 → 一起 commit。
推上 main 後 GitHub Actions 自動部署；用 `gh run list -L1` 確認成功。

## 結構
```
src/template.html   頁面外殼：CSS、HTML、全部前端 JS（含 __DATA__ / __BG__ / __HIST__ 佔位符）
src/data.js         李登輝線：ERAS、METHODS、E（111 則事件）、RELAY
src/bgdata.js       背景補充專題 BG（50 則）；每則配一篇 src/stories/<id>.js 故事導讀（規格 docs/STORY_SPEC.md，檢查 `node tests/check_stories.js`）
src/history.js      台灣史：PERIODS（8 時期）、CONF、H_RAW（事件 259 則）
src/people.js       人物卡 PEOPLE（43 位；`years` 要以出生年開頭，索引依此排序；評價有分歧要在 `views` 並列）
src/threads.js      跨期主線 THREADS（含 30 分鐘／3 小時路徑）
src/maps.js         三張地圖 GEO（底圖路徑）、MAPS（地點與事件 key）
src/teach.js        每時期的教學包 TEACH：講義（pick／chain／think）與 8 題測驗（quiz）
docs/               ROADMAP.md（待辦與擴充流程）、jp_events.research.json（日治原始查證資料）
tests/smoke.py      冒煙測試
```
**對話交接摘要見 `docs/CONVERSATION_DIGEST.md`（使用者的所有關鍵決定與已做的事）。**
頁面（分頁）：台灣史（預設）｜李登輝（總覽圖＋逐年年表同一頁）｜民主接力｜政治手腕｜背景補充｜翻卡複習（含時期測驗）。
每則內容都有網址：`#event-<key>` `#person-<id>` `#period-<p>` `#topic-<bg>` `#story-<bg>` `#map-<id>` `#sheet-<p>` `#test-<p>`；地圖、講義、測驗共用全螢幕視窗 `#tool`（`openTool(k,id)`），講義靠 `@media print` 印成一頁 A4，改內容後要確認仍是一頁。
台灣史三層下鑽：8 時期方塊（上方另有全期泳道圖）→ 該時期泳道圖（統治政權／政治與外交／李登輝線）→ 事件卡。

## 資料格式
**台灣史事件 `H_RAW`（src/history.js）**
```
{y:1930, md:"10月27日", t:"霧社事件", s:"霧社事件"(圖上短標籤≤8字),
 b:"中性陳述", track:"政權"|"政治外交", conf:"verified"|"common"|"disputed",
 aliases:[{term,note}] 各方稱謂, note:"歧異/爭議說明", src:[{t,u}] 來源, bg:"背景專題id"(可選),
 ctx:"中國大陸"(可選：事件發生地不在台灣時填，會進「同期中國大陸」軌道，事件卡註明同期背景，且不顯示日本年號；"世界" 進「同期世界」軌道),
 key:"wushe-1930"(網址與互相引用用，不可改), tip:"教學版說明，1–2 句，給老師用"（note 會收進「查證細節」）,
 why:[{t,k}] 前因, so:[{t,k}] 影響（k："d" 直接＝有文件可證、"s" 學者解釋）, rel:[事件 key], who:[人物 id], topic, per:"p4"(強制歸期)}
```
- `why`／`so` 不可重抄本文，也不可只因時間先後就寫成因果。
- `conf` 的意思：verified＝各來源一致的事實；common＝常見說法/各來源只是記載不同階段；disputed＝學界或各方有實質爭議。有歧見的事不可標 verified。
- 時期歸屬依 `y` 落在 `PERIODS` 的 `[a,b)` 區間。`md` 是範圍（如 1895–1902）時改放進標題，`md` 留空。
- 時期事件沒資料時介面顯示「事件待擴充」，**不要拿未查證的事件充數**。

**李登輝事件 `E`（src/data.js）**：列 `[era,year,md,title,body,w,tags,key,mv,ms,ck]`，檔尾依年份、月排序後以**索引當 id**——新增事件會讓 id 位移，凡是寫死 id 的地方（總覽精選 `OV_SEL`、`ovLane` 等）要一起檢查。

**背景專題 `BG`（src/bgdata.js）**：`{id,k,t,s,ys,html}`，新專題插在 `{id:"jiangnan"` 之前。內文用 `[[bg:id]]` 可產生連結按鈕（id 只能 `[\w-]+`）。輔助函式：`F`(流程) `P`(對照) `T`(表) `N`(補充) `L`(和李登輝的關係) `Pp`(段落)。

## 品質流程（每一批內容都要走）
1. 研究：用 WebSearch/WebFetch 讀實際頁面，每則事件附真實可開的來源網址（優先官方：國史館、國家人權博物館、中研院、教育部辭典），不可只憑記憶。
2. 寫入：中性用語、各方稱謂並列（光復／終戰、日治／日據…）、標 `conf`、有歧見寫在 `note`。
3. **審查**：另派一個沒看過寫作過程的審查 agent（Opus、medium）逐則查日期/人名/數字、conf 標籤合理性、用語中立、來源網址可用（至少抽查 8 個），只回報有證據的問題。依結果修正後才發布。
4. 工作用語不可外洩到頁面（如「本次未讀到」「任務書」）；改寫成「目前未見可引用來源」。
5. build → `tests/smoke.py` → commit → push → 確認 Actions 成功。

## 已知踩雷
- Playwright 在手機寬度點擊常被相鄰標籤擋住，用 `force=True` 或 `dispatchEvent`。
- 三張泳道圖（全期 `#lcAll`、時期 `#lcP`、李登輝總覽 `#lcOv`）共用同一個元件（template.html 的 `lcMake`／`lcRender`）：事件是「點＋標籤方塊」，放不下的合併成「+N」（點一下放大）；縮放是重新排版、字不會變大。改樣式只改 `.lc-*` 這一套 CSS，不要再為單張圖另寫樣式。
- 窄於 700px 時，時期圖與李登輝總覽改為直式列表（全期圖維持橫向縮圖）；事件卡在 ≥700px 顯示在圖表下方（不壓縮圖表，選事件不自動捲動，卡片在畫面外時由 `downHint` 在底部顯示「↓ 事件卡在下方」提示），窄於 700px 時從下方滑出（`.lc-card.open`）。
- 點選後的捲動規則（2026-12 整合）：**點了就要看得到內容，但被點的圖表／格子不能被捲出畫面**（使用者會連續點不同項目）。
  - 時期圖、李登輝總覽（寬螢幕）：`cardReveal(卡片,圖表)` → `keepBoth`：卡片在畫面外時捲最少距離讓卡片開頭露出，最多捲到圖表頂端貼齊分頁列；之後再點不再捲動。螢幕太矮放不下才用 `downHint` 底部提示。
  - 全期圖上的事件：`hallOpen(pid,key,"event")` 帶到該時期圖（圖表貼齊頂端、事件卡在下）；時期方塊與色帶（`browse=true`）只打開、不捲動＋`downHint`。
  - 人物格：人物卡插在被點那一格所在列的下面（`pInline`），上方卡片收起時保持被點格子位置不跳。
  - 手機：事件卡從底部滑出；被點的那一列若被蓋住，捲到卡片正上方。
  - 跨分頁的「前往」連結（搜尋結果、相關事件、翻卡「看這則」等）照舊直接捲過去。
- 有 `position:fixed` 的元素（底部事件卡）不能放在有 `transform` 的祖先裡，所以版面突破欄寬用 margin 計算（`.wide`），不要用 `translateX(-50%)`。
- 目前發布的 Artifact 版本是 `build.py --artifact` 的產物（去掉 viewport meta，加 `claude:viewport-fit-sides`）。

## 現況與下一步
見 `docs/HANDOFF.md`（交接狀態）、`docs/ROADMAP.md`（待辦）、`docs/PROMPTS.md`（研究者／審查者提示詞）。簡述：8 個時期、50 個專題與故事、43 位人物、3 張地圖、講義與測驗都已上線；之後以補來源與修正為主，每批仍要審查。`docs/P4_SCOPE_DRAFT.md` 是已完成的舊草案，只供參考。
