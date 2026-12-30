"""Start real Anki with the built add-on and check it in a review.

Run after build.py: python tests/smoke.py [folder for screenshots]
Needs aqt[qt6], ffmpeg and a display (xvfb-run on a server).
"""
import faulthandler
import os
import subprocess
import sys
import tempfile
import traceback
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None

base = Path(tempfile.mkdtemp())
os.environ["TMPDIR"] = str(base)  # Anki finds running copies of itself through this
tempfile.tempdir = None
addon = base / "addons21" / "anki_surfers"
addon.mkdir(parents=True)
zipfile.ZipFile(ROOT / "dist" / "anki_surfers.ankiaddon").extractall(addon)
clip = base / "clip.mp4"
subprocess.run(
    ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=360x800:r=30:d=3"]
    + ["-f", "lavfi", "-i", "sine=d=3", "-c:a", "aac"]
    + ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(clip)],
    check=True,
)

import aqt  # noqa: E402
from aqt import gui_hooks  # noqa: E402
from aqt.profiles import ProfileManager  # noqa: E402
from aqt.qt import QEventLoop, QTimer  # noqa: E402

pm = ProfileManager(base)
pm.setupMeta()
pm.meta.update(defaultLang="en_US", firstRun=False)
pm.create("Test")
pm.load("Test")
pm.save()
pm.db.close()


def wait(ms: int) -> None:
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def shot(name: str) -> None:
    if SHOTS:
        SHOTS.mkdir(exist_ok=True)
        aqt.mw.grab().save(str(SHOTS / f"{name}.png"))


def click_button() -> None:
    aqt.mw.toolbar.web.eval("document.getElementById('anki-surfers-btn').click()")
    wait(800)


def check() -> None:
    mw = aqt.mw
    addon = sys.modules["anki_surfers"]
    pane = addon.pane
    note = mw.col.new_note(mw.col.models.by_name("Basic"))
    note["Front"], note["Back"] = "Question", "Answer"
    mw.col.add_note(note, mw.col.decks.id("Default"))
    mw.resize(1200, 800)
    assert pane.stack.isHidden(), "hidden outside reviews"

    mw.col.decks.select(mw.col.decks.id("Default"))
    mw.moveToState("review")
    wait(1500)
    assert mw.state == "review"
    assert pane.stack.currentWidget() is pane.welcome and pane.stack.isVisible()
    shot("first-run")

    from anki_surfers.settings import SettingsDialog
    from anki_surfers.sources import VIDEO_DIR, video_files

    video_files()
    (VIDEO_DIR / clip.name).write_bytes(clip.read_bytes())
    dialog = SettingsDialog(addon.config, addon.save_settings)
    assert dialog.play.findData(clip.name) > 0, "new file is offered"
    dialog.accept()
    wait(2000)
    assert pane.player.position() > 0, "video plays"
    assert pane.player.audioOutput() is None, "silent by default"
    fitted = pane.stack.height() * 360 / 800
    assert abs(pane.stack.width() - fitted) < 5, "pane fits a vertical video"
    shot("review")

    source = pane.player.source()
    dialog = SettingsDialog(addon.config, addon.save_settings)
    assert not dialog.volume.isEnabled()
    dialog.sound.setChecked(True)
    dialog.volume.setValue(100)
    dialog.accept()
    wait(300)
    assert pane.player.audioOutput().volume() == 1, "sound turns on"
    assert pane.player.source() == source, "the same video"
    assert pane.player.position() != 0 and pane.stack.isVisible(), "without a restart"
    addon.save_settings({**addon.config, "sound": False})
    assert pane.player.audioOutput() is None, "sound turns off"

    click_button()
    assert pane.stack.isHidden(), "button hides the video"
    click_button()
    assert pane.stack.isVisible(), "button shows it again"

    mw.moveToState("deckBrowser")
    wait(500)
    assert pane.stack.isHidden(), "hides after a review by default"
    dialog = SettingsDialog(addon.config, addon.save_settings)
    dialog.everywhere.setChecked(True)
    dialog.accept()
    wait(1000)
    assert pane.stack.isVisible(), "the option shows it on the deck list"
    shot("deck-list")
    position = pane.player.position()
    for state in ("overview", "review", "deckBrowser"):
        mw.moveToState(state)
        wait(300)
        assert pane.stack.isVisible(), f"stays on in {state}"
    assert pane.player.position() != position, "keeps playing"
    click_button()
    assert pane.stack.isHidden(), "button works on the deck list"


def run() -> None:
    try:
        check()
    except BaseException:
        traceback.print_exc(file=sys.__stderr__)
        code = 1
    else:
        print("Smoke test passed on Anki", aqt.appVersion)
        code = 0
    sys.stdout.flush()
    sys.__stderr__.flush()
    os._exit(code)


faulthandler.dump_traceback_later(60, exit=True, file=sys.__stderr__)  # never hang
gui_hooks.main_window_did_init.append(lambda: QTimer.singleShot(1000, run))
sys.argv = ["anki", "-b", str(base), "-p", "Test"]
aqt.run()
sys.exit("Anki closed before the checks ran")
