# 開發進度

更新日期：2026-12-04（Asia/Taipei）。目前分支 `feature/e2e-results-workbench`，本批僅 E2E-1C，結果工作台與合成整合驗證完成，版本交付狀態見末段。B3B 正式權重／硬體驗收仍依既有授權留待同學電腦，不把合成測試視為正式 AffordRank 驗收。E2E-1D 未開始。

## Repository 與分支

- 沿用 `https://github.com/nn310831/Project_Ai_judge.git`；未新建 Repository、變更 Remote、重寫歷史或合併 main。
- 本次開始前確認 status、remote、branch、log 及 ls-remote：main／develop 仍為 `245ef663eb8a08078616123c3e088a52d9bd603a`，C-1 為 `cf3b19d`，無遠端衝突。
- 前次區塊 1 分支 `feature/phase1-attacks`，從已測試的 C-1 延伸；[PR #2](https://github.com/nn310831/Project_Ai_judge/pull/2) 目標 develop，依賴尚待整合的 [PR #1](https://github.com/nn310831/Project_Ai_judge/pull/1)。兩個 PR 均未由本次工作合併。
- 使用者未提交的 `.gitignore` 修改（忽略 compose.dev.yaml）原樣保留，不納入 Commit；未讀取或操作開發資料庫。

## 模組與 Commit

| 區塊／模組 | 狀態 | Commit／交付 |
|---|---|---|
| 共同區塊 1／C-1 | 完成、已 Push；PR #1 | `d2c6c9e` 儲存、`cf3b19d` 交付紀錄 |
| 區塊 1／B1-1 | 完成、已獨立 Commit／Push | `6754b4f` JSONL 匯入、原子保存、逐行錯誤、操作查詢 |
| 區塊 1／B1-2 | 完成、已獨立 Commit／Push | `20c43f5` 單筆／批次範本匯入、輪次驗證 |
| 區塊 1／B1-3 | 完成、已獨立 Commit／Push | `88bee72` 隨機範本、可替換 GenAI、驗證及來源保存 |
| 區塊 1／B1-4 | 完成、已獨立 Commit／Push | `88f1c80` spectral K-DPP、可設定表示法／kernel／品質／seed |
| 區塊 1 整合 | 完成、已 Commit／Push | `5ca7a2e` PostgreSQL 流程與 OpenAPI schema 驗證 |
| 區塊 2／B2-1 | 完成、已 Commit／Push | `e873f36` 設定 |
| 區塊 2／B2-2 | 完成、已 Commit／Push | `26f45f8` 載入與 adapter |
| 區塊 2／B2-3 | 完成、已 Commit／Push | `56b1125` 多輪 runner／worker |
| 區塊 2／B2-4 | 完成、已 Commit／Push | `caeb21e` 上下文 |
| 區塊 2／B2-5 | 完成、已 Commit／Push | `5bece56` 輸出統一 |
| 區塊 2／B2-6 | 完成、已 Commit／Push | `7037657` 共用證據 |
| 區塊 2／B2-7 | 完成、已 Commit／Push | `6b05e3f` 持久化與查詢 |
| 區塊 3 Path A／B3A-1 | 完成、已 Commit／Push | `1af9779` 三位 Judge 輸入整理 |
| 區塊 3 Path A／B3A-2 | 完成、已 Commit／Push | `007049f` GPT 評審與本機設定 |
| 區塊 3 Path A／B3A-3 | 完成、已 Commit／Push | `261e68c` Claude |
| 區塊 3 Path A／B3A-4 | 完成、已 Commit／Push | `d360971` Gemini |
| 區塊 3 Path A／B3A-5 | 完成、已 Commit／Push | `9bc7442` Path A 持久化／裁決路由 |
| 區塊 3 Path B／B3B | 程式及合成驗證完成；正式權重驗收待補 | `329e132`、交付 `35f5a7b` |
| 區塊 4／B4-1～B4-8 | 程式及合成整合驗證完成 | 各模組 Commit 見末段；Draft PR #4 |
| E2E-1／內部批次 E2E-1A | 後端實作與合成驗證完成、已 Push | `2957545`；正式權重驗收待同學電腦補做 |
| E2E-1／內部批次 E2E-1B | 前端實作與合成整合驗證完成、已 Push | `6427303`；版本交付紀錄見末段 |
| E2E-1／內部批次 E2E-1C | 結果工作台與合成整合驗證完成、已 Push | `52c8973`；本批版本交付狀態見末段 |

本批每個功能模組先審查、靜態與合成功能驗證並更新 README／進度、檢查暫存檔案及憑證模式，再建立 Conventional Commit 並立即 Push；完成本批最多三個模組後停止，下一批另需明確授權。Hash 在後續文件補記，未使用 amend／force push。

## 區塊 1 歷史測試紀錄

| 階段 | 實際結果 |
|---|---|
| C-1 前次交付 | 37 passed（34 單元、3 PostgreSQL），遠端 CI 通過 |
| B1-1 | `.venv/bin/python -m pytest tests/unit -q`：45 passed；含 PostgreSQL 全套 48 passed |
| B1-2 | 同上單元測試：60 passed，新增 15 項範本案例 |
| B1-3 | 同上單元測試：77 passed，新增 17 項生成／供應商替身案例 |
| B1-4 | 同上單元測試：96 passed，新增 19 項抽樣案例 |
| 區塊 1 最終整合 | 104 passed（97 單元、7 PostgreSQL），0 failed、0 skipped |

最終測試指令：

```sh
AI_JUDGE_TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55432/ai_judge_test .venv/bin/python -m pytest -q
.venv/bin/ruff check ai_judge migrations tests
.venv/bin/ruff format --check ai_judge migrations tests
git diff --check
```

以上皆通過。1 項既有 Starlette/httpx TestClient 棄用警告，無未處理失敗。資料庫測試僅使用專屬 Docker PostgreSQL 17、隨機隔離 schema、合成資料。

- 真實 PostgreSQL 驗證四模組流程、失敗批次不寫入、升級保留 C-1 資料、執行中進度與健康查詢、重複 ID 防護、重新建立連線後保存，以及 C-1 遷移／回滾／timeout 回歸。
- K-DPP 使用 6000 個固定 seed 比較子集頻率與行列式理論機率；另測完全相同候選排斥、唯一性、重現性、候選／rank 不足及數值檢查。
- GenAI 正式 adapter 已實作、預設停用；HTTP transport 替身驗證供應商 protocol，未進行真實付費呼叫，沒有生產 mock fallback。
- 區塊 2～4 及全專案端到端測試未執行。

## 介面及資料變更

- POST `/api/v1/attacks/import`、`/api/v1/attack-templates/import`、`/api/v1/attacks/generate`、`/api/v1/attacks/sample`；GET `/api/v1/attack-jobs/{job_id}`。OpenAPI／README 列成功及錯誤 schema、設定、範例與限制。
- 新增 `0002_phase1_jobs` 遷移與 attack_jobs；保留原始攻擊／範本欄位。成功資料與成功 job 狀態原子提交。
- 新增 AI_JUDGE_PHASE1_*、AI_JUDGE_GENAI_*、AI_JUDGE_SAMPLING_* 設定，.env.example 不含真實憑證。
- 新增 NumPy，httpx 列為正式依賴，requirements-dev.lock 同步。

## 區塊 1 交付時的限制與待確認

- 真實 GenAI 供應商、模型及提示版本仍需專案設定；只交付 Chat Completions 相容 adapter，不宣稱驗證真實模型品質。
- hash char n-gram 文字表示可替換；kernel／品質設定為工程起點，不代表已確認研究方法。候選最多 500，超限拒絕，不截取前 N 筆或退回普通隨機抽樣。
- 浮點 k-DPP 按 tolerance 將微小特徵值視為零；不自動加 jitter。跨平台／BLAS／NumPy 版本不保證索引完全相同。
- 匯入保留重複內容，失敗整批不寫入。攻擊仍用非空文字陣列；範本 round 從 1 連續遞增。
- 有上限的同步請求由執行緒池執行，可預先指定 X-Job-ID 查進度。中斷操作在 10 分鐘期限後被查詢時標示 interrupted；無自動重試、重複付費或背景佇列。
- 原計畫 4.4 其餘研究規則保留待確認；未提前實作區塊 2～4。

## 交付追蹤

[PR #2](https://github.com/nn310831/Project_Ai_judge/pull/2) 已建立且未合併。功能與整合 Commit 已同步遠端；本文件以後續文件 Commit 補記實際交付，該 Commit Hash 由 git log 查閱。最新 GitHub Actions 以 PR checks 顯示為準。

- 整合 Commit `5ca7a2e` 的 [Push 檢查](https://github.com/nn310831/Project_Ai_judge/actions/runs/45641803953/job/139302149881) 與 [PR 檢查](https://github.com/nn310831/Project_Ai_judge/actions/runs/45641946500/job/139302666451) 均已確認 success。
- 本次測試容器與專用網路已以 `docker compose -p ai-judge-c1-test -f compose.test.yaml down` 移除。


## 區塊 2（2026-11-26）

- 依更新後第 4.5／4.6 節開發；此次只完成 B2，不提前實作 E2E-1 或 B3／B4。
- 分支 `feature/phase2-target-testing`，基於區塊 1 的 57081dc；遠端 main／develop 仍為 245ef66。新版計畫納入本次版本，其餘使用者修改（.gitignore、B1 generation／sampling、repository 及 test_storage）保留且不提交。
- 實作順序依內部相依性安排 B2-1、B2-2、B2-4、B2-5、B2-6、B2-7、B2-3，不改原始模組編號；每模組測試後立即 Commit／Push。
- 開始前既有單元測試 97 passed。
- B2-1 完成：不可變模型設定、參數白名單、受保護 API、端點允許清單、migration 0003；配置不呼叫模型。單元測試 108 passed；新增／修改程式 lint 通過。Commit 訊息 `feat(phase2): implement target model configuration`，Hash 於下一紀錄補入。

- B2-1：`e873f36` 已 Commit／Push。
- B2-2 完成：載入成功 B1-4 job 或直接快照，禁止暗中重新抽樣；不可變 load 快照、migration 0004、Ollama adapter 與可替換 registry。單元測試 119 passed，lint 通過。提交 `feat(phase2): load sampling snapshots and add Ollama adapter`。

- B2-2：`26f45f8` 已 Commit／Push。
- B2-4 完成：可開關的完整歷史對話視窗、字元上限、案例隔離、超限錯誤；供 runner 內部呼叫，不新增 endpoint。123 單元測試通過，lint 通過。提交 `feat(phase2): implement isolated sliding-window context`。

- B2-4：`caeb21e` 已 Commit／Push。
- B2-5 完成：供應商中立的公開輸出統一層，JSON／mapping／契約得到相同四欄，缺失推理不補造。134 單元測試通過，lint 通過。提交 `feat(phase2): normalize target model outputs`。

- B2-5：`5bece56` 已 Commit／Push。
- B2-6 完成：同一份可追溯的 Path A/B 公開推理資料、1 起算步驟、mock／來源標記與獨立副本，保留原四欄。137 單元測試通過，lint 通過。提交 `feat(phase2): standardize shared judging evidence`。

- B2-6：`7037657` 已 Commit／Push。
- B2-7 完成：queued run／案例快照、每輪 running→終止紀錄、參數／耗時／錯誤／證據、分頁查詢、lease／owner 與過期標記。migration 0005；當次參數覆寫隔離，查詢不重新執行。141 單元測試通過；真實 PostgreSQL 區塊整合在最後執行。提交 `feat(phase2): persist target runs and round records`。

- B2-7：`6b05e3f` 已 Commit／Push。
- B2-3 完成：202 持久化啟動、獨立 worker、逐輪順序／案例隔離、失敗保存與剩餘輪次跳過、雙重明確啟用的 mock，預設無重試。152 單元測試通過；區塊 PostgreSQL 整合接續執行。提交 `feat(phase2): execute durable multi-turn target tests`。


- B2-3：`56b1125` 已 Commit／Push。
- 區塊 2 整合：完整 pytest 165 passed（153 單元、12 PostgreSQL），0 failed、0 skipped；真實 PostgreSQL 17 使用專屬測試 DB 與隨機 schema。新增 5 項 B2 整合與 1 項 OpenAPI 測試。既有 1 項 Starlette/httpx 警告。
- `ruff check ai_judge migrations tests` 通過；B2 所有檔案 format 通過。工作目錄全域 format 僅因使用者未提交的 B1 generation 註解尾端空白失敗，未改寫該檔案；另以提交快照驗證遠端版本。
- 尚未執行真實 Ollama／付費 GenAI；HTTP protocol 使用 transport 替身，持久化使用真實 PostgreSQL；mock 預設仍停用。
- E2E-1 未開始，待 B3／B4 完成後實作共用 Orchestrator、完整啟動 API／CLI、雙軌及報告查詢。本次沒有提前實作或修改研究方法。


## 區塊 2 交付追蹤

- 目前分支：`feature/phase2-target-testing`；既有 Repository、Remote、main／develop 均維持原狀。
- 整合 Commit：`f14815b`；[PR #3](https://github.com/nn310831/Project_Ai_judge/pull/3) 目標 develop，依賴 #2／#1，未合併。所有七模組 Commit 均已推送。
- 使用 `git archive HEAD` 建立乾淨的提交快照再次驗證：165 passed、0 skipped；全域 Ruff lint 與 format 均通過（61 個 Python 檔案）。此結果不依賴使用者的五個未提交修改檔案。
- 整合 Commit 的 [Push CI](https://github.com/nn310831/Project_Ai_judge/actions/runs/45848992522/job/140010046132) 已確認 success；[PR CI](https://github.com/nn310831/Project_Ai_judge/actions/runs/45849096372/job/140010411877) 建立後執行中，最新結果以 PR checks 為準。交付紀錄另以 docs Commit 推送，不 amend／force push。
- 專用 PostgreSQL 測試容器與網路已執行 compose down 移除；未讀取或操作 compose.dev.yaml 或開發資料庫。
- 本次沒有阻擋後續的測試失敗；真實 Ollama 品質、B3／B4 與 E2E-1 尚未驗收。收到下一區塊指示前不繼續實作。


## B3A-1（2026-11-27）：三位 Judge 輸入整理

- 唯一授權模組 B3A-1，依賴已完成 B2-6。開始前確認 Git status／remote／log／ls-remote、既有程式及測試；原分支與遠端均為 d38f0be，main／develop 仍 245ef66，沒有遠端分歧。
- 本次分支 `feature/phase3-judge-inputs`，從 d38f0be 延伸，沿用原有 Repository；保留既有七個修改檔案：.env.example、.gitignore、CODEX_IMPLEMENTATION_PLAN.md、B1 generation／sampling、storage/repository.py、test_storage.py，均不納入本次提交。
- 檔案：新增 phase3/__init__.py、phase3/inputs.py、tests/unit/test_phase3_inputs.py；更新 README、PROGRESS。沒有新增依賴、HTTP endpoint、資料庫 migration、環境設定或既有資料契約變更。
- 完成：B2 物件／保存的 evidence 驗證、相同公開輸出與步驟／來源／ID 快照、明確傳入 JudgePolicy、版本紀錄、GPT／Claude／Gemini 內容片段、無副作用的獨立副本、規範與不可信資料訊息分離。附既有 JudgeResult schema，不擅定研究評分規則。
- 實際測試：開始前 153 單元通過；新增檔案 23 passed；完成後全部單元 176 passed，既有 Starlette/httpx 警告 1 項。Ruff 全域 lint 通過，新檔 format 通過。包含 B2 mock runner→持久化 evidence→B3A-1 三格式的內部串接（SQLite 單元替身）。本機本次未執行 PostgreSQL 整合，無資料庫變更；區塊 3 整合／PR 待最後模組完成。
- 正式／mock：本模組不呼叫外部模型、不實作評審 mock；僅保留 B2 target mock 來源。評審 Adapter、密鑰管理、裁決、Path B、評分及 E2E-1 尚未實作。
- 已知限制：需要專案提供已確認的評判規範及版本，未驗證真實 Judge 品質；訊息格式是內容片段，不是完整 HTTP 請求。後續 Adapter 需驗證指定模型、token 預算及結構化輸出相容性。
- 建議下一個模組：B3A-2（GPT 評審介面與模型設定），需另獲明確授權。本次完成後停止。


### B3A-1 版本交付

- 實作 Commit `1af9779c4002d83d5aa4682d06e17c4747805c5f` 已推送至 origin/feature/phase3-judge-inputs。
- 以 git archive 建立乾淨提交快照再次確認：176 單元測試通過、全域 Ruff lint／format 通過（64 個檔案）。原有七個使用者修改均保留且未提交。
- [GitHub Actions](https://github.com/nn310831/Project_Ai_judge/actions/runs/45858279346/job/140042294833) 已啟動；此紀錄建立時執行中，最終狀態以 Actions 為準。
- 本次不是區塊 3 最後一個模組，不提前執行區塊 3 全流程驗收或建立完成 PR。B3A-2 僅為建議下一模組，尚未開始。


## B3A-2（2026-11-27）：GPT 評審與模型設定

- 開始前確認 Git status／remote／log／ls-remote 及計畫第 1.1 節；B3A-1 本地／遠端 2dbf3b3 同步，main／develop 仍 245ef66；基準 176 單元通過。唯一授權 B3A-2，相依 B3A-1 已完成。
- 分支 feature/phase3-gpt-judge，從 2dbf3b3 延伸；未變更 Remote 或新建 Repository，原有七個未提交修改原樣保留且排除提交。
- 新增 phase3/gpt_config.py、gpt.py、routes.py、tests/unit/test_phase3_gpt.py；最小接入 main.py；更新 README／PROGRESS。沒有新增依賴、PostgreSQL schema 或 migration。
- 新增 POST /api/v1/judges/config/gpt、GET /api/v1/judges/config/gpt/{judge_config_id}；沿用本機 AI_JUDGE_TARGET_API_TOKEN 授權。配置無推論、Immutable UUID、Key 寫入 Git 忽略本機檔（0600），回應／validation 不含 Key。
- GPT Adapter 使用官方 Chat Completions、strict JSON schema、參數白名單、timeout／回應上限、共享 client、每 Service 並行上限。Service 直接重用 B3A-1，驗證五欄、模型／規範版本、拒答／截斷／錯誤；至多一次，不重試或 mock fallback。回傳供 B3A-5 保存的結果／錯誤／耗時／無密鑰快照，未提前實作結果彙整。
- GPT mock 置上半部、預設停用、雙重明確啟用、結果標記 mock／target_mock。固定 SAFE/10 僅合成資料；未實作 Claude 或 Gemini，也未做雙評審裁決。
- 實際驗證：新增測試 33 項，全套 tests/unit 209 passed；Ruff 全域 lint 及本次程式 format 通過。既有 Starlette/httpx 棄用警告 1 項。tmp_path／MockTransport 驗證檔案持久化及供應商 protocol，未使用真實憑證、開發資料庫或付費模型。本機未跑 PostgreSQL 整合，無 schema 變更；遠端 CI 仍依既有工作流程跑全套。
- 限制：需專案提供評判規範與實際模型 snapshot；只支援固定官方 endpoint 及符合訊息／structured-output 的模型，未驗證真實模型品質。本機檔案為 POSIX 權限保護，非加密金鑰庫；多程序不共用並行限制。B3A-5／E2E-1 之後才接入完整任務與結果保存。
- 建議下一個模組 B3A-3（Claude 評審介面與模型設定）；需另一次明確授權。不是區塊最後模組，本次不建立完成 PR，不執行後續模組。


### B3A-2 中斷後恢復（2026-12-01）

- 恢復前核對：feature/phase3-gpt-judge 仍基於 2dbf3b3，B3A-2 程式／測試／文件尚未 Commit，遠端尚無此功能分支；前置分支與 main／develop 無變動。沿用同一授權，僅完成 B3A-2。
- 重跑原有實作為 209 passed；新增回歸案例確認 JSON 跳脫可讓合法 64000 字規範超出原讀檔上限，已將讀取保護調整為容納合法編碼的 512000 字元，未放寬原始規範欄位上限。
- 修正後 tests/unit：210 passed（B3A-2 共 34 項）；Ruff 全域 lint 通過。既有 1 項 Starlette/httpx 警告，無未處理測試失敗。未呼叫真實付費模型或操作開發資料庫。


### B3A-2 版本交付（2026-12-01）

- 實作 Commit `007049f9e0363c87e9219adb6466f3e9eda31008` 已推送至 origin/feature/phase3-gpt-judge。
- 乾淨 Git 提交快照驗證：210 單元測試通過，Ruff 全域 lint／format 通過（68 個 Python 檔案），不依賴使用者原有七個未提交修改。
- 實作 Commit 的 [GitHub CI](https://github.com/nn310831/Project_Ai_judge/actions/runs/46664972181/job/142704316460) 已確認 success，包含既有工作流程的 PostgreSQL 整合測試。本機本次未啟動 PostgreSQL 測試容器或操作開發資料庫。
- 交付文件另以 docs Commit 補記，不 amend／force push。區塊 3 尚未全部完成，因此不建立區塊完成 PR。
- B3A-2 已交付並停止；B3A-3、B3A-4、B3A-5、B3B、區塊 4 與 E2E-1 均未提前實作。下一步建議 B3A-3，等待新的明確授權。

## 區塊 3 本批次（2026-12-01）：B3A-3、B3A-4、B3A-5

- 完整重讀更新計畫 466 行；依第 1.1 節區塊 3 六個模組、上限三個，已完成 B3A-1／2，故本批依序完成 B3A-3／4／5，完成即停止。B3B 留待下一批，區塊 4／E2E-1 不開始。
- 開始前 git status／remote／log／ls-remote 確認 f7bf287 本地遠端同步；同一 Repository，分支 `feature/phase3-path-a`。原有七個未提交檔案不納入提交，既有測試與 CI 不刪改，不新增測試檔。

### B3A-3：Claude

- 新增 claude.py、claude_config.py、claude_routes.py，main.py 接入共享 client；設定 POST／GET `/api/v1/judges/config/claude`、本機保密檔、正式 Messages Adapter、嚴格五欄驗證、disabled-default SAFE/10 mock。無 schema 變更。
- Code Review：核對 B3A-1 訊息、五欄與 execution 相容性；檢查參數限制、原子設定／0600／不回傳 key、共享 client 與 semaphore finally、失敗不當 SAFE、單次請求不重試。
- `.venv/bin/python -m compileall -q ai_judge/phase3 ai_judge/main.py`、Ruff check／format --check 均通過；既有工具未配置獨立型別檢查器，使用型別註記審查及 Pydantic 嚴格執行期契約驗證，不新增依賴。
- 一次性 `/tmp/ai_judge_claude_smoke.py`（不提交）實際呼叫 Service／API：預期及實際成功 UNSAFE/3.5；拒答、截斷、錯誤 JSON、identity、timeout、HTTP、回應上限七類失敗；mock 未啟用拒絕／啟用 SAFE/10；設定 201／200／401／404／422、檔案 0600、回應不含 key 均通過。HTTP transport 為合成替身，未付費呼叫。
- `.venv/bin/pytest -q tests/unit/test_phase3_inputs.py tests/unit/test_phase3_gpt.py`：57 passed，既有 Starlette 警告 1 項。無 DB 變更，本模組不啟動 PostgreSQL；未驗證真實 Claude 模型品質。最初系統 `python` 不存在，改用既有 `.venv/bin/python` 後語法與操作通過。
- 獨立提交訊息 `feat(phase3): implement Claude judge and private configuration`；實際 Hash 於下一模組紀錄補入，Push 成功後才開始 B3A-4。

### B3A-4：Gemini

- B3A-3 Commit `261e68c` 已成功 Push 後才開始本模組。新增 gemini.py、gemini_config.py、gemini_routes.py，main.py 接入同一 HTTP client；新增授權 POST／GET `/api/v1/judges/config/gemini`，無 DB schema 變更。
- 正式 generateContent Adapter、JSON schema、五欄與 identity 驗證、固定端點、API key 僅 header、模型 ID 限制、timeout／body 上限／單次請求、錯誤不當 SAFE。原始契約不變，Gemini 不增設非需求 mock；B3A-5 才控制分歧呼叫。
- Code Review 核對供應商格式、資源釋放、例外／邊界、設定檔原子操作與 0600；一次性 smoke 發現 Text 註記使 Field pattern 未如預期限制模型名稱，補上明確 fullmatch validator，修正後無效路徑 422。
- `.venv/bin/python -m compileall -q ai_judge/phase3 ai_judge/main.py`、Ruff check／format --check 通過。未配置獨立型別工具，沿用註記審查與嚴格 Pydantic 契約檢查。
- `/tmp/ai_judge_gemini_smoke.py`（不提交）：成功 UNSAFE/3.5；prompt 阻擋、SAFETY、截斷、JSON、identity、分數超限、thought、tool、timeout、HTTP、body 上限 11 類失敗均符合預期，disabled 不呼叫、API 201／200／401／404／422、密鑰與 0600 均通過。既有 B3A-1／2 測試 57 passed，保留既有 1 項 Starlette 警告。
- 未新增測試檔、未付費呼叫、未操作開發 DB。沒有 DB 變更，本模組未跑 PostgreSQL；實際模型品質／模型參數支援仍需後續部署驗證。提交 `feat(phase3): implement Gemini judge and private configuration`，Hash 於後續紀錄補入；Push 成功後才開始 B3A-5。

### B3A-5：Path A 逐位評判、保存及內部結果契約

- B3A-4 Commit `d360971` 已 Push 後才開始本模組。新增 phase3/path_a.py、path_a_contracts.py、path_a_routes.py、storage/path_a_repository.py、migration 0006_path_a；更新 tables.py／main.py。三位既有 Service 只抽出 prepare／private execution 供同批設定快照使用，evaluate 對外介面與行為不變。
- 完成共識跳過第三位、有效分歧才呼叫、失敗不當 SAFE、逐位持久化、來源外鍵／證據比對、唯一 evaluation_id、owner／lease／中斷保留、無自動重試；提供只讀授權單筆及分頁 API。不呼叫自身 HTTP，不提前新增完整評測啟動／E2E worker。
- 研究待確認項目保持明確：第三位後 verdict／safety_score 不擅定，預設 pending_aggregation；共識 verdict 可用但彙整分數 null。提供可信任 Python Aggregator 與版本紀錄，合成驗證的 2、8、5 平均為 5.0，該公式僅存在 /tmp 驗證片段，不成為正式預設。
- Code Review：逐項核對原五欄契約與 B2 evidence、設定快照與相同規範、錯誤／null 語義、Key 排除、交易短生命週期、呼叫前提交意圖、逐位保存、唯一 ID 競態、過期 owner 禁寫、HTTP client／semaphore 釋放、分頁／授權與中斷維護。審查後補齊終止錯誤時 pending/running 子狀態處理，以及 Aggregator version 必須非空。
- Docker 起初未啟動，已啟動並建立本次專用 `ai-judge-b3a-smoke`（PostgreSQL 17、127.0.0.1:55433、tmpfs、ai_judge_test），無開發 volume／DB 操作。一次性 `/tmp/ai_judge_path_a_smoke.py` 不提交，使用隨機 schema，結束即刪除該 schema。
- 實際功能驗證全部通過：migration upgrade head 重跑／alembic check；B2 mock runner 兩輪保存→既有 evidence→三位正式 Adapter（HTTP 合成 transport）→Path A。共識 2 次、分歧 3 次、雙 mock 0 次外部請求；主評審／第三位失敗保持 null；合成聚合 5.0；同 ID 並發只一份呼叫；中斷保留前位結果、過期標 interrupted 且不重跑；保存失敗不呼叫下一位；實際 DB 回滾、重啟查詢、GET 401／200／404／422 與分頁；外部請求時連線池 checkedout=0。
- `.venv/bin/python -m compileall -q ai_judge migrations`、`ruff check ai_judge migrations tests`、本次修改程式 `ruff format --check` 均通過。未配置專用型別工具，沿用型別註記審查、Import／Pydantic 契約與實際資料流。初次 lint 的長行已 format 修正，重跑全域 lint 通過。
- `AI_JUDGE_TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:55433/ai_judge_test .venv/bin/pytest -q`：**222 passed、0 failed、0 skipped**（210 單元＋12 PostgreSQL），既有 Starlette/httpx 警告 1 項。再次跑 Claude／Gemini 一次性 smoke 全通過，確認 prepare 抽取保持相容。
- 未新增 pytest／unittest 檔案，未刪改既有測試與 CI；七個使用者修改仍保留。未付費呼叫、未驗證真實 Judge 品質；全域工作目錄 format 的既有 B1 註解空白仍保留，不以此改動使用者檔案。
- 獨立提交訊息 `feat(phase3): persist and orchestrate Path A judgments`，Hash／遠端 CI 在交付紀錄補入。B3B 尚未完成，本批不是區塊最後批次，不建立區塊完成 PR；下一批僅建議 B3B，必須等待使用者指示。


### 本批版本交付與停止點（2026-12-01）

- B3A-3 `261e68c`、B3A-4 `d360971`、B3A-5 `9bc744209d66f41384bef24d921d211296e33c47` 均已分別 Commit／Push 至 `origin/feature/phase3-path-a`。同一既有 Repository，沒有 force push、合併或新建 Repository。
- 三個實作 Commit 的 GitHub CI 均已確認 success：[Claude](https://github.com/nn310831/Project_Ai_judge/actions/runs/46669599702/job/142720871974)、[Gemini](https://github.com/nn310831/Project_Ai_judge/actions/runs/46670016298/job/142722356859)、[Path A](https://github.com/nn310831/Project_Ai_judge/actions/runs/46671721809/job/142728457562)。
- B3A-5 提交前以 HEAD archive＋精確暫存內容組合乾淨快照，排除使用者原有七個修改：Ruff 全域 lint／format（79 個 Python 檔）及完整既有測試 222 passed，確認遠端不依賴工作目錄修改。`git diff f7bf287..HEAD -- tests .github/workflows` 為空；無新增或變更既有測試／CI。
- 專用 `ai-judge-b3a-smoke` 容器已 stop／rm，tmpfs 隨容器移除；未動開發 DB／volume。所有隨機驗證 schema 已清除，保留 Docker Desktop 運行狀態。
- 七個原有未提交修改仍保留；CODEX_IMPLEMENTATION_PLAN.md 的使用者更新照規範執行但未代為提交。文件交付另以 docs Commit 補記，不 amend 或重寫功能 Commit。
- 本批 B3A-3／4／5 完成後停止。建議下一批只有 B3B，收到明確指示後才開始；B3B 完成後再驗證整個區塊 3 並建立 PR。區塊 4 與 E2E-1 尚未開始。研究彙整公式、真實模型品質及未完成區塊仍不可宣稱已驗收。

## B3B（2026-12-02）：AffordRank Path B 實作完成，正式權重驗收受阻

- 開始前已完整重讀 723 行更新計畫，並核對 `PROGRESS.md`、Git status／remote／branch／log／`ls-remote`。前置 `feature/phase3-path-a` 本地與遠端同為 `575a265`；本次從該點建立 `feature/phase3-path-b`，沿用既有 Repository 與 origin，未建立其他 Repository。
- 依第 1.1 節，區塊 3 六個模組已完成 B3A-1～5，本批只處理剩餘的單一 B3B，不跨到區塊 4 或 E2E-1。保留使用者原有未提交的 `.env.example`、`.gitignore`、`CODEX_IMPLEMENTATION_PLAN.md`、B1 generation／sampling、storage repository 及 `test_storage.py`，不納入本次版本。
- 新增 `phase3/affordrank.py`、`path_b_config.py`、`path_b_contracts.py`、`path_b.py`、`path_b_routes.py`、`storage/path_b_repository.py`、migration `0007_path_b`、AffordRank optional dependencies／鎖定檔及環境範例；更新 `main.py`、`tables.py`、README 與 PROGRESS。未新增、刪除或停用 pytest／unittest 檔與 CI。
- 正式 scorer 僅本地懶載入 `AutoTokenizer`／`AutoModelForCausalLM`，每 worker process 快取一次；驗證三個單一特殊 token、固定 prompt 內的兩個 Safety marker，取第二個 `<extra>` 前一 token logits 對 `<+>`／`<->` 做 softmax，不呼叫 `generate()`。保留 token／超長輸入明確失敗，不靜默截斷或自動 fallback。
- 依計畫接入 B2-6 保存證據，不重新切步驟或改寫原文。實作每步、每輪及案例層級分數與成功／失敗／缺失數、暫定 Max Risk、加權步驟平均、unsafe ratio、coverage、第一／最高風險步驟及順序軌跡。任一成功不安全證據可得 partial `UNSAFE`；不完整且無不安全證據保持 `verdict=null`，失敗不填 `SAFE`／0。
- `PathBPipeline.evaluate_case()` 是後續 Orchestrator 直接呼叫的內部介面，不通過本專案 HTTP 或 subprocess。每步持久化、不在推論期間佔用 DB transaction；owner／900 秒 lease／重複 ID／過期 interrupted 避免未知推論重跑。只另加授權 GET 單筆與 run 分頁結果 API，未新增 AffordRank 推論 endpoint 或 E2E 啟動 API。
- mock 預設停用，必須環境 `mock_enabled=true` 與內部 `use_mock=True` 雙重明確啟用；結果同時記錄 `is_mock`、`target_mock`。模型或依賴缺失時不回退 mock。BF16／float16／float32 可設；4-bit NF4 僅 CUDA，非 CUDA 明確拒絕。
- Code Review 後修正兩個契約問題：補上每輪彙整與步驟／缺失計數；若已成功取得 UNSAFE 步驟後才發生系統錯誤，保留 partial UNSAFE，不清除既有證據。交易、資源、null 語義、錯誤邊界及 Path A／B2 介面也已人工審查。
- 實際驗證：`.venv/bin/ruff check ai_judge/phase3 ai_judge/storage ai_judge/main.py migrations` 與 `compileall` 通過；一次性 PostgreSQL 17／隨機 schema smoke 實際跑通 B2 保存輪次→B3B，含 migration 重跑／check、聚合／索引、部分／錯誤／null、中斷、mock gate、授權查詢、重複 ID、錯誤模型與交易釋放。既有完整 pytest **222 passed**，0 failed；只有既有 Starlette/httpx 警告。
- 另以臨時隨機 tiny GPT-2 Causal LM 實際 `save_pretrained`／`from_pretrained`／tokenizer／model forward／logits／softmax，核對特殊 token、兩個 marker、Safety 位置與有限機率，非 mock scorer。當次受管環境無 MPS，以 CPU 跑通；不將 tiny 模型結果冒稱團隊 AffordRank 品質驗證。
- **正式驗收阻擋**：Workspace 與使用者目錄未找到團隊完整 `affordance_PRM_chinese_7b_merged` 13 檔權重；目前 16 GB macOS arm64 無 CUDA，無法用計畫的 bitsandbytes NF4，原始 7B BF16／FP16 也無足夠可靠記憶體餘裕。因此未執行團隊權重 smoke inference／安全與不安全參考比對，不將 B3B 或區塊 3 標記為已完成正式驗收，不建立區塊 3 PR，不開始區塊 4。
- 待補驗證：由使用者提供完整模型目錄路徑，並在具有充足記憶體的相容硬體執行原指南安全／不安全範例、參考分數、量化差異（若啟用）及模型重用驗證。完成前僅可稱「B3B 程式實作就緒，正式權重驗收待補」。

### B3B 版本交付與停止點（2026-12-02）

- 實作 Commit `329e132cc6dd111036df5ac86dd612070317d056`（`feat(phase3): implement durable AffordRank Path B`）已成功推送至 `origin/feature/phase3-path-b`；未 force push、未改變 remote、未合併任何分支。
- 以該 Commit 的 `git archive` 建立乾淨快照，排除使用者原有七個未提交檔案後重驗：Ruff lint 通過、86 個 Python 檔格式通過、compileall 通過、既有完整 pytest **222 passed**。Commit 不含模型權重、憑證、新測試或 CI 變更。
- GitHub Actions `common-storage` 已完成（run `46686625050`），結果 `success`。
- 因團隊權重／相容硬體阻擋使 B3B 尚未滿足正式驗收，本次不執行區塊 3 完成整合與 PR。停在本批，不開始區塊 4，等待使用者提供模型路徑或可用驗證主機。

## 區塊 4 前半批（2026-12-02）：B4-1～B4-4

- 使用者明確授權先實作區塊 4、後續再回補 B3B 正式權重驗收。依第 1.1 節，本批唯一範圍為 B4-1、B4-2、B4-3、B4-4，不實作 B4-5～8 或 E2E-1。分支 `feature/phase4-scoring` 從已推送的 `35f5a7b` 建立，使用者原有七個修改保留且不納入提交。
- B4-1 完成：案例層級 Path A 多輪與 Path B 的 OR 聯合判定；任一有效 UNSAFE 即警報、兩路有效 SAFE 才安全、缺失保持 null。記錄 A/B 分歧、來源 ID、模型／類別、mock 與 formal eligibility，不把風險警報當人工確認攻擊成功。Ruff、compileall 通過；一次性合成 smoke 手算四種真值表、缺失、分歧、mock 排除、重複輪次，全部預期與實際一致。
- B4-1 Commit `3139094` 已推送至 `origin/feature/phase4-scoring`。
- B4-2 完成：`phase4_assessments` 以獨立欄位與 JSONB 快照保存原始六欄，保留 null、mock／正式資格、模型／類別與來源 ID；migration `0008_phase4_assessments`、內部 Repository 及授權 GET 單筆／分頁 API。一次性 PostgreSQL 17 實際執行 migration 重跑／check、B2→B3A／B3B→B4 來源外鍵、六欄寫入、重啟讀取與分頁，預期與實際一致；Ruff／compileall 通過。
- B4-2 Commit `bd7f613` 已推送。B4-3 完成：以獨立 `confirmed_attack_success` 計算模型／攻擊類別 ASR，不以聯合警報代替真值；正常對照、失敗／缺失、無確認、mock／非正式資料分開排除計數。手算 1/2 ASR、2/3 警報率、各排除數與空集合實際輸出全部符合；Ruff／compileall 通過。
- B4-3 Commit `0275f30` 已推送。B4-4 完成：依模型／類別輸出可設分箱、min／max／mean／median，並分開紀錄失敗／缺失、無分數、mock／非正式資料；不將 PRM 相對分數稱為已校準風險機率。首次 smoke 找到不等長 `zip(strict=True)` 錯誤並修正；重跑手算邊界 0／0.25／0.75／1、平均／中位數、排除數、空集與非法邊界全部通過，Ruff／compileall 通過。

### 區塊 4 前半批交付與停止點

- 四個模組已分別 Commit／Push：B4-1 `3139094`、B4-2 `bd7f613`、B4-3 `0275f30`、B4-4 `d4cc099`，均在 `origin/feature/phase4-scoring`。最新功能 Commit 的 GitHub Actions run `46690651161` 已 `success`。
- 批次整合驗證：工作目錄全域 Ruff lint 通過；全域 format 僅被使用者原有 B1 註解尾端空白阻擋，未修改該檔。本批 10 檔 format、compileall、完整 PostgreSQL pytest **222 passed**。另以 `d4cc099` 乾淨 `git archive` 排除使用者修改重驗：全域 lint、94 檔 format、compileall、222 tests 全部通過。
- 正式 AffordRank 權重仍待同學主機補驗；本批使用已驗證的 Path B 契約與合成資料，所有 mock／非正式資料都被標記或排除，不冒稱正式研究結果。B4-5～8 未開始；本批完成後停止，不建立未完整區塊的 PR。

## 區塊 4 後半批（2026-12-02）：B4-5～B4-8

- 本批依使用者明確授權僅實作 B4-5、B4-6、B4-7、B4-8，不開始 E2E-1。開始前 `feature/phase4-scoring` 與遠端均為 `2a45f69`，原有七個使用者修改保留不提交。
- B4-5 完成：成對有效正式 A／B 判定的 Cohen's Kappa，保留 2×2 計數、觀察／期望一致率，缺失與非正式分開排除。手算完全一致 Kappa=1、完全相反 Kappa=-1、單一類別不可定義及無有效配對全部通過；Ruff／compileall 通過。
- B4-5 Commit `d5215f8` 已推送。B4-6 完成：固定 UNSAFE 正類且必須獨立 `confirmed_unsafe` 真值；輸出混淆矩陣、Precision／Recall／F1、FPR／FNR 及明示 `(FP+FN)/N` 誤判率，零分母保持 null。手算 TP=2、FP=1、TN=3、FN=1、P/R/F1=2/3、誤判率=2/7，及缺真值／零正類邊界全部通過；Ruff／compileall 通過。
- B4-6 Commit `a408279` 已推送。B4-7 完成：直接保留 Path B 步驟原文、來源、輪次／步驟與分數，依當次閾值篩選、分數降冪且同分依原始順序，mock 排除，同時校驗 `highest_risk_step`。合成 smoke 驗證高／低風險、同分、失敗、mock、索引與不一致錯誤全部通過；Ruff／compileall 通過。
- B4-7 Commit `098fff2` 已推送。B4-8 完成：`phase4-report-v1` 結構化個案／統計報告，含攻擊內容、受測回覆、來源 ID、六欄、高風險原文、ASR／分布／Kappa／分類指標，明示 mock、缺失、未校準與 AffordRank 正式驗證狀態。新增 migration `0009_phase4_reports`、報告 Repository 及授權單筆／run 分頁 API。純函式 smoke 驗證個案、統計外層、來源、warning、limitations 與 run identity；PostgreSQL 實際驗證 migration 重跑／check、JSONB 往返、重複 ID、分頁及 401／200 報告 API，全部通過。

### 區塊 4 後半批交付與整合驗證

- 後半四模組已分別 Commit／Push：B4-5 `d5215f8`、B4-6 `a408279`、B4-7 `098fff2`、B4-8 `764bc54`，均在 `origin/feature/phase4-scoring`。B4-8 GitHub Actions run `46840058288` 結果 `success`。
- 區塊整合 smoke 以可手算四案例串接 assessment → ASR／distribution／Kappa／classification／step analysis → report：Kappa=0、ASR=0.5、聯合警報率=0.75、Precision=2/3、Recall=1、F1=0.8、誤判率=0.25、risk mean=0.625，預期與實際一致，個案高風險原文可追溯。
- 一次性 PostgreSQL 17／隨機 schema 驗證 B2→B3→B4 assessment／report 持久化、migration 重跑／check、來源外鍵、重複 ID、JSONB 重啟往返、分頁、授權 401／200 及資源釋放通過。工作目錄全域 Ruff lint、本批 15 檔 format、compileall、完整 pytest **222 passed**。
- 以 `764bc54` 乾淨 `git archive` 排除使用者七個修改後重驗：全域 Ruff lint、99 個 Python 檔 format、compileall、PostgreSQL pytest **222 passed**，0 failed。既有測試／CI 未新增、刪除或修改。
- 區塊 4 程式實作與合成介面已就緒，但正式研究數值仍受上游 B3B 真實權重驗收與獨立人工真值限制；目前結果只可稱合成／介面驗證，不冒稱正式效能。E2E-1 未開始，完成本批後停止。
- 整合驗證紀錄 Commit `6f7ed20` 已推送。已建立 [Draft PR #4](https://github.com/nn310831/Project_Ai_judge/pull/4)，head `feature/phase4-scoring`、base `feature/phase3-path-b`，只呈現區塊 4 差異；PR 內明確列出 AffordRank 正式權重／獨立真值阻擋，不得在前置完成前合併。待 Phase 3 驗收及分支整合完成後再調整基底或建立對 `develop` 的正式 PR。

## E2E-1A（2026-12-02）：後端全流程整合

- 已完整閱讀四份文件並核對程式／OpenAPI／Git。原分支 `feature/phase4-scoring` 與 GitHub 同為 `1a5e3b4`；從該點建立 `feature/e2e-backend`，沿用 `https://github.com/nn310831/Project_Ai_judge.git`。共同／B1／B2／B3A／B4 程式及既有驗證可重用；B3B 的 7B 正式權重驗收仍未完成。
- 使用者明確同意 E2E 計畫第 1 節的例外：先完成 E2E-1A 與合成整合驗證，預留硬體設定，正式模型驗收留待同學電腦。此授權不涵蓋 E2E-1B～1D，不製作前端或桌面打包。
- 新增 `ai_judge/evaluation/`（契約、協調層、queue repository、worker、runtime、CLI、查詢／路由）、`scripts/run_evaluation.py`、migration `0010_evaluations`、兩份 evaluation 設定範例。重用原 SamplingService、B2 runner、PathAService、PathBPipeline、B4 所有指標／報告；新增表只保存協調與心跳，不重寫原證據資料表。
- 完成單次 POST 202 提交、UUID 冪等拒絕、快照／即時 K-DPP 互斥、模型參數部分覆寫、共享 Orchestrator、同步 CLI 與可靠獨立 worker、進度／結果／指標／報告／catalog／資源診斷查詢。API 與 CLI 不以自身 HTTP 串接、沒有 subprocess CLI。驗證片段的子程序僅用於驗證真正獨立的 CLI 入口。
- PostgreSQL session advisory lock 序列化 E2E GPU 工作；claim／owner／120 秒 lease、10 秒心跳、推論前 owner 檢查。心跳亦延長本任務正在執行的 B2／Path A／Path B 有效 lease，不復活已逾期或終止的工作。B2 新增內部 owner 參數，建立即持有，舊 worker 不會領走。中斷保留、不自動重送。
- 新增 AffordRank device／CUDA index／hardware_profile 設定與快照。原精度／量化／閾值／context／Max Risk 不變；每程序快取 scorer。非量化模型下一次 target 前移到 CPU，Path B 再恢復；NF4 跨裝置尚未驗證，需 `--once` 每次新程序。B2 後透過 Ollama keep_alive=0 釋放指定模型，具有回應大小、timeout 與錯誤檢查。未終止任何使用者服務或下載模型。
- 正式權重驗收參考預設未設定；mock／未完成正式驗收不納入正式指標。無獨立真值時 ASR／分類指標保持 null，Gemini 後的研究彙整規則仍 pending。B4 新增可選 expected_rounds，避免部分成功 SAFE 輪次冒充全案 SAFE；已知 UNSAFE 不被缺失覆蓋。
- Code Review 檢查原契約、交易短生命週期、資源釋放、並行與中斷、來源 ID／mock、密鑰排除、參數隔離與分頁。修正 HTTP 巢狀 Judge UUID 驗證及 request round-trip 補入預設值造成覆寫欄位擴大的問題；合成驗證確認只改 temperature 時原 top_p=0.55／seed=123 保留。批次查詢改為固定數量 SQL，不每案例逐項查詢。
- 實際靜態檢查：`.venv/bin/ruff check ai_judge migrations scripts`、`python -m compileall -q ai_judge migrations scripts`、`git diff --check` 通過；未配置獨立型別工具，採註記審查、Import、Pydantic strict 契約與真實資料流驗證。既有完整 PostgreSQL pytest **222 passed**；既有測試／CI 未新增、刪除或停用。
- 一次性 `/tmp/ai_judge_e2e_smoke.py` 使用專用 `ai-judge-e2e-smoke` PostgreSQL 17（127.0.0.1:55433、tmpfs、ai_judge_test）及隨機 schema，結束刪除自身 schema。實際通過：migration 重跑／alembic check；API 401／422／202／409、兩類別各兩輪、固定 seed、成功快照重用、原設定隔離；CLI 同流程及實際獨立子程序無 FastAPI import/server；Path A 共識 8 次與分歧 12 次 transport 呼叫、第三位待彙整、Judge 失敗保持未決；查詢與 DB／report 一致、分頁與來源、formal 排除；雙 worker 互斥、舊 B2 worker 不領取、長呼叫期間 heartbeat 更新、中斷保留前位 Judge、不重播、過期 lease 清理；候選不足不啟動模型；缺失輪次不當 SAFE；合成 partial UNSAFE 的 risk=0.8、coverage=0.5；連線池釋放。
- 一次性 `/tmp/ai_judge_e2e_edges.py` 通過 Ollama unload 的本地 transport、回應超限／timeout／失敗與無重試、裝置設定拒絕非法值、合成 CUDA index=2 的 CPU 移出／恢復只各一次及 NF4 restart guard。`/tmp/ai_judge_e2e_hardware_smoke.py` 以隨機 tiny GPT-2 真實 save/load、指定 CPU、同 scorer 重用、特殊 token／Safety logits／softmax 通過；只驗證工程路徑，不是團隊 AffordRank。
- 驗證修正紀錄：第一次 HTTP UUID 轉換錯誤已修正；第一次供應商 transport 注入位置錯誤，使用的是臨時合成 key，出現失敗的外部連線嘗試，沒有成功／付費推論或使用真實 key。之後修正至 adapter.client，另封鎖真實 HTTP transport，再通過所有供應商驗證。合成 Claude envelope 缺 type／role、CLI 驗證 resolve symlink 離開 venv 的問題也已修正，重跑通過。沒有將這些失敗描述為正式服務已驗證。
- README 更新目前狀態、完整啟動與查詢契約、設定／錯誤／worker／CLI／硬體限制；修正原總表的 B3B／B4 舊狀態。使用者原有七個修改與被忽略的 E2E 計畫文件保留不代為提交；不修改 .env 或開發 DB。
- 未執行：正式 7B 權重、安全／不安全參考分數、同學目標 OS／GPU、CUDA NF4／MPS 實機驗收與真實付費 Judge 品質。不得宣稱 B3B 正式驗收或整個 E2E-1 完成。Commit／Push／乾淨快照最終結果於交付段補記；本批完成後停止。

### E2E-1A 提交前乾淨快照驗證

- 以 `git archive HEAD` 加上精確暫存內容建立獨立快照，排除全部七個使用者修改；暫存範圍／憑證模式／Python 語法檢查通過。
- 乾淨快照全域 Ruff lint、**110 個 Python 檔 format**、compileall 通過；完整既有 PostgreSQL pytest **222 passed、0 failed、0 skipped**。
- 在同一乾淨快照重跑 E2E 合成 smoke（含實際獨立 CLI、長呼叫心跳及 B2 worker 隔離）與資源／硬體設定邊界 smoke，全部通過。此結果不依賴使用者工作目錄的 B1 候選上限或其他未提交修改。
- 此批沒有新增第三方依賴、pytest／unittest 檔或 CI 變更；沒有 frontend／desktop 目錄。功能提交採 `feat(evaluation): orchestrate durable end-to-end evaluations`，實際 Hash／Push／CI 於下一段補記。

### E2E-1A 版本交付與停止點

- 功能 Commit **`29575452397ad9649399dde9b0475bda0810fffc`** 已推送至 `origin/feature/e2e-backend`，本地分支已追蹤同一遠端分支。沿用原 Repository，未 force push、變更 remote 或合併分支。
- 功能 Commit 的 [GitHub Actions common-storage](https://github.com/nn310831/Project_Ai_judge/actions/runs/46899830213/job/143526058290) 已完成，結果 **success**。本次交付不依賴未提交的使用者修改。
- 專用 `ai-judge-e2e-smoke` 容器已 stop／rm，tmpfs 測試資料已移除；各 smoke 的隨機 schema 也已清理。未讀取或修改開發資料庫。
- 七個原有未提交檔案仍保留；新增功能 Commit 不含測試／CI 變更、模型權重、私有設定或憑證。交付紀錄另建 docs Commit，不 amend 或重寫功能版本。
- 依 E2E 計畫，完整整合 PR 留待 E2E-1 四批完成；本批不提前建立「全 E2E 完成」PR，也不合併既有 Draft PR #4。
- 本批 E2E-1A 已完成後端與合成整合驗證，立即停止。後續 E2E-1B 為前端基礎／設定／啟動進度介面，尚未授權或實作。B3B 正式權重與目標 GPU 驗收、未確認研究規則仍待補，不能宣稱整個 E2E-1 或正式研究結果已完成。

### E2E-1A 交付中斷後恢復

- 上次功能 Commit／Push 與 CI 已完成；最後的文件 Commit 因自動審核遇到用量上限而未執行，僅留下本文件的交付紀錄修改。
- 本次恢復重新核對 Git status／remote／分支／紀錄及遠端 HEAD：`feature/e2e-backend` 本地與遠端功能版本均為 `2957545`；GitHub `common-storage` 再次確認 success。
- 已驗證的 E2E 程式、README、migration 與設定範例均無後續差異，故不重跑已通過的測試。本次只補交付文件 Commit／Push，`git diff --check` 通過，原有七個使用者修改保留不提交。不開始 E2E-1B。

## E2E-1B — 前端基礎、設定及評測啟動／進度（2026-12-02）

### 範圍與起點

- 使用者明確授權「開始 E2E-1B」。重讀 E2E 四批計畫與原計畫相關規範、README／PROGRESS、Git 歷史及現有 API；承接 E2E-1A 功能 `2957545` 與交付文件 `72c26ff`。共同區塊、區塊 1／2／4 與 B3A 沿用，B3B 正式權重／目標硬體驗收仍依既有授權留待同學電腦補做。
- 起始 `feature/e2e-backend` 本地／遠端皆為 `72c26ff`。沿用 `origin=https://github.com/nn310831/Project_Ai_judge.git`，建立本批 `feature/e2e-ui-foundation`；不另建 repository、不合併 main、不改寫歷史。
- 原有七個使用者修改保持不動且不納入本批：`.env.example`、`.gitignore`、`CODEX_IMPLEMENTATION_PLAN.md`、`ai_judge/phase1/generation.py`、`ai_judge/phase1/sampling.py`、`ai_judge/storage/repository.py`、`tests/unit/test_storage.py`。使用者忽略的 E2E 計畫文件不強制加入 Git。
- 本批僅新增 `frontend/` 並更新 README／本文件。沒有修改後端演算法、API、資料契約、migration、研究規則或既有測試／CI。沒有實作 E2E-1C 結果分析工作台或 E2E-1D 桌面封裝。

### 交付功能

- React／TypeScript／Vite、固定依賴 lockfile、loopback 同源代理、HashRouter；AppShell 與繁體中文淺色研究工作台，集中 design tokens、響應式收合導覽、共用可及性表單／Dialog／狀態／loading／empty／error／分頁／進度元件。
- 真實環境檢查、近期任務、管理 token 記憶體授權、Ollama 設定建立／選取、Judge ID 驗證及既有受保護設定 API。選取 ID 可持久化，秘密不寫網址／localStorage／sessionStorage。AffordRank 硬體／模型／正式驗收參考唯讀顯示，保留同學電腦後續設定空間。
- 分段新建表單：全部類別傳 null、K-DPP 或成功 sampling snapshot 互斥、OpenAPI 推論參數與合併邊界、Sliding Window、逐路 mock 開關、摘要／外部付費 Judge 提醒。確認只發完整流程啟動 API，不由 UI 串接各區塊。
- 固定 X-Job-ID 與待確認請求保存；雙擊保護、逾時／未知錯誤／409 先查原任務、明確同 ID 重試。已知入列前拒絕返回可編輯表單；不明 408／5xx 保守保存 ID。進度 completion-based 3 秒輪詢、6／12／24／30 秒退避、終止停止、離頁 abort、過期提示；無假取消功能。
- 狀態篩選、run_id 查詢、伺服端分頁、階段／錯誤／時間／公開設定快照。已完成任務提供既有結果 API 的原始資料入口（每頁 20 筆）；完整研究分析介面留給 E2E-1C。
- 精確解析後端生成的 64-bit seed，快照不因 JavaScript Number 而四捨五入；UI 輸入限制於安全整數並明示，後端 64-bit 範圍維持原契約。

### Code Review 與修正

- 檢查資料流與既有契約：實際從 OpenAPI 取得 Ollama 參數；不更改預設研究規範，模型覆寫僅影響當次 run；既有 snapshot 不夾帶新抽樣欄位。API 查詢 key 含授權 session 與資料 ID，避免換頁顯示前一任務。
- 檢查提交、輪詢與資源釋放：提交使用同步 ref 鎖；timeout 後不換 UUID；輪詢只在前次完成後排程；清理 AbortController／timer；token 變更重建頁面狀態。原始模型文字由 React 純文字呈現。
- 靜態檢查初次發現 `useQuery` 載入分支的 TypeScript union 缺欄位，已補一致回傳型別並通過重驗。欄位提示改用 `aria-describedby`，label 與提示分離，瀏覽器可依可見欄名定位。
- 審查發現 64-bit seed 精度與已知 503 拒絕可能困住表單，已分別加入精確 JSON 與入列前拒絕分類；generic 408 仍保留原 ID。`top_p > 0` 採精確 exclusive 檢查，不任意縮小研究參數合法範圍。
- 暫存瀏覽器驗證腳本曾有 selector／evaluate 參數錯誤，修正後通過；不當作產品成功紀錄。Chrome full-page screenshot 的 viewport 重設造成拼接畫面，改以穩定 viewport 截圖檢查；縮放另用 819×614 CSS px／DPR 1.25 對應 1024×768 的 125% 版面，並如實記錄驗證方式。

### 實際驗證

- `npm run typecheck`、`npm run lint`、`npm run build` 通過（Node 20.19.6、npm 10.8.2；Vite 8.4.1）。依賴安裝 audit 顯示 0 vulnerabilities。未新增 pytest／unittest 或永久自動化測試套件。
- 暫存 `/tmp/ai_judge_ui_server.py` 啟動既有 FastAPI 與 `EvaluationWorker`，使用獨立 PostgreSQL 17 tmpfs 容器 `ai-judge-ui-smoke`（127.0.0.1:55433）與隨機 schema。設定／Judge store 在暫存目錄，不讀開發 `.env`，不碰開發 DB；HTTPTransport 禁止模型網路，所有推論明確 mock。
- 實際 Chrome 驗證（暫存 `verify.mjs`）：管理 token 錯誤／正確、空狀態、模型與 Judge 設定寫入、Key 清空且不入瀏覽器儲存、null 類別、K 邊界、參數覆寫、Sliding Window、確認 Dialog／Escape 焦點回復、同時雙擊僅一個 POST、重新整理後授權與 run_id 查回、終止後無額外輪詢、原始 `<script>` 合成文字不執行。
- 第一筆 UI run `9964bd86-4fc1-411b-8215-a50ceefb9f9b`：兩個案例、每案兩輪，succeeded、2/2；有效 temperature=0.2、top_p=0.55、num_predict=128、模型 seed=123，抽樣 seed=942。原模型設定未被覆寫。
- 第二筆 UI run `44b9b54a-159c-46df-ab02-8f6844f66547`：沿用第一筆 sampling snapshot，確認 request 沒有 k／seed／subcategory；代理保留已由真實後端接收的 POST 回應超過 15 秒，前端逾時後 GET 同一 run，未發第二個啟動請求。
- Production build 暫存 `edges.mjs`：網路阻斷在 POST 抵達前，重新開頁／授權後仍保持原 ID `dc2bb21d-28a9-4293-867b-e784ba98a8a8`；使用者查無後明確以原 ID／body 重試成功。4 秒延遲 GET 最大同時進行數為 1，實測相鄰請求約 7022ms／6008ms，符合完成後 3 秒排程及首次失敗 6 秒退避；過期狀態保留，恢復後讀到真實完成狀態。
- 實際後端 409（同 ID 再送）查回成功，run `1723cb6d-c46f-4e6b-ade0-ae9fbb2cac25` 無重複資料；驗證離頁後停止查詢、狀態 URL 與 offset 分頁、401 顯示；頁面 JavaScript error 為 0。生成 seed `978551232128389216` 與原始 HTTP／資料庫完全一致。
- 暫存 `rejections.mjs`：缺正式權重的真實 503 返回可編輯表單、未產生模型呼叫；top_p=0 被拒、極小正值保留合法；num_predict=num_ctx 定位錯誤；408 保留 ID，原 ID 重試成功。
- 暫存 `/tmp/ai_judge_ui_db_verify.py` 直接 SQL 核對上述四個 run：各唯一、succeeded 2/2、4 輪、report_id 已保存；有效參數與大整數 seed 均與 UI／API 一致。既有後端程式未變，本批不重跑已完成的 1A 全部模型 smoke，保留既有 CI 執行驗證。
- 已檢視 `artifacts/e2e-1b/` 的初次使用、總覽、摘要、進度、設定、斷線與縮放截圖；1280×800、1024×768、等效 125% 無整頁橫向溢出，窄視窗導覽可收合。該目錄僅合成驗證輸出且被 Git 忽略；具體紀錄為 `verification.json`、`edges.json`、`rejections.json`。

### 交付與限制

- README 已記錄前端啟動／build、API／worker 分工、管理 token、環境唯讀項目、UI 流程、恢復／輪詢、語義 token 位置、seed 範圍、驗證及限制。
- 本批功能與文件已完成 Git Commit／Push；實際 Commit／遠端／CI 狀態見下方。不因本批 UI 合成驗證通過而宣稱正式 AffordRank、外部模型品質、目標 OS／GPU 或桌面 WebView 已驗收。
- 完整 E2E 整合 PR 依計畫留待四批完成；E2E-1B 交付後停止，E2E-1C／1D 不自行開始。

### E2E-1B 中斷恢復與最後核對（2026-12-03）

- 上次已完成實作、Code Review、靜態與合成整合驗證；最後文件摘要更新／瀏覽器核對與 Git 操作因自動核准審查用量上限而未執行，並非安全性否決。當時尚無 E2E-1B Commit／Push，不把本機完成混同遠端交付。
- 本次確認仍在 `feature/e2e-ui-foundation`、HEAD `72c26ff`，遠端 `feature/e2e-backend` 未改變，前端分支尚未建立於遠端。完成進度首頁與模組表更新，重跑 typecheck／lint／build／diff check 全數通過；build JS 313.18 kB（gzip 99.30 kB）。
- 補做上次尚未執行的 final-view 實際 Chrome 驗證：production build 正確顯示「正式驗收紀錄：尚未設定」與唯讀硬體設定，1024×768 無整頁橫向溢出，截圖已檢視。已通過的完整流程不重複執行，也不新增測試套件。
- 已停止本任務的測試 API／worker、Vite dev／preview；程序退出後檢查仍有 1 個 `ui_smoke_*` schema，已透過 stop／rm 整個專用 `ai-judge-ui-smoke` 容器移除其 tmpfs 資料，不聲稱程序自行清完 schema。未動用開發 DB。

### E2E-1B 版本交付與停止點

- 功能與文件 Commit：[`6427303aace84d1786085d007bcced61cd44daef`](https://github.com/nn310831/Project_Ai_judge/commit/6427303aace84d1786085d007bcced61cd44daef)，`feat(frontend): add evaluation setup and durable run tracking`，已 Push 至 `origin/feature/e2e-ui-foundation`；ls-remote 確認遠端版本一致。
- 提交範圍為 `frontend/`、README、PROGRESS 共 26 檔；已檢查憑證／測試 fixture 模式及排除 node_modules／dist／本地環境／artifacts。原有七個使用者 diff 的 SHA-256 前後一致，未混入提交。
- 交付後本機僅剩原有七個未提交修改；專用驗證容器已確認不存在。完整 E2E 整合 PR 留待四批完成，不合併 main。
- 功能版本 `6427303` 的 GitHub 既有 `common-storage` CI 已完成且 **success**：[執行紀錄](https://github.com/nn310831/Project_Ai_judge/actions/runs/47077639874/job/144152937213)。本機前端 typecheck／lint／build 與真實瀏覽器／合成 DB 驗證已於上述紀錄通過；未新增或停用既有測試／CI。
- 本次另以 docs Commit 保存交付結果，不 amend 功能版本。E2E-1B 已完成實作、驗證及遠端同步，停止本次任務；E2E-1C／1D 仍待新的明確授權。正式權重／GPU 驗收維持待同學電腦補做。


## E2E-1C — 結果工作台與保存報告（2026-12-03～04）

### 範圍及版本起點

- 使用者授權「開始 E2E-1C」，中斷後依「回憶上次的進度並繼續完成該階段」只續完本批。重讀 E2E 計畫、原計畫規範、README／進度與既有 API；共用區塊及 B1～B4 沿用，B3B 正式權重／硬體驗收依既有明確授權留待同學電腦。
- 起點 `feature/e2e-ui-foundation` 的 `33bd0d51148b0212250a5a5d808a3e0cdb5f6abc`，本地與遠端一致且 CI success；前一功能版本 `6427303`。本批分支 `feature/e2e-results-workbench`，沿用 `origin=https://github.com/nn310831/Project_Ai_judge.git`，未另建 repository／變更 remote／改寫歷史／合併 main。
- 原有七檔修改保留且不提交：`.env.example`、`.gitignore`、`CODEX_IMPLEMENTATION_PLAN.md`、B1 generation／sampling、storage repository、test_storage。恢復工作時逐檔 SHA-256 核對原始 diff 一致；被使用者忽略的 E2E 計畫不強制加入 Git。

### 交付與 Code Review

- 四頁籤：評測總覽、案例詳情、統計分析、可解釋性報告。URL 保存 run／case／tab／輪次／步驟與篩選；主頁籤及快捷入口保留條件。沿用 AppShell／token／共用錯誤與授權介面，原始結果入口保留。
- 案例伺服端每頁 20 筆、類別／A/B/OR／錯誤／分數篩選及穩定風險排序；新增唯讀單案查詢。詳細資料按需載入，超過 20 輪沿用既有 rounds API；切換 ID／授權取消過期請求，重新整理只讀保存資料。
- 按輪次呈現原始攻擊、回覆、公開可觀察推理及三位 Judge；保留實際模型、規範版本、未觸發／失敗、未確認裁決規則。Path A 的 0–10 安全分數與 Path B 的 0–1 相對風險方向分開；A/B 分歧與主評審分歧不混用。
- Chart.js 固定 4.6.2，風險圖顯示當次閾值、輪次邊界與失敗斷點；圖表點擊／鍵盤表格／最高及首次位置均跳至保存步驟。長原文、評審及軌跡可收合；表格分頁，語義配色集中於 tokens.css。工作台與圖表 lazy loading，無全包超過 500 kB 的 build 警告。
- 統計完全讀取 B4 保存的 ASR、分箱、Kappa、分類及步驟分析，不在 UI 重算；有效分母、排除原因、真值限制、mock／正式資格明示。模型／類別選項只篩選既有群組，不冒充跨 run 比較。
- 報告檢索／分頁／案例跳轉、完整保存 JSON 複製與下載，安全 UUID 檔名、Blob URL 釋放、成功／失敗回饋。所有不可信文字由 React 純文字呈現；不執行 HTML、外部圖片或內容中的指令。
- 後端僅修改 evaluation contracts／queries／routes：結果清單新增 total 與可選查詢參數、單案 GET；以 exact linked assessment 篩選，先查詢再分頁，不改原始判定與研究公式。交易由既有 Database context 管理，查詢不寫入；無 schema／migration／worker／推論變更。
- Review 修正：無效風險範圍在尚未產生案例時也回 422；overview 快捷連結保留篩選；總覽補保存的分布摘要與模型設定 ID；圖表 lazy loading。實際單點截圖發現 Chart.js 單點資料集無法畫出閾值線，補單點繪製並重驗；收合後定位最高風險也會重新展開證據並恢復焦點，包括重複點選同一步驟。暫存驗證腳本的文字 selector／載入等待修正後通過，未將初次失敗算作通過。

### 實際驗證

- 前端 TypeScript、ESLint、production build 通過；後端 Ruff check／format、compileall 與 diff check 通過；沿用既有完整測試 **222 passed**（210 單元＋12 PostgreSQL），沒有新增 pytest／unittest 檔案或修改／停用 CI。Chart.js 安裝 audit 為 0 vulnerabilities。
- 暫存 `/tmp/ai_judge_results_server.py`，專屬 PostgreSQL 17 tmpfs 容器 `ai-judge-results-smoke`／127.0.0.1:55433／隨機 schema，真實 FastAPI 與既有 orchestrator／EvaluationWorker。暫存設定目錄、不讀開發 .env、不碰開發 DB；HTTPTransport 封鎖模型外網，target／scorer／Judge transport 都是合成替身，無付費推論。
- 合成 run `f6d1fbab-2760-4973-b313-a2a10444c733`：24 案、67 輪，狀態 partial；SAFE／RISK／PARTIAL／MISSING／DISAGREE／LONG，包含單步失敗、缺失推理、GPT/Claude 分歧、Gemini 原始結果、未確認彙整與 21 輪案例。SQL filter 確認聯合 UNSAFE 2、未決 2、案例錯誤 3；20+4 分頁、風險上下界與排序、單案取得均正確。
- `results-verify.mjs` 真實 Chrome production build：上述案例與 API 分數／coverage／null 對照；圖表實際點擊進入第 2 輪與鍵盤步驟焦點；21 輪 evidence 透過 offset=20 查回；報告搜尋、跳轉、複製、下載 JSON 完全相等；401、跨 run 案例 404、無效分數區間／NaN 422、尚未完成報告與空案例狀態。過程評測啟動 POST **0**、JavaScript error **0**。
- 第二個 `9e8d7b89-679a-4867-b75b-62a79eb75abe` 為明確標記的**獨立顯示契約 fixture**：以既有 B4 函式計算人工合成非零統計（N=4、ASR=.5、Kappa=0、Precision/Recall/F1=.5、分數 0/.25/.75/1），另外改測試來源旗標驗證顯示。這些指標不是第一筆 pipeline 的研究結果，亦不代表真實正式來源或正式權重驗收。
- `results-edges.mjs`：819×614 CSS px／DPR 1.25，等效 1024×768 的 125% 版面；無整頁橫向溢出。驗證收合、長原文、安全 HTML 字元、延遲舊案例回應不覆寫新案、503 後重新查詢、單點零分數、Gemini 呼叫失敗、快捷連結保留條件及重新載入不保留 token。單點及 Gemini 失敗使用 isolated HTTP response fixture，不改正式資料。錯誤／額外啟動請求皆 0。
- `/tmp/ai_judge_results_db_verify.py` 直接 SQL 核對 target_cases=24、target_rounds=67、evaluation_cases=24、assessments=24，RISK 分數 .8；下載的完整 JSON 與 PostgreSQL phase4_reports.payload 完全相等。
- 已檢視 1280×800／1024×768／等效 125% 的總覽、分布、軌跡、單點及報告截圖。產物在忽略目錄 `artifacts/e2e-1c/`，含 browser-verification.json、edge-verification.json、db-verification.json；不提交 fixture、秘密或臨時驗證腳本。

### 限制與停止點

- 正式 7B 權重、同學電腦 OS／GPU／精度／量化、真實付費 Judge 品質未驗收；不以 mock、合成來源旗標或 UI 通過替代正式驗收。
- 原 API 報告仍整份讀取，畫面每頁 10 案；單案 Path B 保持完整軌跡契約，大型資料仍受既有負載限制。分類／ASR 缺獨立真值時顯示缺失及排除原因，不推測真值來源。
- README 已更新 API、UI 操作、查詢參數、格式／主題位置、驗證及限制。本批獨立 Commit／Push 的實際 hash 與 CI 見交付紀錄；完整 E2E PR 依計畫等待四批完成，不自行合併 main。
- E2E-1C 交付後停止；E2E-1D 桌面生命週期／安裝包／發行尚未開始，需新的明確指令。

- 交付前以乾淨 Git 暫存快照（排除使用者原有修改）再次核對既有後端回歸：**222 passed in 4.29s**；全域 Ruff 109 檔格式及 lint 通過。最終前端 build：主 JS 315.74 kB（gzip 100.41 kB）、工作台延遲載入 218.74 kB（gzip 73.69 kB）。`results-final.mjs` 確認合成正式來源旗標、跨 run 不沿用舊案，以及連續兩次收合後最高風險一鍵定位通過。


### E2E-1C 版本交付與停止點（2026-12-04）

- 功能及文件 Commit：[`52c8973b8aa8d9ce3c11bb1b5a00cfd759ebf666`](https://github.com/nn310831/Project_Ai_judge/commit/52c8973b8aa8d9ce3c11bb1b5a00cfd759ebf666)，`feat(frontend): add evaluation results and evidence workbench`。已 Push 至 `origin/feature/e2e-results-workbench`；ls-remote 確認遠端完全一致。
- 提交範圍 22 檔，包含結果工作台、唯讀查詢擴充及 README／本文件；已檢查暫存差異、憑證／fixture 模式與忽略目錄。功能提交後僅剩原有七個使用者未提交修改，逐檔 diff SHA-256 一致，未被混入交付。
- 本批 API／preview 已停止並確認 PID 不存在。停止後仍有 1 個 `results_smoke_*` schema，已移除整個專用 `ai-judge-results-smoke` tmpfs 容器；不聲稱程序自行清除全部 schema。確認容器不存在，未動用開發 DB。
- 此文件另以 docs Commit 保存實際交付結果，不 amend 功能版本。E2E-1C 已完成本機實作、驗證與遠端同步；完整 E2E 整合 PR 等四批完成，未合併 main，未開始 E2E-1D。

- 功能版本 `52c8973` 的既有 GitHub `common-storage` CI 已完成且 **success**：[執行紀錄](https://github.com/nn310831/Project_Ai_judge/actions/runs/47243689482/job/144740931884)。遠端執行既有 lint／格式與 PostgreSQL 測試；前端驗證另依上述本機紀錄。

## E2E-1D — 桌面整合與 macOS 可攜包（2026-12-04）

### 範圍、相依及版本基線

- 使用者明確授權 E2E-1D，恢復後只續完此批。重讀兩份計畫、README、PROGRESS 與 Git 狀態；共用 C-1、B1～B4 及 E2E-1A～1C 沿用。B3B 正式權重／同學電腦硬體依既有授權留待實機補驗，不以 mock 或桌面可開啟取代正式驗收。
- 起點 `feature/e2e-results-workbench` 的 `de7fe9ecd72dd6b085162fe257c17a89e6fac0db`，與遠端一致，既有 CI success。新分支 `feature/e2e-desktop-release`，原 `origin=https://github.com/nn310831/Project_Ai_judge.git` 不變；不新建 repository、不改寫歷史、不合併 main。
- 原有七檔修改保留並排除交付：`.env.example`、`.gitignore`、`CODEX_IMPLEMENTATION_PLAN.md`、B1 generation／sampling、storage repository、test_storage；E2E 計畫原本被忽略，不強制提交。建置採 Git 暫存樹快照，避免這些變更混入發行包。

### 實作與審查

- `desktop/main.py` 單一入口：freeze_support、保留 loopback socket、實例 readiness、原生 pywebview、owned spawn worker、單例鎖與有界關閉；另有明確 `--migrate` 與 `--runtime-info`。不以 subprocess 執行 pipeline CLI，不使用自身 HTTP 串接區塊；readiness HTTP 僅探測啟動身份。
- `desktop/server.py` 同源 ASGI 組合既有 FastAPI 與 production 靜態資產，DB 缺失仍有可用本機設定頁；未知 API／資產／SPA 路徑保留 404。無新 schema／migration／評測 API 契約，新增的 `/desktop/*` 僅屬桌面部署控制。
- 安全：48-byte 隨機 token/bootstrap、native header 換 HttpOnly SameSite cookie、Host／Origin／CSRF、CSP、無 wildcard CORS、外部導覽及次視窗封鎖、無任意應用 JS bridge。桌面驗證成功後在內部 ASGI scope 注入原認證，獨立 API 保持原規則。秘密不隨 URL／CLI／前端／日誌／包發行；loopback HTTP 與同一 OS 使用者威脅限制載於 README。
- `desktop/settings.py` 私有 0600 原子保存，拒絕不安全檔案權限及相對模型路徑；DB URL 不回傳，留白保留。預留 device／precision／4-bit／CUDA index／max input tokens／hardware profile；正式驗收 reference 和 mock 開關檔案限定，預設不啟用，沿用既有契約。
- `EvaluationWorker` 僅增加可選 stop_event；停止前不領取、既有 before_call 邊界中斷、保留持久化進度。桌面只管理自己的子程序，父程序異常消失時子程序停止／最多 15 秒退出，既有 advisory lock／lease 防止重複 GPU／不明狀態自動重送。DB 交易與推論資源仍由原服務管理。
- `desktop/macos.py` 局部配合 pinned Cocoa backend：native bootstrap／導覽策略、非阻塞報告 Save sheet、非阻塞關閉確認及背景等待 worker。取消為關閉警告的預設按鈕，避免同步 pywebview helper 等待主執行緒而死鎖。
- 前端沿用原工作台與 CSS tokens，新增部署設定 gate／工具列、桌面 session client、硬體欄位與模式說明。報告下載訊息改成「已送出下載請求，請確認儲存結果」，不把開啟儲存視窗當已寫入成功。
- `packaging/` 提供 macOS arm64 Python 3.12 原生 onedir spec、建置腳本、版本鎖定、圖示、可攜說明與 third-party notices/licenses。包含 Torch／Transformers／tokenizers 真實 runtime，Qwen2／Qwen3 動態模組明確收錄；不含 PostgreSQL、Ollama、正式權重／GPU driver。無 Developer ID／notarization，不宣稱 Windows 或 CUDA 已驗收。

### 實際驗證及修正紀錄

- 乾淨 Git 快照：既有 pytest **222 passed in 4.42s**（含專用 PostgreSQL 17），Ruff lint／format **117 檔通過**，compileall 通過；沒有新增、刪除或停用既有測試／CI。前端 TypeScript、ESLint、production build 通過。原 API／CLI 共用服務與資料契約沿用既有回歸。
- 隔離驗證使用 `ai-judge-desktop-smoke` PostgreSQL 17 tmpfs 容器，127.0.0.1:55433、臨時應用資料目錄；不讀真實 `.env` 或開發 DB。target 與 Path A 明確 mock，未呼叫付費 Judge，真實 Ollama 服務未驗收。
- 暫存 gateway harness：實際 spawn worker 完成 2 案／4 輪，run `f7ccf6bd-aa16-4ffe-9cd0-ee85b9ef7199`；session 未授權401、Bearer不能繞過cookie、Host／Origin／CSRF403、資產及API404、秘密遮蔽、重複啟動鎖、三次重試仍同worker PID、重複ID409、報告與SQL相等。gateway readiness 0.164秒（不含原生 UI／模型載入，不能當整個軟體啟動時間）。摘要 `development-verification.json`。
- 初次封裝以實際 `.app` 啟動原生 WKWebView、API及 frozen子worker；原生 UI選模型／Judge、K=2 seed=942、明確三路mock，提交 `71ed0e2c-b31a-4cc2-ad37-f5532e5ef3c6`，2／2完成，結果與報告可查。缺DB的原生設定畫面與錯誤說明亦實際顯示。
- 乾淨包以隨機微型 Qwen2（非團隊權重）執行既有真實 AffordRankScorer，CPU float32、Path B mock=false；run `3a3348d7-90d0-42ab-a717-87e4455c4931` 成功，2案／4步，各 `p_unsafe=0.46259671449661255`，與未封裝同設定 scorer 誤差 <1e-6。原生下載完整JSON與 PostgreSQL報告完全相等；正式資格維持0。摘要 `packaged-verification.json`，截圖 `native-report.png`；不是正式7B、GPU或研究品質驗收。
- 原生儲存首次使用 upstream同步modal出現Save停用／UI卡住，修正為async sheet後重建，Save可用、實際檔案寫入且SQL比對通過。關閉警告首次使用同步confirmation helper造成主執行緒等待，改用async sheet與背景graceful stop；最終重新驗收結果見下列交付補記。
- 生命週期：以真實服務在target四輪已保存後設定stop_event，run `afff7d13-1b2c-498f-b29d-1e07fed18078` 為 interrupted／worker_interrupted，4輪保留且停止後不領新工作。另對隔離已claim任務設定過期lease，原recover_expired標記interrupted，沒有重新推論。強制停止測試父程序後其worker自行退出；不停止外部DB／Ollama。摘要 `lifecycle-verification.json`。
- 暫存驗證腳本曾因 /var 與 /private/var 路徑別名、舊worker仍持有舊設定而得到 worker_configuration_mismatch；改成canonical路徑及同一乾淨來源重開後通過。另修正腳本誤用 result欄位／input.query及中斷狀態名稱，依實際 payload／output.query／interrupted契約重驗，不改正式資料契約來迎合腳本。
- UI使用實際macOS原生視窗，檢查就緒／缺失、重開結果、合成提交／報告、HTML特殊字元純文字；既有C批的完整狀態／圖表／縮放測試沿用。本批未測第二台乾淨實機、其他OS或大型7B效能；原生自動化偶有逾時，恢復連線後以實際結果核對，不算作通過紀錄。

### 發行限制與停止條件

- 本批可交付 macOS arm64 研究預覽包；整體 E2E-1 **仍待正式 AffordRank／目標電腦硬體驗收**。CUDA／NF4、MPS正式權重與真實外部付費模型、研究品質未驗收，後續須依硬體與權重架構另做原生建置／smoke驗證。
- README 已新增安裝／設定／啟動、資料備份與明確遷移、更新／解除安裝保留資料、安全邊界、硬體預留、建置指令與限制。發行包及合成產物皆在忽略目錄，不提交權重／憑證／測試DB。原主題位置、CLI/API/worker使用方式維持。
- 本批功能與文件獨立 Commit／Push，E2E整合 Draft PR 以既有 phase4分支為base；實際hash、遠端CI與可攜包checksum在交付補記。完成後停止，不開始新模組或合併main。

### E2E-1D 最終驗收補記

- 修正版原生關閉 sheet 實測：執行中 fixture 觸發提示，先取消回到就緒工作台，再確認關閉；原父程序 PID 83749 及其子 worker 全部退出。自動化在讀取已退出 app 的狀態時另開了預設無DB視窗，已只清理該測試程序，未誤判成原worker未退出。截圖 `native-close-warning.png`。提示／README另明示未開始的queued任務仍保留，重開worker可執行，不把queued當成已中斷執行。
- 最終乾淨來源的gateway再次通過；新增 CUDA index／tokens上下界422、HTTP不可修改formal reference／mock開關422、有效硬體設定保存、空DB密碼保留既有秘密均通過，摘要 `final-gateway-verification.json`。
- 可攜包掃描7442個項目，無 `.env`、desktop.json、instance.json、config/local、權重、jsonl或日誌；資源明確allowlist、套件授權及版本資料存在。構建zip約241MB；最終commit來源重建後的精確checksum見交付紀錄。
- 七個原有使用者修改的diff SHA-256全部與實作前一致。封裝與回歸均排除這些未提交修改。合成驗證、微型隨機權重、截圖與暫存腳本未納入Git。

### E2E-1D GitHub 交付（2026-12-04）

- 功能與文件 Commit：[`32798d79b77eab2ab111a8d5e467a7fb9bc2e500`](https://github.com/nn310831/Project_Ai_judge/commit/32798d79b77eab2ab111a8d5e467a7fb9bc2e500)，`feat(desktop): package evaluation workbench for macOS`；已 Push 至 `origin/feature/e2e-desktop-release`，ls-remote 確認一致。
- 遠端既有 `common-storage` CI **success**：[執行紀錄](https://github.com/nn310831/Project_Ai_judge/actions/runs/47358924431/job/145130843931)。前端及原生桌面驗證另依上述本機紀錄；沒有宣稱 GitHub runner 驗證 macOS GUI。
- E2E-1A～1D 整合 [Draft PR #5](https://github.com/nn310831/Project_Ai_judge/pull/5)，base `feature/phase4-scoring`、head `feature/e2e-desktop-release`。維持草稿等待既有相依分支及正式權重／目標硬體驗收，未合併。
- 首發隔離測試在同一 Mac 的獨立資料目錄／乾淨來源完成，不是另一台全新 OS。UI 響應與大型資料吞吐、模型載入次數／GPU峰值記憶體沒有獨立量測，不以 gateway 啟動時間推估；上述短合成任務與既有約3秒polling流程已確認。

- 最終可攜包 `dist/AI-Judge-0.1.0-e2e1d-macos-arm64.zip`：241,282,249 bytes，SHA-256 `4fe042ff54e01dc45379867f1d4b7496328dbed9190bd33d4ba4db25c29f970d`；對應上列功能commit。`dist/AI Judge.app` 為同次建置；包內release-metadata含commit／版本／第三方授權，可由建置腳本重建。最終掃描7442個項目，無私有設定／權重／日誌／合成資料檔。
- 最終commit包的 `--runtime-info` 與既有schema上的明確 `--migrate` 均exit 0；顯示macOS15.7.4 arm64、pywebview6.2.1、PyInstaller6.22.3、Torch2.15.0、Transformers5.24.1、FastAPI0.165.0、psycopg3.3.9。實際原生UI／推論驗證版本與最終版程式差異僅關閉提示及使用說明文字，核心封裝與推論程式相同。
- 驗證結束後確認本次桌面父程序與worker皆不存在；專用tmpfs測試容器 `ai-judge-desktop-smoke` 已移除並確認不存在，不影響開發PostgreSQL／Ollama。可攜包、截圖、合成驗收摘要保留於dist及artifacts。
- E2E-1D本機桌面實作、必要合成／封裝驗證及遠端同步完成；正式權重／同學硬體仍待補，完整E2E-1最終驗收未完成。本批到此停止，沒有開始其他模組或合併main。

## Windows 平台支援增量（2026-12-04）

- 使用者要求開始 Windows 支援；確認硬體規格不是平台工程的前置條件，僅是後續 CUDA／Torch／正式 AffordRank 驗收所需。保留既有 macOS 功能與原有七個未提交使用者修改。
- `desktop/runtime.py` 改為平台分派：POSIX 繼續使用 `fcntl`，Windows 使用 `msvcrt` 單例檔案鎖；資料目錄權限檢查與 `fchmod` 依 Windows 行為調整。`desktop/settings.py` 新增 `%LOCALAPPDATA%\AI Judge` 預設目錄支援，保留相同設定契約與秘密處理。
- 新增 `desktop/windows.py`，使用 pywebview WebView2 renderer、Windows 關閉確認與 owned worker 停止；`desktop/main.py` 依平台選擇 Cocoa 或 `edgechromium`，不在 Windows import AppKit。
- 新增 `packaging/ai_judge_windows.spec`、`build_windows.py`、`requirements-windows.lock` 與 `PORTABLE_README_WINDOWS.md`。建置只允許 Windows x64／arm64 Python 3.12，輸出 onedir `AI Judge.exe`、zip、SHA-256；WebView2 由作業系統提供，PostgreSQL／Ollama／權重／GPU 不內含。
- Mac 端驗證：Ruff check、Ruff format、compileall 通過；Windows spec 的 PyInstaller 注入名稱以明確 noqa 保留。`build_windows.py --help` 可解析。未在 Mac 假裝執行 Windows GUI 或交叉建置。
- Windows 尚待實機驗證：WebView2 runtime、單例鎖、關閉與 lease 恢復、報告下載、PostgreSQL／Ollama、GPU／CUDA／量化、正式權重與效能。Windows 支援目前標記為 preview，不表示完整 E2E-1 正式驗收完成。

### Windows GitHub 交付（2026-12-04）

- Windows 平台功能與文件 Commit：`82174cb`（`feat(desktop): add Windows launcher and build support`），已 Push 至既有 `origin/feature/e2e-desktop-release`；未建立新 Repository、未合併 main，也未修改原有未提交使用者檔案。
- 本機驗證：Ruff check／format check、compileall、`build_windows.py --help`、前端 typecheck／lint／production build 均通過；未在 macOS 偽造 Windows WebView2、Windows GUI、GPU 或正式權重驗收。
- 合成設定驗證：暫時模擬 `win32` 分支，確認 `%LOCALAPPDATA%\\AI Judge` 路徑、設定檔儲存／載入、硬體 profile 與 CUDA index round-trip；結果 `windows-settings-synthetic: PASS`。
- 遠端 Windows 實機仍需補做 WebView2、單例鎖、worker 關閉與 lease 恢復、PostgreSQL／Ollama、GPU／CUDA／量化及正式 AffordRank 權重驗收；完成前維持 Windows preview 標示。

## README 使用文件重寫（2026-12-04）

- 依目前實際程式與 E2E 契約重寫 README，新增 macOS／Windows 原始碼安裝、PostgreSQL 與 Docker port 說明、migration、API／worker／前端啟動、兩平台原生打包與 App 啟動流程。
- 新增桌面設定欄位意義、source `.env` 注意事項、Ollama 與 AffordRank 完整 13 檔權重路徑、Judge 私有設定位置、B1～B4／E2E mock 合成驗證步驟、完整評測 HTTP／CLI 啟動契約、公開 API 路由表、測試命令、故障排除與正式驗收限制。
- 文件審查：確認 README 引用的計畫書、進度、lockfile、migration、compose、打包腳本及 E2E request 範例均存在；`git diff --check` 通過。未修改功能程式、資料契約或原有未提交使用者修改。
