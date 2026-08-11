"""X (Twitter) platform provider — direct publishing via API v2."""

from __future__ import annotations

import httpx

from ..media import open_validated_image
from . import BasePlatform, PublishResult


TWEETS_URL = "https://api.twitter.com/2/tweets"
MEDIA_UPLOAD_URL = "https://upload.twitter.com/1.1/media/upload.json"


class XProvider(BasePlatform):
    def __init__(self, bearer_token: str):
        self.bearer_token = bearer_token

    @property
    def name(self) -> str:
        return "x"

    @property
    def display_name(self) -> str:
        return "X (Twitter)"

    @property
    def description(self) -> str:
        return "X/Twitter — direct publishing via API v2. Supports text + images."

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
        return ["X_BEARER_TOKEN"]

    def _auth_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.bearer_token}",
            "Content-Type": "application/json",
        }

    async def _upload_media(self, file_path: str) -> str | None:
        """Upload a media file to X and return the media_id string."""
        try:
            image_context = open_validated_image(file_path)
        except (FileNotFoundError, OSError, ValueError):
            return None
        try:
            with image_context as (asset, source):
                async with httpx.AsyncClient() as client:
                    # Simple upload (for images under the local 5 MiB bound)
                    resp = await client.post(
                        MEDIA_UPLOAD_URL,
                        headers={"Authorization": f"Bearer {self.bearer_token}"},
                        data={"media_category": "tweet_image"},
                        files={
                            "media_data": (
                                asset.path.name,
                                source,
                                asset.mime_type,
                            )
                        },
                        timeout=60.0,
                    )
                    if resp.status_code == 200:
                        return resp.json().get("media_id_string")
        except (FileNotFoundError, OSError, ValueError, httpx.HTTPError):
            return None
        return None

    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        # Build tweet text: title + content + hashtags
        parts = []
        if title:
            parts.append(title)
        if content:
            parts.append(content)
        if tags:
            parts.append(" ".join(f"#{t.lstrip('#')}" for t in tags))

        tweet_text = "\n\n".join(parts)

        # X has a 280 character limit (approx, varies with URLs/Unicode)
        if len(tweet_text) > 280:
            tweet_text = tweet_text[:277] + "..."

        body: dict = {"text": tweet_text}

        # Upload images if provided
        if image_paths:
            media_ids = []
            for img_path in image_paths[:4]:  # X allows max 4 images
                media_id = await self._upload_media(img_path)
                if media_id:
                    media_ids.append(media_id)
            if media_ids:
                body["media"] = {"media_ids": media_ids}

        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(
                    TWEETS_URL,
                    headers=self._auth_headers(),
                    json=body,
                    timeout=30.0,
                )
                data = resp.json()

                if resp.status_code in (200, 201):
                    tweet_id = data.get("data", {}).get("id", "")
                    post_url = (
                        f"https://x.com/i/status/{tweet_id}" if tweet_id else None
                    )
                    return PublishResult(
                        status="success",
                        post_url=post_url,
                        post_id=tweet_id,
                        message=f"Tweet published successfully. ID: {tweet_id}",
                    )
                else:
                    error_detail = data.get("detail") or data.get("title") or str(data)
                    return PublishResult(
                        status="failed",
                        error=f"X API error ({resp.status_code}): {error_detail}",
                    )
        except Exception as e:
            return PublishResult(
                status="failed", error=f"X publish error: {type(e).__name__}"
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
            parts.append(" ".join(f"#{t.lstrip('#')}" for t in tags))

        tweet_text = "\n\n".join(parts)
        char_count = len(tweet_text)
        truncated = char_count > 280

        lines = [
            "=== X (Twitter) Preview ===",
            "",
            tweet_text[:280] + ("..." if truncated else ""),
            "",
            f"--- {char_count}/280 characters {'(TRUNCATED)' if truncated else ''} ---",
        ]
        return "\n".join(lines)
