from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from social_publisher.platforms.x_platform import (
    MEDIA_UPLOAD_URL,
    XProvider,
    build_tweet_preview,
    build_tweet_text,
)
from social_publisher.platforms.xquik import XQUIK_TWEETS_URL, XquikProvider


class FakeResponse:
    def __init__(self, status_code: int, body: dict[str, object]):
        self.status_code = status_code
        self.body = body

    def json(self) -> dict[str, object]:
        return self.body


class FakeClient:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.request: dict[str, object] | None = None

    async def __aenter__(self) -> FakeClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def post(self, url: str, **kwargs: object) -> FakeResponse:
        self.request = {"url": url, **kwargs}
        return self.response


class XquikProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_publishes_text_with_account_and_api_key(self) -> None:
        client = FakeClient(FakeResponse(200, {"success": True, "tweetId": "123"}))
        provider = XquikProvider("test-key", "@example", client_factory=lambda: client)

        result = await provider.publish("Launch", "Now available", tags=["ai"])

        self.assertEqual(result.status, "success")
        self.assertEqual(result.post_url, "https://x.com/i/status/123")
        self.assertIsNotNone(client.request)
        assert client.request is not None
        self.assertEqual(client.request["url"], XQUIK_TWEETS_URL)
        self.assertEqual(
            client.request["json"],
            {"account": "@example", "text": "Launch\n\nNow available\n\n#ai"},
        )
        headers = client.request["headers"]
        self.assertIsInstance(headers, dict)
        assert isinstance(headers, dict)
        self.assertEqual(headers["x-api-key"], "test-key")

    async def test_rejects_local_media_before_request(self) -> None:
        client = FakeClient(FakeResponse(200, {"tweetId": "123"}))
        provider = XquikProvider("test-key", "@example", client_factory=lambda: client)

        result = await provider.publish("Title", "Body", image_paths=["local.png"])

        self.assertEqual(result.status, "failed")
        self.assertIn("text posts only", result.error or "")
        self.assertIsNone(client.request)

    async def test_returns_api_error_without_exposing_key(self) -> None:
        client = FakeClient(FakeResponse(400, {"message": "Invalid account."}))
        provider = XquikProvider(
            "do-not-print", "@example", client_factory=lambda: client
        )

        result = await provider.publish("Title", "Body")

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.error, "Xquik API error (400): Invalid account.")
        self.assertNotIn("do-not-print", result.error or "")


class TweetTextTests(unittest.TestCase):
    def test_shared_formatter_bounds_long_posts(self) -> None:
        result = build_tweet_text("Title", "x" * 400, ["launch"])

        self.assertEqual(len(result), 280)
        self.assertTrue(result.endswith("..."))

    def test_shared_preview_preserves_original_character_count(self) -> None:
        result = build_tweet_preview("Title", "x" * 400)
        published_text = build_tweet_text("Title", "x" * 400)

        self.assertIn("407/280 characters (TRUNCATED)", result)
        self.assertIn(f"\n\n{published_text}\n\n---", result)
        self.assertEqual(len(published_text), 280)


class XProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_media_upload_uses_binary_media_field(self) -> None:
        client = FakeClient(FakeResponse(200, {"media_id_string": "media-123"}))
        provider = XProvider("test-token", client_factory=lambda: client)

        with TemporaryDirectory() as directory:
            image_path = Path(directory) / "image.png"
            image_path.write_bytes(b"image")
            media_id = await provider._upload_media(str(image_path))

        self.assertEqual(media_id, "media-123")
        self.assertIsNotNone(client.request)
        assert client.request is not None
        self.assertEqual(client.request["url"], MEDIA_UPLOAD_URL)
        files = client.request["files"]
        self.assertIsInstance(files, dict)
        assert isinstance(files, dict)
        self.assertIn("media", files)
        self.assertNotIn("media_data", files)


if __name__ == "__main__":
    unittest.main()
