# Cynthia Twitch

[![Cynthia](https://img.shields.io/github/v/release/serenagrace/cynthia?label=Cynthia)](https://github.com/serenagrace/cynthia)
[![Tests](https://github.com/serenagrace/cynthia-twitch/actions/workflows/tests.yml/badge.svg)](https://github.com/serenagrace/cynthia-twitch/actions/workflows/tests.yml)
[![Twitch](https://img.shields.io/badge/Twitch-9146FF?logo=twitch&logoColor=white)](https://www.twitch.tv/)

Twitch chat, broadcast controls, and channel automation for Cynthia.
CyCapture and Cynthia OBS are required; CyCV is optional for automatic
game/hunt metadata. Overlay templates are bundled; CyStream is not required.

## Installation

Install Cynthia with Python 3.11. See
[CyCapture](https://github.com/serenagrace/cycapture) and
[Cynthia OBS](https://github.com/serenagrace/cynthia-obs) for their system
dependencies, then list the plugins in `plugins.toml`:

```toml
plugins = [
    "serenagrace/cycapture",
    "serenagrace/cynthia-obs",
    "serenagrace/cynthia-twitch",
]
```

Shorthand requires Cynthia 2.0.3 or later. Merge entries into your existing
`plugins` array. Older hosts require explicitly named `[[plugins]]`
entries with full GitHub URLs.

Cynthia 2.0.4 or later can resolve required plugins from their
`dependency_repositories` metadata. On older hosts, list each required
plugin explicitly as shown above.

Install plugins as the non-root owner of the virtual environment and restart
Cynthia. Put Twitch credentials in the working-directory `.env`, not the drive.
The owner can toggle chat forwarding independently of stream-live state.
With CyAPI enabled, `twitch.api_enabled` and `twitch.overlay_enabled` control
the Twitch API and pane independently; both default to true. Controller input
visualization is provided by CyNX instead.

The plugin owns the restart/reboot and shutdown chat announcements through
Cynthia's `on_restart` and `on_shutdown` lifecycle hooks. Missing or unavailable
Twitch workers are skipped. After a successful goodbye, shutdown waits five
seconds for it to appear on stream before the stream stop.

## Development

Install the Python 3.11 development dependencies, then run
`env/bin/pre-commit install --install-hooks` to enable formatting checks on
commits and pushes. Activate `env` before running `bin/black.sh` to format the
project.

Licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
