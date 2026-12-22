"""Embedded editor. Keep drafts local until the user presses Apply."""
from dataclasses import asdict
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget, QPushButton,
                             QLabel, QSpinBox, QLineEdit, QButtonGroup)

from .config import Config, save


class Settings(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.fields = {}
        self.hide()
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setStyleSheet("""
            QWidget {color:#eceef5; font:12px 'DejaVu Sans'}
            QPushButton,QLineEdit,QSpinBox {background:#20232b; border:1px solid #30333d;
                border-radius:7px; padding:4px; min-height:17px}
            QSpinBox::up-button,QSpinBox::down-button {width:18px; border:none; padding-right:2px}
            QSpinBox::up-arrow {image:url("ASSETS/up.svg");width:9px;height:6px}
            QSpinBox::down-arrow {image:url("ASSETS/down.svg");width:9px;height:6px}
            QPushButton:hover,QLineEdit:focus,QSpinBox:focus {border-color:#74d9ad}
            QPushButton:checked {background:#183c32; color:#8ee9c2; border-color:#295846}
            QPushButton#apply {background:#74d9ad; color:#07251a; font-weight:bold}
            QPushButton#tab {border:0; padding:4px; font-size:11px; font-weight:bold}
            QPushButton#tab:checked {color:#9af4cc; background:#203f35}
            QLabel#note {color:#b6bcc9; font-size:10px}
        """.replace("ASSETS",Path(__file__).with_name("assets").as_posix()))
        body = QVBoxLayout(self)
        body.setContentsMargins(16, 2, 16, 13)
        body.setSpacing(6)
        tabs = QHBoxLayout()
        body.addLayout(tabs)
        self.group = QButtonGroup(self)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        for i, title in enumerate(("Layout", "Data", "Style", "Alerts")):
            b = QPushButton(title)
            b.setObjectName("tab")
            b.setCheckable(True)
            self.group.addButton(b, i)
            tabs.addWidget(b)
            page = QWidget()
            self.stack.addWidget(page)
            layout = QVBoxLayout(page)
            layout.setContentsMargins(0, 2, 0, 0)
            layout.setSpacing(3)
        self.group.idClicked.connect(self.stack.setCurrentIndex)
        self.group.button(0).setChecked(True)
        self.row(0, "Position", self.toggle("position", "Below panel", "Overlay"))
        self.row(0, "Offset  X / Y", self.spin("x_offset",-10000,10000),self.spin("y_offset",-10000,10000))
        self.row(0, "Pill  W / H", self.spin("width",196,320),self.spin("height",26,48))
        self.row(0, "Dashboard  W / H", self.spin("expanded_width",330,720),self.spin("expanded_height",390,840))
        self.row(0, "Animation", self.spin("animation_ms",0,2000," ms"))
        self.row(0, "Expand on", self.toggle("hover","Click","Hover"))
        self.row(1, "Claude Code", self.toggle("show_claude"))
        self.row(1, "Codex", self.toggle("show_codex"))
        self.row(1, "Herdr", self.toggle("show_herdr"))
        self.row(1, "Quota display", self.toggle("remaining","Used","Remaining"))
        self.row(1, "Quota refresh", self.spin("refresh_seconds",1,86400," s"))
        self.row(1, "Herdr discovery", self.spin("herdr_seconds",5,3600," s"))
        self.row(2, "Theme", self.toggle("theme","Midnight","Slate"))
        for k, name in (("claude_color","Claude accent"),("codex_color","Codex accent")):
            entry = QLineEdit()
            entry.setMaxLength(7)
            swatch = QLabel()
            swatch.setFixedSize(22,22)
            entry.textChanged.connect(lambda text, tile=swatch: self.tint(tile,text))
            self.fields[k] = entry
            self.row(2,name,swatch,entry)
        self.row(3, "Usage alerts", self.toggle("notify_quota"))
        self.row(3, "Levels %", *(self.spin(f"level{i}",1,100) for i in range(3)))
        self.row(3, "Quota restored", self.toggle("notify_reset"))
        self.row(3, "Input needed", self.toggle("notify_input"))
        self.row(3, "Agent completed", self.toggle("notify_done"))
        self.row(3, "Cooldown", self.spin("cooldown",0,86400," s"))
        self.note = QLabel()
        self.note.setObjectName("note")
        body.addWidget(self.note)
        footer = QHBoxLayout()
        body.addLayout(footer)
        reset = QPushButton("Defaults")
        reset.clicked.connect(lambda: self.populate(Config()))
        footer.addWidget(reset)
        footer.addStretch()
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(lambda: parent.settings_open(False))
        footer.addWidget(cancel)
        commit = QPushButton("Apply")
        commit.setObjectName("apply")
        commit.clicked.connect(self.apply)
        footer.addWidget(commit)
        self.stack.currentChanged.connect(self.hint)

    def hint(self):
        self.note.setText(("Overlay may overlap panel items.", "Keep one provider visible. Live minimum 30 s.",
                           "Enter colours in #RRGGBB format.", "Live only. Levels track usage consumed.")[self.stack.currentIndex()])

    def tint(self, tile, text):
        import re
        if re.fullmatch("#[0-9a-fA-F]{6}", text):
            tile.setStyleSheet(f"background:{text};border-radius:11px")

    def row(self, page, title, *controls):
        row = QHBoxLayout()
        row.setSpacing(5)
        row.addWidget(QLabel(title), 2)
        for control in controls:
            row.addWidget(control, 1 if len(controls)>1 else 2)
        self.stack.widget(page).layout().addLayout(row)

    def toggle(self, key, off="Hidden", on="Visible"):
        b = QPushButton()
        b.setCheckable(True)
        if key.startswith("notify_"):
            off, on = "Off", "On"
        b.setText(off)
        b.toggled.connect(lambda checked: b.setText(on if checked else off))
        self.fields[key] = b
        return b

    def spin(self, key, lo, hi, suffix=""):
        b = QSpinBox()
        b.setRange(lo,hi)
        b.setSuffix(suffix)
        b.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.fields[key] = b
        return b

    def populate(self,cfg):
        values = asdict(cfg)
        values.update(position=cfg.position=="overlay", theme=cfg.theme=="slate")
        for i,n in enumerate(cfg.thresholds):
            values[f"level{i}"] = n
        for key,b in self.fields.items():
            if isinstance(b,QSpinBox):
                b.setValue(values[key])
            elif isinstance(b,QLineEdit):
                b.setText(values[key])
            else:
                b.setChecked(values[key])
        self.hint()

    def apply(self):
        values = {}
        for k,b in self.fields.items():
            values[k] = (b.value() if isinstance(b,QSpinBox) else
                         b.text() if isinstance(b,QLineEdit) else b.isChecked())
        values["position"] = "overlay" if values["position"] else "below"
        values["theme"] = "slate" if values["theme"] else "midnight"
        values["thresholds"] = tuple(values.pop(f"level{i}") for i in range(3))
        try:
            cfg = Config(**values)
            save(cfg)
        except ValueError as error:
            self.note.setText(str(error))
            return
        except OSError:
            self.note.setText("Could not save settings.")
            return
        self.parent().apply_config(cfg)
