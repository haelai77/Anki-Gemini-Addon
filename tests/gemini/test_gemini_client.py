import json
import unittest
from unittest import mock

from gemini_chinese_tutor.gemini.gemini_client import GeminiClient, requests
from gemini_chinese_tutor.gemini.gemini_error import GeminiError
from gemini_chinese_tutor.gemini.tutor import Tutor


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
    """Asks through a Tutor, as the panel does."""

    def setUp(self):
        self.client = GeminiClient("secret", ["a", "b"])

    def ask(self, *replies):
        with mock.patch.object(requests, "post", side_effect=replies) as post:
            result = Tutor(self.client).write_passage("你好", "hello", ["你好", "再见"], "known", 1)
        return result, post

    def test_success_and_key_stays_out_of_url(self):
        result, post = self.ask(reply(body=PASSAGE))
        self.assertEqual(result, {**PASSAGE, "model": "a", "readings": []})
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
        self.assertTrue(self.client.usage.is_used_up("a"))
        self.assertEqual(self.client.usage.sent_today("b"), 1)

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
        for n, words in ((1, "exactly 1 sentence that"), (4, "exactly 4 sentences that")):
            with mock.patch.object(requests, "post", return_value=reply(body=PASSAGE)) as post:
                Tutor(self.client).write_passage("你好", "hello", ["你好"], "known", 1, n)
            sent = post.call_args.kwargs["json"]["contents"][0]["parts"][0]["text"]
            self.assertIn(words, sent)

    def test_says_how_long_until_the_first_model_has_room(self):
        soon = reply(429, error='{"@type": "RetryInfo", "retryDelay": "20s"}')
        with self.assertRaises(GeminiError) as caught:
            self.ask(reply(429), soon)
        self.assertEqual(caught.exception.kind, "minute")
        self.assertAlmostEqual(caught.exception.wait, 21, delta=1)
        with self.assertRaises(GeminiError) as caught:  # still too early: Google isn't asked
            self.ask()
        self.assertEqual(caught.exception.kind, "minute")

    def test_no_waiting_time_when_another_model_was_only_overloaded(self):
        with self.assertRaisesRegex(GeminiError, "overloaded") as caught:
            self.ask(reply(429), reply(503))
        self.assertEqual((caught.exception.kind, caught.exception.wait), ("", 0))

    def test_a_text_nobody_asked_for_leaves_the_spared_models_free(self):
        self.client.models = ["gemini-3-flash-preview", "gemini-3.1-flash-lite"]
        with mock.patch.object(requests, "post", side_effect=[reply(429)]):
            with self.assertRaises(GeminiError) as caught:
                self.client.ask("", "", {}, ahead=True)
        self.assertEqual(caught.exception.wait, 0)  # asking yourself works at once

    def test_all_models_exhausted(self):
        with self.assertRaisesRegex(GeminiError, "in a minute"):
            self.ask(reply(429), reply(429))

    def test_daily_limit_only_when_every_model_is_used_up(self):
        daily = reply(429, error="GenerateRequestsPerDayPerProject")
        with self.assertRaisesRegex(GeminiError, "in a minute"):
            self.ask(daily, reply(429))
        self.setUp()
        with self.assertRaisesRegex(GeminiError, "Today's"):
            self.ask(daily, daily)
        with self.assertRaisesRegex(GeminiError, "Today's"):
            self.ask()  # remembered without asking Google again
        self.client.use_key("another key")
        self.assertEqual(self.ask(reply(body=PASSAGE))[0]["model"], "a")

    def test_bad_key_stops_at_once(self):
        with self.assertRaisesRegex(GeminiError, "didn't accept"):
            self.ask(reply(400, error="API key not valid."))

    def test_offline(self):
        with self.assertRaisesRegex(GeminiError, "internet"):
            self.ask(requests.ConnectionError())

    def test_google_out_of_reach_is_not_called_a_limit(self):
        for _ in range(2):  # it used to say "free limit reached" the second time
            with self.assertRaisesRegex(GeminiError, "internet"):
                self.ask(requests.ConnectTimeout())
        self.assertEqual(self.client.usage.sent, {})

    def test_only_a_bad_key_is_called_a_bad_key(self):
        refused = reply(403, error="Billing is not enabled for this project.")
        result, _ = self.ask(refused, reply(body=PASSAGE))
        self.assertEqual(result["model"], "b")
        self.setUp()
        with self.assertRaisesRegex(GeminiError, "Billing is not enabled") as caught:
            self.ask(refused, refused)
        self.assertEqual(caught.exception.kind, "")

    def test_unsupported_country_asks_once(self):
        with self.assertRaisesRegex(GeminiError, "location is not supported"):
            self.ask(reply(400, error="User location is not supported for the API use."))

    def test_check_key_gives_the_reason(self):
        for status, error, expected in (
            (400, "API key not valid. Please pass a valid API key.", "didn't accept"),
            (403, "Verify your account first.", "Verify your account"),
        ):
            with mock.patch.object(requests, "get", return_value=reply(status, error=error)):
                with self.assertRaisesRegex(GeminiError, expected):
                    self.client.check_key()
        with self.assertRaisesRegex(GeminiError, "doesn't look like a key"):
            GeminiClient("AIza\u200bkey", ["a"]).check_key()

    def test_asking_again_tries_models_that_had_trouble(self):
        with self.assertRaisesRegex(GeminiError, "overloaded"):
            self.ask(reply(503), reply(503))
        self.assertEqual(self.ask(reply(body=PASSAGE))[0]["model"], "a")

    def test_texts_nobody_asked_for_spare_the_scarce_models(self):
        def write(ahead):
            with mock.patch.object(requests, "post", return_value=reply(body=PASSAGE)):
                args = ("你好", "hello", ["你好"], "known", 1, 1, (), (), ahead)
                return Tutor(client).write_passage(*args)["model"]

        scarce, plenty = "gemini-3-flash-preview", "gemini-3.1-flash-lite"
        client = GeminiClient("k", [scarce, plenty])
        self.assertEqual((write(True), write(False)), (plenty, scarce))
        client = GeminiClient("k", [scarce])  # the only one you ticked
        self.assertEqual(write(True), scarce)


def listed(name, methods=("generateContent", "countTokens"), **more):
    return {"name": f"models/{name}", "supportedGenerationMethods": list(methods), "thinking": True, **more}


class OtherModels(unittest.TestCase):
    """Adding one of Google's models that isn't in the add-on's own list."""

    def setUp(self):
        self.client = GeminiClient("secret", ["a"])

    def test_offers_only_models_that_write(self):
        answer = mock.Mock(status_code=200)
        answer.json.return_value = {"models": [
            listed("gemini-9-new"),
            listed("gemma-9-new"),
            listed("gemini-9-tts", thinking=None),
            {"name": "models/gemini-9-transcribe", "supportedGenerationMethods": ["generateContent"]},
            listed("gemini-9-flash-image"),
            listed("gemini-nano-banana-9"),
            listed("gemini-robotics-er-9"),
            listed("gemini-9-live", methods=["bidiGenerateContent"]),
            listed("gemini-embedding-9", methods=["embedContent"]),
            listed("lyria-9"),
            {"name": "models/gemini-9-odd"},
        ]}
        with mock.patch.object(requests, "get", return_value=answer) as get:
            self.assertEqual(self.client.offered_models(), ["gemini-9-new", "gemma-9-new"])
        self.assertNotIn("secret", str(get.call_args.args) + str(get.call_args.kwargs["params"]))

    def test_says_if_google_cannot_be_reached(self):
        with mock.patch.object(requests, "get", side_effect=requests.ConnectionError()):
            self.assertRaises(GeminiError, self.client.offered_models)

    def try_it(self, answer):
        with mock.patch.object(requests, "post", side_effect=[answer]) as post:
            self.client.try_model("gemini-9-new")
        return post

    def test_a_model_that_answers_is_fine(self):
        self.assertIn("/gemini-9-new:", self.try_it(reply(body={"chinese": "你好"})).call_args.args[0])

    def test_says_why_a_model_does_not_work(self):
        for answer, words in (
            (reply(429, error="requests PerDay limit: 0, model: x"), "no free requests"),
            (reply(429, error="requests PerMinute"), "no requests left"),
            (reply(404, error="not found"), "does not know"),
            (reply(503, error="busy"), "overloaded"),
            (requests.ReadTimeout(), "too long"),
        ):
            with self.subTest(words), self.assertRaisesRegex(GeminiError, words):
                self.client.usage.clear()
                self.try_it(answer)
