"""Build dist/anki_surfers.ankiaddon. Videos in user_files are left out."""
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "anki_surfers"
SKIP = {"__pycache__", "meta.json", ".DS_Store", "user_files"}


def build() -> Path:
    out = ROOT / "dist" / "anki_surfers.ankiaddon"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(ROOT / "LICENSE", "LICENSE")
        for f in sorted(SRC.rglob("*")):
            rel = f.relative_to(SRC)
            if f.is_file() and not SKIP & set(rel.parts):
                z.write(f, rel)
    return out


if __name__ == "__main__":
    print(build())
