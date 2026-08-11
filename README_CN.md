# mcp-social-publisher

<p align="center">
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="https://modelcontextprotocol.io/"><img src="https://img.shields.io/badge/MCP-compatible-green.svg" alt="MCP"></a>
  <img src="https://img.shields.io/badge/version-0.1.0-blue.svg" alt="Version 0.1.0">
</p>

<p align="center">
  <strong>多平台社交媒体内容发布 MCP 服务器。</strong><br>
  通过 AI 助手发布内容到 X/Twitter、微博、B站、小红书。<br>
  支持 Claude Code、Claude Desktop、Cursor 及所有 MCP 兼容客户端。
</p>

<p align="center">
  <a href="README.md">English</a>
</p>

> [!IMPORTANT]
> 本机 Codex 的 `social` profile 默认只读：
>
> ```bash
> codex-mcp run social -- --cd /path/to/project
> ```
>
> 只暴露 `list_platforms` 和 `preview_content`。直接发布必须在单独授权的会话中同时配置 Provider 凭据和 `SOCIAL_ENABLE_PUBLISH=1`；只有凭据不会暴露或启用 `publish`。

## 特性

- **4 个平台** — X/Twitter、微博、B站、小红书
- **显式启用发布** — X、微博和 B站发布默认关闭，只有 `SOCIAL_ENABLE_PUBLISH=1` 才启用
- **手动发布支持** — 小红书生成格式化内容，方便手动发布（无公开 API）
- **内容预览** — `preview_content` 按平台规范格式化内容，无需 API 密钥
- **平台适配格式** — 自动处理标签格式、字数限制、媒体规则
- **Provider 注册模式** — 易于扩展新平台
- **有界预览和媒体** — 限制正文/标签输入；图片仅接受 5 MiB 以内 PNG/JPEG/WebP

## 工作原理

```
用户提示词 -> AI 助手（Claude / Cursor）-> MCP Server -> 平台 API
                                               |
                                     publish() -> 帖子链接
                                     preview_content() -> 格式化文本
```

默认情况下服务器只列出平台并预览格式化内容。仅在明确授权的发布会话中，支持直接 API 的平台才会发帖并返回链接；没有公开 API 的平台生成手动发布内容。

## 支持的平台

| 平台 | 直接发布 | 图片 | 视频 | 认证方式 | 环境变量 |
|---|---|---|---|---|---|
| **X (Twitter)** | 是 | 是（最多4张） | 否 | Bearer Token | `X_BEARER_TOKEN` |
| **微博** | 是 | 是（1张） | 否 | Access Token | `WEIBO_ACCESS_TOKEN` |
| **B站 (哔哩哔哩)** | 是（专栏） | 否 | 否 | Cookie 认证 | `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT` |
| **小红书** | 否（手动） | 手动 | 手动 | 无需认证 | — |

### 平台详情

#### X (Twitter) — 直接发布
- 通过 X API v2 发推（`POST /2/tweets`）
- 通过媒体上传接口上传图片（`/1.1/media/upload.json`）
- 280 字符限制，超出自动截断加 "..."
- 每条推文最多 4 张图片
- 标签格式：`#tag`

#### 微博 — 直接发布
- 通过微博开放 API 发布
- 支持文字 + 单张图片上传
- 2000 字符限制
- 标签格式：`#tag#`（双井号，微博惯例）
- 需要 OAuth 授权令牌（会过期）

#### B站 (哔哩哔哩) — 直接发布（专栏）
- 通过 B站 API 发布文字专栏
- 标题限制 40 字
- 内容转换为 HTML 格式
- Cookie 认证（SESSDATA + bili_jct）— 会过期，需要从浏览器重新提取
- 不支持视频上传（请使用 B站创作中心）

#### 小红书 — 仅手动发布
- **没有公开的内容发布 API**
- 生成符合小红书风格的格式化内容
- 提供图片/视频准备指南（推荐 3:4 比例）
- 包含逐步手动发布说明
- 标题限制 20 字
- 始终可用 — 无需任何 API 密钥

## 快速开始

### 1. 克隆 & 安装

```bash
git clone https://github.com/kevinten-ai/mcp-social-publisher.git
cd mcp-social-publisher
uv sync
```

### 2. 配置 MCP

只需配置你要使用的平台。小红书无需任何 API 密钥即可使用。

<details>
<summary><b>Claude Code 兼容配置</b></summary>

```bash
# 安全默认：只列出和预览，无需密钥
claude mcp add -s user mcp-social-publisher \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher

# 明确授权的 X 发布会话
claude mcp add -s user mcp-social-publisher \
  --env SOCIAL_ENABLE_PUBLISH=1 \
  --env X_BEARER_TOKEN=你的token \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher

# 完整配置（所有平台）
claude mcp add -s user mcp-social-publisher \
  --env SOCIAL_ENABLE_PUBLISH=1 \
  --env X_BEARER_TOKEN=你的token \
  --env WEIBO_ACCESS_TOKEN=你的token \
  --env BILIBILI_SESSDATA=你的sessdata \
  --env BILIBILI_BILI_JCT=你的bili_jct \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher
```

</details>

<details>
<summary><b>Claude Desktop / Cursor（JSON 配置）</b></summary>

```json
{
  "mcpServers": {
    "mcp-social-publisher": {
      "command": "uv",
      "args": ["--directory", "/path/to/mcp-social-publisher", "run", "social-publisher"],
      "env": {
        "SOCIAL_ENABLE_PUBLISH": "1",
        "X_BEARER_TOKEN": "你的token",
        "WEIBO_ACCESS_TOKEN": "你的token",
        "BILIBILI_SESSDATA": "你的sessdata",
        "BILIBILI_BILI_JCT": "你的bili_jct"
      }
    }
  }
}
```

</details>

### 3. 使用

直接告诉 AI 助手：

```
"把我的新项目发到 X 上，加上 #opensource #ai 标签"
```

```
"预览一下这段内容在小红书上的效果"
```

```
"列出我配置好的发布平台"
```

## 工具说明

默认只暴露 2 个只读工具；只有配置 `SOCIAL_ENABLE_PUBLISH=1` 时才出现第三个工具。

### publish
有副作用的工具，默认隐藏且拒绝调用。只能在明确授权的会话中发布。
- **platform**（必填）：`xiaohongshu`、`bilibili`、`x`、`weibo`
- **title**（必填）：帖子标题
- **content**（必填）：帖子正文
- **image_paths**（可选）：最多 4 张本地 PNG/JPEG/WebP，每张不超过 5 MiB
- **video_path**（可选）：本地视频文件路径
- **tags**（可选）：标签列表

### list_platforms
列出所有已配置的发布平台及其状态、能力和认证信息。

### preview_content
按平台规范格式化内容（不实际发布）。即使未配置平台也可使用 — 无需 API 密钥。
- **platform**（必填）：`xiaohongshu`、`bilibili`、`x`、`weibo`
- **title**（必填）：帖子标题
- **content**（必填）：帖子正文
- **tags**（可选）：标签列表

## 认证配置指南

<details>
<summary><b>1. X (Twitter) — Bearer Token</b></summary>

| 项目 | 详情 |
|---|---|
| 平台 | X 开发者门户 |
| URL | https://developer.x.com |
| 免费额度 | 每月 1,500 条推文（写入） |
| 环境变量 | `X_BEARER_TOKEN` |

**步骤：**
1. 在 https://developer.x.com 申请开发者账号
2. 创建 Project 和 App
3. 生成 Bearer Token
4. 复制 token

> 注意：免费版每月限制 1,500 条推文创建。媒体上传需要更高权限。

</details>

<details>
<summary><b>2. 微博 — Access Token</b></summary>

| 项目 | 详情 |
|---|---|
| 平台 | 微博开放平台 |
| URL | https://open.weibo.com |
| 免费额度 | 通过审核后免费 |
| 环境变量 | `WEIBO_ACCESS_TOKEN` |

**步骤：**
1. 在 https://open.weibo.com 注册
2. 创建应用
3. 通过 OAuth2 授权流程获取 access token
4. Token 会过期 — 需定期刷新

> 注意：微博 access token 通常几天后过期。使用 OAuth2 刷新流程或重新授权。

</details>

<details>
<summary><b>3. B站 (哔哩哔哩) — Cookie 认证</b></summary>

| 项目 | 详情 |
|---|---|
| 平台 | 哔哩哔哩 |
| URL | https://www.bilibili.com |
| 免费额度 | 免费 |
| 环境变量 | `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT` |

**步骤：**
1. 在浏览器登录 https://www.bilibili.com
2. 打开开发者工具（F12）> Application > Cookies
3. 复制 `SESSDATA` 和 `bili_jct` 的值
4. 退出登录或长时间后会过期

> 注意：Cookie 认证是非官方方式。退出浏览器会话后 token 会失效。

</details>

<details>
<summary><b>4. 小红书 — 无需认证</b></summary>

| 项目 | 详情 |
|---|---|
| 平台 | 小红书 |
| URL | https://www.xiaohongshu.com |
| 认证 | 无需认证 |
| 环境变量 | — |

小红书**没有公开的内容发布 API**。本 provider：
- 生成符合小红书风格的格式化内容
- 提供图片/视频准备指南
- 给出逐步手动发布说明

无需配置 — 始终可用。

</details>

## 环境变量

| 变量 | 平台 | 说明 |
|---|---|---|
| `SOCIAL_ENABLE_PUBLISH` | 全部 | 仅在明确授权的发布会话中设为 `1` |
| `X_BEARER_TOKEN` | X (Twitter) | 用于 X 发布 |
| `WEIBO_ACCESS_TOKEN` | 微博 | 用于微博发布 |
| `BILIBILI_SESSDATA` | B站 | 用于 B站发布 |
| `BILIBILI_BILI_JCT` | B站 | 用于 B站发布 |

> 小红书无需环境变量 — 始终可用于内容格式化和手动发布指导。

## 常见问题排查

### 通用错误

| 错误 | 根因 | 解决方案 |
|---|---|---|
| `Platform 'xxx' is not configured` | 未设置 API 密钥 | 设置该平台所需的环境变量 |
| `Invalid platform` | 平台名拼写错误 | 使用：`xiaohongshu`、`bilibili`、`x`、`weibo` |

### 平台特定错误

| 错误 | 平台 | 解决方案 |
|---|---|---|
| `401 Unauthorized` | X | 检查 `X_BEARER_TOKEN` 是否有效且有写入权限 |
| `403 Forbidden` | X | 应用可能需要更高权限才能上传媒体 |
| `error_code: 21332` | 微博 | Access token 已过期 — 重新授权 |
| `code: -101` | B站 | Cookie 已过期 — 从浏览器重新提取 SESSDATA 和 bili_jct |
| `code: -111` | B站 | CSRF token (bili_jct) 不匹配 — 从浏览器重新提取 |

### Token 过期时间

| 平台 | Token 有效期 | 刷新方式 |
|---|---|---|
| X | 长期（Bearer） | 在开发者门户重新生成 |
| 微博 | 几天（OAuth2） | 重新授权或使用刷新令牌 |
| B站 | 基于会话 | 从浏览器重新提取 Cookie |
| 小红书 | 不适用 | 无需认证 |

## 项目结构

```
src/social_publisher/
├── __init__.py
├── __main__.py
├── server.py              # MCP 服务器 + 工具定义
└── platforms/
    ├── __init__.py        # BasePlatform 基类 + 注册机制
    ├── x_platform.py      # X/Twitter（API v2，直接发布）
    ├── weibo.py           # 微博（Open API，直接发布）
    ├── xiaohongshu.py     # 小红书（手动发布，无 API）
    └── bilibili.py        # B站（专栏 API，Cookie 认证）
```

### 添加新平台

1. 创建 `src/social_publisher/platforms/your_platform.py`
2. 实现 `BasePlatform`（属性：`name`、`display_name`、`description`、`supports_direct_publish`、`supports_images`、`supports_video`、`env_vars`；方法：`publish()`、`preview()`）
3. 在 `server.py:_init_platforms()` 中注册，通过环境变量控制启用
4. 将平台名添加到 `server.py` 的 `VALID_PLATFORMS` 列表
5. 新平台自动出现在 `list_platforms`、`publish`、`preview_content` 工具中

## 本地开发

```bash
git clone https://github.com/kevinten-ai/mcp-social-publisher.git
cd mcp-social-publisher
uv sync

# 直接运行
uv run social-publisher

# MCP Inspector 调试
npx @modelcontextprotocol/inspector uv --directory . run social-publisher
```

## 相关项目

- [mcp-video-gen](https://github.com/kevinten-ai/mcp-video-gen) — AI 视频生成 MCP 服务器
- [mcp-image-gen](https://github.com/kevinten-ai/mcp-image-gen) — AI 图片生成 MCP 服务器
- [mcp-3d-gen](https://github.com/kevinten-ai/mcp-3d-gen) — AI 3D 模型生成 MCP 服务器

## 许可证

MIT — 详见 [LICENSE](LICENSE)。
