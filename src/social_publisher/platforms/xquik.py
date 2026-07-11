"""X publishing provider backed by the Xquik API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from . import BasePlatform, PublishResult
from .x_platform import build_tweet_preview, build_tweet_text


XQUIK_TWEETS_URL = "https://xquik.com/api/v1/x/tweets"


class XquikProvider(BasePlatform):
    def __init__(
        self,
        api_key: str,
        account: str,
        client_factory: Callable[[], Any] = httpx.AsyncClient,
    ):
        self.api_key = api_key.strip()
        self.account = account.strip()
        self.client_factory = client_factory

    @property
    def name(self) -> str:
        return "x"

    @property
    def display_name(self) -> str:
        return "X (Twitter) via Xquik"

    @property
    def description(self) -> str:
        return "X/Twitter text publishing through Xquik."

    @property
    def supports_direct_publish(self) -> bool:
        return True

    @property
    def supports_images(self) -> bool:
        return False

    @property
    def supports_video(self) -> bool:
        return False

    @property
    def env_vars(self) -> list[str]:
        return ["XQUIK_API_KEY", "XQUIK_ACCOUNT"]

    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        if image_paths or video_path:
            return PublishResult(
                status="failed",
                error="The Xquik backend currently supports text posts only in this MCP server.",
            )

        tweet_text = build_tweet_text(title, content, tags)
        try:
            async with self.client_factory() as client:
                response = await client.post(
                    XQUIK_TWEETS_URL,
                    headers={
                        "Accept": "application/json",
                        "Content-Type": "application/json",
                        "x-api-key": self.api_key,
                    },
                    json={"account": self.account, "text": tweet_text},
                    timeout=30.0,
                )

            try:
                data = response.json()
            except ValueError:
                data = {}
            if not isinstance(data, dict):
                data = {}

            if response.status_code in (200, 201):
                tweet_id = str(data.get("tweetId", ""))
                return PublishResult(
                    status="success",
                    post_url=(
                        f"https://x.com/i/status/{tweet_id}" if tweet_id else None
                    ),
                    post_id=tweet_id or None,
                    message="Tweet published through Xquik.",
                )

            detail = data.get("message") or data.get("error") or "Request failed"
            return PublishResult(
                status="failed",
                error=f"Xquik API error ({response.status_code}): {detail}",
            )
        except httpx.HTTPError as error:
            return PublishResult(
                status="failed",
                error=f"Xquik publish request failed: {error}",
            )

    def preview(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        return build_tweet_preview(title, content, tags)
