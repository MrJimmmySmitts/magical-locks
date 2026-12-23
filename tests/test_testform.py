"""Tests for the tester form: what the game fills in, how it opens, and that it's all there."""

from __future__ import annotations

import re
import tempfile
import unittest
import webbrowser
from pathlib import Path
from unittest import mock

import magicallocks
from magicallocks.testform import BLANKS, NAME, form_page, open_form

EMAIL = "hello@alloworld.com.au"


class PageTests(unittest.TestCase):
    def test_the_version_and_system_are_filled_in(self) -> None:
        page = form_page("win32")
        self.assertNotIn(BLANKS, page)
        self.assertIn(f'data-version="{magicallocks.__version__}" data-system="Windows"', page)
        self.assertIn('data-system="Linux"', form_page("linux"))
        self.assertIn('data-system="Mac"', form_page("darwin"))
        self.assertIn('"Mac"', page, "an answer the form offers")
        self.assertIn('data-system=""', form_page("plan9"), "left for the tester")

    def test_it_covers_what_testers_are_asked_and_says_where_to_send_it(self) -> None:
        page = form_page()
        for part in ("(UI)", "(UX)", "Balance", "replayability", "Open comments", EMAIL):
            self.assertIn(part, page)

    def test_no_question_shares_a_key_or_must_be_answered(self) -> None:
        page = form_page()
        keys = re.findall(r'^ {4}\["([\w-]+)", "(?:one|many|line|text)"', page, re.MULTILINE)
        self.assertGreater(len(keys), 30)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertNotIn("required", page)

    def test_it_loads_and_sends_nothing(self) -> None:
        page = form_page()
        for way in (
            "http:",
            "https:",
            "fetch(",
            "XMLHttpRequest",
            "sendBeacon",
            " src=",
            "@import",
        ):
            self.assertNotIn(way, page)


class OpenTests(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve() / "a new folder"

    def test_a_copy_is_written_and_opened(self) -> None:
        with mock.patch("webbrowser.open", return_value=True) as opened:
            said = open_form(self.folder)
        path = self.folder / NAME
        self.assertEqual(path.read_text(encoding="utf-8"), form_page())
        opened.assert_called_once_with(path.as_uri())
        self.assertIn("open in your browser", said[0])

    def test_with_no_browser_it_says_where_the_file_is(self) -> None:
        for failing in ({"return_value": False}, {"side_effect": webbrowser.Error("none")}):
            with mock.patch("webbrowser.open", **failing):
                said = open_form(self.folder)
            self.assertIn("No browser", said[0])
            self.assertIn(str(self.folder / NAME), said)

    def test_a_folder_that_cannot_be_written_is_said_and_opens_nothing(self) -> None:
        self.folder.write_text("a file, not a folder", encoding="utf-8")
        with mock.patch("webbrowser.open") as opened:
            said = open_form(self.folder)
        opened.assert_not_called()
        self.assertIn("couldn't be written", said[0])


if __name__ == "__main__":
    unittest.main()
