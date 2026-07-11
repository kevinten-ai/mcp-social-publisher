from __future__ import annotations
import asyncio
import os

from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio

from .platforms import (
    register_platform,
    list_platforms as get_all_platforms,
)
from .platforms.x_platform import XProvider
from .platforms.xquik import XquikProvider
from .platforms.weibo import WeiboProvider
from .platforms.xiaohongshu import XiaohongshuProvider
from .platforms.bilibili import BilibiliProvider


server = Server("mcp-social-publisher")

# Xiaohongshu is always registered (no API key needed — manual posting)
_ALWAYS_REGISTER_MANUAL = True


def _init_platforms() -> None:
    """Register platforms based on available environment variables."""
    # X (Twitter) through Xquik or the direct provider
    xquik_key = os.getenv("XQUIK_API_KEY", "")
    xquik_account = os.getenv("XQUIK_ACCOUNT", "")
    x_token = os.getenv("X_BEARER_TOKEN", "")
    if xquik_key and xquik_account:
        register_platform(XquikProvider(xquik_key, xquik_account))
    elif x_token:
        register_platform(XProvider(x_token))

    # Weibo — requires access token
    weibo_token = os.getenv("WEIBO_ACCESS_TOKEN", "")
    if weibo_token:
        register_platform(WeiboProvider(weibo_token))

    # Bilibili — requires cookie auth
    bili_sessdata = os.getenv("BILIBILI_SESSDATA", "")
    bili_jct = os.getenv("BILIBILI_BILI_JCT", "")
    if bili_sessdata and bili_jct:
        register_platform(BilibiliProvider(bili_sessdata, bili_jct))

    # Xiaohongshu — always registered (no API, manual posting only)
    if _ALWAYS_REGISTER_MANUAL:
        register_platform(XiaohongshuProvider())


_init_platforms()

VALID_PLATFORMS = ["xiaohongshu", "bilibili", "x", "weibo"]


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    platforms = get_all_platforms()

    # Build platform status for description
    configured = []
    for name in VALID_PLATFORMS:
        p = platforms.get(name)
        if p:
            mode = "direct" if p.supports_direct_publish else "manual"
            configured.append(f"{name} ({mode})")
        else:
            configured.append(f"{name} (not configured)")

    status_str = ", ".join(configured)

    tools = [
        types.Tool(
            name="publish",
            description=f"Publish content to a social media platform. Configured: {status_str}.",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": f"Target platform: {', '.join(VALID_PLATFORMS)}",
                        "enum": VALID_PLATFORMS,
                    },
                    "title": {
                        "type": "string",
                        "description": "Post title",
                    },
                    "content": {
                        "type": "string",
                        "description": "Post content / body text",
                    },
                    "image_paths": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of local image file paths to attach",
                    },
                    "video_path": {
                        "type": "string",
                        "description": "Optional local video file path to attach",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of hashtags/topic tags",
                    },
                },
                "required": ["platform", "title", "content"],
            },
        ),
        types.Tool(
            name="list_platforms",
            description="List all configured social media publishing platforms and their status.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        types.Tool(
            name="preview_content",
            description="Format content for a specific platform without publishing (dry run). Shows how the post would appear and platform-specific formatting tips.",
            inputSchema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": f"Target platform: {', '.join(VALID_PLATFORMS)}",
                        "enum": VALID_PLATFORMS,
                    },
                    "title": {
                        "type": "string",
                        "description": "Post title",
                    },
                    "content": {
                        "type": "string",
                        "description": "Post content / body text",
                    },
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Optional list of hashtags/topic tags",
                    },
                },
                "required": ["platform", "title", "content"],
            },
        ),
    ]

    return tools


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent]:
    if not arguments:
        arguments = {}

    if name == "list_platforms":
        platforms = get_all_platforms()
        lines = ["**Configured Platforms:**\n"]

        for platform_name in VALID_PLATFORMS:
            p = platforms.get(platform_name)
            if p:
                info = p.get_info()
                mode = "Direct Publish" if info.supports_direct_publish else "Manual Posting Only"
                media = []
                if info.supports_images:
                    media.append("images")
                if info.supports_video:
                    media.append("video")
                media_str = ", ".join(media) if media else "text only"

                lines.append(f"  **{info.display_name}** [{mode}]")
                lines.append(f"    {info.description}")
                lines.append(f"    Media: {media_str}")
                if info.env_vars:
                    lines.append(f"    Env: {', '.join(info.env_vars)}")
                lines.append("    Status: ready")
                lines.append("")
            else:
                lines.append(f"  **{platform_name}** [Not Configured]")
                lines.append("    Set required environment variables to enable.")
                lines.append("")

        return [types.TextContent(type="text", text="\n".join(lines))]

    if name == "preview_content":
        platform_name = arguments.get("platform")
        title = arguments.get("title", "")
        content = arguments.get("content", "")
        tags = arguments.get("tags")

        if not platform_name:
            return [types.TextContent(type="text", text="Missing platform parameter")]
        if platform_name not in VALID_PLATFORMS:
            return [types.TextContent(type="text", text=f"Invalid platform: {platform_name}. Valid: {', '.join(VALID_PLATFORMS)}")]

        platforms = get_all_platforms()
        p = platforms.get(platform_name)

        if not p:
            # For unconfigured platforms, use a temporary instance for preview
            # (preview doesn't need API keys)
            if platform_name == "x":
                p = XProvider("")
            elif platform_name == "weibo":
                p = WeiboProvider("")
            elif platform_name == "xiaohongshu":
                p = XiaohongshuProvider()
            elif platform_name == "bilibili":
                p = BilibiliProvider("", "")
            else:
                return [types.TextContent(type="text", text=f"Unknown platform: {platform_name}")]

        preview_text = p.preview(title, content, tags)
        return [types.TextContent(type="text", text=preview_text)]

    if name == "publish":
        platform_name = arguments.get("platform")
        title = arguments.get("title", "")
        content = arguments.get("content", "")
        image_paths = arguments.get("image_paths")
        video_path = arguments.get("video_path")
        tags = arguments.get("tags")

        if not platform_name:
            return [types.TextContent(type="text", text="Missing platform parameter")]
        if not title:
            return [types.TextContent(type="text", text="Missing title parameter")]
        if not content:
            return [types.TextContent(type="text", text="Missing content parameter")]
        if platform_name not in VALID_PLATFORMS:
            return [types.TextContent(type="text", text=f"Invalid platform: {platform_name}. Valid: {', '.join(VALID_PLATFORMS)}")]

        platforms = get_all_platforms()
        p = platforms.get(platform_name)

        if not p:
            return [types.TextContent(
                type="text",
                text=f"Platform '{platform_name}' is not configured. Set the required environment variables.\n\n"
                     f"Tip: You can still use `preview_content` to format content for manual posting.",
            )]

        result = await p.publish(
            title=title,
            content=content,
            image_paths=image_paths,
            video_path=video_path,
            tags=tags,
        )

        if result.status == "success":
            parts = [f"Published to **{p.display_name}** successfully!"]
            if result.post_url:
                parts.append(f"URL: {result.post_url}")
            if result.post_id:
                parts.append(f"Post ID: {result.post_id}")
            if result.message:
                parts.append(result.message)
            return [types.TextContent(type="text", text="\n".join(parts))]

        elif result.status == "manual":
            parts = [
                f"**{p.display_name}** does not support direct publishing.",
                "Formatted content for manual posting:",
                "",
            ]
            if result.message:
                parts.append(result.message)
            return [types.TextContent(type="text", text="\n".join(parts))]

        else:
            return [types.TextContent(type="text", text=f"Publish failed: {result.error}")]

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="mcp-social-publisher",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
