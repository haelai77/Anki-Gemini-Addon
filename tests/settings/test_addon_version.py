import unittest
from unittest.mock import patch

from gemini_chinese_tutor.settings.addon_version import AddonVersion


class AddonVersionTest(unittest.TestCase):
    def test_knows_the_installed_version(self):
        self.assertRegex(AddonVersion.installed(), r"^\d+\.\d+\.\d+$")

    def test_compares_numbers_and_not_letters(self):
        for version, than, newer in (
            ("1.10.0", "1.9.9", True),
            ("1.2.0", "1.2.0", False),
            ("1.1.9", "1.2.0", False),
            ("2.0.0", "", True),
        ):
            self.assertEqual(AddonVersion.is_newer(version, than), newer, (version, than))

    def test_reads_the_newest_version(self):
        with patch("requests.get") as get:
            get.return_value.json.return_value = {"human_version": "1.4.2"}
            self.assertEqual(AddonVersion.newest(), "1.4.2")

    def test_refuses_what_is_not_a_version(self):
        with patch("requests.get") as get:
            get.return_value.json.return_value = {"human_version": "<b>soon</b>"}
            self.assertRaises(ValueError, AddonVersion.newest)


if __name__ == "__main__":
    unittest.main()
