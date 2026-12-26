# AI 電子詳解 Android App：給 Claude Code 的工作說明

全程用繁體中文回覆。使用者不會寫程式，請用一步一步、可以直接照做的方式回報；需要他動手的地方（登入、按允許）要明確說「現在請你做什麼」。

## 這是什麼

把「AI 電子詳解」網頁包成 Android App（Capacitor 9）。學生拍照或打字丟國中題目，AI 逐步寫詳解，可以追問，也能做成圖解動畫。

- AI 用**學生自己的 Claude API 金鑰**，App 直接連到 `https://api.anthropic.com/v1/messages`（串流、帶 `anthropic-dangerous-direct-browser-access: true`），不經過任何伺服器。
- 金鑰只存在手機上（localStorage 的 `ai-xiangjie-apikey`），學生第一次打開 App 時在「拍題」頁貼上。
- 解題、做動畫用 `claude-sonnet-5-5`（effort `medium`），追問和測試金鑰用 `claude-haiku-5-5`（effort `low`）。要換模型，只改 `www/index.html` 裡的 `const AI={...}`。

## 檔案

| 路徑 | 做什麼 |
|---|---|
| `www/index.html` | 整個 App 的畫面與程式（單一檔案：樣式、流程、AI 轉接層、圖解動畫引擎都在裡面） |
| `www/katex/` | 數學式排版（KaTeX 0.16.11），放在 App 裡，沒網路也能顯示 |
| `www/manifest.webmanifest`、`www/sw.js`、`www/icons/` | 網頁版（iPhone「加入主畫面」）用：名稱與圖示、離線快取。`sw.js` 只在網頁版註冊，Android App 裡會跳過 |
| `.github/workflows/pages.yml` | `www/` 有改動推上 GitHub 後，自動發布網頁版到 GitHub Pages |
| `android/` | Capacitor 產生的 Android 專案（圖示、啟動畫面、簽章設定已改好） |
| `capacitor.config.json` | App 名稱、套件名 `tw.aixiangjie.app` |
| `.github/workflows/android.yml` | 推上 GitHub 後自動打包 APK，放到 Releases |
| `tools/make-keystore.py` | 產生正式版簽章金鑰，並寫進 GitHub Secrets |

## 鐵則

1. **任何 API 金鑰都不准寫進程式碼、設定檔或 GitHub。** 學生各自貼自己的。
2. 簽章檔 `signing/`（`release.p12`、`簽章資料.txt`）不准推上 GitHub；`.gitignore` 已排除。提醒使用者另外備份，弄丟就無法更新已安裝的 App。
3. 改網頁只改 `www/index.html`，改完執行 `npx cap sync android`。同一份檔案也是 iPhone 網頁版，推上去兩邊都會更新。改了 `www/` 裡要離線可用的檔案清單時，把 `www/sw.js` 的 `CACHE` 版本號加一。
4. 不要改 localStorage 的鍵名（`ai-xiangjie-` 開頭），學生的紀錄、設定、金鑰都存在那裡。
5. 套件名 `tw.aixiangjie.app` 第一次發給學生之後就不要再改（改了會變成另一個 App）。
6. 介面文字一律繁體中文；按鈕至少 44px；手機直向優先。

## 第一次打包（推薦：交給 GitHub 打包，電腦不用裝 Android Studio）

前提：電腦有 git、Python 3、GitHub CLI（`gh`）。沒有 gh 就用 `winget install GitHub.cli` 安裝，再請使用者執行 `gh auth login` 完成登入（瀏覽器會跳出來，要他按確認）。

```bash
# 1. 建立本機版本庫
git init -b main
git add .
git commit -m "AI 電子詳解 App 第一版"

# 2. 在 GitHub 建公開專案（學生才能下載 APK），先不要推
gh repo create ai-xiangjie-app --public --source . --remote origin

# 3. 產生簽章金鑰，寫進 GitHub Secrets（只做一次）
pip install cryptography
python tools/make-keystore.py --gh

# 4. 推上去，GitHub 會自動打包（約 5–10 分鐘）
git push -u origin main
gh run watch
```

完成後告訴使用者兩個網址：

- 下載最新版（固定不變，可以直接傳給學生）：`https://github.com/<帳號>/ai-xiangjie-app/releases/latest/download/ai-xiangjie.apk`
- 所有版本：`https://github.com/<帳號>/ai-xiangjie-app/releases`

打包失敗時：`gh run view --log-failed` 看錯誤，修好再推。沒有設定 Secrets 時，流程會打包「測試版」並在 Actions 頁面顯示警告；測試版每次簽章不同，學生更新要先移除舊版。

## iPhone 網頁版（GitHub Pages）

iPhone 不能裝 APK，所以同一份 `www/` 也發布成網頁版：`https://<帳號>.github.io/ai-xiangjie-app/`。

- 第一次要開啟 Pages：`gh api -X POST repos/<帳號>/ai-xiangjie-app/pages -f build_type=workflow`（已開過就不用）。之後 `www/` 有改動推上去，`pages.yml` 會自動發布，約 1 分鐘。
- 安裝：Safari 打開網址 → 分享按鈕 →「加入主畫面」→ 從主畫面圖示打開（全螢幕）→ 在 App 裡貼金鑰。
- 主畫面 App 和 Safari 分頁的儲存空間是分開的：金鑰要在「從主畫面打開的 App」裡輸入。
- 連 Claude API 的方式和 Android 版一樣（瀏覽器直連），金鑰只存在那支 iPhone 的 localStorage。

## 備案：在這台電腦直接打包

需要 Node.js 24 以上、JDK 21、Android SDK（compileSdk 37）。最省事的裝法是安裝 Android Studio（內含 JDK 與 SDK），第一次打開時讓它下載 SDK。

```bash
npm ci
npx cap sync android
cd android
gradlew.bat assembleDebug          # Windows；macOS／Linux 用 ./gradlew assembleDebug
```

APK 在 `android/app/build/outputs/apk/debug/app-debug.apk`。正式版要先設定環境變數 `KEYSTORE_PATH`（指向 `signing/release.p12`）、`KEYSTORE_PASSWORD`、`KEY_PASSWORD`（同一個密碼）、`KEY_ALIAS`（`aixiangjie`），再執行 `gradlew.bat assembleRelease`。

## 改版流程

1. 改 `www/index.html`（畫面、文字、AI 指示都在這裡）。
2. 在桌面瀏覽器打開 `www/index.html` 先看一次。沒有金鑰時，範例題（凸透鏡）照樣能看，不花額度。
3. `git commit`、`git push`，GitHub 自動打包新版。版本號是打包次數，每次都比舊版大，學生下載新的 APK 直接覆蓋安裝，紀錄和金鑰都會留著。

網頁內建自我測試：在瀏覽器的開發者工具 Console 執行 `await __selftest()`，應該全部通過（目前 87 項）。

## 學生怎麼裝（可以轉述給使用者）

1. 用手機打開下載網址，下載 `ai-xiangjie.apk`。
2. 點下載好的檔案。第一次會問要不要允許「安裝不明來源的應用程式」，按允許，再按安裝。
3. 打開 App，在「拍題」頁最上面貼上自己的 Claude API 金鑰（App 裡有申請步驟），按「測試並儲存」。

## 裝到手機後的測試清單

- [ ] 第一次打開出現金鑰卡；貼錯格式會提示；貼對的會顯示「金鑰可以用了」
- [ ] 點拍照框會打開相機；「從相簿選一張照片」會打開相簿
- [ ] 按「開始解題」會跳到詳解頁，看得到 AI 一行一行寫出來
- [ ] 圖解頁「做成圖解動畫」會出現動畫，滑桿拉得動
- [ ] 追問有回答；「問這步」會帶到追問頁
- [ ] 最上面紅色標題列延伸到狀態列底下；底部分頁沒有被手勢列蓋住；打字時鍵盤不會蓋住輸入框
- [ ] Android 返回鍵：先關設定 → 再回「拍題」頁 → 最後才離開 App
- [ ] 關掉 App 再打開，最近解過的題目還在

## 常見問題

- **「金鑰不能用」**：金鑰打錯、過期或被停用。到 Claude Console（https://platform.claude.com/keys/api-keys）重新建立一把。
- **「額度用完」**：到 Claude Console 的 Billing 儲值。API 和 Claude 的訂閱方案分開計費。
- **「組織設定不允許 App 直接連線」**：那把金鑰所屬的組織關掉了瀏覽器直連，請改用個人帳號建立的金鑰。
- **費用**：解一題大約 0.03–0.05 美元，做動畫再約 0.03–0.07 美元（看題目長短與照片），追問很便宜。
