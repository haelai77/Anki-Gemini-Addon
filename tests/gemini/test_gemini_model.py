import unittest

from gemini_chinese_tutor.gemini.gemini_model import MODELS, GeminiModel


class Order(unittest.TestCase):
    def test_recommended_by_default(self):
        self.assertEqual([x.id for x, _ in GeminiModel.in_order([])], [x.id for x in MODELS])

    def test_starts_with_these_ticked(self):
        on = [x.name.removeprefix("Gemini ") for x, on in GeminiModel.in_order([]) if on]
        self.assertEqual(on, ["3 Flash", "3.1 Flash-Lite", "3.5 Flash-Lite", "Helium"])

    def test_own_order_keeps_new_and_custom_models(self):
        last = MODELS[-1].id
        found = GeminiModel.in_order([[last, True], ["my-model", True], [MODELS[0].id, False]])
        self.assertEqual([x.id for x, _ in found[:3]], [last, "my-model", MODELS[0].id])
        self.assertFalse(found[2][1])
        self.assertEqual(len(found), len(MODELS) + 1)

    def test_a_model_you_added_gets_a_readable_name(self):
        for id_, name in (("gemini-9.1-flash-new", "Gemini 9.1 Flash New"), ("gemma-4-26b-a4b-it", "Gemma 4 26B A4B IT")):
            self.assertEqual(GeminiModel.in_order([[id_, True]])[0][0], GeminiModel(id_, name))
