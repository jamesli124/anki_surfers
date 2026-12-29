"""Anki Surfers: a silent, looping video beside your reviews."""
from __future__ import annotations

import json

from aqt import gui_hooks, mw
from aqt.qt import QKeySequence, QShortcut, qconnect

from .pane import VideoPane
from .settings import SettingsDialog

CMD = "anki_surfers:toggle"
config = mw.addonManager.getConfig(__name__) or {}
wanted = bool(config.get("start_visible", True))
pane: VideoPane | None = None

# A light button in both themes: the dark controller has to stand out from dark
# mode and from custom background images.
BUTTON_CSS = """
#anki-surfers-btn {
  background: #f5f5f5 !important;
  border: 1px solid #b5b5b5 !important;
  border-radius: var(--border-radius) !important;
  box-shadow: 0 1px 2px rgba(20, 20, 20, .25);
  line-height: 1;
  margin-top: 3px;
  padding: 4px 9px !important;
}
#anki-surfers-btn:hover {
  border-color: var(--border-focus) !important;
  text-decoration: none;
}
"""

# Some add-ons (AMBOSS) pin their button to the corner with absolute
# positioning, on top of Anki's own right tray. Slide left past anything there.
TRAY_JS = """
(() => {
  const btn = document.getElementById('anki-surfers-btn');
  if (!btn) return;
  const place = () => {
    let shift = 5;
    btn.style.marginRight = shift + 'px';
    const others = [...document.querySelectorAll('body *')].filter(e =>
      !btn.contains(e) && !e.contains(btn) &&
      ['absolute', 'fixed'].includes(getComputedStyle(e).position));
    for (let i = 0; i < 10; i++) {
      const b = btn.getBoundingClientRect();
      const hit = others.map(e => e.getBoundingClientRect()).find(r =>
        r.width && r.height && r.left < b.right && r.right > b.left &&
        r.top < b.bottom && r.bottom > b.top);
      if (!hit) break;
      shift += b.right - hit.left + 6;
      btn.style.marginRight = shift + 'px';
    }
  };
  place();
  window.addEventListener('resize', place);
  window.addEventListener('load', place);
})();
"""


def in_use() -> bool:
    """Whether the current screen is one where the video belongs."""
    if config.get("show_everywhere"):
        return mw.state in ("deckBrowser", "overview", "review")
    return mw.state == "review"


def refresh() -> None:
    if pane is None:
        return
    active = in_use()
    if active and wanted:
        pane.start()
    else:
        pane.stop()
    mw.toolbar.web.eval(
        "{const b = document.getElementById('anki-surfers-btn');"
        f"if (b) b.style.visibility = {json.dumps('visible' if active else 'hidden')};}}"
    )


def toggle() -> None:
    global wanted
    if in_use():
        wanted = not wanted
        refresh()


def add_button(content: list[str], _toolbar) -> None:
    visibility = "visible" if in_use() else "hidden"
    content.insert(
        0,
        f"""<style>{BUTTON_CSS}</style><a id="anki-surfers-btn" class="hitem" href="#" tabindex="-1"
 title="Show or hide video" style="visibility:{visibility}"
 onclick="pycmd('{CMD}'); return false;">🎮</a><script>{TRAY_JS}</script>""",
    )


def on_message(handled, message, _context):
    if message == CMD:
        toggle()
        return (True, None)
    return handled


def save_settings(new: dict) -> None:
    global config
    config = new
    mw.addonManager.writeConfig(__name__, new)
    shortcut.setKey(QKeySequence(new["shortcut"]))
    if pane is not None:
        pane.reload(new)
    refresh()


def open_settings() -> None:
    SettingsDialog(config, save_settings).exec()


def setup() -> None:
    global pane
    pane = VideoPane(config, open_settings)
    refresh()


shortcut = QShortcut(QKeySequence(config.get("shortcut", "")), mw)
qconnect(shortcut.activated, toggle)
mw.addonManager.setConfigAction(__name__, open_settings)
gui_hooks.top_toolbar_will_set_right_tray_content.append(add_button)
gui_hooks.webview_did_receive_js_message.append(on_message)
gui_hooks.state_did_change.append(lambda *_: refresh())
gui_hooks.profile_will_close.append(lambda: pane and pane.stop())
gui_hooks.main_window_did_init.append(setup)
