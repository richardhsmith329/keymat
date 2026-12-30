# SPDX-FileCopyrightText: 2026 richardhsmith329
# SPDX-License-Identifier: GPL-3.0-or-later

"""The desktop window."""

import sys
from pathlib import Path

from PyQt6.QtCore import QMimeData, QSettings, Qt, QTimer
from PyQt6.QtGui import QFontDatabase, QIcon, QKeySequence, QShortcut, QTextOption
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QPlainTextEdit, QProgressBar, QPushButton, QSlider, QSpinBox, QTabWidget,
    QVBoxLayout, QWidget,
)

from . import APP_NAME, COPYRIGHT, GITHUB_URL, LICENCE_URL, VERSION, core

ICON_PATH = Path(__file__).parent / "data" / "keymat.svg"
CLIPBOARD_SECONDS = 45
SEPARATORS = [("Hyphen  -", "-"), ("Space", " "), ("Full stop  .", "."),
              ("Underscore  _", "_"), ("None", "")]


class NumberControl(QWidget):
    """A slider and a number box that stay in step."""

    def __init__(self, low: int, high: int, value: int, name: str):
        super().__init__()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.box = QSpinBox()
        for control in (self.slider, self.box):
            control.setRange(low, high)
            control.setValue(value)
            control.setAccessibleName(name)
        self.slider.valueChanged.connect(self.box.setValue)
        self.box.valueChanged.connect(self.slider.setValue)
        self.changed = self.box.valueChanged

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.slider, 1)
        layout.addWidget(self.box)

    def value(self) -> int:
        return self.box.value()

    def set_value(self, value: int) -> None:
        self.box.setValue(value)


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        icon = QLabel()
        icon.setPixmap(QIcon(str(ICON_PATH)).pixmap(64, 64))
        github = (f'<a href="{GITHUB_URL}">{GITHUB_URL.removeprefix("https://")}</a>'
                  if GITHUB_URL else "coming soon")
        self.details = QLabel(
            f"<h2>{APP_NAME}</h2>"
            f"<p>Version {VERSION}<br>Secure password and passphrase generator</p>"
            "<p>In military signals, <i>keymat</i> is keying material: "
            "the secrets that keep communications secure.</p>"
            f"<p>GitHub: {github}</p>"
            f'<p>{COPYRIGHT}<br>Licence: <a href="{LICENCE_URL}">GNU GPL v3 or later</a>. '
            "You may use, share and change this app under its terms. "
            "It comes with no warranty.</p>"
            '<p>Word list: <a href="https://www.eff.org/dice">EFF large wordlist</a>, '
            '<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a></p>'
        )
        self.details.setTextFormat(Qt.TextFormat.RichText)
        self.details.setWordWrap(True)
        self.details.setMinimumWidth(340)
        self.details.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self.details.setOpenExternalLinks(True)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)

        content = QHBoxLayout()
        content.setSpacing(16)
        content.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
        content.addWidget(self.details, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.addLayout(content)
        layout.addWidget(buttons)


class MainWindow(QWidget):
    def __init__(self, settings: QSettings):
        super().__init__()
        self.settings = settings
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(ICON_PATH)))

        self.output = QPlainTextEdit(readOnly=True)
        self.output.setAccessibleName("Generated password")
        font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        font.setPointSize(16)
        self.output.setFont(font)
        self.output.setMinimumHeight(120)

        self.strength_bar = QProgressBar(textVisible=False)
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setMaximumHeight(8)
        self.message = QLabel()

        self.generate_button = QPushButton("Generate")
        self.copy_button = QPushButton("Copy")
        self.generate_button.setToolTip("Ctrl+R")
        self.copy_button.setToolTip("Ctrl+Shift+C")
        self.generate_button.clicked.connect(self.generate)
        self.copy_button.clicked.connect(self.copy)
        QShortcut(QKeySequence("Ctrl+R"), self, self.generate)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, self.copy)
        buttons = QHBoxLayout()
        buttons.addWidget(self.generate_button, 1)
        buttons.addWidget(self.copy_button, 1)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._password_tab(), "Password")
        self.tabs.addTab(self._passphrase_tab(), "Passphrase")

        self.reset_button = QPushButton("Reset to defaults")
        self.reset_button.clicked.connect(self.reset)
        self.about_button = QPushButton("About")
        self.about_button.clicked.connect(self.show_about)
        self.exit_button = QPushButton("Exit")
        self.exit_button.setToolTip("Ctrl+Q")
        self.exit_button.clicked.connect(self.close)
        QShortcut(QKeySequence("Ctrl+Q"), self, self.close)
        footer = QHBoxLayout()
        footer.addWidget(self.reset_button)
        footer.addStretch(1)
        footer.addWidget(self.about_button)
        footer.addWidget(self.exit_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(10)
        layout.addWidget(self.output, 1)
        layout.addWidget(self.strength_bar)
        layout.addWidget(self.message)
        layout.addLayout(buttons)
        layout.addWidget(self.tabs)
        layout.addLayout(footer)

        self.clear_timer = QTimer(self, singleShot=True)
        self.clear_timer.timeout.connect(self.clear_clipboard)

        self._load()
        self._connect_options()
        self.generate()
        self.resize(480, self.minimumSizeHint().height())

    def _password_tab(self) -> QWidget:
        self.length = NumberControl(core.MIN_LENGTH, core.MAX_LENGTH, 14, "Length")
        self.lowercase = QCheckBox("Lowercase letters (a-z)")
        self.uppercase = QCheckBox("Uppercase letters (A-Z)")
        self.digits = QCheckBox("Numbers (0-9)")
        self.symbols = QCheckBox("Special characters")
        self.symbol_set = QLineEdit()
        self.symbol_set.setAccessibleName("Special characters to use")
        self.symbol_set.setToolTip("Remove any characters a website does not accept")
        self.avoid_ambiguous = QCheckBox("Avoid look-alikes (0/O, 1/l/I)")

        tab = QWidget()
        form = QFormLayout(tab)
        form.addRow("Length", self.length)
        form.addRow("Include", self.lowercase)
        form.addRow("", self.uppercase)
        form.addRow("", self.digits)
        form.addRow("", self.symbols)
        form.addRow("", self.symbol_set)
        form.addRow("", self.avoid_ambiguous)
        return tab

    def _passphrase_tab(self) -> QWidget:
        self.words = NumberControl(core.MIN_WORDS, core.MAX_WORDS, 5, "Number of words")
        self.separator = QComboBox()
        for label, value in SEPARATORS:
            self.separator.addItem(label, value)
        self.capitalise = QCheckBox("Capitalise each word")
        self.add_digit = QCheckBox("Add a number")

        tab = QWidget()
        form = QFormLayout(tab)
        form.addRow("Words", self.words)
        form.addRow("Separator", self.separator)
        form.addRow("Options", self.capitalise)
        form.addRow("", self.add_digit)
        return tab

    def _connect_options(self) -> None:
        self.symbols.toggled.connect(self.symbol_set.setEnabled)
        for number in (self.length, self.words):
            number.changed.connect(self.generate)
        for box in (self.lowercase, self.uppercase, self.digits, self.symbols,
                    self.avoid_ambiguous, self.capitalise, self.add_digit):
            box.toggled.connect(self.generate)
        self.symbol_set.textChanged.connect(self.generate)
        self.separator.currentIndexChanged.connect(self.generate)
        self.tabs.currentChanged.connect(self.generate)

    # Options

    def password_options(self) -> core.PasswordOptions:
        return core.PasswordOptions(
            length=self.length.value(),
            lowercase=self.lowercase.isChecked(),
            uppercase=self.uppercase.isChecked(),
            digits=self.digits.isChecked(),
            symbols=self.symbols.isChecked(),
            symbol_set=self.symbol_set.text(),
            avoid_ambiguous=self.avoid_ambiguous.isChecked(),
        )

    def passphrase_options(self) -> core.PassphraseOptions:
        return core.PassphraseOptions(
            words=self.words.value(),
            separator=self.separator.currentData(),
            capitalise=self.capitalise.isChecked(),
            add_digit=self.add_digit.isChecked(),
        )

    def _apply(self, password: core.PasswordOptions, phrase: core.PassphraseOptions) -> None:
        self.length.set_value(password.length)
        self.lowercase.setChecked(password.lowercase)
        self.uppercase.setChecked(password.uppercase)
        self.digits.setChecked(password.digits)
        self.symbols.setChecked(password.symbols)
        self.symbol_set.setText(password.symbol_set)
        self.symbol_set.setEnabled(password.symbols)
        self.avoid_ambiguous.setChecked(password.avoid_ambiguous)
        self.words.set_value(phrase.words)
        self.separator.setCurrentIndex(max(0, self.separator.findData(phrase.separator)))
        self.capitalise.setChecked(phrase.capitalise)
        self.add_digit.setChecked(phrase.add_digit)

    def reset(self) -> None:
        self._apply(core.PasswordOptions(), core.PassphraseOptions())
        self.generate()

    def _load(self) -> None:
        """Restore the last used options. Passwords themselves are never saved."""
        def restore(group, defaults):
            return type(defaults)(**{
                name: self.settings.value(f"{group}/{name}", default, type=type(default))
                for name, default in vars(defaults).items()
            })
        self._apply(restore("password", core.PasswordOptions()),
                    restore("passphrase", core.PassphraseOptions()))
        self.tabs.setCurrentIndex(self.settings.value("tab", 0, type=int))

    def _save(self) -> None:
        for group, options in (("password", self.password_options()),
                               ("passphrase", self.passphrase_options())):
            for name, value in vars(options).items():
                self.settings.setValue(f"{group}/{name}", value)
        self.settings.setValue("tab", self.tabs.currentIndex())
        self.settings.sync()

    # Actions

    def generate(self) -> None:
        try:
            if self.tabs.currentIndex() == 0:
                options = self.password_options()
                text, bits = core.generate_password(options), core.password_entropy(options)
                wrap = QTextOption.WrapMode.WrapAnywhere
            else:
                options = self.passphrase_options()
                text, bits = core.generate_passphrase(options), core.passphrase_entropy(options)
                wrap = QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere
        except ValueError as error:
            self.output.clear()
            self.strength_bar.setValue(0)
            self.message.setText(str(error))
            self.copy_button.setEnabled(False)
            return
        self.output.setWordWrapMode(wrap)
        self.output.setPlainText(text)
        self.strength_bar.setValue(min(100, round(bits)))
        self.message.setText(f"{core.strength_label(bits)} ({bits:.0f} bits)")
        self.copy_button.setEnabled(True)

    def show_about(self) -> None:
        AboutDialog(self).exec()

    def copy(self) -> None:
        text = self.output.toPlainText()
        if not text:
            return
        data = QMimeData()
        data.setText(text)
        # Asks clipboard managers, including KDE's Klipper, not to keep a history entry.
        data.setData("x-kde-passwordManagerHint", b"secret")
        QApplication.clipboard().setMimeData(data)
        self.clear_timer.start(CLIPBOARD_SECONDS * 1000)
        self.message.setText(f"Copied. Clears in {CLIPBOARD_SECONDS} seconds, or when you close this window.")

    def clear_clipboard(self) -> None:
        self.clear_timer.stop()
        clipboard = QApplication.clipboard()
        # If something else has been copied since, leave it alone.
        if clipboard.ownsClipboard():
            # Wayland may ignore a clear request from a window without focus. Pastes are
            # served by this app, so emptying the data first makes them return nothing.
            clipboard.mimeData().clear()
            clipboard.clear()
            if self.message.text().startswith("Copied"):
                self.message.setText("Clipboard cleared.")

    def closeEvent(self, event) -> None:
        self._save()
        if self.clear_timer.isActive():
            self.clear_clipboard()
        super().closeEvent(event)


def run() -> int:
    app = QApplication(sys.argv[:1])
    app.setApplicationName("keymat")
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName("keymat")
    window = MainWindow(QSettings("keymat", "keymat"))
    window.show()
    return app.exec()
