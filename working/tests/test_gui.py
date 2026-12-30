import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"  # never touches the real screen or clipboard
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QApplication

from keymat_app.gui import AboutDialog, MainWindow

# The offscreen platform always reports False here, so tests state who owns the clipboard.
OWNS = "keymat_app.gui.QApplication.clipboard"

app = QApplication.instance() or QApplication([])


class WindowTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = str(Path(folder.name) / "settings.ini")
        self.window = self.open()

    def open(self):
        return MainWindow(QSettings(self.path, QSettings.Format.IniFormat))

    def clipboard_owned(self, owned):
        clipboard = mock.Mock(wraps=QApplication.clipboard())
        clipboard.ownsClipboard = lambda: owned
        return mock.patch(OWNS, return_value=clipboard)

    def about_text(self):
        dialog = AboutDialog()
        return dialog.details.text()

    def text(self):
        return self.window.output.toPlainText()

    def test_opens_with_default_password(self):
        self.assertEqual(len(self.text()), 14)
        self.assertIn("Very strong", self.window.message.text())

    def test_options_regenerate(self):
        self.window.length.slider.setValue(30)
        self.assertEqual(len(self.text()), 30)
        self.window.symbols.setChecked(False)
        self.assertTrue(self.text().isalnum())
        self.assertFalse(self.window.symbol_set.isEnabled())

    def test_invalid_options_disable_copy_and_recover(self):
        self.window.symbol_set.setText("")
        self.assertEqual(self.text(), "")
        self.assertFalse(self.window.copy_button.isEnabled())
        self.window.reset_button.click()
        self.assertEqual(len(self.text()), 14)
        self.assertTrue(self.window.copy_button.isEnabled())

    def test_passphrase_tab(self):
        self.window.tabs.setCurrentIndex(1)
        self.assertEqual(len(self.text().split("-")), 5)
        self.window.separator.setCurrentIndex(self.window.separator.findData(" "))
        self.assertEqual(len(self.text().split(" ")), 5)

    def test_copy_and_clear(self):
        clipboard = QApplication.clipboard()
        self.window.copy_button.click()
        self.assertEqual(clipboard.text(), self.text())
        self.assertEqual(bytes(clipboard.mimeData().data("x-kde-passwordManagerHint")), b"secret")
        with self.clipboard_owned(True):
            self.window.clear_timer.timeout.emit()
        self.assertEqual(clipboard.text(), "")

    def test_clear_leaves_other_apps_clipboard_alone(self):
        self.window.copy_button.click()
        QApplication.clipboard().setText("something else")
        with self.clipboard_owned(False):
            self.window.clear_clipboard()
        self.assertEqual(QApplication.clipboard().text(), "something else")

    def test_close_clears_clipboard(self):
        self.window.copy_button.click()
        with self.clipboard_owned(True):
            self.window.close()
        self.assertEqual(QApplication.clipboard().text(), "")

    def test_exit_button_saves_and_closes(self):
        self.window.show()
        self.window.exit_button.click()
        self.assertFalse(self.window.isVisible())
        self.assertTrue(Path(self.path).exists())

    def test_about_button_opens_dialog(self):
        with mock.patch.object(AboutDialog, "exec") as opened:
            self.window.about_button.click()
        opened.assert_called_once()

    def test_about_github_link(self):
        self.assertIn("GNU GPL v3", self.about_text())
        with mock.patch("keymat_app.gui.GITHUB_URL", ""):
            self.assertIn("coming soon", self.about_text())
        with mock.patch("keymat_app.gui.GITHUB_URL", "https://github.com/a/b"):
            self.assertIn('href="https://github.com/a/b"', self.about_text())

    def test_settings_are_remembered_but_passwords_are_not(self):
        self.window.length.set_value(22)
        self.window.digits.setChecked(False)
        self.window.symbol_set.setText('!,;"%')
        self.window.add_digit.setChecked(True)
        self.window.separator.setCurrentIndex(self.window.separator.findData(""))
        password = self.text()
        self.window.close()
        self.assertNotIn(password, Path(self.path).read_text())
        before = self.window.password_options(), self.window.passphrase_options()
        self.window = self.open()
        self.assertEqual((self.window.password_options(), self.window.passphrase_options()), before)


if __name__ == "__main__":
    unittest.main()
