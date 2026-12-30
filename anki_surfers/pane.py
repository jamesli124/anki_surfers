"""The video pane beside the card."""
from __future__ import annotations

import random
from collections.abc import Callable

from aqt import mw
from aqt.qt import (
    QEvent,
    QLabel,
    QObject,
    QPushButton,
    QSplitter,
    QStackedWidget,
    Qt,
    QUrl,
    QVBoxLayout,
    QWidget,
    qconnect,
)
from PyQt6.QtMultimedia import QAudio, QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget

from .sources import VIDEO_DIR, choices, is_short, youtube_id
from .youtube import YouTubeView

MIN_WIDTH = 200  # also the narrowest player YouTube allows


def _welcome(open_settings: Callable[[], None]) -> QWidget:
    """Shown in place of the video until there is something to play."""
    text = QLabel(
        "<h3>Pick something to watch</h3>"
        "Add a video file or paste a YouTube link, and it will play here "
        "while you review."
    )
    text.setWordWrap(True)
    text.setAlignment(Qt.AlignmentFlag.AlignCenter)
    button = QPushButton("Add a video")
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # answer keys stay with Anki
    qconnect(button.clicked, lambda: open_settings())
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.addStretch()
    layout.addWidget(text)
    layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)
    layout.addStretch()
    return box


class VideoPane(QObject):
    """Sits below Anki's toolbar, sharing the card's row.

    AMBOSS swaps the card view for its own two-pane splitter when it loads.
    Create this once every add-on has loaded: it wraps whatever is in the
    card's slot, so AMBOSS's splitter stays intact inside this one.
    """

    def __init__(self, config: dict, open_settings: Callable[[], None]) -> None:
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
        self.player = QMediaPlayer(self)
        self.player.setVideoOutput(self.video)
        self.player.setLoops(QMediaPlayer.Loops.Infinite)
        qconnect(self.video.videoSink().videoSizeChanged, self._on_video_size)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.video)
        self.welcome = _welcome(open_settings)
        self.stack.addWidget(self.welcome)
        self.stack.setMinimumWidth(MIN_WIDTH)
        self.stack.hide()

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        mw.mainLayout.insertWidget(slot, self.splitter, 1)
        self.splitter.addWidget(card)
        self.splitter.addWidget(self.stack)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.installEventFilter(self)
        self._apply_side()
        self._apply_sound()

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
        slot = 0 if self.config.get("side") == "left" else 1
        if self.splitter.indexOf(self.stack) != slot:
            self.splitter.insertWidget(slot, self.stack)
            self.fit()

    # Sound

    def _apply_sound(self) -> None:
        on = bool(self.config.get("sound"))
        volume = max(0, min(100, int(self.config.get("volume", 50))))
        if on:
            output = self.player.audioOutput() or QAudioOutput(self)
            scale = QAudio.VolumeScale
            output.setVolume(
                QAudio.convertVolume(
                    volume / 100, scale.LogarithmicVolumeScale, scale.LinearVolumeScale
                )
            )
            self.player.setAudioOutput(output)
        elif (output := self.player.audioOutput()) is not None:
            # Without an output, files can't make a sound.
            self.player.setAudioOutput(None)
            output.deleteLater()
        if self.youtube is not None:
            self.youtube.set_sound(on, volume)

    # Playback

    def _load(self) -> None:
        if self.current is not None:
            return
        options = choices(self.config)
        if not options:
            self.aspect = 9 / 16
            self.stack.setCurrentWidget(self.welcome)
            return
        pick = self.config.get("play")
        self.current = pick if pick in options else random.choice(options)
        if youtube_id(self.current):
            if self.youtube is None:
                self.youtube = YouTubeView()
                self.stack.addWidget(self.youtube)
                self._apply_sound()
            self.aspect = 9 / 16 if is_short(self.current) else 16 / 9
            self.stack.setCurrentWidget(self.youtube)
            self.youtube.load_video(self.current)
        else:
            self.stack.setCurrentWidget(self.video)
            self.player.setSource(QUrl.fromLocalFile(str(VIDEO_DIR / self.current)))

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
        self._load()
        if self.stack.isHidden():
            self.stack.show()
            self.fit()
        self._set_playing(True)

    def stop(self) -> None:
        self._set_playing(False)
        self.stack.hide()

    def reload(self, config: dict) -> None:
        """Pick up new settings. The caller starts playback again if needed."""
        same_video = all(self.config.get(k) == config.get(k) for k in ("play", "youtube_urls"))
        self.config = config
        self._apply_side()
        self._apply_sound()
        if same_video and self.current is not None:
            return  # keep playing from the same spot
        self.stop()
        self.current = None
        self.player.setSource(QUrl())
        if self.youtube is not None:
            self.stack.removeWidget(self.youtube)
            self.youtube.deleteLater()
            self.youtube = None
