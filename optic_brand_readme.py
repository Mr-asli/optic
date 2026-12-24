from pathlib import Path
import xml.etree.ElementTree as ET
import shutil
import sys

root = Path.cwd()
readme = root / "README.md"
logo = root / "assets/branding/optic-logo.svg"
mark = root / "assets/branding/optic-mark.svg"
backup = root / "README.md.before-vector-branding.bak"

for path in (readme, logo, mark):
    if not path.is_file():
        sys.exit(f"ERROR: Missing file: {path}")

for path in (logo, mark):
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        sys.exit(f"ERROR: Invalid SVG {path}: {exc}")

    if any(element.tag.split("}")[-1] == "image"
           for element in tree.iter()):
        sys.exit(f"ERROR: Embedded image in {path}")

content = readme.read_text(encoding="utf-8")

old_logo = (
    '<p align="center"><img src="assets/branding/optic-logo-3d.webp" '
    'alt="OPTIC polished chrome spiral-eye logo with electric-blue light" '
    'width="760" /></p>'
)

new_logo = (
    '<p align="center">'
    '<img src="assets/branding/optic-logo.svg" '
    'alt="OPTIC vector chrome spiral-eye logo" width="760" />'
    '</p>'
)

if old_logo in content:
    content = content.replace(old_logo, new_logo, 1)
elif 'src="assets/branding/optic-logo.svg"' not in content:
    sys.exit("ERROR: Unexpected README logo markup.")

headings = {
    "## Vision",
    "## Architecture",
    "## Quick start",
    "## Roadmap",
}

for heading in headings:
    replacement = (
        '## <img src="assets/branding/optic-mark.svg" '
        f'width="20" height="20" alt="" /> {heading[3:]}'
    )

    count = content.count(heading)
    if count == 1:
        content = content.replace(heading, replacement, 1)
    elif count == 0 and replacement not in content:
        sys.exit(f"ERROR: Heading not found: {heading}")

if not backup.exists():
    shutil.copy2(readme, backup)

readme.write_text(content, encoding="utf-8")

print("SUCCESS: README branding updated.")
print(f"Backup: {backup.name}")
