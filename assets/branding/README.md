# OPTIC Brand Assets

## Approved reference and identity fidelity

`optic-logo-3d.webp` is a byte-for-byte copy of the user-supplied approved OPTIC reference image. It retains the original full 3D chrome spiral-eye, silver OPTIC wordmark, black background, blue flares, reflections, proportions, and spacing without re-rendering or reinterpretation.

The standalone mark assets are crops of the emblem region from that exact same reference image. They preserve the original emblem geometry and internal spatial relationships; only the outer wordmark area is excluded. The crop is fitted into a square black canvas without stretching or changing the mark.

## Asset usage

- Primary wordmark and emblem: `optic-logo-3d.webp` (exact approved reference)
- Wide banner: `optic-banner.png` (1600 × 900, aspect-preserving fit)
- Social preview: `optic-social-preview.png` (1280 × 640, aspect-preserving fit)
- Square icon: `optic-mark-512.png` (512 × 512, exact emblem crop)
- Compact icon: `optic-mark-64.png` (64 × 64, same crop and proportions)
- WebP icon: `optic-mark.webp` (512 × 512, lossless WebP derivative; decoded pixels match the PNG master exactly)
- Root project icon: `../optic-mark.png` (1024 × 1024, generated from the same 512 × 512 master crop with aspect-preserving high-quality resampling)
- SVG aliases: `../logo.svg`, `../optic-icon.svg`, `../favicon.svg`
- SVG banner wrapper: `../banner.svg`

## SVG fidelity note

The approved artwork is a photorealistic 3D raster render. A hand-drawn SVG path cannot preserve its real chrome reflections, bevels, lighting, and exact silhouette. The SVG aliases therefore reference the authoritative raster crop rather than claiming to be a genuine vector reconstruction. This is intentional and documented, not an accidental raster embedding. The vector SVG files for architecture and research-monitor diagrams remain genuine vector diagrams.

## Usage constraints

Do not stretch, skew, mirror, recolor, re-light, or alter the symbol geometry. For wordmark use, use the primary reference asset; for small UI placements, use the cropped standalone mark. The 64-pixel icon retains the same source geometry but fine brushed-metal details are naturally reduced by raster downsampling.

## Final whole-project review — 0.5.2

The root-level 1024-pixel icon and WebP derivative are normalized to the exact 512-pixel master crop. The WebP derivative is lossless. The SVG favicon was rendered and inspected at 16, 32, 48, and 64 pixels; the same emblem source is used at each size.
