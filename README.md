首次安裝或搬家請依照「咖啡_玩家搬家教學.html」操作。

## 本機自動更新

使用 `Start-Coffee.cmd`（Windows）或 `Start-Coffee.command`（macOS）啟動。啟動器會檢查本專案的 GitHub Releases，有較新的版本才下載。下載或驗證出錯時會啟動已安裝的版本。若新版 Web 啟動失敗，啟動器會嘗試恢復上一版 Web。可用環境變數 `COFFEE_SKIP_UPDATE=1` 略過版本檢查。

舊版需要手動安裝一次啟動器。先把新版 ZIP 解壓到其他目錄，再將 `Start-Coffee.cmd`、`Start-Coffee.ps1`、`Start-Coffee.command` 和 `scripts/start-local.py` 複製到原遊戲目錄的對應位置，接著從原目錄的捷徑啟動。這四個檔案只會安裝更新器。必須有可下載的 GitHub Release 才會自動更新遊戲。若要在首次發布前套用遊戲修正，請使用含遊戲檔案的本機更新包，並保留下列本機資料。

保留原遊戲目錄的 **`.env`** 和 **`var/`**。帳號與存檔的主要資料在 Docker 的 **`coffee-survivors_coffee-data`** 資料卷，使用自訂 Compose 專案名稱時前綴會不同。保留原 Compose 專案名稱及 Docker 環境，勿執行 `docker compose down -v` 或刪除資料卷。`var/` 內可能有角色搬家備份與舊資料，更新器只會新增自己的 `var/updates/` 快取。

公開儲存庫可直接下載。若儲存庫為私有，請在本機啟動啟動器前設定有該儲存庫 Contents 讀取權限的 `GH_TOKEN`。保持憑證在本機，避免寫入遊戲檔案或提交到 Git。

## 發布本機版

將要發布的程式提交到 GitHub，再推送遞增的 `v主版號.次版號.修訂號` 標籤，例如 `v1.0.0`。GitHub Actions 會發布內含 `coffee-ro.zip` 的 GitHub Release。更新器使用 Release 資產的 SHA-256 摘要驗證下載。版本包放在 `var/updates/`，原本的啟動器與資料目錄會保留。若日後要更新啟動器本身，再按上面的四檔方式安裝。
