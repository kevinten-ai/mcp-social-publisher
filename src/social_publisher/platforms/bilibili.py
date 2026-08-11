"""Bilibili platform provider — article publishing via Bilibili Open API."""

from __future__ import annotations

import httpx
from . import BasePlatform, PublishResult


# Bilibili article API endpoints
ARTICLE_SUBMIT_URL = "https://api.bilibili.com/x/article/creative/draft/addupdate"
ARTICLE_PUBLISH_URL = "https://member.bilibili.com/x/web/article/add"


class BilibiliProvider(BasePlatform):
    def __init__(self, sessdata: str, bili_jct: str):
        self.sessdata = sessdata
        self.bili_jct = bili_jct

    @property
    def name(self) -> str:
        return "bilibili"

    @property
    def display_name(self) -> str:
        return "Bilibili (哔哩哔哩)"

    @property
    def description(self) -> str:
        return (
            "Bilibili — article publishing via Open API. "
            "Supports text articles (专栏). Cookie-based authentication (SESSDATA + bili_jct)."
        )

    @property
    def supports_direct_publish(self) -> bool:
        return True

    @property
    def supports_images(self) -> bool:
        return False  # Article API does not handle image upload separately

    @property
    def supports_video(self) -> bool:
        return False  # Video upload requires separate complex flow

    @property
    def env_vars(self) -> list[str]:
        return ["BILIBILI_SESSDATA", "BILIBILI_BILI_JCT"]

    def _cookies(self) -> dict[str, str]:
        return {
            "SESSDATA": self.sessdata,
            "bili_jct": self.bili_jct,
        }

    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        # Build article HTML content
        # Bilibili articles use HTML format
        html_content = content.replace("\n", "<br>")

        # Add tags if provided
        tag_str = ""
        if tags:
            tag_str = ",".join(t.lstrip("#") for t in tags)

        body = {
            "title": title[:40],  # Bilibili title limit is ~40 chars
            "content": html_content,
            "category": 0,  # 0 = uncategorized
            "list_id": 0,
            "tid": 4,  # Default category: animation
            "csrf": self.bili_jct,
        }

        if tag_str:
            body["tags"] = tag_str

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    ARTICLE_PUBLISH_URL,
                    cookies=self._cookies(),
                    data=body,
                    headers={
                        "User-Agent": "Mozilla/5.0",
                        "Referer": "https://member.bilibili.com/",
                    },
                    timeout=30.0,
                )
                data = resp.json()

                code = data.get("code", -1)
                if code == 0:
                    article_id = str(data.get("data", {}).get("aid", ""))
                    post_url = (
                        f"https://www.bilibili.com/read/cv{article_id}"
                        if article_id
                        else None
                    )
                    return PublishResult(
                        status="success",
                        post_url=post_url,
                        post_id=article_id,
                        message=f"Bilibili article published successfully. ID: {article_id}",
                    )
                else:
                    error_msg = data.get("message", "") or str(data)
                    return PublishResult(
                        status="failed",
                        error=f"Bilibili API error ({code}): {error_msg}",
                    )
        except Exception as e:
            return PublishResult(
                status="failed",
                error=f"Bilibili publish error: {type(e).__name__}",
            )

    def preview(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        bili_title = title[:40] if title else ""

        lines = [
            "=== Bilibili (哔哩哔哩) Article Preview ===",
            "",
            f"Title: {bili_title}",
            f"  ({len(bili_title)}/40 characters)",
            "",
            "--- Content ---",
            content,
        ]

        if tags:
            lines.append("")
            lines.append("--- Tags ---")
            lines.append(", ".join(t.lstrip("#") for t in tags))

        lines.append("")
        lines.append("--- Bilibili Notes ---")
        lines.append("- This publishes as a Bilibili article (专栏), not a video")
        lines.append("- Title limit: 40 characters")
        lines.append("- Content will be converted to HTML format")
        lines.append(
            "- Cookie auth (SESSDATA + bili_jct) required; tokens expire periodically"
        )
        lines.append("- For video uploads, use Bilibili Creator Studio directly")

        return "\n".join(lines)
