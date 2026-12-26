# Verification — bond-casino_royale_1967

Run from a clean checkout with `uv`:

```bash
uv sync --locked --extra dev
uv run --no-sync pytest tests/ --cov=src --cov-fail-under=90
uv run --no-sync ruff check src/ scripts/ tests/
uv run --no-sync ruff format --check src/ scripts/ tests/
uv run --no-sync mypy src/ scripts/
uv run --no-sync python scripts/vendor.py --check
```

The test suite covers the six domain modules, the `bond_api` MissionProvider adapter, layer contract (`bond_api` blocked), token hydration, figures, vendor provenance, and manuscript variables. `.github/workflows/verify.yml` runs these gates. The docxology public-repository standard checker verifies docs/manuscript/API/versioning/CI metadata.
