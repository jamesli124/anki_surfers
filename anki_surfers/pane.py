"""The video pane beside the card."""
from __future__ import annotations

import random

from aqt import mw
from aqt.qt import QEvent, QObject, QSplitter, QStackedWidget, Qt, QUrl, qconnect
from aqt.utils import tooltip
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget

from .sources import VIDEO_DIR, choices, is_short, youtube_id
from .youtube import YouTubeView

MIN_WIDTH = 200  # also the narrowest player YouTube allows


class VideoPane(QObject):
    """Sits below Anki's toolbar, sharing the card's row.

    AMBOSS swaps the card view for its own two-pane splitter when it loads.
    Create this once every add-on has loaded: it wraps whatever is in the
    card's slot, so AMBOSS's splitter stays intact inside this one.
    """

    def __init__(self, config: dict) -> None:
        super().__init__(mw)
        card = mw.web
        while card.parentWidget() is not mw.form.centralwidget:
            card = card.parentWidget()
        slot = mw.mainLayout.indexOf(card)
        self.card = card
        self.config = config
        self.current: str | None = None
        self.aspect = 16 / 9
        self.youtube: YouTubeView | None = None

        self.video = QVideoWidget()
        # Fills the pane; anything that doesn't fit is cropped.
        self.video.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        self.video.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # answer keys stay with Anki
        # No QAudioOutput is attached, so files never make a sound.
        self.player = QMediaPlayer(self)
        self.player.setVideoOutput(self.video)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)
        qconnect(self.video.videoSink().videoSizeChanged, self._on_video_size)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.video)
        self.stack.setMinimumWidth(MIN_WIDTH)
        self.stack.hide()

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        mw.mainLayout.insertWidget(slot, self.splitter, 1)
        self.splitter.addWidget(card)
        self.splitter.addWidget(self.stack)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.installEventFilter(self)
        self._apply_side()

    # Size

    def eventFilter(self, obj: QObject, event: QEvent) -> bool:
        if obj is self.splitter and event.type() == QEvent.Type.Resize:
            self.fit()
        return False

    def _on_video_size(self) -> None:
        size = self.video.videoSink().videoSize()
        if size.width() > 0 and size.height() > 0:
            self.aspect = size.width() / size.height()
            self.fit()

    def fit(self) -> None:
        """Take the width the video needs at full height, up to half the window."""
        if self.stack.isHidden():
            return
        total = self.splitter.width() - self.splitter.handleWidth()
        width = min(round(self.splitter.height() * self.aspect), total // 2)
        width = max(width, MIN_WIDTH)
        sizes = [total - width, width]
        if self.splitter.widget(0) is self.stack:
            sizes.reverse()
        self.splitter.setSizes(sizes)

    def _apply_side(self) -> None:
        left = self.config.get("side") == "left"
        self.splitter.insertWidget(0 if left else 1, self.stack)

    # Playback

    def _load(self) -> bool:
        if self.current is not None:
            return True
        options = choices(self.config)
        if not options:
            tooltip("Anki Surfers has no videos yet. Add some in Tools > Add-ons > Config.")
            return False
        pick = self.config.get("play")
        self.current = pick if pick in options else random.choice(options)
        if youtube_id(self.current):
            if self.youtube is None:
                self.youtube = YouTubeView()
                self.stack.addWidget(self.youtube)
            self.aspect = 9 / 16 if is_short(self.current) else 16 / 9
            self.stack.setCurrentWidget(self.youtube)
            self.youtube.load_video(self.current)
        else:
            self.stack.setCurrentWidget(self.video)
            self.player.setSource(QUrl.fromLocalFile(str(VIDEO_DIR / self.current)))
        return True

    def _set_playing(self, on: bool) -> None:
        if self.current is None:
            return
        if self.youtube and self.stack.currentWidget() is self.youtube:
            self.youtube.set_playing(on)
        elif on:
            self.player.play()
        else:
            self.player.pause()

    def start(self) -> None:
        if not self._load():
            return
        if self.stack.isHidden():
            self.stack.show()
            self.fit()
        self._set_playing(True)

    def stop(self) -> None:
        self._set_playing(False)
        self.stack.hide()

    def reload(self, config: dict) -> None:
        """Pick up new settings. The caller starts playback again if needed."""
        self.stop()
        self.config = config
        self.current = None
        self.player.setSource(QUrl())
        if self.youtube is not None:
            self.stack.removeWidget(self.youtube)
            self.youtube.deleteLater()
            self.youtube = None
        self._apply_side()
