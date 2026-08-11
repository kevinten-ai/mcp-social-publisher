import asyncio
import os
import re
import shutil

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ENTRYPOINT = "social-publisher"
DEFAULT_TOOLS = ["list_platforms", "preview_content"]
PUBLISH_TOOLS = ["publish", "list_platforms", "preview_content"]


async def _list_tools(*, publish: bool = False):
    command = shutil.which(ENTRYPOINT)
    assert command is not None, f"{ENTRYPOINT} console script is not installed"

    env = {**os.environ, "SOCIAL_ENABLE_PUBLISH": "1" if publish else "0"}
    params = StdioServerParameters(command=command, env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            return (await session.list_tools()).tools


def test_tools_list_contract():
    tools = asyncio.run(_list_tools())
    assert [tool.name for tool in tools] == DEFAULT_TOOLS

    for tool in tools:
        assert re.fullmatch(r"[a-z][a-z0-9_]*", tool.name)
        assert tool.description and tool.description.strip()
        assert tool.inputSchema.get("type") == "object"
        properties = tool.inputSchema.get("properties", {})
        required = tool.inputSchema.get("required", [])
        assert isinstance(properties, dict)
        assert set(required).issubset(properties)


def test_publish_tool_requires_explicit_opt_in():
    tools = asyncio.run(_list_tools(publish=True))
    assert [tool.name for tool in tools] == PUBLISH_TOOLS
