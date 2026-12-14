# Daily Dutch

## Overview

A local-first desktop app for practising English→Dutch vocabulary and phrases every day with spaced repetition. No account and no network needed. Your progress stays on your computer.

Status: early development (1.0.0). Runs on macOS, Windows and Linux. B1 is the only built-in dataset. [Create a Unit](docs/PRODUCT.md#create-a-unit-experimental) is experimental and uses a separately installed local Ollama model.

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
- [Backlog](docs/backlog/)
- [Changelog](docs/changelog/)
- [Curriculum](curriculum/README.md): the CEFR levels and the vocabulary the app teaches.

## License

See [LICENSE](LICENSE).
