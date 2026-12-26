"""Tells whether an answer was written in Cantonese. No dictionary, so it is instant."""

from __future__ import annotations

import re

# Words that only one of the two writes in everyday sentences. Both kinds of characters are here,
# because people type Cantonese in either. Left out: words that both use, such as 今日 and 飲茶.
_CANTONESE = re.compile(
    "[唔喺嘅佢哋咗嘢冇嚟啲咁噉乜嗰睇畀俾攞瞓咩啱嘞㗎嗌嘥攰嗮]|屋企|而家|依家|同埋|返工|返[学學]|落雨"
    "|[听聽寻尋琴]日|[点點]解|[边邊][度个個位]|[几幾]多|[钟鍾鐘]意|呢[个個度啲位次]|[倾傾]偈"
    "|食[饭飯晚早午完紧緊]|好[食饮飲]|(?<![关關联聯])係(?![数數])|(?<=[我你都就])系"
)
_MANDARIN = re.compile(
    "的(?![士确確])|不(?![如过過])|(?<![现現实實存])在|了(?!解)|(?<!其)他|[是她们們这這那没沒吃喝给給很哪]"
    "|和(?![平味])|看(?!护護)|什[么麼]|怎[么麼]|[东東]西|睡|[说說]"
)


class CantoneseDetector:
    @staticmethod
    def is_cantonese(text: str) -> bool:
        """More Cantonese words than Mandarin ones. If it could be either, it is Mandarin: that
        is what the texts ask for, and learners mix a word of the other in."""
        return len(_CANTONESE.findall(text)) > len(_MANDARIN.findall(text))
