import builtins
import importlib
import time
from types import SimpleNamespace

from cynthia.utils.config import Config
from cynthia.utils.drive import Drive
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cynthia_twitch.routes import create_router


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


def test_twitch_routes_filter_chat_and_keep_inputs_synchronized(tmp_path):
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
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert client.get("/pane/chat").status_code == 200
        assert 'id="DPAD_UP"' in client.get("/pane/inputs").text
        time.sleep(0.7)
        uns.pressed_buttons = ["B"]
        time.sleep(0.25)
        assert client.get("/api/inputs?delayed=true").json() == {"pressed": ["B"]}
        assert client.get("/api/inputs?delayed=true&feed=obs").json() == {
            "pressed": ["A"]
        }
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


def test_streamelements_reads_activity_and_tolerates_partial_writes(tmp_path):
    stats = tmp_path / "activity_stats.json"
    stats.write_text('{"hunt":"mew","self_encounter":true}')
    context = SimpleNamespace(
        uns=SimpleNamespace(), drive=Drive(tmp_path), config=Config()
    )
    app = FastAPI()
    app.include_router(create_router(context))
    with TestClient(app) as client:
        assert (
            client.get("/api/streamelements/description").text
            == "trying to get a shiny Mew"
        )
        stats.write_text("{")
        assert (
            client.get("/api/streamelements/description").text
            == "trying to get a shiny Mew"
        )
        assert client.get("/api/streamelements/online").text == "True"
