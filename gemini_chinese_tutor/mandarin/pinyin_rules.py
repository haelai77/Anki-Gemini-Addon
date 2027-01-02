"""What the dictionaries can't tell: words they get wrong, and which reading fits where."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .syllable import HANZI

_COUNT = re.compile(r"[\d一二两三四五六七八九十百千万几这那哪每半某各多单]$")
_DEGREE = re.compile(r"(很|太|最|更|较|够|不|真|好|多|么|样|有|挺|米|里|尺|越|得|特别|非常|十分)$")
_DI_BEFORE = re.compile(r"[这那此各本当外内土陆两某满遍该每]$")
_DRY = re.compile(r"(没|没有|还没|很|不|完全|未|擦|晾|晒|吹|烘|太|快|哭|弄)$")


class PinyinRules:
    """Tables and small grammar rules, all written by hand.

    A reading comes with a bool: True if we trust it, False if it is a guess.
    """

    # Words where both dictionaries are wrong or unhelpful for modern standard Mandarin.
    OVERRIDES = {
        "一场": "yī chǎng",
        "看似": "kàn sì",
        "划痕": "huá hén",
        "褪色": "tuì sè",
        "觉得": "jué de",
        "视为": "shì wéi",
        "温差": "wēn chā",
        "兼职": "jiān zhí",
        "颈椎": "jǐng zhuī",
        "照片": "zhào piàn",
        "教学": "jiào xué",
        "更深": "gèng shēn",
        "直发抖": "zhí fā dǒu",
        "当天": "dàng tiān",
        "大夫": "dài fu",
        "下载": "xià zài",
        "不得了": "bù dé liǎo",
        "肚子": "dù zi",
        "好处": "hǎo chù",
        "时差": "shí chā",
        "倒车": "dào chē",
        "转动": "zhuàn dòng",
        "运转": "yùn zhuǎn",
        "散发": "sàn fā",
        "还款": "huán kuǎn",
        "献血": "xiàn xuè",
        "清创": "qīng chuāng",
        "刚刚": "gāng gāng",
        "记住": "jì zhù",
        # jieba splits or joins these badly
        "重五": "zhòng wǔ",
        "做作业": "zuò zuò yè",
        "占地面积": "zhàn dì miàn jī",
        "老师傅": "lǎo shī fu",
        "到时候": "dào shí hou",
        "个别人": "gè bié rén",
        "木棉花": "mù mián huā",
        "儿媳妇": "ér xí fu",
        "孙媳妇": "sūn xí fu",
        "侄媳妇": "zhí xí fu",
        # written with the full tone in most textbooks
        "一个": "yī gè",
        "每个": "měi gè",
    }

    # Also a philosopher (Lǎozǐ, Zhuāngzǐ), and just as likely to be him: always a guess.
    SAGES = {"老子": "lǎo zǐ", "庄子": "zhuāng zǐ"}

    # Words with more than one reading in CC-CEDICT: the everyday one. 东西 is nearly always "thing"
    # (dōng xi), not "east and west" (dōng xī). Others with several readings are marked as guesses.
    EVERYDAY = {
        "不是": "bù shì", "东西": "dōng xi", "告诉": "gào su", "多少": "duō shao", "故事": "gù shi",
        "妻子": "qī zi", "生意": "shēng yi", "地方": "dì fang", "起来": "qǐ lai", "出来": "chū lái",
        "当时": "dāng shí", "过去": "guò qù", "过来": "guò lái", "土地": "tǔ dì", "女人": "nǚ rén",
        "人家": "rén jia", "教授": "jiào shòu", "高中": "gāo zhōng", "说法": "shuō fa", "小子": "xiǎo zi",
        "好吃": "hǎo chī", "尽量": "jǐn liàng", "尽快": "jǐn kuài", "尽可能": "jǐn kě néng",
        "大都": "dà dōu", "罢了": "bà le", "本事": "běn shi", "得罪": "dé zui", "老公": "lǎo gōng",
        "大爷": "dà ye", "工夫": "gōng fu", "大王": "dà wáng", "琢磨": "zuó mo", "播种": "bō zhǒng",
        "恶心": "ě xīn", "冷战": "lěng zhàn", "大方": "dà fang", "口音": "kǒu yīn", "个头": "gè tóu",
        "结实": "jiē shi", "澄清": "chéng qīng", "把手": "bǎ shou", "下场": "xià chǎng",
        "烟火": "yān huǒ", "出息": "chū xi", "裁缝": "cái feng", "摆设": "bǎi she", "疏散": "shū sàn",
        "好玩": "hǎo wán", "笼子": "lóng zi", "款式": "kuǎn shì", "单子": "dān zi", "卷子": "juàn zi",
        "用钱": "yòng qián", "饮水": "yǐn shuǐ", "省事": "shěng shì", "盛装": "shèng zhuāng",
        "做生意": "zuò shēng yi", "媳妇": "xí fu", "温和": "wēn hé", "利害": "lì hài", "片子": "piān zi",
        "杆子": "gān zi", "开通": "kāi tōng", "小儿": "xiǎo ér", "好事": "hǎo shì", "厉害": "lì hai",
        "倒数": "dào shǔ", "空心": "kōng xīn", "便宜": "pián yi", "结果": "jié guǒ", "重点": "zhòng diǎn",
        "地下": "dì xià", "言语": "yán yǔ", "转头": "zhuǎn tóu", "粒子": "lì zǐ", "较差": "jiào chà",
        "看好": "kàn hǎo", "乖乖": "guāi guāi", "下水": "xià shuǐ", "下调": "xià tiáo", "空地": "kòng dì",
        "差事": "chāi shi", "禁用": "jìn yòng", "失调": "shī tiáo", "转向": "zhuǎn xiàng",
        "不了": "bù liǎo", "买卖": "mǎi mai", "说道": "shuō dào", "分量": "fèn liàng", "散落": "sàn luò",
        "所长": "suǒ zhǎng", "本色": "běn sè", "供养": "gōng yǎng", "电线杆": "diàn xiàn gān",
        "虾子": "xiā zi", "穿着": "chuān zhe", "到了": "dào le",
        "中的": "zhōng de",
    }

    # Default reading when one of these stands alone. The bool says whether we trust it.
    SINGLE: dict[str, tuple[str, bool]] = {
        "了": ("le", True), "着": ("zhe", True), "的": ("de", True), "得": ("de", True),
        "都": ("dōu", True), "和": ("hé", True), "还": ("hái", True), "更": ("gèng", True),
        "好": ("hǎo", True), "发": ("fā", True), "看": ("kàn", True), "中": ("zhōng", True),
        "重": ("zhòng", True), "难": ("nán", True), "要": ("yào", True), "与": ("yǔ", True),
        "给": ("gěi", True), "片": ("piàn", True), "脏": ("zāng", True), "场": ("chǎng", True),
        "似": ("sì", True), "少": ("shǎo", True), "觉": ("jué", False), "教": ("jiāo", True),
        "切": ("qiē", True), "薄": ("báo", True), "铺": ("pū", True), "晃": ("huàng", True),
        "差": ("chà", True), "曲": ("qǔ", True), "个": ("gè", True), "这": ("zhè", True),
        "那": ("nà", True), "谁": ("shéi", True), "只": ("zhǐ", True), "地": ("dì", False),
        "长": ("cháng", False), "为": ("wèi", False), "干": ("gàn", False),
        "种": ("zhòng", False), "转": ("zhuǎn", False), "划": ("huá", False),
        "倒": ("dào", False), "背": ("bèi", False), "结": ("jié", False),
        "卷": ("juǎn", False), "盛": ("chéng", False), "冲": ("chōng", False),
        "当": ("dāng", False), "尽": ("jìn", False), "行": ("xíng", False),
        "数": ("shǔ", False), "调": ("tiáo", False), "空": ("kōng", False),
        "假": ("jiǎ", False), "处": ("chù", True), "量": ("liàng", True),
        "分": ("fēn", False), "降": ("jiàng", False), "藏": ("cáng", False),
        "弹": ("tán", False), "传": ("chuán", False), "担": ("dān", False),
        "露": ("lù", False), "挑": ("tiāo", False), "应": ("yīng", False),
        "相": ("xiāng", False), "朝": ("cháo", False), "散": ("sàn", False),
        "待": ("dài", True), "卡": ("kǎ", True), "削": ("xiāo", True), "嚼": ("jiáo", True),
        "落": ("luò", False), "扎": ("zhā", False), "吐": ("tǔ", False),
        "炸": ("zhà", False), "钉": ("dīng", False), "称": ("chēng", False),
        "间": ("jiān", False), "号": ("hào", False), "乐": ("lè", False),
        "正": ("zhèng", False), "载": ("zài", False), "闷": ("mēn", False),
        "圈": ("quān", False), "占": ("zhàn", False), "撒": ("sā", False),
        "奔": ("bēn", False), "磨": ("mó", False), "涨": ("zhǎng", False),
        "便": ("biàn", False), "率": ("lǜ", True), "会": ("huì", True),
        "兴": ("xìng", False), "令": ("lìng", True), "哪": ("nǎ", True),
        "吧": ("ba", True), "吗": ("ma", True), "呢": ("ne", True), "啊": ("a", True),
        "没": ("méi", True), "嗯": ("ǹg", True), "过": ("guò", True), "们": ("men", True), "把": ("bǎ", True),
        "被": ("bèi", True), "吓": ("xià", True), "喝": ("hē", True), "几": ("jǐ", True),
    }

    # Usually right, but the other reading is common too, so Gemini may question these.
    DOUBTED = set("还得处重待看差卡系发量难")

    # Words the dictionary gives one reading, although another is just as common.
    UNSURE_WORDS = {"落下": ("luò xià", "là xià")}

    # Readings that depend on more than the words next door. The group is the character; the first
    # rule that matches wins. Used only where the character is not part of a dictionary word.
    _CLAUSE = "[^，。！？；,.!?;]"
    _LEFT_BEHIND = (
        "伞|手机|钥匙|钱包|书包|背包|包|行李|箱子|护照|身份证|眼镜|帽子|外套|衣服|围巾|手套|书|本子|作业|电脑"
        "|平板|耳机|充电器|相机|票|卡|杯子|水杯|钱|手表|东西"
    )
    _PLACE = (
        "这里|那里|哪里|这儿|那儿|哪儿|家|办公室|公司|学校|教室|车|地铁|飞机|酒店|宾馆|饭店|饭馆|餐厅|咖啡馆|咖啡店"
        "|商店|超市|书店|图书馆|宿舍|房间|医院|机场|车站|银行"
    )
    _HOW_LONG = (
        r"[一两二三四五六七八九十几半\d]|会儿|久|[很好太多]久|[那这]么[久长]|[很好太]长|多长|多[一两几]"
        "|[很好][多几]|整|大半|差不多|快|将近|不到"
    )
    _TIME = (
        r"[一两二三四五六七八九十几半\d]|早|晚|天[黑亮]|上午|中午|下午|半夜|深夜|凌晨|傍晚|明|后天|现在|今"
        "|周|星期|月|年|什么时候|最后|很晚"
    )
    _CONTEXT = [
        (re.compile(pattern), reading, sure)
        for pattern, reading, sure in (
            (rf"睡{_CLAUSE}{{0,6}}(觉)", "jiào", True),  # 睡个好觉
            # 长得很高 (grows, looks), but not 这条路长得很 (long)
            (r"(长)(?=得(?!多|要命|不得了|很(?:[，。！？；]|$)))", "zhǎng", True),
            (r"(重)(?=新|复|说|写|做|来|考|读|算|拍|装|播|启|抄|建|排|修|选|唱|印|查)", "chóng", True),
            (r"(中)(?=[了过]?(?:[头特大一二三四五六]等?)?(?:奖|彩票|毒|枪|弹|计|暑))", "zhòng", True),
            (r"(中)(?=[了过])", "zhòng", False),
            (r"(?:衣服|裤子|裙子|袜子|鞋|毛巾|头发|被子|床单|地|地板|路|嘴|嘴唇|杯子|碗|油漆|墨水|眼泪|汗|河|井)"
             r"(?:也|都|已经|快|就|全|终于|还没|没|没有|不){0,2}(干)(?=[了吗吧，。！？；]|$)", "gān", True),
            (r"(干)(?=了(?:[吗吧啊，。！？；]|$))", "gàn", False),  # 不干了, but 都干了 is gān
            (rf"(?:请|放|休|度){_CLAUSE}{{0,5}}(假)(?!的|如|装|话)", "jià", True),  # 请了三天假
            (r"(?<!不)(?:有|没有|抽)(空)(?=[吗吧呢，。！？；]|$)", "kòng", True),
            (r"(?<=[\u3400-\u9fff])(还)(?=[吗呢吧]?(?:[，。！？；]|$))", "huán", True),  # 什么时候还？
            (r"(处)(?=得|理|了)", "chǔ", True),
            (rf"(?:(?<![周范氛包])围|绕)[着绕]?{_CLAUSE}{{1,6}}(转)(?=[了着]?(?:[一二两三几半\d]|圈|[，。！？；]|$))",
             "zhuàn", False),  # 月亮绕着地球转
            (r"第[一二两三四五六七八九十百\d]+(行)(?!不行|吗|吧|呢)", "háng", False),
            # 把伞落在车上了 (left behind), but 书落在地上 (fell) and 把目光落在他身上 are luò
            (rf"把{_CLAUSE}{{0,4}}(?:{_LEFT_BEHIND})(?:都|也|又|给)?(落)(?=(?:在{_CLAUSE}{{0,3}}(?:{_PLACE})|家)[里上]?(?:了|[，。！？；]|$))", "là", True),
            (rf"(?:{_LEFT_BEHIND})(?:都|也|又)?(落)(?=(?:在{_CLAUSE}{{0,3}}(?:{_PLACE})|家)[里上]?(?:了|[，。！？；]|$))", "là", False),
            # 在家待了一天, 待久了. But 待到山花烂漫时 (once the flowers are out) and 待她很好 are dài.
            (rf"(待)(?=在|着|不住|不了|不下去|得|下去|够|家里|[了过]?(?:{_HOW_LONG}))", "dāi", True),
            (rf"(?<=[\u3400-\u9fff])(待)(?=到(?:了)?(?:{_TIME}))", "dāi", True),
            (rf"在{_CLAUSE}{{1,6}}(待)(?=[了吗吧呢]?(?:[，。！？；]|$))", "dāi", True),  # 可以在这里待吗
            (r"(?:帮|替|给)[\u3400-\u9fff]{0,3}(看)(?=(?:一下|一会儿|着|好)?(?:行李|包|东西|孩子|小孩|门|家|店))", "kān", False),
            (r"(?:今天|明天|现在|早上|上午|中午|下午|晚上|周末|以后|每天)(得)(?![了到])", "děi", False),
            (r"(还)(?=[我你他她您咱](?:们)?(?:[的了]?(?:钱|书)|[，。！？；了]|$))", "huán", False),  # 还我钱, 还他了
            (rf"把{_CLAUSE}{{1,8}}(还)(?=给|回|清|掉|[我你他她您])", "huán", False),
            (r"[理剪烫染](?:了个|了一次|个|完|过)(发)(?!现|生|给)", "fà", True),
            (r"(削)(?=[了个完好一]{0,2}(?:皮|苹果|梨|铅笔|土豆|水果))", "xiāo", True),
            (r"(?<=火)(着)(?=了)", "zháo", True),
            # 系领带, 系好安全带, 把鞋带系上, but 中文系上课 is xì
            (r"(系)(?=[上好紧着]?了?[一二两三]?[个条根]?(?:红|新|黑|蓝|白)?(?:领带|领结|鞋带|安全带|围巾|腰带|皮带|带子|扣子|围裙|蝴蝶结|绳子))", "jì", True),
            (r"(?:领带|领结|鞋带|安全带|围巾|腰带|皮带|带子|扣子|围裙|绳子)(?:也|都|没|没有|要|请|快|先|已经)?(系)", "jì", True),
            (r"(?<=[\u3400-\u9fff]得)(?<![觉获取赢懂记值]得)(了)(?=吗|[，。！？；]|$)", "liǎo", True),  # 来得了吗
            (r"[一二两三四五六七八九十几这那每](行)(?=字|诗|代码|树|人|，|。|$)", "háng", True),
            (r"(看)(?=孩子|小孩|门|家)", "kàn", False),  # 看孩子 is kān when it means looking after
            (r"(倒)(?=[了一点些杯满]{0,3}(?:水|茶|酒|牛奶|咖啡|果汁|垃圾))", "dào", True),
        )
    ]

    # When the words next door call for the other reading: word, what comes before, what comes after.
    _UNLESS = [
        (word, re.compile(rf"(?:{before})$"), re.compile(after), reading)
        for word, before, after, reading in (
            ("长得", "", "多|要命|不得了", "cháng de"),
            ("地方", "", "戏|剧|色彩|特色|特产|势力|记忆|政府|法院|法规|官|经济|文化|财政|小吃|风味|菜|口音|方言|志|台|媒体|组织|部门|企业|性", "dì fāng"),
            ("把手", "", "伸|放|举|拿|洗|擦|抬|收|缩|插|搭|松|给|机|里|上的|都|也|弄|按|贴|背|摊|张", "bǎ shǒu"),
            ("穿着", "", "打扮|讲究|得体|朴素|整齐|时尚|随便|简单|风格|很|非常|十分", "chuān zhuó"),
            ("穿着", "的", "[，。！？；,.!?;]|$", "chuān zhuó"),
            ("得来", "[做处回当合谈说吃学划聊玩过]", "", "de lái"),
            ("结果", "开花|开始|树|不", "[了，。！？；,.!?;]|$", "jiē guǒ"),
        )
    ]

    @staticmethod
    def for_character(char: str, before: str, after: str) -> tuple[str, bool] | None:
        """Grammar rules for a multi-reading character standing on its own."""
        if char == "地":
            # adverb + 地 + verb: 慢慢地走
            if len(before) >= 2 and HANZI.match(after or " ") and not _DI_BEFORE.search(before):
                return "de", True
        elif char in "只种场":
            if _COUNT.search(before):
                return {"只": "zhī", "种": "zhǒng", "场": "chǎng"}[char], True
            if char == "种" and after[:1] in ("满", "了", "着", "在", "下"):
                return "zhòng", True
        elif char == "重":
            if HANZI.match(after or " ") and after[0] not in "的了吗吧啊呢一二两三四五六七八九十百千几" and not _DEGREE.search(before):
                return "zhòng", False
        elif char == "量":
            if after[:1] in ("一", "了", "体", "身", "血"):
                return "liáng", True
        elif char == "弹":
            if after[:1] in ("得", "钢", "吉", "琴"):
                return "tán", True
        elif char == "长":
            if before.endswith("队") and before != "排队":  # 消防队长
                return "zhǎng", True
            if after[:1] in ("大", "出", "着", "成", "满", "高", "胖"):
                return "zhǎng", True
            if _DEGREE.search(before) or after[:1] in ("的", "达"):
                return "cháng", True
            if after[:1] == "了":  # 头发长了: "grew" is likelier than "is long now"
                return "zhǎng", False
        elif char == "得":
            if after[:2] == "了不":  # 高兴得了不得
                return "de", True
            if after[:1] in ("了", "过", "奖", "第"):
                return "dé", True
            if re.search(r"(你|我|他|她|们|也|都|还|就|可|总|必|又|非|只)$", before):
                return "děi", False
        elif char == "着":
            if before == "得" or before.endswith("不"):  # 睡不着
                return "zháo", True
        elif char == "了":
            if before.endswith("不"):  # 受不了
                return "liǎo", True
        elif char == "干":
            if _DRY.search(before):
                return "gān", True
            if after[:1] in ("了", "什", "活", "得", "完"):
                return "gàn", True
        elif char == "还":
            if after[:1] in ("给", "钱", "书", "了", "清"):
                return "huán", False
        return None

    @classmethod
    def for_word(cls, word: str, before: str, after: str) -> str | None:
        """The word's other reading, if the words next door call for it."""
        for name, earlier, later, reading in cls._UNLESS:
            if word == name and earlier.search(before) and later.match(after):
                return reading
        return None

    @classmethod
    def for_text(cls, text: str) -> Iterator[tuple[int, str, bool]]:
        """(place, reading, sure) wherever a rule about the wider context fits."""
        for pattern, reading, sure in cls._CONTEXT:
            for match in pattern.finditer(text):
                yield match.start(1), reading, sure
