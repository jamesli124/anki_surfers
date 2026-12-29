"""Build dist/anki_surfers.ankiaddon. Includes any videos in user_files."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "anki_surfers"
SKIP = {"__pycache__", "meta.json", ".DS_Store", ".gitkeep"}

out = ROOT / "dist" / "anki_surfers.ankiaddon"
out.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(SRC.rglob("*")):
        rel = f.relative_to(SRC)
        if f.is_file() and not SKIP & set(rel.parts):
            z.write(f, rel)
print(out)
