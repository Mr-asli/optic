# Applying this OPTIC update

This ZIP is an **overlay**, not a full repository export. Extract its contents into the root of a fresh clone of `https://github.com/Mr-asli/optic` and allow the listed files to replace their existing counterparts.

No GitHub repository, branch, commit, issue, or pull request was modified while preparing this package.

## Replaced files

- `README.md` — rewritten project overview, architecture, Research Monitor guide, and static dashboard preview.
- `CONTRIBUTING.md` — clarified the local, read-only Research Monitor boundary.
- `.gitignore` — preserves the repository's existing ignore rules and adds `research-output/`.
- `assets/logo.svg` — replaced with a vector trace of the supplied black-and-white reference mark.
- `assets/banner.svg` — updated to use the same supplied mark and black-and-white identity.

## Added files

- `pyproject.toml`
- `assets/optic-mark.png` — supplied logo artwork, retained as the exact raster reference.
- `assets/optic-icon.svg` — compact black-backed heading icon derived from the same mark.
- `assets/optic-architecture.svg`
- `assets/research-monitor-preview.svg`
- `docs/research-monitor/ARCHITECTURE.md`
- `docs/research-monitor/USAGE.md`
- `src/optic_research_monitor/` — standalone package and CLI.
- `tests/` — deterministic tests.
- `examples/research.json` and `examples/index.html` — clearly labelled demo snapshot and browser preview.

## Verify after extraction

```bash
python -m pip install -e ".[dev]"
python -m pytest
optic-research validate examples/research.json
```

To fetch live arXiv metadata and create a local dashboard:

```bash
optic-research fetch --query '(all:agent OR all:memory OR all:reasoning)' --max-results 30 --output-dir research-output
```

Open `research-output/index.html` directly in a browser. The generated dashboard is self-contained and does not require GitHub or a local web server.
