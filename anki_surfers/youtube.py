"""YouTube's own embedded player, always muted."""
from __future__ import annotations

import json

from aqt import mw
from aqt.qt import (
    QApplication,
    QDesktopServices,
    QUrl,
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
    QWebEngineView,
    qconnect,
)
from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor

from .sources import youtube_id

# YouTube refuses to play (error 153) unless the app identifies itself here.
APP_URL = "https://com.anki-surfers.addon/"

PAGE = """<!doctype html>
<style>
  html, body { margin: 0; height: 100%; background: #000; overflow: hidden }
  #player { width: 100%; height: 100%; border: 0 }
  #msg { color: #ccc; font: 15px sans-serif; padding: 2em; text-align: center }
</style>
<div id="player"></div>
<script>
let player, wanted = true;
const fail = text => {
  document.body.innerHTML = '<div id="msg"></div>';
  document.getElementById('msg').textContent = text;
};
function setPlaying(on) {
  wanted = on;
  if (player && player.playVideo) on ? player.playVideo() : player.pauseVideo();
}
function onYouTubeIframeAPIReady() {
  const id = VIDEO_ID;
  player = new YT.Player('player', {
    videoId: id,
    playerVars: {autoplay: 1, mute: 1, loop: 1, playlist: id, playsinline: 1, rel: 0},
    events: {
      onReady: e => { e.target.mute(); setPlaying(wanted); },
      onError: e => fail([101, 150].includes(e.data)
        ? "This video's owner doesn't allow it to play outside YouTube."
        : 'YouTube could not play this video (error ' + e.data + ').'),
    },
  });
}
</script>
<script src="https://www.youtube.com/iframe_api"
  onerror="fail('Could not reach YouTube. Check your internet connection.')"></script>
"""


class _Identify(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info) -> None:
        if info.requestUrl().host().endswith(("youtube.com", "youtube-nocookie.com")):
            info.setHttpHeader(b"Referer", APP_URL.encode())


class YouTubeView(QWebEngineView):
    def __init__(self) -> None:
        super().__init__()
        self._interceptor = _Identify()
        self._profile = QWebEngineProfile(self)  # separate from Anki's, kept in memory
        self._profile.setUrlRequestInterceptor(self._interceptor)
        page = QWebEnginePage(self._profile, self)
        page.setAudioMuted(True)
        attr = QWebEngineSettings.WebAttribute
        page.settings().setAttribute(attr.PlaybackRequiresUserGesture, False)
        page.settings().setAttribute(attr.FocusOnNavigationEnabled, False)
        qconnect(
            page.newWindowRequested,
            lambda req: QDesktopServices.openUrl(req.requestedUrl()),
        )
        self.setPage(page)
        qconnect(QApplication.instance().focusChanged, self._return_focus)

    def _return_focus(self, _old, new) -> None:
        """After a click on the player, give the keyboard back to the card."""
        if new is not None and (new is self or self.isAncestorOf(new)):
            mw.web.setFocus()

    def load_video(self, url: str) -> None:
        html = PAGE.replace("VIDEO_ID", json.dumps(youtube_id(url)))
        self.setHtml(html, QUrl(APP_URL))

    def set_playing(self, on: bool) -> None:
        self.page().runJavaScript(f"window.setPlaying && setPlaying({json.dumps(on)})")
