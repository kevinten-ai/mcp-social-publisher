# mcp-social-publisher

<p align="center">
  <a href="https://opensource.org/licenses/MIT"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10+-blue.svg" alt="Python 3.10+"></a>
  <a href="https://modelcontextprotocol.io/"><img src="https://img.shields.io/badge/MCP-compatible-green.svg" alt="MCP"></a>
  <img src="https://img.shields.io/badge/version-0.1.0-blue.svg" alt="Version 0.1.0">
</p>

<p align="center">
  <strong>Multi-platform social media content publishing MCP server.</strong><br>
  Publish to X/Twitter, Weibo, Bilibili, and Xiaohongshu from your AI assistant.<br>
  Works with Claude Code, Claude Desktop, Cursor, and any MCP-compatible client.
</p>

<p align="center">
  <a href="README_CN.md">中文文档</a>
</p>

> [!IMPORTANT]
> The local Codex profile is read-only by default:
>
> ```bash
> codex-mcp run social -- --cd /path/to/project
> ```
>
> It exposes only `list_platforms` and `preview_content`. Direct publishing requires a separately authorized session with both provider credentials and `SOCIAL_ENABLE_PUBLISH=1`; credentials alone never expose or enable `publish`.

## Features

- **4 platforms** — X/Twitter, Weibo, Bilibili, Xiaohongshu
- **Explicit opt-in publishing** — X, Weibo, and Bilibili publishing stays disabled unless `SOCIAL_ENABLE_PUBLISH=1`
- **Manual posting support** — Xiaohongshu generates formatted content for manual posting (no public API)
- **Content preview** — `preview_content` formats content per platform conventions without needing API access
- **Platform-aware formatting** — hashtag styles, character limits, and media rules per platform
- **Provider registry pattern** — easy to add new platforms
- **Bounded previews and media** — constrained text/tag inputs; PNG/JPEG/WebP uploads up to 5 MiB

## How It Works

```
User Prompt -> AI Assistant (Claude / Cursor) -> MCP Server -> Platform API
                                                     |
                                           publish() -> post URL
                                           preview_content() -> formatted text
```

By default the server only lists platforms and previews formatted content. In an explicitly authorized publishing session, platforms with direct APIs post immediately and return a URL. Platforms without public APIs generate formatted content for manual posting.

## Supported Platforms

| Platform | Direct Publish | Images | Video | Auth | Env Vars |
|---|---|---|---|---|---|
| **X (Twitter)** | Yes | Yes (up to 4) | No | Bearer Token | `X_BEARER_TOKEN` |
| **Weibo (微博)** | Yes | Yes (1 image) | No | Access Token | `WEIBO_ACCESS_TOKEN` |
| **Bilibili (哔哩哔哩)** | Yes (articles) | No | No | Cookie Auth | `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT` |
| **Xiaohongshu (小红书)** | No (manual) | Manual | Manual | None needed | — |

### Platform Details

#### X (Twitter) — Direct Publish
- Posts tweets via X API v2 (`POST /2/tweets`)
- Uploads images via media upload endpoint (`/1.1/media/upload.json`)
- 280 character limit; auto-truncates with "..."
- Up to 4 images per tweet
- Hashtags: `#tag` format

#### Weibo (微博) — Direct Publish
- Posts via Weibo Open API
- Supports text + single image upload
- 2000 character limit
- Hashtags: `#tag#` format (double hash, Weibo convention)
- Requires OAuth access token (expires periodically)

#### Bilibili (哔哩哔哩) — Direct Publish (Articles)
- Publishes text articles (专栏) via Bilibili API
- 40 character title limit
- Content converted to HTML
- Cookie-based auth (SESSDATA + bili_jct) — tokens expire, re-extract from browser
- Video upload not supported via this tool (use Bilibili Creator Studio)

#### Xiaohongshu (小红书) — Manual Posting Only
- **No public API exists** for content publishing
- Generates formatted content optimized for Xiaohongshu's style
- Provides image/video preparation guidance (3:4 aspect ratio recommended)
- Includes step-by-step manual posting instructions
- Title limit: 20 characters
- Always available — no API keys needed

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/kevinten-ai/mcp-social-publisher.git
cd mcp-social-publisher
uv sync
```

### 2. Configure MCP

Only configure the platforms you want to use. Xiaohongshu works without any API keys.

<details>
<summary><b>Claude Code compatibility</b></summary>

```bash
# Safe default: list and preview only, no keys needed
claude mcp add -s user mcp-social-publisher \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher

# Explicitly authorized X publishing session
claude mcp add -s user mcp-social-publisher \
  --env SOCIAL_ENABLE_PUBLISH=1 \
  --env X_BEARER_TOKEN=your_token \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher

# Full (all platforms)
claude mcp add -s user mcp-social-publisher \
  --env SOCIAL_ENABLE_PUBLISH=1 \
  --env X_BEARER_TOKEN=your_token \
  --env WEIBO_ACCESS_TOKEN=your_token \
  --env BILIBILI_SESSDATA=your_sessdata \
  --env BILIBILI_BILI_JCT=your_bili_jct \
  -- uv --directory /path/to/mcp-social-publisher run social-publisher
```

</details>

<details>
<summary><b>Claude Desktop / Cursor (JSON config)</b></summary>

```json
{
  "mcpServers": {
    "mcp-social-publisher": {
      "command": "uv",
      "args": ["--directory", "/path/to/mcp-social-publisher", "run", "social-publisher"],
      "env": {
        "SOCIAL_ENABLE_PUBLISH": "1",
        "X_BEARER_TOKEN": "your_token",
        "WEIBO_ACCESS_TOKEN": "your_token",
        "BILIBILI_SESSDATA": "your_sessdata",
        "BILIBILI_BILI_JCT": "your_bili_jct"
      }
    }
  }
}
```

</details>

### 3. Use it

Ask your AI assistant:

```
"Publish a post about my new project to X with tags #opensource #ai"
```

```
"Preview how this content would look on Xiaohongshu"
```

```
"List my configured publishing platforms"
```

## Tools

The default surface has 2 read-only tools. A third tool appears only when `SOCIAL_ENABLE_PUBLISH=1`.

### publish
Side-effecting tool, hidden and rejected by default. Publish content only in an explicitly authorized session.
- **platform** (required): `xiaohongshu`, `bilibili`, `x`, `weibo`
- **title** (required): Post title
- **content** (required): Post body text
- **image_paths** (optional): Up to 4 local PNG/JPEG/WebP files, each at most 5 MiB
- **video_path** (optional): Local video file path
- **tags** (optional): List of hashtags/topic tags

### list_platforms
List all configured publishing platforms with their status, capabilities, and auth info.

### preview_content
Format content for a specific platform without publishing (dry run). Works even for unconfigured platforms — no API keys needed.
- **platform** (required): `xiaohongshu`, `bilibili`, `x`, `weibo`
- **title** (required): Post title
- **content** (required): Post body text
- **tags** (optional): List of hashtags/topic tags

## API Key / Auth Setup

<details>
<summary><b>1. X (Twitter) — Bearer Token</b></summary>

| Item | Detail |
|---|---|
| Platform | X Developer Portal |
| URL | https://developer.x.com |
| Free Tier | Free tier: 1,500 tweets/month (write) |
| Env Var | `X_BEARER_TOKEN` |

**Steps:**
1. Apply for a developer account at https://developer.x.com
2. Create a Project and App
3. Generate a Bearer Token (or use OAuth 2.0 User Context for tweet posting)
4. Copy the token

> Note: The free tier allows 1,500 tweet creates per month. Media upload requires elevated access.

</details>

<details>
<summary><b>2. Weibo (微博) — Access Token</b></summary>

| Item | Detail |
|---|---|
| Platform | Weibo Open Platform |
| URL | https://open.weibo.com |
| Free Tier | Free with approved app |
| Env Var | `WEIBO_ACCESS_TOKEN` |

**Steps:**
1. Register at https://open.weibo.com
2. Create an application
3. Get OAuth2 access token via authorization flow
4. Access tokens expire — refresh as needed

> Note: Weibo access tokens typically expire after a few days. Use the OAuth2 refresh flow or re-authorize.

</details>

<details>
<summary><b>3. Bilibili (哔哩哔哩) — Cookie Auth</b></summary>

| Item | Detail |
|---|---|
| Platform | Bilibili |
| URL | https://www.bilibili.com |
| Free Tier | Free |
| Env Vars | `BILIBILI_SESSDATA`, `BILIBILI_BILI_JCT` |

**Steps:**
1. Log in to https://www.bilibili.com in your browser
2. Open DevTools (F12) > Application > Cookies
3. Copy `SESSDATA` and `bili_jct` values
4. These expire when you log out or after extended periods

> Note: Cookie-based auth is unofficial. Tokens expire when you log out of the browser session.

</details>

<details>
<summary><b>4. Xiaohongshu (小红书) — No Auth Needed</b></summary>

| Item | Detail |
|---|---|
| Platform | Xiaohongshu |
| URL | https://www.xiaohongshu.com |
| Auth | None required |
| Env Vars | — |

Xiaohongshu has **no public API** for content publishing. This provider:
- Formats content optimized for Xiaohongshu's style
- Provides image/video preparation guidance
- Gives step-by-step manual posting instructions

No setup needed — always available.

</details>

## Environment Variables

| Variable | Platform | Required |
|---|---|---|
| `SOCIAL_ENABLE_PUBLISH` | All | Set to `1` only for an explicitly authorized publishing session |
| `X_BEARER_TOKEN` | X (Twitter) | For X publishing |
| `WEIBO_ACCESS_TOKEN` | Weibo | For Weibo publishing |
| `BILIBILI_SESSDATA` | Bilibili | For Bilibili publishing |
| `BILIBILI_BILI_JCT` | Bilibili | For Bilibili publishing |

> Xiaohongshu requires no environment variables — it is always available for content formatting and manual posting guidance.

## Troubleshooting

### Common Errors

| Error | Root Cause | Solution |
|---|---|---|
| `Platform 'xxx' is not configured` | Missing API keys | Set required env vars for that platform |
| `Invalid platform` | Typo in platform name | Use one of: `xiaohongshu`, `bilibili`, `x`, `weibo` |

### Platform-Specific Errors

| Error | Platform | Solution |
|---|---|---|
| `401 Unauthorized` | X | Check `X_BEARER_TOKEN` is valid and has write permissions |
| `403 Forbidden` | X | App may need elevated access for media upload |
| `error_code: 21332` | Weibo | Access token expired — re-authorize |
| `code: -101` | Bilibili | Cookie expired — re-extract SESSDATA and bili_jct from browser |
| `code: -111` | Bilibili | CSRF token (bili_jct) mismatch — re-extract from browser |

### Auth Expiration

| Platform | Token Lifetime | Refresh Method |
|---|---|---|
| X | Long-lived (Bearer) | Regenerate in Developer Portal |
| Weibo | Days (OAuth2) | Re-authorize or use refresh token |
| Bilibili | Session-based | Re-extract cookies from browser |
| Xiaohongshu | N/A | No auth needed |

## Project Structure

```
src/social_publisher/
├── __init__.py
├── __main__.py
├── server.py              # MCP server + tool handlers
└── platforms/
    ├── __init__.py        # BasePlatform abstract class + registry
    ├── x_platform.py      # X/Twitter (API v2, direct publish)
    ├── weibo.py           # Weibo (Open API, direct publish)
    ├── xiaohongshu.py     # Xiaohongshu (manual posting, no API)
    └── bilibili.py        # Bilibili (article API, cookie auth)
```

### Adding a New Platform

1. Create `src/social_publisher/platforms/your_platform.py`
2. Implement `BasePlatform` (properties: `name`, `display_name`, `description`, `supports_direct_publish`, `supports_images`, `supports_video`, `env_vars`; methods: `publish()`, `preview()`)
3. Register in `server.py:_init_platforms()` with env var check
4. Add platform name to `VALID_PLATFORMS` list in `server.py`
5. Platform appears automatically in `list_platforms`, `publish`, and `preview_content` tools

## Local Development

```bash
git clone https://github.com/kevinten-ai/mcp-social-publisher.git
cd mcp-social-publisher
uv sync

# Run directly
uv run social-publisher

# Debug with MCP Inspector
npx @modelcontextprotocol/inspector uv --directory . run social-publisher
```

## Related Projects

- [mcp-video-gen](https://github.com/kevinten-ai/mcp-video-gen) — AI video generation MCP server
- [mcp-image-gen](https://github.com/kevinten-ai/mcp-image-gen) — AI image generation MCP server
- [mcp-3d-gen](https://github.com/kevinten-ai/mcp-3d-gen) — AI 3D model generation MCP server

## License

MIT — see [LICENSE](LICENSE) for details.
