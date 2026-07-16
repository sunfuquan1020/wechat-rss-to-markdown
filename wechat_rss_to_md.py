#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
公众号 RSS -> Markdown 自动下载脚本
配合 wewe-rss (https://github.com/cooderl/wewe-rss) 使用

前置依赖：
    pip install -r requirements.txt

工作原理：
    wewe-rss 把微信公众号变成标准 RSS（可开启 fulltext 输出正文），
    本脚本定时读取该 RSS，把每篇新文章转换为带 frontmatter 的 .md 文件。
    已下载的文章用 .state.txt 去重，不会重复保存。

配置（可用环境变量覆盖，见 .env.example）：
    RSS_URL      wewe-rss 生成的 feed 地址，例如
                 http://127.0.0.1:4000/feeds/MP_WXS_xxxx.rss
                 （想拿到正文，请让 wewe-rss 开启 FEED_MODE=fulltext）
    AUTH_CODE    若 wewe-rss 设置了 AUTH_CODE 才需要填
    OUT_DIR      markdown 输出根目录
    SAVE_IMAGES  是否把图片下载到本地（避免微信防盗链日后失效），True/False
"""
import os
import sys
import re
import hashlib

import feedparser
import requests
from markdownify import markdownify as md

# -------------------- CONFIG（环境变量可覆盖） --------------------
RSS_URL     = os.getenv("RSS_URL", "http://127.0.0.1:4000/feeds/MP_WXS_xxxx.rss")
AUTH_CODE   = os.getenv("AUTH_CODE", "")                # 留空即可，除非接口要求鉴权
OUT_DIR     = os.getenv("OUT_DIR", "./wechat_md")       # 输出目录
SAVE_IMAGES = os.getenv("SAVE_IMAGES", "True").lower() in ("1", "true", "yes", "on")
STATE_FILE  = os.path.join(OUT_DIR, ".state.txt")
# ----------------------------------------------------------------


def auth_header():
    return {"Authorization": AUTH_CODE} if AUTH_CODE else {}


def load_state():
    if not os.path.exists(STATE_FILE):
        return set()
    with open(STATE_FILE, encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def save_state(seen):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted(seen)))


def safe_name(s, maxlen=60):
    for c in '/\\:*?"<>|':
        s = s.replace(c, "_")
    return (s[:maxlen].strip() or "untitled")


def download_images(md_text, article_dir):
    """把 Markdown 里的远程微信图片下载到本地 images/ 目录，规避防盗链。"""
    os.makedirs(article_dir, exist_ok=True)

    def repl(m):
        url = m.group(1)
        try:
            r = requests.get(
                url,
                headers={"Referer": "https://mp.weixin.qq.com"},
                timeout=15,
            )
            if r.status_code == 200:
                ct = r.headers.get("Content-Type", "")
                ext = ".jpg"
                if "png" in ct:
                    ext = ".png"
                elif "gif" in ct:
                    ext = ".gif"
                elif "webp" in ct:
                    ext = ".webp"
                fn = hashlib.md5(url.encode()).hexdigest()[:12] + ext
                with open(os.path.join(article_dir, fn), "wb") as img:
                    img.write(r.content)
                return f"![image](images/{fn})"
        except Exception:
            pass
        return m.group(0)

    return re.sub(r"!\[[^\]]*\]\((https?://[^)]+)\)", repl, md_text)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    seen = load_state()

    resp = requests.get(RSS_URL, headers=auth_header(), timeout=20)
    resp.encoding = resp.apparent_encoding or "utf-8"
    feed = feedparser.parse(resp.text)

    if feed.bozo and not feed.entries:
        print("RSS 解析失败：", feed.get("bozo_exception"))
        sys.exit(1)

    new = 0
    for entry in feed.entries:
        link = entry.get("link", "")
        key = hashlib.md5(link.encode()).hexdigest()
        if key in seen:
            continue

        title = entry.get("title", "untitled")
        published = entry.get("published", "")
        author = entry.get("author", "")

        # fulltext 模式下正文在 content；否则退回摘要
        content_html = ""
        if entry.get("content"):
            content_html = entry.content[0].value
        elif entry.get("summary"):
            content_html = entry.summary

        body = md(content_html, heading_style="ATX") if content_html else ""
        if not body.strip():
            print(f"  [跳过·无正文] {title}（请开启 wewe-rss 的 FEED_MODE=fulltext）")
            continue

        adir = os.path.join(OUT_DIR, safe_name(title))
        if SAVE_IMAGES:
            body = download_images(body, os.path.join(adir, "images"))
        os.makedirs(adir, exist_ok=True)

        frontmatter = (
            "---\n"
            f'title: "{title}"\n'
            f'author: "{author}"\n'
            f'date: "{published}"\n'
            f'source: "{link}"\n'
            "category: wechat\n"
            "---\n\n"
        )
        with open(os.path.join(adir, "article.md"), "w", encoding="utf-8") as f:
            f.write(frontmatter + f"# {title}\n\n" + body + "\n")

        seen.add(key)
        new += 1
        print(f"  [已保存] {title}")

    save_state(seen)
    print(f"完成，本次新增 {new} 篇。")


if __name__ == "__main__":
    main()
