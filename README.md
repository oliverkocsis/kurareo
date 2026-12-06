# Daily Dutch

## Overview

A local-first desktop app for learning Dutch with guided lessons and English–Dutch spaced-repetition practice. Everything runs offline and progress stays on your computer.

Status: early development (0.3.0). Includes three guided Mid-B1 lessons and a B1 vocabulary dataset. Runs on macOS, Windows and Linux. Other levels have guides in the [curriculum](curriculum/README.md).

## Installation and Setup

Requires Python 3.10 or newer.

```sh
cd app
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Quick Start

```sh
cd app
.venv/bin/daily-dutch
```

Choose **Start de les** on Home for the next guided lesson or **Practice vocabulary** for spaced repetition.

## Documentation

- [Agent instructions](AGENTS.md)
- [Product specification](docs/PRODUCT.md)
- [Development documentation](docs/DEVELOPMENT.md)
- [Backlog](docs/BACKLOG.md)
- [Changelog](docs/changelog/)
- [Curriculum](curriculum/README.md): the CEFR levels and the vocabulary the app teaches.

## License

See [LICENSE](LICENSE).
