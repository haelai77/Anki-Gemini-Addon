import unittest

from tools.conventional_commits import is_conventional, next_version, release_notes


class ConventionalCommitsTest(unittest.TestCase):
    def test_accepts_conventional_messages(self):
        for message in (
            "feat: read Cantonese aloud",
            "fix(speech): read 长 correctly\n\nBefore 得 it is zhǎng.",
            "feat!: need Anki 26.11",
            "docs: show the voice in the GIF",
        ):
            self.assertTrue(is_conventional(message), message)

    def test_refuses_other_messages(self):
        for message in ("Read Cantonese aloud", "feature: x", "fix:no space", "fix: ", "Fix: x"):
            self.assertFalse(is_conventional(message), message)

    def test_the_biggest_change_decides_the_version(self):
        for messages, version in (
            (["fix: a"], "v1.2.4"),
            (["perf: a", "docs: b"], "v1.2.4"),
            (["fix: a", "feat: b"], "v1.3.0"),
            (["feat: a", "fix!: b"], "v2.0.0"),
            (["fix: a\n\nBREAKING CHANGE: b"], "v2.0.0"),
        ):
            self.assertEqual(next_version("v1.2.3", messages), version)

    def test_no_new_version_if_the_add_on_stays_the_same(self):
        self.assertIsNone(next_version("v1.2.3", ["docs: a", "ci: b", "An old message"]))
        self.assertIsNone(next_version("v1.2.3", []))

    def test_starts_at_version_1(self):
        self.assertEqual(next_version(None, []), "v1.0.0")

    def test_the_notes_list_what_people_notice(self):
        notes = release_notes(["fix(speech): read 长 correctly\n\nWhy.", "docs: b", "feat: add a volume", "feat!: need Anki 26.11"])
        self.assertTrue(notes.startswith(
            "**Please note**\n\n- Need Anki 26.11\n\n**New**\n\n- Add a volume\n\n**Better**\n\n- Read 长 correctly\n\n**If you"
        ), notes)
        self.assertNotIn("Why", notes)


if __name__ == "__main__":
    unittest.main()
