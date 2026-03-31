"""Xiaohongshu (小红书) platform provider — stub/manual posting only.

Xiaohongshu does NOT have a public API for content publishing.
This provider generates formatted content that users can manually paste
into the Xiaohongshu app or web editor.
"""

from __future__ import annotations
from . import BasePlatform, PublishResult


class XiaohongshuProvider(BasePlatform):
    @property
    def name(self) -> str:
        return "xiaohongshu"

    @property
    def display_name(self) -> str:
        return "Xiaohongshu (小红书)"

    @property
    def description(self) -> str:
        return (
            "Xiaohongshu — NO public API. Generates formatted content for manual posting. "
            "Optimized for Xiaohongshu's style: emoji-rich titles, structured content, topic tags."
        )

    @property
    def supports_direct_publish(self) -> bool:
        return False

    @property
    def supports_images(self) -> bool:
        return True  # Supports images via manual upload guidance

    @property
    def supports_video(self) -> bool:
        return True  # Supports video via manual upload guidance

    @property
    def env_vars(self) -> list[str]:
        return []  # No env vars needed — manual posting only

    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        # Cannot publish directly — return formatted content for manual posting
        formatted = self.preview(title, content, tags)

        parts = [formatted]

        if image_paths:
            parts.append("")
            parts.append("--- Images to upload manually ---")
            for i, path in enumerate(image_paths, 1):
                parts.append(f"  {i}. {path}")
            parts.append("")
            parts.append(
                "Tip: Xiaohongshu recommends 3:4 aspect ratio images. "
                "Use 1080x1440px for best quality."
            )

        if video_path:
            parts.append("")
            parts.append(f"--- Video to upload manually ---")
            parts.append(f"  {video_path}")
            parts.append("")
            parts.append(
                "Tip: Xiaohongshu supports videos up to 15 minutes. "
                "Recommended: 1080x1440 (3:4) or 1080x1920 (9:16)."
            )

        parts.append("")
        parts.append("--- How to post on Xiaohongshu ---")
        parts.append("1. Open Xiaohongshu app or https://creator.xiaohongshu.com")
        parts.append("2. Tap '+' to create a new post")
        parts.append("3. Upload your images/video")
        parts.append("4. Copy the title and content above into the editor")
        parts.append("5. Add topic tags at the bottom")
        parts.append("6. Tap 'Publish'")

        return PublishResult(
            status="manual",
            message="\n".join(parts),
        )

    def preview(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        # Xiaohongshu titles are limited to 20 characters and often use emojis
        xhs_title = title[:20] if title else ""

        # Xiaohongshu content style: short paragraphs, emoji bullets
        lines = [
            "=== Xiaohongshu (小红书) Preview ===",
            "",
            f"Title: {xhs_title}",
            f"  ({len(xhs_title)}/20 characters)",
            "",
            "--- Content ---",
            content,
        ]

        if tags:
            lines.append("")
            lines.append("--- Topic Tags ---")
            # Xiaohongshu uses #tag format with topic links
            xhs_tags = " ".join(f"#{t.lstrip('#')}" for t in tags)
            lines.append(xhs_tags)

        lines.append("")
        lines.append("--- Xiaohongshu Formatting Tips ---")
        lines.append("- Keep title under 20 characters, use emojis to attract attention")
        lines.append("- Use short paragraphs with emoji bullets")
        lines.append("- Add 3-5 topic tags for discoverability")
        lines.append("- First image is the cover — make it eye-catching")
        lines.append("- Recommended image ratio: 3:4 (1080x1440)")
        lines.append("")
        lines.append("Note: Xiaohongshu has no public API. Copy this content and post manually.")

        return "\n".join(lines)
