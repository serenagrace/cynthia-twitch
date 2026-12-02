"""Optional Twitch chat notifications for Cynthia's lifecycle."""

import asyncio
import logging

from cynthia.utils.ipc import DaemonUnavailable

GOODBYE_SECONDS = 5
logger = logging.getLogger(__name__)


async def announce(client, key):
    manager = getattr(client, "dman", None)
    if manager is None or "TwitchDaemon" not in manager.loaded_daemons:
        return False
    try:
        return await manager.request("TwitchDaemon", "announce", timeout=5, key=key)
    except DaemonUnavailable:
        return False


async def announce_restart(client):
    """Notify chat before a process restart or host reboot."""
    await announce(client, "twitch_reboot_message")


async def announce_shutdown(client):
    """Let the goodbye appear in chat before Cynthia stops the stream."""
    try:
        if await announce(client, "twitch_goodbye_message"):
            await asyncio.sleep(GOODBYE_SECONDS)
    except Exception:
        logger.exception("Could not announce shutdown to Twitch.")
