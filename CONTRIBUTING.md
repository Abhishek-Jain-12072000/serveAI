# Contributing to ServeAI

Thank you for your interest in contributing! Here's how to get started.

## Development Setup

```bash
git clone https://github.com/abhishekjain/serveai.git
cd serveai
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest
```

## Code Style

```bash
ruff check src/
ruff format src/
mypy src/
```

## Pull Requests

1. Fork the repo and create a feature branch
2. Write tests for new functionality
3. Ensure all tests pass
4. Submit a PR with a clear description
