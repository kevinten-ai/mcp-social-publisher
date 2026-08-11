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
from .platforms.weibo import WeiboProvider
from .platforms.xiaohongshu import XiaohongshuProvider
from .platforms.bilibili import BilibiliProvider
from .media import MAX_PATH_CHARS


server = Server("mcp-social-publisher")

# Xiaohongshu is always registered (no API key needed — manual posting)
_ALWAYS_REGISTER_MANUAL = True


def _init_platforms() -> None:
    """Register platforms based on available environment variables."""
    # X (Twitter) — requires bearer token
    x_token = os.getenv("X_BEARER_TOKEN", "")
    if x_token:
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
MAX_PLATFORM_CHARS = 64
MAX_TITLE_CHARS = 300
MAX_CONTENT_CHARS = 20_000
MAX_TAG_CHARS = 64
MAX_TAGS = 30
MAX_IMAGES = 4
MAX_ERROR_CHARS = 4_096


def _publishing_enabled() -> bool:
    return os.getenv("SOCIAL_ENABLE_PUBLISH", "").strip().lower() in {
        "1",
        "true",
        "yes",
    }


def _validate_post_arguments(arguments: dict, *, include_media: bool) -> str | None:
    for key, max_chars in (
        ("title", MAX_TITLE_CHARS),
        ("content", MAX_CONTENT_CHARS),
    ):
        value = arguments.get(key)
        if not isinstance(value, str) or not value.strip():
            return f"Missing {key} parameter"
        if len(value) > max_chars:
            return f"{key} exceeds maximum length"

    tags = arguments.get("tags")
    if tags is not None:
        if not isinstance(tags, list) or len(tags) > MAX_TAGS:
            return f"tags must contain at most {MAX_TAGS} items"
        if any(
            not isinstance(tag, str) or not tag or len(tag) > MAX_TAG_CHARS
            for tag in tags
        ):
            return "Each tag must be a bounded non-empty string"

    if include_media:
        image_paths = arguments.get("image_paths")
        if image_paths is not None:
            if not isinstance(image_paths, list) or len(image_paths) > MAX_IMAGES:
                return f"image_paths must contain at most {MAX_IMAGES} items"
            if any(
                not isinstance(path, str) or not path or len(path) > MAX_PATH_CHARS
                for path in image_paths
            ):
                return "Each image path must be a bounded non-empty string"
        video_path = arguments.get("video_path")
        if video_path is not None and (
            not isinstance(video_path, str)
            or not video_path
            or len(video_path) > MAX_PATH_CHARS
        ):
            return "video_path must be a bounded non-empty string"
    return None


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
                        "minLength": 1,
                        "maxLength": MAX_PLATFORM_CHARS,
                    },
                    "title": {
                        "type": "string",
                        "description": "Post title",
                        "minLength": 1,
                        "maxLength": MAX_TITLE_CHARS,
                    },
                    "content": {
                        "type": "string",
                        "description": "Post content / body text",
                        "minLength": 1,
                        "maxLength": MAX_CONTENT_CHARS,
                    },
                    "image_paths": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": MAX_PATH_CHARS,
                        },
                        "maxItems": MAX_IMAGES,
                        "description": "Optional list of local image file paths to attach",
                    },
                    "video_path": {
                        "type": "string",
                        "description": "Optional local video file path to attach",
                        "minLength": 1,
                        "maxLength": MAX_PATH_CHARS,
                    },
                    "tags": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": MAX_TAG_CHARS,
                        },
                        "maxItems": MAX_TAGS,
                        "description": "Optional list of hashtags/topic tags",
                    },
                },
                "required": ["platform", "title", "content"],
                "additionalProperties": False,
            },
        ),
        types.Tool(
            name="list_platforms",
            description="List all configured social media publishing platforms and their status.",
            inputSchema={
                "type": "object",
                "properties": {},
                "additionalProperties": False,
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
                        "minLength": 1,
                        "maxLength": MAX_PLATFORM_CHARS,
                    },
                    "title": {
                        "type": "string",
                        "description": "Post title",
                        "minLength": 1,
                        "maxLength": MAX_TITLE_CHARS,
                    },
                    "content": {
                        "type": "string",
                        "description": "Post content / body text",
                        "minLength": 1,
                        "maxLength": MAX_CONTENT_CHARS,
                    },
                    "tags": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "minLength": 1,
                            "maxLength": MAX_TAG_CHARS,
                        },
                        "maxItems": MAX_TAGS,
                        "description": "Optional list of hashtags/topic tags",
                    },
                },
                "required": ["platform", "title", "content"],
                "additionalProperties": False,
            },
        ),
    ]

    if not _publishing_enabled():
        tools = [tool for tool in tools if tool.name != "publish"]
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
                mode = (
                    "Direct Publish"
                    if info.supports_direct_publish
                    else "Manual Posting Only"
                )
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

        if not isinstance(platform_name, str) or not platform_name:
            return [types.TextContent(type="text", text="Missing platform parameter")]
        if (
            len(platform_name) > MAX_PLATFORM_CHARS
            or platform_name not in VALID_PLATFORMS
        ):
            return [
                types.TextContent(
                    type="text",
                    text=f"Invalid platform: {platform_name}. Valid: {', '.join(VALID_PLATFORMS)}",
                )
            ]
        validation_error = _validate_post_arguments(arguments, include_media=False)
        if validation_error:
            return [types.TextContent(type="text", text=validation_error)]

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
                return [
                    types.TextContent(
                        type="text", text=f"Unknown platform: {platform_name}"
                    )
                ]

        preview_text = p.preview(title, content, tags)
        return [types.TextContent(type="text", text=preview_text)]

    if name == "publish":
        if not _publishing_enabled():
            return [
                types.TextContent(
                    type="text",
                    text=(
                        "Publishing is disabled. Set SOCIAL_ENABLE_PUBLISH=1 "
                        "only for an explicitly authorized publishing session."
                    ),
                )
            ]
        platform_name = arguments.get("platform")
        title = arguments.get("title", "")
        content = arguments.get("content", "")
        image_paths = arguments.get("image_paths")
        video_path = arguments.get("video_path")
        tags = arguments.get("tags")

        if not isinstance(platform_name, str) or not platform_name:
            return [types.TextContent(type="text", text="Missing platform parameter")]
        if (
            len(platform_name) > MAX_PLATFORM_CHARS
            or platform_name not in VALID_PLATFORMS
        ):
            return [
                types.TextContent(
                    type="text",
                    text=f"Invalid platform: {platform_name}. Valid: {', '.join(VALID_PLATFORMS)}",
                )
            ]
        validation_error = _validate_post_arguments(arguments, include_media=True)
        if validation_error:
            return [types.TextContent(type="text", text=validation_error)]

        platforms = get_all_platforms()
        p = platforms.get(platform_name)

        if not p:
            return [
                types.TextContent(
                    type="text",
                    text=f"Platform '{platform_name}' is not configured. Set the required environment variables.\n\n"
                    f"Tip: You can still use `preview_content` to format content for manual posting.",
                )
            ]

        try:
            result = await p.publish(
                title=title,
                content=content,
                image_paths=image_paths,
                video_path=video_path,
                tags=tags,
            )
        except Exception as exc:
            return [
                types.TextContent(
                    type="text",
                    text=f"Publish failed: {type(exc).__name__}",
                )
            ]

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
            error = str(result.error)[:MAX_ERROR_CHARS]
            return [types.TextContent(type="text", text=f"Publish failed: {error}")]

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
