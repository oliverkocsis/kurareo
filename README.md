# Daily Dutch

## Overview

A local-first desktop app for practising English→Dutch vocabulary and phrases every day with spaced repetition. No account and no network needed. Your progress stays on your computer.

Status: early development (0.2.0). Runs on macOS, Windows and Linux. Only the B1 dataset exists so far; other levels have guides in the [curriculum](curriculum/README.md) and get datasets later.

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

## Documentation

- [Agent instructions](AGENTS.md)
- [Product specification](docs/PRODUCT.md)
- [Development documentation](docs/DEVELOPMENT.md)
- [Backlog](docs/BACKLOG.md)
- [Changelog](docs/changelog/)
- [Curriculum](curriculum/README.md): the CEFR levels and the vocabulary the app teaches.

## License

See [LICENSE](LICENSE).
