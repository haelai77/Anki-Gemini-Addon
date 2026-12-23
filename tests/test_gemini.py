import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
from gemini_chinese_tutor import gemini as g


def reply(status=200, body=None, error=""):
    r = mock.Mock(status_code=status)
    if status == 200:
        parts = [{"text": "thinking", "thought": True}, {"text": json.dumps(body)}]
        r.json.return_value = {"candidates": [{"content": {"parts": parts}}]}
    else:
        r.json.return_value = {"error": {"message": error}}
    r.text = error
    return r


PASSAGE = {"english": "Hi", "chinese": "你好"}


class Client(unittest.TestCase):
    def setUp(self):
        self.client = g.Gemini("secret", ["a", "b"])

    def ask(self, *replies):
        with mock.patch.object(g.requests, "post", side_effect=replies) as post:
            result = self.client.passage("你好", "hello", ["你好", "再见"], "known", 1)
        return result, post

    def test_success_and_key_stays_out_of_url(self):
        result, post = self.ask(reply(body=PASSAGE))
        self.assertEqual(result, {**PASSAGE, "model": "a"})
        self.assertIn("你好 再见", post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"])
        self.assertNotIn("secret", post.call_args.args[0])

    def test_quota_moves_to_next_model_and_remembers(self):
        result, _ = self.ask(
            reply(429, error="GenerateRequestsPerDayPerProject"), reply(body=PASSAGE)
        )
        self.assertEqual(result["model"], "b")
        _, post = self.ask(reply(body=PASSAGE))
        self.assertIn("/b:", post.call_args.args[0])

    def test_learns_the_daily_limit_google_states(self):
        details = '"violations": [{"quotaId": "GenerateRequestsPerMinute", "quotaValue": "5"}, ' \
            '{"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "quotaValue": "25"}]'
        self.ask(reply(429, error=details), reply(body=PASSAGE))
        self.assertEqual(self.client.usage.limits, {"a": 25})
        self.assertTrue(self.client.usage.used_up("a"))
        self.assertEqual(self.client.usage.today("b"), 1)

    def test_model_not_in_the_free_plan(self):
        self.ask(reply(429, error="requests PerDay limit: 0, model: a"), reply(body=PASSAGE))
        self.assertEqual(self.client.usage.limits, {"a": 0})

    def test_remembers_models_that_refuse_a_thinking_level(self):
        refused = reply(400, error="Thinking level is not supported for this model.")
        _, post = self.ask(refused, reply(body=PASSAGE))
        self.assertEqual(post.call_count, 2)
        _, post = self.ask(reply(body=PASSAGE))
        self.assertNotIn("thinkingConfig", post.call_args.kwargs["json"]["generationConfig"])

    def test_sentences(self):
        for n, words in ((1, "exactly 1 sentence for"), (4, "exactly 4 sentences for")):
            with mock.patch.object(g.requests, "post", return_value=reply(body=PASSAGE)) as post:
                self.client.passage("你好", "hello", ["你好"], "known", 1, n)
            sent = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
            self.assertIn(words, sent)

    def test_all_models_exhausted(self):
        with self.assertRaisesRegex(g.GeminiError, "in a minute"):
            self.ask(reply(429), reply(429))

    def test_daily_limit_only_when_every_model_is_used_up(self):
        daily = reply(429, error="GenerateRequestsPerDayPerProject")
        with self.assertRaisesRegex(g.GeminiError, "in a minute"):
            self.ask(daily, reply(429))
        self.setUp()
        with self.assertRaisesRegex(g.GeminiError, "Today's"):
            self.ask(daily, daily)
        with self.assertRaisesRegex(g.GeminiError, "Today's"):
            self.ask()  # remembered without asking Google again
        self.client.use_key("another key")
        self.assertEqual(self.ask(reply(body=PASSAGE))[0]["model"], "a")

    def test_bad_key_stops_at_once(self):
        with self.assertRaisesRegex(g.GeminiError, "didn't accept"):
            self.ask(reply(400, error="API key not valid."))

    def test_offline(self):
        with self.assertRaisesRegex(g.GeminiError, "internet"):
            self.ask(g.requests.ConnectionError())

    def test_google_out_of_reach_is_not_called_a_limit(self):
        for _ in range(2):  # it used to say "free limit reached" the second time
            with self.assertRaisesRegex(g.GeminiError, "internet"):
                self.ask(g.requests.ConnectTimeout())
        self.assertEqual(self.client.usage.sent, {})

    def test_only_a_bad_key_is_called_a_bad_key(self):
        refused = reply(403, error="Billing is not enabled for this project.")
        result, _ = self.ask(refused, reply(body=PASSAGE))
        self.assertEqual(result["model"], "b")
        self.setUp()
        with self.assertRaisesRegex(g.GeminiError, "Billing is not enabled") as caught:
            self.ask(refused, refused)
        self.assertEqual(caught.exception.kind, "")

    def test_unsupported_country_asks_once(self):
        with self.assertRaisesRegex(g.GeminiError, "location is not supported"):
            self.ask(reply(400, error="User location is not supported for the API use."))

    def test_check_key_gives_the_reason(self):
        for status, error, expected in (
            (400, "API key not valid. Please pass a valid API key.", "didn't accept"),
            (403, "Verify your account first.", "Verify your account"),
        ):
            with mock.patch.object(g.requests, "get", return_value=reply(status, error=error)):
                with self.assertRaisesRegex(g.GeminiError, expected):
                    self.client.check_key()
        with self.assertRaisesRegex(g.GeminiError, "doesn't look like a key"):
            g.Gemini("AIza\u200bkey", ["a"]).check_key()

    def test_asking_again_tries_models_that_had_trouble(self):
        with self.assertRaisesRegex(g.GeminiError, "overloaded"):
            self.ask(reply(503), reply(503))
        self.assertEqual(self.ask(reply(body=PASSAGE))[0]["model"], "a")

    def test_texts_nobody_asked_for_spare_the_scarce_models(self):
        def write(ahead):
            with mock.patch.object(g.requests, "post", return_value=reply(body=PASSAGE)):
                args = ("你好", "hello", ["你好"], "known", 1, 1, (), (), ahead)
                return client.passage(*args)["model"]

        scarce, plenty = "gemini-3-flash-preview", "gemini-3.1-flash-lite"
        client = g.Gemini("k", [scarce, plenty])
        self.assertEqual((write(True), write(False)), (plenty, scarce))
        client = g.Gemini("k", [scarce])  # the only one you ticked
        self.assertEqual(write(True), scarce)


if __name__ == "__main__":
    unittest.main()
