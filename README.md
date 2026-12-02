# Cynthia Twitch

[![Cynthia](https://img.shields.io/github/v/release/serenagrace/cynthia?label=Cynthia)](https://github.com/serenagrace/cynthia)
[![Tests](https://github.com/serenagrace/cynthia-twitch/actions/workflows/tests.yml/badge.svg)](https://github.com/serenagrace/cynthia-twitch/actions/workflows/tests.yml)
[![Twitch](https://img.shields.io/badge/Twitch-9146FF?logo=twitch&logoColor=white)](https://www.twitch.tv/)

Twitch chat, broadcast controls, and channel automation for Cynthia.
CyCapture and Cynthia OBS are required; CyCV is optional for automatic
game/hunt metadata. Install a Cynthia build with plugin support and list:

```toml
[[plugins]]
name = "cycapture"
repository = "https://github.com/serenagrace/cycapture.git"

[[plugins]]
name = "cynthia-obs"
repository = "https://github.com/serenagrace/cynthia-obs.git"

[[plugins]]
name = "cynthia-twitch"
repository = "https://github.com/serenagrace/cynthia-twitch.git"
```

Install plugins as the non-root owner of the virtual environment and restart
Cynthia. Put Twitch credentials in the working-directory `.env`, not the drive.
The owner can toggle chat forwarding independently of stream-live state.

Python 3.11 is required. For development, install `.[dev]`, run
`pre-commit install`, and run `python -m pytest`.

To bump the package version, run `python bin/bump_version.py patch` (or
`minor`, `major`, or an explicit `X.Y.Z`); add `--dry-run` to preview it.

Licensed under GPL-3.0-or-later; see [LICENSE](LICENSE).
