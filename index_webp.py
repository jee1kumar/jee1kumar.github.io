"""Index existing WebP files for local previews without modifying any images."""
from pathlib import Path
import json
import re

site = Path(__file__).resolve().parent
page = site / "icts.html"
root = site / "images" / "icts"
if not page.is_file():
    raise SystemExit("Keep this script beside the supplied icts.html file.")
source = page.read_text(encoding="utf-8")
pattern = r"/\* ICTS-LIST \*/.*?/\* END-ICTS-LIST \*/"
if len(re.findall(pattern, source, re.S)) != 1:
    raise SystemExit("This page is a different version. No changes made.")
paths = []
for name in ("archive", "worldsheet"):
    folder = root / name
    if folder.is_symlink() or root.is_symlink() or (site / "images").is_symlink():
        raise SystemExit("Use real album folders instead of symbolic links.")
    folder.mkdir(parents=True, exist_ok=True)
    files = {"loose": set(), "views": set(), "thumbs": set()}
    for directory in (folder, folder / "views", folder / "thumbs"):
        if directory.is_symlink():
            raise SystemExit("Use real folders for thumbnails and views.")
        directory.mkdir(exist_ok=True)
        category = "loose" if directory == folder else directory.name
        for image in sorted(directory.iterdir(), key=lambda p: p.name):
            if image.name.startswith(".") or image.is_symlink() or not image.is_file():
                continue
            if image.suffix.lower() not in (".webp", ".web"):
                continue
            with image.open("rb") as f:
                header = f.read(12)
            if header[:4] != b"RIFF" or header[8:12] != b"WEBP":
                raise SystemExit("This file is not WebP: " + str(image) + ". No page changes made.")
            paths.append(image.relative_to(root).as_posix())
            files[category].add(image.name)
    visible = files["views"] | files["loose"]
    print(f"{name}: {len(visible)} photos, {len(visible & files['thumbs'])} with matching thumbnails.")
    for filename in sorted(visible - files["thumbs"]):
        print(f"  Using viewing copy in grid (no matching thumbnail): {filename}")
    for filename in sorted(files["thumbs"] - visible):
        print(f"  Skipping thumbnail without a viewing copy: {filename}")
if not paths:
    print("No WebP files found. The preview will show two empty albums.")
data = json.dumps(paths, ensure_ascii=True).replace("<", r"\u003c")
replacement = "/* ICTS-LIST */ " + data + " /* END-ICTS-LIST */"
result = re.sub(pattern, lambda m: replacement, source, count=1, flags=re.S)
if result != source:
    temp = site / ".icts-list.tmp"
    with temp.open("x", encoding="utf-8") as out:
        out.write(result)
    temp.replace(page)
print("Updated the photo list in icts.html. Photos and gallery.js were left unchanged.")
print("Preview:", page)
