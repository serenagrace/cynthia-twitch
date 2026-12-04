"""Twitch chat, StreamElements and synchronized input endpoints."""

import time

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
    """Create routes backed by Twitch shared state."""
    from fastapi import APIRouter
    from fastapi.responses import HTMLResponse, PlainTextResponse

    router = APIRouter()
    router.cynthia_web_config_paths = ("twitch.api_enabled", "twitch.overlay_enabled")
    if "cyapi" not in getattr(context, "active_plugins", set()):
        return router
    api_enabled = context.config.get("twitch.api_enabled", True)
    overlay_enabled = context.config.get("twitch.overlay_enabled", True)
    if not api_enabled:
        if overlay_enabled:
            router.cynthia_web_warnings = [
                "Twitch chat overlay is disabled because its API is disabled."
            ]
        return router
    if overlay_enabled:

        @router.get("/pane/chat", response_class=HTMLResponse)
        async def overlay():
            return render_overlay()

    def activity_stats():
        snapshot = getattr(context.uns, "status_snapshot", None)
        if isinstance(snapshot, dict):
            return snapshot.get("activity_stats") or {}
        return {}

    @router.get("/api/twitch_chat")
    async def twitch_chat():
        return {
            "messages": [
                {key: message[key] for key in PUBLIC_FIELDS}
                for message in pane_messages(context.uns)
            ]
        }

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

    return router
