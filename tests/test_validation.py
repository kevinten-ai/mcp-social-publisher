import asyncio

import pytest

from social_publisher import media, server
from social_publisher.platforms.x_platform import XProvider


PNG = b"\x89PNG\r\n\x1a\n" + b"image"


def test_media_rejects_unsupported_and_oversized_images(tmp_path, monkeypatch):
    unsupported = tmp_path / "image.bmp"
    unsupported.write_bytes(b"BMdata")
    with pytest.raises(ValueError, match="PNG, JPEG, or WebP"):
        media.validate_image(str(unsupported))

    oversized = tmp_path / "image.png"
    oversized.write_bytes(PNG)
    monkeypatch.setattr(media, "MAX_IMAGE_BYTES", 8)
    with pytest.raises(ValueError, match="maximum"):
        media.validate_image(str(oversized))


class FakeResponse:
    status_code = 200

    def json(self):
        return {"media_id_string": "media-id"}


class FakeClient:
    def __init__(self, captured):
        self.captured = captured

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return False

    async def post(self, *_args, **kwargs):
        upload = kwargs["files"]["media_data"]
        self.captured["was_stream"] = hasattr(upload[1], "read")
        self.captured["bytes"] = upload[1].read()
        self.captured["mime"] = upload[2]
        return FakeResponse()


def test_x_upload_streams_validated_image(monkeypatch, tmp_path):
    image = tmp_path / "image.png"
    image.write_bytes(PNG)
    captured = {}
    monkeypatch.setattr(
        "social_publisher.platforms.x_platform.httpx.AsyncClient",
        lambda: FakeClient(captured),
    )

    media_id = asyncio.run(XProvider("secret")._upload_media(str(image)))

    assert media_id == "media-id"
    assert captured == {
        "was_stream": True,
        "bytes": PNG,
        "mime": "image/png",
    }


def test_validated_image_stream_rejects_file_replacement(tmp_path):
    image = tmp_path / "image.png"
    image.write_bytes(PNG)

    with media.open_validated_image(str(image)) as (asset, stream):
        image.write_bytes(PNG[:8])
        stream.seek(0)
        with pytest.raises(ValueError, match="changed"):
            stream.read()

    assert asset.size == len(PNG)


def test_publish_call_is_rejected_when_opt_in_is_disabled(monkeypatch):
    monkeypatch.setenv("SOCIAL_ENABLE_PUBLISH", "0")

    result = asyncio.run(
        server.handle_call_tool(
            "publish",
            {"platform": "x", "title": "title", "content": "content"},
        )
    )

    assert "disabled" in result[0].text


def test_preview_schema_and_runtime_share_context_limits(monkeypatch):
    tools = asyncio.run(server.handle_list_tools())
    preview = next(tool for tool in tools if tool.name == "preview_content")
    schema = preview.inputSchema
    assert schema["properties"]["content"]["maxLength"] == server.MAX_CONTENT_CHARS
    assert schema["properties"]["tags"]["maxItems"] == server.MAX_TAGS
    assert schema["additionalProperties"] is False

    monkeypatch.setattr(server, "MAX_CONTENT_CHARS", 4)
    result = asyncio.run(
        server.handle_call_tool(
            "preview_content",
            {"platform": "x", "title": "title", "content": "too long"},
        )
    )
    assert "maximum" in result[0].text


@pytest.mark.parametrize("platform", [["x"], "x" * 65])
def test_preview_rejects_unbounded_platform_values(platform):
    result = asyncio.run(
        server.handle_call_tool(
            "preview_content",
            {"platform": platform, "title": "title", "content": "content"},
        )
    )

    assert result[0].text.startswith(("Missing platform", "Invalid platform"))
