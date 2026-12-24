"""The dictionary tools, made once for all tests because loading them takes a few seconds."""

from gemini_chinese_tutor.cantonese.cantonese import Cantonese
from gemini_chinese_tutor.collection.field_text_reader import FieldTextReader
from gemini_chinese_tutor.mandarin.mandarin import Mandarin

MANDARIN = Mandarin()
CANTONESE = Cantonese(MANDARIN.cedict)
FIELD_READER = FieldTextReader(MANDARIN.cedict, MANDARIN.annotator)
