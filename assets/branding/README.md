# OPTIC Brand Assets

## Master mark

`../optic-mark.png` is the approved 1254×1254 three-dimensional silver emblem. It is the visual source of truth for this repository. Do not redraw, recolor, crop, or replace it without maintainer approval.

## Derived files

- `optic-mark-512.png` — high-quality 512px derivative for UI and app surfaces.
- `optic-mark-64.png` — compact raster favicon derivative.
- `optic-mark.webp` — optimized web delivery derivative.
- `optic-banner.png` — 1600×600 black banner for project surfaces.
- `optic-social-preview.png` — 1280×640 image suitable for GitHub social-preview upload.

All derivatives are generated from the unchanged master PNG. They are not alternative logo designs. Use the master PNG for large artwork and README display; use the smaller derivatives only where size or transfer efficiency matters.

## SVG note

`assets/logo.svg`, `assets/optic-icon.svg`, and `assets/banner.svg` are SVG containers that reference the PNG master. They preserve the exact rendered 3D artwork but are **not vector artwork** and depend on the adjacent PNG. For maximum compatibility in GitHub Markdown, reference `assets/optic-mark.png` directly.

## Background and contrast

The master artwork includes a black background. Use it on dark/black surfaces or within the black banner. Do not assume it has transparency. Test any use on a light background before publishing.

## GitHub social preview

The repository social-preview image is configured in GitHub repository settings, not by committing a file alone. Use `assets/banner.svg` only after verifying GitHub's accepted format; a PNG export is the safer upload choice.
