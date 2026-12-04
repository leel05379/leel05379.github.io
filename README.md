# Gitpage

以 Hexo 建立的靜態部落格，透過 GitHub Actions 部署到 GitHub Pages。

- 網站：<https://leel05379.github.io/>
- Repo：<https://github.com/leel05379/leel05379.github.io>

## 本地開發

```bash
npm install
npm run server
```

預設網址：<http://localhost:4000>

## 寫文章

```bash
npx hexo new "文章標題"
```

文章會建立在 `source/_posts/`，使用 Markdown 撰寫。完成後可本地預覽：

```bash
npm run clean
npm run build
```

輸出目錄為 `public/`。

## 自動 AI 論文文章

`scripts/auto_ai_blog.py` 會每天從 arXiv 抓取最新的 AI / ML / NLP 論文，呼叫
Gemini 產生繁體中文導讀文章，輸出到 `source/_posts/`，並自動 commit / push。

- 已發布的論文 ID 會記錄在 `.auto_blog_history.json`，避免重複發文。
- 每次執行只會發布一篇尚未寫過的論文。
- 文章 front matter 已包含 `title`、`date`、`description`、`tags`、`categories`
  與 `source_paper`，可直接由 Hexo 建置。
- 排程 workflow：`.github/workflows/auto-ai-blog.yml`，每天台灣時間 09:00 執行。

### 啟用方式

1. 到 GitHub repo 的 **Settings → Secrets and variables → Actions**，新增
   repository secret `GEMINI_API_KEY`（可至 Google AI Studio 申請）。
2. 到 **Actions → Auto AI Research Blog → Run workflow** 手動測試一次。
3. 若要調整 Gemini 模型，修改 workflow 內的 `GEMINI_MODEL` 即可。

### 本機測試

```bash
# 只預覽，不寫檔、不更新紀錄、不推送
GEMINI_API_KEY="你的金鑰" python3 scripts/auto_ai_blog.py --dry-run

# 正式產生文章（不推送）
GEMINI_API_KEY="你的金鑰" python3 scripts/auto_ai_blog.py

# 產生文章並自動 commit / push
GEMINI_API_KEY="你的金鑰" python3 scripts/auto_ai_blog.py --git-push
```

> 腳本只用 Python 標準函式庫，不需要額外安裝套件。由於 workflow 使用
> `GITHUB_TOKEN` 推送，push 事件不會自動觸發 `pages.yml`，因此腳本發布成功後
> 會再以 `workflow_dispatch` 明確觸發 Pages 部署。

## 部署到 GitHub Pages

1. 在 GitHub 建立新的 repository（不需要先勾選任何模板）。
2. 將本地專案連到 remote 並推送：

   ```bash
   git remote add origin git@github.com:<你的帳號>/<repo>.git
   git push -u origin main
   ```

3. 到 repository 的 **Settings → Pages**，將 **Source** 設為 **GitHub Actions**。
   workflow 也會嘗試自動啟用 Pages；若第一次失敗，手動設定後重新執行即可。
4. 推送後 `.github/workflows/pages.yml` 會自動建置並部署。

部署網址會是：

- 專案網站：`https://<帳號>.github.io/<repo>/`
- 使用者網站（repo 名為 `<帳號>.github.io`）：`https://<帳號>.github.io/`

workflow 會用 `actions/configure-pages` 的輸出，自動把 `_config.yml` 的 `url` 與
`root` 改成正確的值，因此不需要手動硬編碼 repo 路徑。

## 設定

- 站點設定：`_config.yml`
- Butterfly 主題設定：`_config.butterfly.yml`
- 本地搜尋：`hexo-generator-searchdb`（輸出 `search.json`）
- 季節配色：`source/css/season.css`、`source/js/season-theme.js`
- 自訂網域：將網域寫入 `source/CNAME`，並在 GitHub Pages 設定中填寫 custom domain。

## 季節配色

網站會依訪客瀏覽器的月份自動切換配色與橫幅：

| 季節 | 月份 | 主色 |
| --- | --- | --- |
| 春 | 3–5 月 | 粉紅／嫩綠 |
| 夏 | 6–8 月 | 海洋藍／金黃 |
| 秋 | 9–11 月 | 橙紅／琥珀 |
| 冬 | 12–2 月 | 冰藍／雪白 |

每一季都有對應的淺色與深色模式。想預覽其他季節，可在網址加上 `?season=`：

```text
https://leel05379.github.io/?season=spring
https://leel05379.github.io/?season=summer
https://leel05379.github.io/?season=autumn
https://leel05379.github.io/?season=winter
```

> 預覽參數只影響當前頁面，重新整理或點擊站內連結後會回到自動判定。

## 常用指令

| 指令 | 說明 |
| --- | --- |
| `npm run server` | 啟動本地預覽伺服器 |
| `npm run build` | 產生靜態檔案到 `public/` |
| `npm run clean` | 清除快取與 `public/` |
| `npx hexo new "標題"` | 新增文章 |
