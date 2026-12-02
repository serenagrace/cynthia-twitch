"""Twitch chat, StreamElements and synchronized input endpoints."""

import asyncio
import json
import time
from contextlib import asynccontextmanager

from cycapture.timing import SnapshotHistory, configured_delays
from fastapi import APIRouter
from fastapi.responses import HTMLResponse, PlainTextResponse

from cynthia_twitch.presentation import render_overlay

from .chat import PUBLIC_FIELDS, pane_messages


def spoken_duration(seconds):
    seconds = max(0, int(seconds))
    units = [
        ("day", seconds // 86400),
        ("hour", seconds // 3600 % 24),
        ("minute", seconds // 60 % 60),
        ("second", seconds % 60),
    ]
    first = min(
        next((i for i, (_, amount) in enumerate(units) if amount), 2), len(units) - 2
    )
    return " and ".join(
        f"{amount} {unit}{'' if amount == 1 else 's'}"
        for unit, amount in units[first : first + 2]
    )


def describe_activity(stats):
    hunt = stats.get("hunt")
    if hunt:
        if stats.get("self_encounter"):
            return f"trying to get a shiny {hunt.title()}"
        return f"hunting shiny {hunt.title()}"
    if stats.get("status"):
        return stats["status"]
    return "not doing anything in particular right now"


def create_router(context):
    """Create routes backed by the Twitch and controller shared state."""
    history = SnapshotHistory(
        context.uns, "pressed_buttons", *configured_delays(context.config)
    )
    last_stats = {}

    @asynccontextmanager
    async def lifespan(app):
        task = asyncio.create_task(history.run())
        try:
            yield
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    router = APIRouter(lifespan=lifespan)

    @router.get("/pane/chat", response_class=HTMLResponse)
    @router.get("/pane/inputs", response_class=HTMLResponse)
    async def overlay():
        return render_overlay()

    def activity_stats():
        if not context.drive.enabled:
            return {}
        try:
            with context.drive.open("activity_stats.json", "r", touch=True) as stream:
                stats = json.load(stream) or {}
            last_stats.clear()
            last_stats.update(stats)
        except json.JSONDecodeError:
            stats = dict(last_stats)
        return stats

    @router.get("/api/twitch_chat")
    async def twitch_chat():
        return {
            "messages": [
                {key: message[key] for key in PUBLIC_FIELDS}
                for message in pane_messages(context.uns)
            ]
        }

    @router.get("/api/inputs")
    async def inputs(delayed: bool = False, feed: str = "web"):
        return {"pressed": history.read(delayed, feed)}

    @router.get("/api/streamelements/uptime", response_class=PlainTextResponse)
    async def uptime():
        started = activity_stats().get("bot_started")
        if not isinstance(started, (int, float)):
            return "isn't running right now"
        return f"has been running for {spoken_duration(time.time() - started / 1000)}"

    @router.get("/api/streamelements/online", response_class=PlainTextResponse)
    async def online():
        return "True"

    @router.get("/api/streamelements/description", response_class=PlainTextResponse)
    async def description():
        return describe_activity(activity_stats())

    router.cynthia_web_config_paths = (
        "cystream.delay_ms",
        "obsfeed.delay_ms",
        "obs.overlay_lag_ms",
    )
    return router
