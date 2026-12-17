# Contributing

Thanks for your interest in improving `cp-sublime-toolkit`.

## Development setup

1. Use Python 3.9+.
2. Install dev dependencies:

   ```bash
   python -m pip install -e ".[dev]"
   ```

## Checks

Run these before opening a PR:

```bash
ruff check src tests
pytest -v
```

## Guidelines

- Preserve existing runner/submitter behavior unless the change is intentional and documented.
- Keep runtime code in `src/cp_toolkit/` compatible with Python 3.9+ and free of third-party runtime dependencies.
- Keep `integrations/sublime/cp_terminus_run.py` compatible with Sublime Text's plugin host (Python 3.8 / legacy host constraints): no f-strings and no Python 3.9+ syntax.
- Add or update tests for behavior changes.
- Do not commit personal config, credentials, or local binaries.
