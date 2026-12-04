import builtins
import importlib
import time
from types import SimpleNamespace

from cynthia.utils.config import Config
from cynthia.utils.drive import Drive
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cynthia_twitch.routes import create_router


def test_web_module_import_does_not_require_fastapi(monkeypatch):
    import cynthia_twitch.routes as routes

    original = builtins.__import__

    def reject_fastapi(name, *args, **kwargs):
        if name == "fastapi" or name.startswith("fastapi."):
            raise ImportError("FastAPI unavailable")
        return original(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "__import__", reject_fastapi)
        assert callable(importlib.reload(routes).create_router)


def test_overlay_works_without_streaming_plugin(monkeypatch):
    import cynthia_twitch.routes as routes

    original = builtins.__import__

    def reject_streaming(name, *args, **kwargs):
        if name == "cystream" or name.startswith("cystream."):
            raise ImportError("streaming plugin unavailable")
        return original(name, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(builtins, "__import__", reject_streaming)
        importlib.reload(routes)
        html = routes.render_overlay()
    assert 'id="DPAD_UP"' in html
    assert "<!--PAD-->" not in html and "<!--VERSION-->" not in html


def test_twitch_routes_filter_chat_without_owning_controller_inputs(tmp_path):
    uns = SimpleNamespace(
        pressed_buttons=["A"],
        twitch_chat_messages=[
            {
                "id": "1",
                "login": "viewer",
                "user": "Viewer",
                "color": None,
                "text": "hello",
                "time": time.time(),
            }
        ],
    )
    context = SimpleNamespace(
        uns=uns,
        drive=Drive(tmp_path),
        config=Config({"cystream": {"delay_ms": 100}, "obsfeed": {"delay_ms": 600}}),
        active_plugins={"cyapi"},
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert client.get("/pane/chat").status_code == 200
        assert client.get("/pane/inputs").status_code == 404
        assert client.get("/api/inputs").status_code == 404
        assert client.get("/api/twitch_chat").json() == {
            "messages": [
                {
                    "user": "Viewer",
                    "color": None,
                    "text": "hello",
                    "time": uns.twitch_chat_messages[0]["time"],
                }
            ]
        }


def test_streamelements_reads_shared_activity_without_drive(tmp_path):
    context = SimpleNamespace(
        uns=SimpleNamespace(
            status_snapshot={"activity_stats": {"hunt": "mew", "self_encounter": True}}
        ),
        drive=Drive(None),
        config=Config(),
        active_plugins={"cyapi"},
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert (
            client.get("/api/streamelements/description").text
            == "trying to get a shiny Mew"
        )
        context.uns.status_snapshot = {"activity_stats": {"status": "Taking a break"}}
        assert client.get("/api/streamelements/description").text == "Taking a break"
        assert client.get("/api/streamelements/online").text == "True"


def test_chat_api_and_overlay_switches_are_independent(tmp_path):
    context = SimpleNamespace(
        uns=SimpleNamespace(),
        drive=Drive(tmp_path),
        config=Config({"twitch": {"api_enabled": False, "overlay_enabled": True}}),
        active_plugins={"cyapi"},
    )
    router = create_router(context)
    assert router.routes == []
    assert "API is disabled" in router.cynthia_web_warnings[0]
    context.config.set("twitch.api_enabled", True)
    context.config.set("twitch.overlay_enabled", False)
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert client.get("/api/twitch_chat").status_code == 200
        assert client.get("/pane/chat").status_code == 404
