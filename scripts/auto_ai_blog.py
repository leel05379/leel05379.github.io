#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全自動 AI 論文研究與 Hexo 部落格發文機器人
================================================
改寫自 `ai_github_pages.py`，針對本站的 Hexo + Butterfly 架構調整：

1. 從 arXiv API 抓取最新 AI / ML / NLP 論文。
2. 使用 Google Gemini REST API 產生繁體中文技術導讀文章。
3. 輸出符合 Hexo 規範的 Markdown 檔到 `source/_posts/`。
4. 以 `.auto_blog_history.json` 記錄已發布論文，避免重複發文。
5. 可選擇自動執行 git add / commit / push，供 GitHub Actions 排程使用。

環境需求：
- Python 3.9 以上（僅使用標準函式庫）
- 環境變數 `GEMINI_API_KEY`（Google AI Studio 申請）

使用方式：
    # 預覽（不寫檔、不更新紀錄、不推送）
    GEMINI_API_KEY="..." python scripts/auto_ai_blog.py --dry-run

    # 正式產生文章
    GEMINI_API_KEY="..." python scripts/auto_ai_blog.py

    # 產生文章並自動 commit / push
    GEMINI_API_KEY="..." python scripts/auto_ai_blog.py --git-push
"""

import argparse
import datetime
import json
import logging
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

# =============================================================================
# 全域設定與常數
# =============================================================================
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARXIV_CATEGORIES = ["cs.AI", "cs.LG", "cs.CL"]
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "source" / "_posts"
HISTORY_FILE = REPO_ROOT / ".auto_blog_history.json"
TAIPEI_TZ = datetime.timezone(datetime.timedelta(hours=8))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("AutoAIBlog")

# GitHub Actions 排程檔範本（每日台灣時間 09:00 執行）
GITHUB_WORKFLOW_TEMPLATE = """name: Auto AI Research Blog

on:
  schedule:
    # 每日 UTC 01:00（台灣時間 09:00）
    - cron: '0 1 * * *'
  workflow_dispatch:

permissions:
  contents: write
  # 讓 workflow 可以在 push 後手動觸發 pages.yml
  actions: write

concurrency:
  group: auto-ai-blog
  cancel-in-progress: false

jobs:
  publish:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - name: Checkout
        uses: actions/checkout@v7
        with:
          fetch-depth: 0

      - name: Setup Python
        uses: actions/setup-python@v7
        with:
          python-version: '3.11'

      - name: Generate AI research post
        id: publish
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          GEMINI_MODEL: 'gemini-2.5-flash'
        run: python scripts/auto_ai_blog.py --max-papers 25 --git-push

      # 使用 GITHUB_TOKEN 推送到 main 不會觸發 pages.yml 的 push event，
      # 因此這裡明確呼叫 workflow_dispatch 觸發部署。
      - name: Trigger GitHub Pages deployment
        if: steps.publish.outputs.published == 'true'
        env:
          GH_TOKEN: ${{ github.token }}
        run: gh workflow run pages.yml --ref "${GITHUB_REF_NAME}"
"""


# =============================================================================
# 工具函式：歷史紀錄與文字處理
# =============================================================================
def load_published_history(history_path: Path) -> List[str]:
    """讀取已發布過的論文 ID 清單，避免重複撰寫。"""
    if not history_path.exists():
        return []
    try:
        with history_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return list(data.get("published_ids", []))
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("讀取歷史紀錄檔失敗，將建立新紀錄：%s", exc)
        return []


def save_published_history(history_path: Path, published_ids: List[str]) -> None:
    """儲存更新後的已發布論文 ID 清單。"""
    payload = {
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "published_ids": published_ids,
    }
    try:
        with history_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except OSError as exc:
        logger.error("無法寫入歷史紀錄檔：%s", exc)
        raise


def sanitize_slug(raw_slug: str) -> str:
    """將英文標題或自訂 slug 清理為合法的網址與檔名格式。"""
    slug = raw_slug.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    if not slug:
        slug = f"ai-research-{int(time.time())}"
    return slug[:60]


def escape_yaml_string(value: str) -> str:
    """跳脫 YAML 雙引號字串中的特殊字元，避免 Hexo 編譯失敗。"""
    return (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", " ")
        .replace("\n", " ")
        .replace("\t", " ")
        .strip()
    )


def set_github_output(key: str, value: str) -> None:
    """若在 GitHub Actions 中執行，將結果寫入 GITHUB_OUTPUT。"""
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    try:
        with open(output_path, "a", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")
    except OSError as exc:
        logger.warning("無法寫入 GITHUB_OUTPUT：%s", exc)


# =============================================================================
# 模組一：資料蒐集（arXiv API）
# =============================================================================
def fetch_latest_arxiv_papers(
    categories: List[str],
    max_results: int = 25,
    timeout: int = 30,
    max_retries: int = 3,
) -> List[Dict[str, Any]]:
    """透過 arXiv Open API 抓取指定領域最新提交的論文。"""
    query = "+OR+".join(f"cat:{cat.strip()}" for cat in categories)
    url = (
        "https://export.arxiv.org/api/query?"
        f"search_query={query}&sortBy=submittedDate&sortOrder=descending"
        f"&max_results={max_results}"
    )
    logger.info("正在從 arXiv 抓取最新論文（分類：%s）...", ", ".join(categories))

    xml_data: Optional[bytes] = None
    for attempt in range(1, max_retries + 1):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "AutoAIBlogBot/2.0 (+https://github.com/leel05379)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                xml_data = response.read()
            break
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            logger.warning("第 %d 次連線 arXiv 失敗：%s", attempt, exc)
            if attempt == max_retries:
                raise RuntimeError("無法從 arXiv 取得論文資料。") from exc
            time.sleep(2 ** attempt)

    if xml_data is None:
        raise RuntimeError("arXiv 未回傳任何資料。")

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise RuntimeError("arXiv 回傳的 XML 格式無法解析。") from exc

    papers: List[Dict[str, Any]] = []
    for entry in root.findall("atom:entry", ns):
        entry_id_el = entry.find("atom:id", ns)
        title_el = entry.find("atom:title", ns)
        summary_el = entry.find("atom:summary", ns)
        published_el = entry.find("atom:published", ns)

        if entry_id_el is None or title_el is None or summary_el is None:
            continue

        raw_id = (entry_id_el.text or "").strip()
        # 2501.12345v1 -> 2501.12345
        short_id = re.sub(r"v\d+$", "", raw_id.split("/")[-1])

        authors = [
            (author.find("atom:name", ns).text or "").strip()
            for author in entry.findall("atom:author", ns)
            if author.find("atom:name", ns) is not None
        ]

        papers.append(
            {
                "id": short_id,
                "url": raw_id,
                "title": re.sub(r"\s+", " ", (title_el.text or "").strip()),
                "summary": re.sub(r"\s+", " ", (summary_el.text or "").strip()),
                "authors": authors[:5],
                "published": (published_el.text or "").strip() if published_el is not None else "",
            }
        )

    logger.info("成功取得 %d 篇最新論文。", len(papers))
    return papers


def select_candidate_paper(
    papers: List[Dict[str, Any]], published_ids: List[str]
) -> Optional[Dict[str, Any]]:
    """篩選尚未發布且摘要足夠完整的候選論文。"""
    published_set = set(published_ids)
    for paper in papers:
        if paper["id"] not in published_set and len(paper["summary"]) >= 120:
            return paper
    return None


# =============================================================================
# 模組二：Gemini 撰稿引擎
# =============================================================================
def _clean_gemini_json(text: str) -> str:
    """移除 Gemini 偶爾額外包上的 Markdown code fence。"""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _strip_front_matter(text: str) -> str:
    """移除開頭的 YAML Front Matter（僅在內容看起來像 key: value 時）。"""
    if not text.startswith("---"):
        return text
    match = re.match(r"^---\s*\n(.*?\n)---\s*\n", text, flags=re.S)
    if not match or not re.search(r"^[\w-]+:\s", match.group(1), flags=re.M):
        return text
    return text[match.end():].lstrip()


def _clean_markdown_body(body: str) -> str:
    """移除 AI 可能誤加的 Front Matter 或 H1 標題。"""
    body = body.strip()
    if body.startswith("```"):
        body = re.sub(r"^```(?:markdown|md)?\s*\n", "", body)
        body = re.sub(r"\n```$", "", body)

    # AI 可能以 H1 或 Front Matter 開頭，兩種都清掉
    for _ in range(2):
        body = re.sub(r"^#\s+.*?\n+", "", body.strip(), count=1).strip()
        body = _strip_front_matter(body).strip()
    return body.strip()


def generate_blog_post_with_gemini(
    paper: Dict[str, Any],
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
    max_retries: int = 3,
) -> Dict[str, Any]:
    """呼叫 Gemini API，將論文解析為繁體中文技術文章（JSON 結構輸出）。"""
    # 使用 x-goog-api-key header，避免 API Key 出現在 URL 或錯誤日誌中
    endpoint = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(model)}:generateContent"
    )

    prompt = f"""你是一位頂尖的 AI 研究員與技術部落格主編。
請根據以下最新發表的 arXiv 論文，進行深度技術解析，撰寫一篇適合發表在 Hexo 技術部落格的「繁體中文（台灣用語）」導讀文章。

【論文資訊】
- 標題：{paper['title']}
- 作者：{', '.join(paper['authors'])}
- 發布時間：{paper['published']}
- 連結：{paper['url']}
- 英文摘要：{paper['summary']}

【撰寫要求】
1. 內容須專業、有條理、易讀，避免生硬的機器翻譯腔調。
2. 文章結構必須包含以下 Markdown 小節（使用 ## 標題）：
   - ## 研究背景與痛點
   - ## 核心方法與技術亮點
   - ## 實驗觀察與潛在應用
   - ## 總結與延伸思考
   - ## 參考資料（附上原始論文標題與連結）
3. 內文請直接從第一個 ## 小節開始，不要加上 H1 標題，也不要輸出 Front Matter。
4. 請嚴格以 JSON 格式回傳，包含以下欄位（不要加上 Markdown code fence）：
{{
  "title": "吸引人且精準的繁體中文文章標題",
  "slug": "short-english-kebab-case-slug",
  "description": "約 60 到 100 字的繁體中文 SEO 摘要",
  "tags": ["AI", "標籤2", "標籤3", "標籤4"],
  "markdown_body": "完整的 Markdown 文章內文"
}}
"""

    request_body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 8192,
            "responseMimeType": "application/json",
        },
    }
    encoded_data = json.dumps(request_body).encode("utf-8")

    for attempt in range(1, max_retries + 1):
        logger.info("正在呼叫 Gemini API（%s，第 %d 次嘗試）...", model, attempt)
        req = urllib.request.Request(
            endpoint,
            data=encoded_data,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as response:
                raw_resp = json.loads(response.read().decode("utf-8"))

            candidates = raw_resp.get("candidates", [])
            if not candidates:
                raise ValueError(f"Gemini 未回傳候選內容：{raw_resp}")

            text_output = candidates[0]["content"]["parts"][0]["text"]
            parsed_post = json.loads(_clean_gemini_json(text_output))

            required_keys = ["title", "slug", "description", "tags", "markdown_body"]
            for key in required_keys:
                if key not in parsed_post or not parsed_post[key]:
                    raise ValueError(f"AI 回傳的 JSON 缺少必要欄位：{key}")

            tags = parsed_post["tags"]
            if isinstance(tags, str):
                tags = [tags]
            parsed_post["tags"] = [str(tag).strip() for tag in tags if str(tag).strip()][:6]
            parsed_post["markdown_body"] = _clean_markdown_body(
                str(parsed_post["markdown_body"])
            )

            if not parsed_post["markdown_body"]:
                raise ValueError("AI 回傳的文章內文為空。")

            return parsed_post

        except (urllib.error.HTTPError, urllib.error.URLError, ValueError, KeyError,
                IndexError, TypeError, json.JSONDecodeError) as exc:
            logger.warning("第 %d 次呼叫 Gemini 失敗：%s", attempt, exc)
            if attempt == max_retries:
                raise RuntimeError("已達最大重試次數，Gemini 文章生成失敗。") from exc
            sleep_sec = 2 ** attempt
            logger.info("等待 %d 秒後重試...", sleep_sec)
            time.sleep(sleep_sec)

    raise RuntimeError("無法完成 Gemini 文章生成。")


# =============================================================================
# 模組三：Hexo Markdown 文章建置
# =============================================================================
def inject_more_marker(body: str) -> str:
    """在第一個段落後插入 Hexo 的 <!-- more --> 摘要分隔標記。"""
    if "<!-- more -->" in body:
        return body
    blocks = body.split("\n\n")
    for index, block in enumerate(blocks):
        stripped = block.lstrip()
        if stripped and not stripped.startswith("#") and not stripped.startswith("```"):
            blocks.insert(index + 1, "<!-- more -->")
            break
    return "\n\n".join(blocks)


def build_markdown_file(
    post_data: Dict[str, Any],
    paper: Dict[str, Any],
    output_dir: Path,
    dry_run: bool = False,
) -> Path:
    """組合 Hexo 規範的 Markdown 文章並寫入 `source/_posts/`。"""
    now = datetime.datetime.now(TAIPEI_TZ)
    slug = sanitize_slug(str(post_data["slug"]))
    target_path = output_dir / f"{slug}.md"

    # 若 slug 撞名，附上 arXiv ID 以避免覆蓋既有文章
    if target_path.exists():
        paper_suffix = sanitize_slug(paper["id"].replace(".", "-"))
        target_path = output_dir / f"{slug}-{paper_suffix}.md"

    safe_title = escape_yaml_string(str(post_data["title"]))
    safe_desc = escape_yaml_string(str(post_data["description"]))
    safe_source = escape_yaml_string(paper["url"])
    tags = [str(tag) for tag in post_data["tags"]][:6] or ["AI"]

    tags_yaml = "\n".join(f'  - "{escape_yaml_string(tag)}"' for tag in tags)
    body = inject_more_marker(post_data["markdown_body"].strip())

    front_matter = (
        "---\n"
        f'title: "{safe_title}"\n'
        f'date: "{now.isoformat()}"\n'
        f'description: "{safe_desc}"\n'
        "tags:\n"
        f"{tags_yaml}\n"
        "categories:\n"
        '  - "AI Research"\n'
        f'source_paper: "{safe_source}"\n'
        "---\n\n"
    )
    full_content = front_matter + body + "\n"

    if dry_run:
        logger.info("[Dry Run] 模擬產出檔案：%s", target_path)
        print("\n" + "=" * 60)
        print(full_content[:1600] + ("\n...（以下略）" if len(full_content) > 1600 else ""))
        print("=" * 60 + "\n")
        return target_path

    output_dir.mkdir(parents=True, exist_ok=True)
    target_path.write_text(full_content, encoding="utf-8")
    logger.info("文章已寫入：%s", target_path)
    return target_path


# =============================================================================
# 模組四：Git 自動提交
# =============================================================================
def run_git_command(args: List[str]) -> str:
    """在專案根目錄執行 Git 指令，失敗時拋出例外。"""
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Git 指令失敗 (`git {' '.join(args)}`)：\n{result.stderr.strip()}"
        )
    return result.stdout.strip()


def commit_and_push_changes(post_path: Path, history_path: Path, post_title: str) -> bool:
    """將文章與歷史紀錄加入 Git、建立 Commit 並推送。"""
    logger.info("正在準備 Git 提交與推送...")

    # GitHub Actions 環境若沒有 git 身分，自動補上機器人身分
    try:
        run_git_command(["config", "user.name"])
    except RuntimeError:
        run_git_command(["config", "user.name", "github-actions[bot]"])

    try:
        run_git_command(["config", "user.email"])
    except RuntimeError:
        run_git_command(
            ["config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"]
        )

    run_git_command(["add", "--", str(post_path), str(history_path)])

    staged = subprocess.run(
        ["git", "diff", "--cached", "--quiet"],
        cwd=REPO_ROOT,
        check=False,
    )
    if staged.returncode == 0:
        logger.info("沒有偵測到需要提交的變更，跳過 Git Commit。")
        return False

    commit_msg = f"feat(blog): 自動發布 AI 研究文章 - {post_title}"
    run_git_command(["commit", "-m", commit_msg])
    run_git_command(["push", "origin", "HEAD"])
    logger.info("已成功推送；GitHub Pages 將重新建置與部署。")
    return True


def init_github_workflow() -> None:
    """建立 `.github/workflows/auto-ai-blog.yml` 排程檔。"""
    workflow_dir = REPO_ROOT / ".github" / "workflows"
    workflow_file = workflow_dir / "auto-ai-blog.yml"
    workflow_dir.mkdir(parents=True, exist_ok=True)
    workflow_file.write_text(GITHUB_WORKFLOW_TEMPLATE, encoding="utf-8")
    logger.info("已建立 GitHub Actions 排程檔：%s", workflow_file)
    logger.info(
        "請至 GitHub repo Settings -> Secrets and variables -> Actions 新增 GEMINI_API_KEY。"
    )


# =============================================================================
# 主程式
# =============================================================================
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="全自動研究最新 AI 論文並發布到 Hexo 部落格"
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=str(DEFAULT_OUTPUT_DIR),
        help="文章輸出目錄（預設：source/_posts）",
    )
    parser.add_argument(
        "--categories",
        type=str,
        default=",".join(DEFAULT_ARXIV_CATEGORIES),
        help="arXiv 分類代碼，以逗號分隔（預設：cs.AI,cs.LG,cs.CL）",
    )
    parser.add_argument(
        "--max-papers",
        type=int,
        default=25,
        help="每次向 arXiv 查詢的候選論文數量（預設：25）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="預覽模式：不寫檔、不更新紀錄、不推送 Git",
    )
    parser.add_argument(
        "--git-push",
        action="store_true",
        help="產出文章後自動執行 git add / commit / push",
    )
    parser.add_argument(
        "--init-workflow",
        action="store_true",
        help="建立 .github/workflows/auto-ai-blog.yml 後結束",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.init_workflow:
        init_github_workflow()
        return 0

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        logger.error("找不到環境變數 GEMINI_API_KEY，請先設定金鑰。")
        return 1

    gemini_model = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    categories = [c.strip() for c in args.categories.split(",") if c.strip()]

    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = REPO_ROOT / output_dir

    try:
        published_ids = load_published_history(HISTORY_FILE)
        papers = fetch_latest_arxiv_papers(
            categories=categories, max_results=args.max_papers
        )
        candidate = select_candidate_paper(papers, published_ids)

        if not candidate:
            logger.info(
                "目前抓回的 %d 篇論文皆已發布過，本次無需更新。", len(papers)
            )
            set_github_output("published", "false")
            return 0

        logger.info("選定本次研究主題：[%s] %s", candidate["id"], candidate["title"])

        post_data = generate_blog_post_with_gemini(
            paper=candidate,
            api_key=api_key,
            model=gemini_model,
        )
        post_path = build_markdown_file(
            post_data=post_data,
            paper=candidate,
            output_dir=output_dir,
            dry_run=args.dry_run,
        )

        if args.dry_run:
            set_github_output("published", "false")
            logger.info("Dry Run 完成，未寫入任何檔案。")
            return 0

        published_ids.append(candidate["id"])
        save_published_history(HISTORY_FILE, published_ids)
        logger.info("已更新歷史紀錄，累計發布 %d 篇。", len(published_ids))

        if args.git_push:
            commit_and_push_changes(post_path, HISTORY_FILE, str(post_data["title"]))

        set_github_output("published", "true")
        try:
            set_github_output("post_path", str(post_path.relative_to(REPO_ROOT)))
        except ValueError:
            set_github_output("post_path", str(post_path))
        logger.info("全自動研究與發文流程完成。")
        return 0

    except Exception as exc:  # noqa: BLE001 - 排程工作需要完整記錄錯誤
        logger.exception("執行過程中發生錯誤：%s", exc)
        set_github_output("published", "false")
        return 1


if __name__ == "__main__":
    sys.exit(main())
