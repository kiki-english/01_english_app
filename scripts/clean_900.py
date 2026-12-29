# -*- coding: utf-8 -*-
"""
Clean data/raw_900.txt -> data/classic_900.json (+ data/bundle.js fallback)
1. Remove Category 61 (901-930 Construction And Industry)
2. Remove exact/near duplicates
3. Remove obviously outdated 1990s sentences (modems, 1999 dates, fax, remittance, short-wave, TV Guide, etc.)
4. Fix spelling, grammar, punctuation, and English-Chinese mismatch errors
"""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw_900.txt"
CLASSIC_JSON_PATH = ROOT / "data" / "classic_900.json"
DAILY_JSON_PATH = ROOT / "data" / "my_daily.json"
BUNDLE_JS_PATH = ROOT / "data" / "bundle.js"
REPORT_PATH = ROOT / "data" / "clean_report.json"

# Duplicate original sentence numbers to drop (keeping the better/earlier one)
DUPLICATE_IDS = {
    46,   # What's this? (dup of 31)
    136,  # What day is today? (dup of 91)
    137,  # Today is Monday. (dup of 92)
    138,  # What's the date today? (dup of 93)
    191,  # What will you do this weekend? (dup of 99; we modernize 99)
    194,  # Do you like traveling? (dup of 481 + zh mismatch)
    286,  # Where are you going? (dup of 187)
    466,  # It's up to you. (dup of 458)
    525,  # Here is your change. (dup of 497)
    530,  # With pleasure. (dup of 326)
    721,  # Would you open the door for me, please? (dup of 316)
    722,  # With pleasure. (dup of 326)
    724,  # Not at all. (dup of 330)
    829,  # What do you do in your spare time? (dup of 223)
    831,  # Lots of people like stamp collecting. (dup topic of 702 + dated)
    841,  # What's your favorite sport? (dup of 691 + zh mismatch)
    842,  # I like football. (dup of 692 + zh mismatch)
}

# Obviously outdated 1990s sentences to remove
OUTDATED_IDS = {
    94,   # It's January the 15th, 1999.
    98,   # It's the year of 1999.
    112,  # Does your computer have a modem?
    220,  # I answer telephones and do some typing.
    535,  # I don't know. You may look in the TV Guide.
    551,  # You can reach me at 6609823. (7-digit landline)
    565,  # The doctor says that I should take quinine.
    577,  # I want to make a long distance call.
    589,  # I put some photographs in the envelope.
    596,  # To make it fast, you can send a fax.
    598,  # I found my name on the blackboard. I must have got a remittance.
    599,  # Do you want to airmail it or not?
    678,  # ...I would have bought that tape. (cassette tape)
    702,  # I like collecting stamps.
    738,  # Traveler's checks are very convenient for long-distance travel.
    745,  # Can you tell me the phone number of the inquiry office?
    762,  # We have 50 provinces. (factually odd)
    814,  # He has bought 10 tractors for the village.
    822,  # State-owned enterprises are getting out of difficulty.
    856,  # I subscribed to a lot of periodicals last year.
    867,  # I once took a part-time job delivering the Evening Post.
    873,  # Do you have a TV guide? (outdated + zh error)
    877,  # We can't get good pictures on our TV set.
    878,  # Can this radio receive short-wave?
    879,  # If you install an outside antenna, you will have better reception.
    884,  # You can receive our program at short wave 37.5 MH.
    885,  # There's too much static.
}

# Specific corrections: orig_id -> (en, zh, reason)
CORRECTIONS = {
    1: ("Hello!", "你好！", "规范化斜杠为自然单句"),
    2: ("Good morning!", "早上好！", "规范化斜杠为自然单句"),
    5: ("Yes, I am.", "是的，我是。", "规范化斜杠为自然单句"),
    9: ("How is Amy?", "艾米好吗？", "规范化斜杠为自然单句并修正译名"),
    34: ("Yes, it is.", "是的，它是。", "规范化斜杠为自然单句"),
    72: ("I really don't know.", "我真不知道。", "修正拼写错误 known -> know"),
    81: ("My family name is Ainsworth.", "我姓安斯沃思。", "修正拼写错误 Ayneswonth -> Ainsworth"),
    99: ("What will you do this weekend?", "这周末你干什么？", "去掉冗余介词 during，使表达更地道"),
    104: ("I'll work for the next 5 days.", "接下来5天我都要工作。", "去掉括号说明，译文更自然"),
    111: ("No, I'm an only child.", "没有，我是独生子女。", "修正中式英语 a single son -> an only child"),
    171: ("You speak English pretty well.", "你的英语讲得很好。", "修正中文用字 的 -> 得"),
    174: ("He speaks with a London accent.", "他带点伦敦口音。", "补充缺失不定冠词 a"),
    177: ("I always confuse \"s\" and \"th\".", "我常把 s 和 th 搞混。", "修正搭配 confused with -> confuse"),
    195: ("Yes, I like it very much.", "是的，我很喜欢。", "规范化斜杠为自然单句"),
    197: ("I'm twenty-two years old.", "我二十二岁了。", "去掉括号并补全中文“岁”"),
    200: ("My elder sister is one year older than her husband.", "我姐比她丈夫大一岁。", "修正中文错别字 他 -> 她"),
    211: ("When do you get up every day?", "你每天几点起床？", "修正拼写错误 everyday -> every day"),
    229: ("I woke up at seven and got up right away.", "我七点醒了，然后马上起床了。", "补充缺失介词 at"),
    233: ("I was 10 minutes late.", "我迟到了十分钟。", "修正中英数字不一致 10 minutes vs 五分钟"),
    240: ("I slept soundly all night.", "我整夜睡得很熟。", "修正中文用字 的 -> 得"),
    244: ("Yes, but you look as pretty now as you did then.", "是的，但你现在看起来还是和当年一样漂亮。", "去掉英文多余逗号并完善译文"),
    245: ("Oh, thank you. How have you been these days?", "哦，谢谢。这段时间你好吗？", "修正中文错别字 欧 -> 哦"),
    312: ("He can run as fast as Jim.", "他跑得和吉姆一样快。", "修正中文用字 的 -> 得"),
    313: ("Kate is smarter than me.", "凯特比我聪明。", "口语自然化 than I -> than me"),
    320: ("Would you help me move the refrigerator?", "能帮忙移一下冰箱吗？", "修正选词 remove -> move"),
    329: ("Would you mind closing the window for me?", "你介意帮我关一下窗户吗？", "去掉多余括号说明"),
    330: ("Not at all.", "一点也不介意。", "去掉多余括号说明"),
    339: ("Which one is Mr. James's office?", "哪间是詹姆斯先生的办公室？", "修正拼写错误 Mr. Jame's -> Mr. James's"),
    345: ("Thank you for the directions.", "感谢你为我指路。", "补充缺失定冠词 the"),
    350: ("She's married to John.", "她和约翰结婚了。", "规范化斜杠为自然单句"),
    366: ("Start a company? But I thought she would be a scholar.", "开公司？我原以为她会成为一个学者。", "补全中文句末句号"),
    370: ("You two don't have much contact?", "你们俩没怎么联系吗？", "修正英文全角问号为半角"),
    377: ("Is he coming to dinner?", "他会来吃饭吗？", "修正中文错别字 回来 -> 会来"),
    398: ("And it may get colder. It's already November.", "并且天气可能会更冷，已经十一月了。", "修正英文逗号拼接并补全译文"),
    400: ("I'm afraid it won't be cold enough for a snowfall.", "我恐怕天不会冷得下雪。", "修正中文用字 的 -> 得"),
    411: ("He's got a bad headache.", "他头痛得厉害。", "修正中文用字 的 -> 得"),
    423: ("I shave, brush my teeth, and comb my hair.", "我刮胡子、刷牙、梳头。", "修正中英不一致 shave(刮胡子) 误译为 洗脸"),
    425: ("I cook breakfast for the family.", "我为一家人做早餐。", "修正时态不一致 cooked -> cook"),
    441: ("That's fine.", "挺好的。", "规范化斜杠为自然单句"),
    451: ("What do you plan to do this Friday?", "这周五你打算干什么？", "修正中英不一致 this Friday 误译为 明天"),
    456: ("I suppose I can finish the project next year.", "我想我明年能完成这个项目。", "优化译文"),
    474: ("I've changed my mind.", "我改主意了。", "修正中文错别字 注意 -> 主意"),
    476: ("Don't hesitate anymore.", "别再犹豫了。", "修正中文错别字 在 -> 再"),
    480: ("Don't dilly-dally.", "别犹豫不决。", "规范化斜杠并去掉过时词 shilly-shally"),
    493: ("You must have enjoyed yourself.", "你一定玩得很开心。", "修正中文用字 的 -> 得"),
    533: ("You're a good dancer.", "你舞跳得真好。", "修正中文用字 的 -> 得"),
    578: ("This is Mary speaking.", "我是玛丽。", "修正大小写 Speaking -> speaking"),
    592: ("We have kept in touch with each other by email since he left China.", "他离开中国以后，我们一直用邮件保持联系。", "修正时态 keep -> have kept"),
    610: ("You look elegant in that dress.", "你穿这条裙子显得很优雅。", "修正中文用字 显的 -> 显得"),
    613: ("We had a good time.", "我们玩得很开心。", "修正中文用字 的 -> 得"),
    614: ("We enjoyed ourselves very much.", "我们玩得非常尽兴。", "修正中文用字 的 -> 得并区分译文"),
    625: ("I feel at home living here. The landlady is very kind to me.", "我觉得住在这里像在家里一样，房东太太对我很好。", "修正中文错别字 象 -> 像"),
    632: ("I'll wear my blue dress.", "我会穿我的蓝色裙子。", "修正中文错别字 兰色 -> 蓝色"),
    639: ("My son has outgrown these trousers.", "我儿子已经长得穿不下这条裤子了。", "修正中文用字 长的 -> 长得"),
    643: ("Your shoelace is loose.", "你的鞋带松了。", "修正拼写 shoe lace -> shoelace"),
    644: ("You forgot to fasten the collar buttons.", "你忘了扣领口的扣子。", "修正严重中英不一致 collar buttons 误译为 系鞋带"),
    659: ("There are always two sides to everything.", "每件事都有两面性。", "修正中文错别字 每件是 -> 每件事"),
    668: ("I'll work for 5 years and then go back to school.", "我会工作五年，然后回学校。", "修正中文错别字 会学校 -> 回学校"),
    669: ("He will become a writer if he goes on doing well in writing.", "如果他继续写得这么好，他会成为一名作家。", "修正中文用字 写的 -> 写得"),
    676: ("I would have had a much better holiday if I had stayed at home.", "我要是待在家里的话，假期会好过得多。", "修正中文用字 好过的多 -> 好过得多"),
    679: ("Looking back on it, I think I shouldn't have given up the contest so easily.", "回过头来看，我想我不应该如此轻易地放弃那次比赛。", "修正中文用字 轻易的 -> 轻易地"),
    683: ("What would you have done if you hadn't gone out for a picnic yesterday?", "如果你昨天没有出去野餐的话，你会干什么？", "修正中文标点 句号 -> 逗号"),
    688: ("You should have studied much harder.", "你本应该更努力地学习。", "修正中文用字 努力的 -> 努力地"),
    697: ("He's crazy about Michael Jordan.", "他疯狂喜爱迈克尔•乔丹。", "统一译名 迈克 -> 迈克尔"),
    718: ("Your work doesn't seem satisfactory.", "你的工作看起来并不令人满意。", "规范化斜杠为自然单句"),
    725: ("I was wondering if you could buy me some pencils.", "不知你能否帮我买几支铅笔。", "修正语气与句末标点"),
    742: ("Make it an hour and a half. We have to get more food.", "定一个半小时吧，我们还得多准备些食物。", "修正中文错别字 事物 -> 食物"),
    760: ("My country has an area of 500,000 square kilometers.", "我国面积五十万平方公里。", "修正中文错别字 平里 -> 平方公里"),
    774: ("The scenery is very beautiful in the small islands in the Pacific Ocean.", "太平洋上一些小岛的景色十分优美。", "修正语法错误 Pacific Oceans -> Pacific Ocean"),
    781: ("Everyone must receive 9 years of compulsory education.", "每人都必须接受九年义务教育。", "修正拼写 Every one -> Everyone"),
    785: ("He majored in Computer Science.", "他主修计算机科学。", "修正专业表达 Computers -> Computer Science"),
    801: ("I have an interview next week.", "我下周有个面试。", "修正严重中英不一致 interview 误译为 考试"),
    807: ("My cousin has just been promoted to the rank of major.", "我表兄刚被提升为少校。", "修正中英不一致 major(少校) 误译为 上校"),
    810: ("He was appointed president of the committee recently.", "他最近被任命为那个委员会的主席。", "修正严重中文错别字 革命会的总裁 -> 委员会的主席"),
    839: ("He plays the violin just for enjoyment.", "他拉小提琴只是为了自娱自乐。", "补充乐器前定冠词 the"),
    844: ("I'm a catcher.", "我是个捕手。", "简化译文去掉括号"),
    847: ("How many years have you been playing ping-pong?", "你打乒乓球多少年了？", "修正拼写 pingpong -> ping-pong"),
    848: ("My favorite winter sport is skiing.", "我最喜欢的冬季运动是滑雪。", "修正中文错别字 动机 -> 冬季"),
    864: ("Vogue is a very popular magazine in America.", "《时尚》是美国很流行的杂志。", "规范化斜杠为自然单句"),
    871: ("What channel are you watching now?", "现在你在看哪个频道？", "修正严重中英不一致 channel 误译为 新闻"),
    881: ("We'll have a soap opera series on TV this week.", "这周电视上会播一部肥皂剧。", "修正中英不一致 this week 误译为 这周末"),
    896: ("I never grow tired of novels though I read them every day.", "我每天看小说，但从没厌烦过。", "修正拼写错误 everyday -> every day"),
    898: ("What do you think about this poem?", "你觉得这首诗怎么样？", "补充缺失单词 you"),
}


def normalize_quotes(text: str) -> str:
    return (
        text.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u3000", " ")
        .strip()
    )


def split_en_zh(body: str):
    """Split a line body like 'Hello! 你好！' into (en, zh)."""
    # Find the first CJK character (or Chinese opening quote/bracket 《 （)
    m = re.search(r"[\u4e00-\u9fff《（]", body)
    if not m:
        return body.strip(), ""
    idx = m.start()
    en = body[:idx].strip()
    zh = body[idx:].strip()
    return en, zh


def parse_raw():
    text = RAW_PATH.read_text(encoding="utf-8")
    raw_lines = [line.strip() for line in text.splitlines() if line.strip()]

    # Merge continuation lines (e.g., line after 555 where Chinese is on next line)
    merged = []
    for line in raw_lines:
        is_cat = bool(re.match(r"^[一二三四五六七八九十百]+、", line))
        is_sent = bool(re.match(r"^\d+\.", line))
        if not is_cat and not is_sent and merged:
            merged[-1] = merged[-1] + " " + line
        else:
            merged.append(line)

    current_cat_idx = 0
    current_cat_en = ""
    current_cat_zh = ""
    entries = []

    for line in merged:
        m_cat = re.match(r"^([一二三四五六七八九十百]+)、\s*(.+)$", line)
        if m_cat:
            current_cat_idx += 1
            cat_rest = m_cat.group(2).strip().rstrip("。")
            en_c, zh_c = split_en_zh(cat_rest)
            current_cat_en = en_c.strip()
            current_cat_zh = zh_c.strip().rstrip("。")
            continue

        m_sent = re.match(r"^(\d+)\.\s*(.+)$", line)
        if m_sent:
            orig_id = int(m_sent.group(1))
            body = normalize_quotes(m_sent.group(2))
            en, zh = split_en_zh(body)
            entries.append(
                {
                    "orig_id": orig_id,
                    "cat_idx": current_cat_idx,
                    "category_en": current_cat_en,
                    "category": current_cat_zh,
                    "en": en,
                    "zh": zh,
                }
            )
    return entries


def main():
    entries = parse_raw()
    kept = []
    removed_construction = []
    removed_duplicates = []
    removed_outdated = []
    fixed_log = []

    seen_en = set()

    for item in entries:
        oid = item["orig_id"]
        if item["cat_idx"] >= 61 or oid >= 901:
            removed_construction.append(oid)
            continue
        if oid in DUPLICATE_IDS:
            removed_duplicates.append({"orig_id": oid, "en": item["en"]})
            continue
        if oid in OUTDATED_IDS:
            removed_outdated.append({"orig_id": oid, "en": item["en"]})
            continue

        en = item["en"]
        zh = item["zh"]
        if oid in CORRECTIONS:
            new_en, new_zh, reason = CORRECTIONS[oid]
            fixed_log.append(
                {
                    "orig_id": oid,
                    "old_en": en,
                    "new_en": new_en,
                    "old_zh": zh,
                    "new_zh": new_zh,
                    "reason": reason,
                }
            )
            en, zh = new_en, new_zh

        # Secondary exact duplicate safeguard
        key = re.sub(r"[^a-z0-9]+", " ", en.lower()).strip()
        if key in seen_en:
            removed_duplicates.append({"orig_id": oid, "en": en, "auto": True})
            continue
        seen_en.add(key)

        new_idx = len(kept) + 1
        cid = f"C{new_idx:03d}"
        kept.append(
            {
                "id": cid,
                "orig_id": oid,
                "source": "classic",
                "category": item["category"],
                "category_en": item["category_en"],
                "en": en,
                "zh": zh,
                "audio": f"audio/{cid}.mp3",
            }
        )

    CLASSIC_JSON_PATH.write_text(
        json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    report = {
        "raw_total": len(entries),
        "kept_total": len(kept),
        "removed_construction_count": len(removed_construction),
        "removed_duplicates_count": len(removed_duplicates),
        "removed_outdated_count": len(removed_outdated),
        "fixed_count": len(fixed_log),
        "removed_duplicates": removed_duplicates,
        "removed_outdated": removed_outdated,
        "fixed": fixed_log,
    }
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Also build bundle.js fallback so file:// works cleanly
    daily = []
    if DAILY_JSON_PATH.exists():
        daily = json.loads(DAILY_JSON_PATH.read_text(encoding="utf-8"))
    bundle_content = (
        "// Auto-generated fallback bundle for file:// access.\n"
        "// When served via HTTP, index.html fetches data/classic_900.json and data/my_daily.json live.\n"
        f"window.__CLASSIC_900__ = {json.dumps(kept, ensure_ascii=False)};\n"
        f"window.__MY_DAILY__ = {json.dumps(daily, ensure_ascii=False)};\n"
    )
    BUNDLE_JS_PATH.write_text(bundle_content, encoding="utf-8")

    # Sanity check for any missing en/zh or leftover slashes
    issues = []
    for x in kept:
        if not x["en"] or not x["zh"]:
            issues.append((x["id"], x["orig_id"], "missing en/zh", x))
        if "/" in x["en"]:
            issues.append((x["id"], x["orig_id"], "slash in en", x["en"]))
    print(f"Raw total: {len(entries)}")
    print(f"Removed construction (cat 61): {len(removed_construction)}")
    print(f"Removed duplicates: {len(removed_duplicates)}")
    print(f"Removed outdated: {len(removed_outdated)}")
    print(f"Fixed sentences: {len(fixed_log)}")
    print(f"Final classic_900.json count: {len(kept)}")
    print(f"Sanity issues: {len(issues)}")
    for iss in issues[:20]:
        print("  ISSUE:", iss)


if __name__ == "__main__":
    main()
