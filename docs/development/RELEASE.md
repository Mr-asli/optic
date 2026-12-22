# Release and Upgrade Procedure

## Pre-release checklist

- Run the full test, lint, format, type, and example validation checks.
- Build and inspect the source distribution and wheel in a clean environment.
- Review dependency changes and vulnerability reports.
- Review `.env.example` and ensure no secrets or local data are included.
- Update `CHANGELOG.md`, README, and roadmap status.
- Verify the branding assets and offline Research Monitor dashboard.
- Document known limitations and migration steps.

## Persistent data

The current JSON stores use explicit schema version 1. Do not hand-edit production state while the application is running. Before a schema migration, back up the data file, validate the backup, implement a migration that writes to a new file, and verify the new file before replacing the old one.

## Rollback

Keep a copy of the previous release artifact and persistent data backup. Roll back code and data together when a schema change is involved. Do not assume an older binary can read a newer schema.

## GitHub publication

A maintainer reviews the generated ZIP, commits the approved changes, and publishes through the repository's normal review policy. The scheduled research workflow does not publish code.
