# Applying a complete OPTIC release archive

This file describes how to apply a **full repository archive**, not an overlay of selected files.

## Recommended: fresh working directory

1. Back up your current working copy and any local `.optic-data/` or `research-output/` files.
2. Extract the archive into a new directory.
3. Review `CHANGELOG.md`, `README.md`, and `ROADMAP.md` before using the release.
4. Verify the per-file release manifest from the repository root:

   ```bash
   sha256sum -c RELEASE-MANIFEST-0.6.5-xml-security.sha256
   ```

   The manifest covers every release-tree file except the manifest itself. The ZIP archive SHA-256 is provided separately with the release download.
5. Create a virtual environment and install the project:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   python -m pip install -e ".[dev]"
   ```

6. Verify the release:

   ```bash
   python -m pytest
   optic-research validate examples/research.json
   ```

7. Compare the new directory with your existing clone and selectively migrate local data. Do not overwrite `.env`, credentials, or runtime memory without a deliberate backup and migration review.

## Existing Git clone

For a Git-managed installation, use a separate branch or a clean worktree. Review the complete diff before merging. Do not extract an archive over a working tree with uncommitted changes. The release archive does not push commits or change GitHub settings on your behalf.

## Important

The Research Monitor's GitHub Issue workflow requires review of `.github/workflows/research-monitor.yml` and its `issues: write` permission. It does not need or receive permission to modify repository contents, branches, commits, or pull requests.
