from pathlib import Path

import pytest
from cynthia.plugins import Plugin, PluginManager, read_manifest


@pytest.fixture
def twitch_registry():
    manager = PluginManager()
    manager.active["cynthia-twitch"] = read_manifest(
        Path(__file__).resolve().parents[1], Plugin("cynthia-twitch", "")
    )
    return manager.settings_registry()
