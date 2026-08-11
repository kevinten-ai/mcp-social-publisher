"""Weibo platform provider — publishing via Weibo Open API."""

from __future__ import annotations
import httpx

from ..media import open_validated_image
from . import BasePlatform, PublishResult


# Weibo API endpoints
STATUSES_SHARE_URL = "https://api.weibo.com/2/statuses/share.json"
STATUSES_UPDATE_URL = "https://api.weibo.com/2/statuses/update.json"
STATUSES_UPLOAD_URL = "https://api.weibo.com/2/statuses/upload.json"


class WeiboProvider(BasePlatform):
    def __init__(self, access_token: str):
        self.access_token = access_token

    @property
    def name(self) -> str:
        return "weibo"

    @property
    def display_name(self) -> str:
        return "Weibo (微博)"

    @property
    def description(self) -> str:
        return "Weibo — publishing via Open API. Supports text + single image. Requires authorized access token."

    @property
    def supports_direct_publish(self) -> bool:
        return True

    @property
    def supports_images(self) -> bool:
        return True

    @property
    def supports_video(self) -> bool:
        return False

    @property
    def env_vars(self) -> list[str]:
        return ["WEIBO_ACCESS_TOKEN"]

    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        # Build status text: title + content + hashtags (Weibo uses #tag# format)
        parts = []
        if title:
            parts.append(title)
        if content:
            parts.append(content)
        if tags:
            parts.append(" ".join(f"#{t.lstrip('#')}#" for t in tags))

        status_text = "\n\n".join(parts)

        # Weibo has a 2000 character limit for text
        if len(status_text) > 2000:
            status_text = status_text[:1997] + "..."

        try:
            async with httpx.AsyncClient() as client:
                # If we have an image, use upload endpoint (single image)
                if image_paths:
                    with open_validated_image(image_paths[0]) as (asset, source):
                        resp = await client.post(
                            STATUSES_UPLOAD_URL,
                            data={
                                "access_token": self.access_token,
                                "status": status_text,
                            },
                            files={
                                "pic": (
                                    asset.path.name,
                                    source,
                                    asset.mime_type,
                                )
                            },
                            timeout=60.0,
                        )
                else:
                    # Text-only post
                    resp = await client.post(
                        STATUSES_UPDATE_URL,
                        data={
                            "access_token": self.access_token,
                            "status": status_text,
                        },
                        timeout=30.0,
                    )

                data = resp.json()

                if resp.status_code == 200 and "id" in data:
                    weibo_id = str(data["id"])
                    mid = data.get("mid", weibo_id)
                    uid = data.get("user", {}).get("id", "")
                    post_url = f"https://weibo.com/{uid}/{mid}" if uid else None
                    return PublishResult(
                        status="success",
                        post_url=post_url,
                        post_id=weibo_id,
                        message=f"Weibo published successfully. ID: {weibo_id}",
                    )
                else:
                    error_code = data.get("error_code", "")
                    error_msg = data.get("error", "") or str(data)
                    return PublishResult(
                        status="failed",
                        error=f"Weibo API error ({error_code}): {error_msg}",
                    )
        except Exception as e:
            return PublishResult(
                status="failed", error=f"Weibo publish error: {type(e).__name__}"
            )

    def preview(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        parts = []
        if title:
            parts.append(title)
        if content:
            parts.append(content)
        if tags:
            # Weibo hashtag format: #tag#
            parts.append(" ".join(f"#{t.lstrip('#')}#" for t in tags))

        status_text = "\n\n".join(parts)
        char_count = len(status_text)

        lines = [
            "=== Weibo (微博) Preview ===",
            "",
            status_text[:2000],
            "",
            f"--- {char_count}/2000 characters ---",
            "",
            "Note: Weibo uses #tag# format for hashtags (double hash).",
            "Only the first image will be attached (Weibo API limitation).",
        ]
        return "\n".join(lines)
