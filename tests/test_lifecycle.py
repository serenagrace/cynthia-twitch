import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from cynthia.utils.ipc import DaemonUnavailable

from cynthia_twitch import lifecycle


@pytest.mark.parametrize("loaded", [False, True])
def test_missing_or_unavailable_twitch_skips_announcements(loaded):
    manager = SimpleNamespace(
        loaded_daemons={"TwitchDaemon": object()} if loaded else {},
        request=AsyncMock(side_effect=DaemonUnavailable("offline")),
    )
    assert not asyncio.run(
        lifecycle.announce(SimpleNamespace(dman=manager), "twitch_reboot_message")
    )
    assert manager.request.await_count == int(loaded)


def test_restart_and_shutdown_messages_remain_plugin_owned(monkeypatch):
    async def run():
        events = []

        async def request(peer, operation, **kwargs):
            events.append((peer, operation, kwargs))
            return True

        async def sleep(seconds):
            events.append(("delay", seconds))

        manager = SimpleNamespace(
            loaded_daemons={"TwitchDaemon": object()}, request=request
        )
        client = SimpleNamespace(dman=manager)
        monkeypatch.setattr(lifecycle.asyncio, "sleep", sleep)
        await lifecycle.announce_restart(client)
        await lifecycle.announce_shutdown(client)
        assert events == [
            (
                "TwitchDaemon",
                "announce",
                {"timeout": 5, "key": "twitch_reboot_message"},
            ),
            (
                "TwitchDaemon",
                "announce",
                {"timeout": 5, "key": "twitch_goodbye_message"},
            ),
            ("delay", lifecycle.GOODBYE_SECONDS),
        ]

    asyncio.run(run())


def test_unsent_goodbye_does_not_delay_shutdown(monkeypatch):
    monkeypatch.setattr(lifecycle, "announce", AsyncMock(return_value=False))
    sleep = AsyncMock()
    monkeypatch.setattr(lifecycle.asyncio, "sleep", sleep)
    asyncio.run(lifecycle.announce_shutdown(object()))
    sleep.assert_not_awaited()


def test_goodbye_failure_does_not_prevent_shutdown(monkeypatch):
    monkeypatch.setattr(lifecycle, "announce", AsyncMock(side_effect=RuntimeError()))
    asyncio.run(lifecycle.announce_shutdown(object()))
