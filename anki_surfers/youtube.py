"""YouTube's own embedded player, muted unless sound is turned on."""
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
  button { display: block; margin: 1em auto; font: inherit; padding: .4em 1em }
</style>
<body>
<script>
const id = VIDEO_ID;
let player, wanted = true, sound = SOUND;
let startedAt = 0, restarted = false;
const fail = text => {
  document.body.innerHTML = '<div id="msg"><span></span><button>Try again</button></div>';
  document.querySelector('#msg span').textContent = text;
  document.querySelector('#msg button').onclick = load;
};
// YouTube sometimes stops sending a video after about a minute (error 5).
// Carry on from there; if that gets nowhere, start over; then give up.
function recover() {
  const at = player.getCurrentTime() || 0;
  if (at - startedAt >= 10) restarted = false;
  else if (restarted) return fail('YouTube stopped sending this video (error 5).');
  else restarted = true;
  startedAt = restarted ? 0 : at;
  player.loadVideoById({videoId: id, startSeconds: startedAt});
  if (!wanted) player.pauseVideo();
}
function setPlaying(on) {
  wanted = on;
  if (player && player.playVideo) on ? player.playVideo() : player.pauseVideo();
}
function setSound(to) {
  sound = to;
  if (!player || !player.setVolume) return;
  player.setVolume(sound.volume);
  sound.on ? player.unMute() : player.mute();
}
function onYouTubeIframeAPIReady() {
  player = new YT.Player('player', {
    videoId: id,
    playerVars: {autoplay: 1, mute: 1, loop: 1, playlist: id, playsinline: 1, rel: 0,
                 origin: location.origin},
    events: {
      onReady: () => { setSound(sound); setPlaying(wanted); },
      onError: e => e.data === 5 ? recover() : fail([101, 150].includes(e.data)
        ? "This video's owner doesn't allow it to play outside YouTube."
        : 'YouTube could not play this video (error ' + e.data + ').'),
    },
  });
}
function load() {
  document.body.innerHTML = '<div id="player"></div>';
  startedAt = 0;
  restarted = false;
  if (window.YT && YT.Player) return onYouTubeIframeAPIReady();
  const api = document.createElement('script');
  api.src = 'https://www.youtube.com/iframe_api';
  api.onerror = () => fail('Could not reach YouTube. Check your internet connection.');
  document.head.append(api);
}
load();
</script>
"""


class _Identify(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info) -> None:
        # Only for requests from our own page. The player's own requests must keep
        # the Referer it sets, or YouTube has reason to doubt it's a real player.
        ours = info.initiator().host() == QUrl(APP_URL).host()
        if ours and info.requestUrl().host().endswith("youtube.com"):
            info.setHttpHeader(b"Referer", APP_URL.encode())


class YouTubeView(QWebEngineView):
    def __init__(self) -> None:
        super().__init__()
        self._interceptor = _Identify()
        self._profile = QWebEngineProfile(self)  # separate from Anki's, kept in memory
        self._profile.setUrlRequestInterceptor(self._interceptor)
        page = QWebEnginePage(self._profile, self)
        page.setAudioMuted(True)
        self._sound = {"on": False, "volume": 50}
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
        html = html.replace("SOUND", json.dumps(self._sound))
        self.setHtml(html, QUrl(APP_URL))

    def set_sound(self, on: bool, volume: int) -> None:
        self._sound = {"on": on, "volume": volume}
        self.page().setAudioMuted(not on)  # covers ads too
        self.page().runJavaScript(f"window.setSound && setSound({json.dumps(self._sound)})")

    def set_playing(self, on: bool) -> None:
        self.page().runJavaScript(f"window.setPlaying && setPlaying({json.dumps(on)})")
