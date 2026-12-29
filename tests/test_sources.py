import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "sources", Path(__file__).parent.parent / "anki_surfers" / "sources.py"
)
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)

ID = "Bs0mbIUlGgw"


@pytest.mark.parametrize(
    "url",
    [
        f"https://www.youtube.com/watch?v={ID}&time_continue=43",
        f"youtube.com/watch?app=desktop&v={ID}",
        f"https://m.youtube.com/watch?v={ID}",
        f"https://youtu.be/{ID}?t=43",
        f"https://www.youtube.com/shorts/{ID}",
        f"https://www.youtube.com/embed/{ID}",
    ],
)
def test_reads_id(url):
    assert sources.youtube_id(url) == ID


@pytest.mark.parametrize(
    "url", ["", "hello", "https://example.com/watch?v=" + ID, "https://youtu.be/short"]
)
def test_rejects_other_text(url):
    assert sources.youtube_id(url) is None
