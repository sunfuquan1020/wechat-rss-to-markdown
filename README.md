# 公众号文章自动转 Markdown

每天自动把指定微信公众号的新文章下载成 Markdown 文件。

微信公众号没有官方 API，本项目用 [wewe-rss](https://github.com/cooderl/wewe-rss) 把公众号变成标准 RSS（开启 `FEED_MODE=fulltext` 后正文直接进 RSS），再用一个 Python 脚本把 RSS 里的文章转成带 YAML frontmatter 的 `.md`，并支持图片本地化与按链接去重。

```
微信公众号 → 微信读书账号(wewe-rss 先输 auth code 进后台, 再微信扫码绑定)
         → wewe-rss(定时抓 RSS, fulltext)
         → wechat_rss_to_md.py(RSS→Markdown) → ./wechat_md/*.md
```

## 特性

- 一键起服务：`docker compose up -d` 即可运行 wewe-rss（SQLite 版，数据持久化）
- 正文进 RSS：默认 `FEED_MODE=fulltext`，转出的 md 含完整文章，不只摘要
- 图片本地化：自动把微信远程图片下载到本地 `images/`，规避日后防盗链失效
- 去重：用 `.state.txt` 记录已下载链接，定时跑不会重复保存
- 容易自动化：脚本读环境变量，配合 cron 或 WorkBuddy 定时任务即可每天运行

## 快速开始

### 1. 启动 wewe-rss

```bash
cp .env.example .env        # 可改 AUTH_CODE
docker compose up -d
```

打开 http://localhost:4000 。

### 2. 登录（v2.6.1 分两层，别在第一步找二维码）

- **第一层 · 进后台**：首页是一个 `AuthCode` 文字输入框（不是二维码），填入 `.env` 里的 `AUTH_CODE`（默认 `123567`）并点「确认」。
- **第二层 · 绑定微信读书**：后台左侧「账号管理」→「添加读书账号」→ 这时弹出的二维码用**手机微信**扫 → 手机点「确认登录」。

> 二维码内容来自外部中继 `weread.111965.xyz`，容器需能联网。

### 3. 添加要订阅的公众号

后台左侧「公众号源」→「添加」→ 粘贴公众号文章分享链接（手机微信打开该号任意文章 → 右上角 `…` → 复制链接）。

添加成功后，在「公众号源」列表点开该源，地址栏形如 `http://localhost:4000/feeds/MP_WXS_xxxx.rss`，其中 `xxxx` 即 feedId。

### 4. 运行转换脚本

```bash
pip install -r requirements.txt

# 把 feedId 填进环境变量（或直接在脚本顶部 CONFIG 改 RSS_URL）
export RSS_URL="http://127.0.0.1:4000/feeds/MP_WXS_你的feedId.rss"
python3 wechat_rss_to_md.py
```

看到 `完成，本次新增 N 篇`，且生成 `wechat_md/标题/article.md` 即成功。

## 配置

脚本支持以下环境变量（`.env.example` 可参考）：

| 变量 | 默认 | 说明 |
|------|------|------|
| `RSS_URL` | `http://127.0.0.1:4000/feeds/MP_WXS_xxxx.rss` | wewe-rss 生成的 feed 地址 |
| `AUTH_CODE` | 空 | 仅当 wewe-rss 启用 AUTH_CODE 且 `/feeds` 要求鉴权时填写 |
| `OUT_DIR` | `./wechat_md` | Markdown 输出根目录 |
| `SAVE_IMAGES` | `True` | 是否把图片下载到本地（`True`/`False`） |

## 每天自动运行

**方式 A · 本机 cron（mac / linux）**

```bash
0 7 * * * cd /path/to/this-repo && /usr/bin/python3 wechat_rss_to_md.py >> run.log 2>&1
```

**方式 B · WorkBuddy 定时任务**

建一个每日定时任务，命令同上即可（需保证 wewe-rss 容器常驻运行）。

## 常见问题

- **首页没有二维码 / 只有 AuthCode 输入框**：正常。v2.6.1 进后台靠 auth code 文字登录，二维码只在「账号管理 → 添加读书账号」时出现。
- **「添加读书账号」后二维码空白**：刷新重试；持续空白多为中继临时不可用，稍等或重启容器。
- **脚本报 401**：若 wewe-rss 设了 `AUTH_CODE`，把脚本 `AUTH_CODE`（或环境变量）填上相同值。
- **RSS 只有摘要没正文**：确认 wewe-rss 启动带了 `FEED_MODE=fulltext`（docker-compose 已默认开启）。
- **微信读书账号被「关小黑屋」**：添加太频繁触发，等一天自动恢复，建议一次加 1–2 个号。

## 文件结构

```
.
├── docker-compose.yml      # wewe-rss 一键部署
├── wechat_rss_to_md.py     # RSS -> Markdown 转换脚本
├── requirements.txt        # Python 依赖
├── .env.example            # 配置样例
└── README.md
```

## 免责声明

本项目仅用于个人学习与信息归档。请遵守微信公众号相关平台规则，勿用于批量爬取、商业分发或侵犯他人权益的行为。
