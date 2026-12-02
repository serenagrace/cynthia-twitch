import asyncio
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from cynthia_twitch.daemon import TwitchDaemon


@pytest.mark.parametrize("stream", [None, {"type": ""}, {"type": "live"}])
def test_homepage_live_publisher_uses_twitch_not_obs(stream):
    cog = TwitchDaemon.__new__(TwitchDaemon)
    cog.api = SimpleNamespace(
        authorized=True, live_stream=AsyncMock(return_value=stream)
    )
    uns = SimpleNamespace()
    cog.context = SimpleNamespace(env={"TWITCH_CHANNEL": "test_channel"}, uns=uns)
    asyncio.run(cog.publish_live())
    assert uns.homepage_twitch["live"] is bool(stream and stream["type"] == "live")
    assert time.time() - uns.homepage_twitch["checked_at"] < 1
    cog.api.live_stream.assert_awaited_once_with("test_channel")


def test_homepage_live_publisher_clears_errors_and_missing_authorization():
    cog = TwitchDaemon.__new__(TwitchDaemon)
    cog.api = SimpleNamespace(
        authorized=True, live_stream=AsyncMock(side_effect=RuntimeError("offline"))
    )
    uns = SimpleNamespace(homepage_twitch={"live": True})
    cog.context = SimpleNamespace(env={"TWITCH_CHANNEL": "test_channel"}, uns=uns)
    asyncio.run(cog.publish_live())
    assert uns.homepage_twitch["live"] is False
    cog.api.authorized = False
    uns.homepage_twitch = {"live": True}
    asyncio.run(cog.publish_live())
    assert uns.homepage_twitch["live"] is False
    assert cog.api.live_stream.await_count == 1
