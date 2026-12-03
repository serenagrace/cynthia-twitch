import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from cynthia.context.config import ConfigLoader
from cynthia.context.perms import PermsLoader
from cynthia.utils.config import Config
from cynthia.utils.ipc import DaemonUnavailable
from cynthia.utils.namespace import Namespace
from discord import app_commands
from host_support import cynthia_host, cynthia_ipc

from cynthia_twitch import applications as twitch_app


def test_chat_toggle_uses_real_host_and_ipc(cynthia_host, cynthia_ipc):
    async def run():
        sync = AsyncMock(return_value={})
        async with cynthia_host() as bot:
            bot.env.TWITCH_CHANNEL = "test-channel"
            async with cynthia_ipc(bot, {"TwitchDaemon": {"sync_forwarding": sync}}):
                interaction = SimpleNamespace(
                    client=bot,
                    response=SimpleNamespace(defer=AsyncMock()),
                    followup=SimpleNamespace(send=AsyncMock()),
                )
                await twitch_app.notifychat.callback(interaction, True)
                assert bot.config.get("twitch_forward_chat") is True
                sync.assert_awaited_once_with(on=True)
                interaction.followup.send.assert_awaited_once()

    asyncio.run(run())


def make_interaction(tmp_path, *, user_id=10, guild_id=20):
    perms_file = tmp_path / "perms.yaml"
    perms_file.write_text("{}")
    loader = PermsLoader(perms_file)
    bot = SimpleNamespace(owner="10", guilds=[SimpleNamespace(id=guild_id)])
    permissions = loader(bot)
    loader._perms = permissions
    tree = SimpleNamespace(get_command=lambda name: SimpleNamespace(name=name))
    client = SimpleNamespace(
        owner="10",
        permsloader=loader,
        perms=Namespace(permissions),
        perms_check=loader.check,
        tree=tree,
    )
    user = SimpleNamespace(id=user_id, roles=[])
    response = SimpleNamespace(send_message=AsyncMock(), defer=AsyncMock())
    return (
        SimpleNamespace(
            client=client,
            user=user,
            guild_id=guild_id,
            guild=SimpleNamespace(name="Test Guild", id=guild_id),
            response=response,
            followup=SimpleNamespace(send=AsyncMock()),
        ),
        perms_file,
    )


def test_twitch_chat_toggle_is_owner_only_and_persists(tmp_path, twitch_registry):
    async def run():
        interaction, _ = make_interaction(tmp_path)
        config_path = tmp_path / "config.yaml"
        config_path.write_text("owner: '10'\n")
        loader = ConfigLoader(config_path, registry=twitch_registry)
        interaction.client.config = Config(loader(), registry=twitch_registry)
        interaction.client.env = {"TWITCH_CHANNEL": "streamer"}
        interaction.client.dman = SimpleNamespace(request=AsyncMock())
        for on in (False, True):
            await twitch_app.notifychat.callback(interaction, on)
            assert interaction.client.config["twitch_forward_chat"] is on
            loader.save(interaction.client.config.dict())
            assert (
                Config(
                    ConfigLoader(config_path, registry=twitch_registry)(),
                    registry=twitch_registry,
                )["twitch_forward_chat"]
                is on
            )
        calls = interaction.client.dman.request.await_args_list
        assert [call.args for call in calls] == [
            ("TwitchDaemon", "sync_forwarding"),
            ("TwitchDaemon", "sync_forwarding"),
        ]
        assert [call.kwargs for call in calls] == [
            {"timeout": 30, "on": False},
            {"timeout": 30, "on": True},
        ]
        assert await twitch_app.twitch.interaction_check(interaction)
        interaction.user.id = 99
        with pytest.raises(app_commands.CheckFailure, match="Only the bot owner"):
            await twitch_app.twitch.interaction_check(interaction)
        assert not twitch_app.twitch.allowed_contexts.guild
        assert twitch_app.twitch.allowed_contexts.dm_channel

    asyncio.run(run())


def test_twitch_chat_toggle_requires_a_channel_and_available_daemon(tmp_path):
    async def run():
        interaction, _ = make_interaction(tmp_path)
        interaction.client.config = Namespace({})
        interaction.client.env = {}
        interaction.client.dman = SimpleNamespace(request=AsyncMock())
        with pytest.raises(app_commands.CheckFailure, match="TWITCH_CHANNEL"):
            await twitch_app.notifychat.callback(interaction, True)
        assert "twitch_forward_chat" not in interaction.client.config
        interaction.client.dman.request.assert_not_awaited()
        await twitch_app.notifychat.callback(interaction, False)
        interaction.client.dman.request.assert_awaited_once_with(
            "TwitchDaemon", "sync_forwarding", timeout=30, on=False
        )
        interaction.client.env = {"TWITCH_CHANNEL": "streamer"}
        interaction.client.dman.request.side_effect = DaemonUnavailable(
            "Daemon TwitchDaemon is unavailable."
        )
        with pytest.raises(DaemonUnavailable, match="TwitchDaemon"):
            await twitch_app.notifychat.callback(interaction, True)

    asyncio.run(run())
