"""The window behind the Config button in Tools > Add-ons."""
from __future__ import annotations

from collections.abc import Callable

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QKeySequence,
    QKeySequenceEdit,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    Qt,
    qconnect,
)
from aqt.utils import openFolder, showWarning

from .sources import VIDEO_DIR, choices, video_files, youtube_id


class SettingsDialog(QDialog):
    def __init__(self, config: dict, on_save: Callable[[dict], None]) -> None:
        super().__init__(mw.app.activeWindow() or mw)
        self.setWindowTitle("Anki Surfers")
        self.setMinimumWidth(520)
        self.config = config
        self.on_save = on_save

        self.play = QComboBox()
        self.folder = QPushButton("Open video folder")
        self.folder.setAutoDefault(False)
        self.links = QPlainTextEdit("\n".join(config.get("youtube_urls", [])))
        self.links.setPlaceholderText("One YouTube link per line")
        self.links.setFixedHeight(90)
        privacy = QLabel(
            "Playing a link connects to YouTube, under "
            '<a href="https://www.youtube.com/t/terms">YouTube\'s terms</a> and '
            '<a href="https://policies.google.com/privacy">Google\'s privacy policy</a>.'
        )
        privacy.setOpenExternalLinks(True)
        privacy.setWordWrap(True)
        self.side = QComboBox()
        self.side.addItem("Right", "right")
        self.side.addItem("Left", "left")
        self.side.setCurrentIndex(max(0, self.side.findData(config.get("side"))))
        self.shortcut = QKeySequenceEdit(QKeySequence(config.get("shortcut", "")))
        self.sound = QCheckBox("Play sound")
        self.sound.setChecked(bool(config.get("sound", False)))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setValue(int(config.get("volume", 50)))
        self.volume.setEnabled(self.sound.isChecked())
        self.visible = QCheckBox("Start with the video showing")
        self.visible.setChecked(bool(config.get("start_visible", True)))
        self.everywhere = QCheckBox("Keep it on outside reviews, such as in the deck list")
        self.everywhere.setChecked(bool(config.get("show_everywhere", False)))
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )

        form = QFormLayout(self)
        form.addRow("Play", self.play)
        form.addRow("Video files", self.folder)
        form.addRow("YouTube links", self.links)
        form.addRow("", privacy)
        form.addRow("", self.sound)
        form.addRow("Volume", self.volume)
        form.addRow("Side", self.side)
        form.addRow("Show/hide shortcut", self.shortcut)
        form.addRow("", self.visible)
        form.addRow("", self.everywhere)
        form.addRow(buttons)

        qconnect(self.folder.clicked, self.open_folder)
        qconnect(self.links.textChanged, self.refresh_choices)
        qconnect(self.sound.toggled, self.volume.setEnabled)
        qconnect(buttons.accepted, self.accept)
        qconnect(buttons.rejected, self.reject)
        self.refresh_choices(config.get("play"))

    def _urls(self) -> list[str]:
        return [u.strip() for u in self.links.toPlainText().splitlines() if u.strip()]

    def refresh_choices(self, selected: str | None = None) -> None:
        selected = selected or self.play.currentData()
        self.play.clear()
        self.play.addItem("Random", "random")
        for item in choices({"youtube_urls": self._urls()}):
            self.play.addItem(item, item)
        self.play.setCurrentIndex(max(0, self.play.findData(selected)))

    def event(self, event) -> bool:
        # Files may have been added while the folder was open.
        if event.type() == event.Type.WindowActivate:
            self.refresh_choices()
        return super().event(event)

    def open_folder(self) -> None:
        video_files()  # creates the folder if it's missing
        openFolder(str(VIDEO_DIR))

    def accept(self) -> None:
        bad = [u for u in self._urls() if not youtube_id(u)]
        if bad:
            showWarning("These don't look like YouTube links:\n\n" + "\n".join(bad), self)
            return
        self.on_save(
            {
                **self.config,
                "play": self.play.currentData(),
                "youtube_urls": self._urls(),
                "sound": self.sound.isChecked(),
                "volume": self.volume.value(),
                "side": self.side.currentData(),
                "shortcut": self.shortcut.keySequence().toString(),
                "start_visible": self.visible.isChecked(),
                "show_everywhere": self.everywhere.isChecked(),
            }
        )
        super().accept()
