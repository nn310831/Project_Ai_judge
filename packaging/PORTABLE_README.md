# AI Judge macOS arm64 preview — 0.1.0-e2e1d

解壓縮後將 AI Judge.app 放在可讀取的位置並開啟。此包包含 Python、FastAPI、worker、前端與非量化 PyTorch/Transformers；不需要 Node 或 Vite。初次開啟會顯示本機部署設定。

這是未經 Developer ID 簽章／Apple notarization 的研究預覽包；PyInstaller 的本機 ad-hoc 簽章不等於正式簽章。下載的 app 可能被 macOS 安全機制阻擋。僅在確認來源與 SHA-256 後，使用系統的「隱私權與安全性」允許開啟流程。不要停用整體系統保護。

外部需求：PostgreSQL 17、Ollama 與受測模型、完整 AffordRank 權重目錄、三位 Judge 的有效設定及憑證。應用不會安裝系統服務、下載權重或偷偷使用 mock。Mac 首發包只納入 Qwen2／Qwen3 Causal LM 的動態載入模組；團隊權重的實際架構與推論仍須正式驗收。CUDA、NF4、Windows、Intel Mac 未驗收。

設定與日誌：~/Library/Application Support/AI Judge/。desktop.json 為本機 0600 檔案，包含資料庫連線秘密；不應分享。Judge 憑證沿用 config/local/judges/ 私有檔案。關閉會停止本應用的 worker；可取消關閉以等待完成。已保存紀錄不刪除，狀態不明的執行在既有 lease 到期後標記中斷，不自動重新推論。

資料庫遷移不會自動執行。設定連線並備份資料庫後，明確執行：

```sh
"/path/to/AI Judge.app/Contents/MacOS/AI Judge" --migrate
```

設定改變須重新啟動套用。資料庫恢復後，可按「重試資料庫／啟動 worker」。部署參數不同時避免同一資料庫上同時跑其他版本的 worker。

更新：關閉應用後替換 app；解除安裝：刪除 app。兩者都不刪除使用者設定、PostgreSQL、模型、Ollama 或評測紀錄。外部服務與資料生命週期由使用者管理。

版本及第三方授權位於應用資源中的 release-metadata/；建置來源與驗證紀錄見 Repository 的 README／PROGRESS。正式 AffordRank、GPU／精度、模型品質與付費服務驗收仍待完成，不以合成整合結果宣稱正式研究通過。

關閉不刪除尚未開始的 queued 任務；重開 worker 後可繼續執行。已進入執行且中斷／狀態不明的任務依既有中斷規則處理，不自動重送。
