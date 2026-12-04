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
- 自訂網域：將網域寫入 `source/CNAME`，並在 GitHub Pages 設定中填寫 custom domain。

## 常用指令

| 指令 | 說明 |
| --- | --- |
| `npm run server` | 啟動本地預覽伺服器 |
| `npm run build` | 產生靜態檔案到 `public/` |
| `npm run clean` | 清除快取與 `public/` |
| `npx hexo new "標題"` | 新增文章 |
