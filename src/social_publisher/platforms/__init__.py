from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class PublishResult:
    status: str  # "success", "failed", "manual"
    post_url: str | None = None
    post_id: str | None = None
    message: str | None = None
    error: str | None = None


@dataclass
class PlatformInfo:
    name: str
    display_name: str
    description: str
    supports_direct_publish: bool
    supports_images: bool
    supports_video: bool
    env_vars: list[str] = field(default_factory=list)
    status: str = "not configured"  # "ready", "not configured", "manual only"


class BasePlatform(ABC):
    """Base class for social media platform providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier, e.g. 'x', 'weibo'."""
        ...

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable name, e.g. 'X (Twitter)'."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        ...

    @property
    @abstractmethod
    def supports_direct_publish(self) -> bool:
        """Whether this platform supports direct API publishing."""
        ...

    @property
    @abstractmethod
    def supports_images(self) -> bool:
        ...

    @property
    @abstractmethod
    def supports_video(self) -> bool:
        ...

    @property
    @abstractmethod
    def env_vars(self) -> list[str]:
        """Required environment variables."""
        ...

    @abstractmethod
    async def publish(
        self,
        title: str,
        content: str,
        image_paths: list[str] | None = None,
        video_path: str | None = None,
        tags: list[str] | None = None,
    ) -> PublishResult:
        """Publish content to the platform."""
        ...

    @abstractmethod
    def preview(
        self,
        title: str,
        content: str,
        tags: list[str] | None = None,
    ) -> str:
        """Format content for preview without publishing."""
        ...

    def get_info(self) -> PlatformInfo:
        return PlatformInfo(
            name=self.name,
            display_name=self.display_name,
            description=self.description,
            supports_direct_publish=self.supports_direct_publish,
            supports_images=self.supports_images,
            supports_video=self.supports_video,
            env_vars=self.env_vars,
        )


# Platform registry
_platforms: dict[str, BasePlatform] = {}


def register_platform(platform: BasePlatform) -> None:
    _platforms[platform.name] = platform


def get_platform(name: str) -> BasePlatform | None:
    return _platforms.get(name)


def list_platforms() -> dict[str, BasePlatform]:
    return dict(_platforms)
