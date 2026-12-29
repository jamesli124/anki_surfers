import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from build import SRC, build  # noqa: E402


def test_package_holds_only_code():
    clip = SRC / "user_files" / "test-clip.mp4"
    clip.parent.mkdir(exist_ok=True)
    clip.write_bytes(b"x")
    try:
        names = zipfile.ZipFile(build()).namelist()
    finally:
        clip.unlink()
    assert {"__init__.py", "manifest.json", "config.json", "LICENSE"} <= set(names)
    assert {Path(n).suffix for n in names} <= {".py", ".json", ""}
    assert not any("__pycache__" in n for n in names)
