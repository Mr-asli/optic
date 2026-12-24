# Applying the OPTIC Vector Branding Update

The vector branding assets are stored in `assets/branding/`.

## Files

- `assets/branding/optic-logo.svg`: Main vector logo.
- `assets/branding/optic-mark.svg`: Standalone vector emblem.
- `assets/banner.svg`: Vector banner.
- `assets/logo.svg`, `assets/optic-icon.svg`, and
  `assets/favicon.svg`: Root-level branding assets.

## README update

Apply the README branding update with:

```bash
python optic_brand_readme.py
```

The script validates the primary logo and emblem SVGs, creates a README backup,
and updates the logo and selected section headings.

## Validation

```bash
git diff --check
git status --short
```

Review all changes before committing.

No commit or push is performed automatically.
