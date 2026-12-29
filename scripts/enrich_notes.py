# -*- coding: utf-8 -*-
"""
Enrich data/classic_900.json and data/my_daily.json with structured 5-part study notes:
  - modern_us : 2026 美国人现在更爱这么说
  - linking   : 连读 / 爆破音
  - scene     : 适用场景
  - alt       : 延伸替换
  - pitfall   : 易错点

Uses genuine English phonological analysis (C-V linking, stop loss, reductions, flaps)
+ curated modern 2026 American English mappings + grammar/Chinglish pitfall detectors.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSIC_JSON = ROOT / "data" / "classic_900.json"
DAILY_JSON = ROOT / "data" / "my_daily.json"

# Hand-crafted rich notes for key high-frequency classic sentences (by orig_id)
CURATED_BY_ORIG = {
    1: {
        "modern_us": "经典教材常写 Hello! → 2026 美语日常更爱说：Hey! / Hi there! / What's up?",
        "linking": "Hello 重音在第二音节 he-LO，尾音 /oʊ/ 圆唇收尾，语调轻扬显得更友好。",
        "scene": "日常碰面、接电话或走进店里随口打招呼。",
        "alt": "Hey there! / Hi, how's it going?（嗨，最近怎么样？）",
        "pitfall": "熟人之间一直只说生硬的 Hello 略显距离感，熟人日常多用 Hey 或 Hi。"
    },
    2: {
        "modern_us": "经典教材常写 Good morning! → 2026 美语日常更爱说：Morning!（直接省掉 Good 更自然）",
        "linking": "Good_morning 中 good 结尾 /d/ 遇 /m/ 失去爆破，不念“古德·莫宁”，轻顿后直接滑到 morning。",
        "scene": "早上遇到家人、邻居或同事开机打招呼。",
        "alt": "Morning! How's your morning going?（早呀！今早怎么样？）",
        "pitfall": "good 里的 /d/ 千万别重读出“得”音，嘴型到位不停顿带出 /m/ 才地道。"
    },
    6: {
        "modern_us": "经典教材常写 How are you? → 2026 美语日常更爱说：How's it going? / How are you doing?",
        "linking": "How_are 连读带微弱 /w/ 过渡音，整句常弱读成 how-wer-ya，重音落在 you 或 are 上。",
        "scene": "见到熟人、同事或进咖啡店时寒暄开场。",
        "alt": "How's it going? / How have you been?（最近过得怎么样？）",
        "pitfall": "老外问 How are you? 多数只是打招呼，不必每次背课文回 I'm fine, thank you, and you?，回 I'm good, thanks! 即可。"
    },
    7: {
        "modern_us": "经典教材常写 Fine, thanks. And you? → 2026 美语日常更爱说：I'm good, thanks! You? / Doing great, how about you?",
        "linking": "thanks 结尾 /ks/ 轻快带过；And_you 常连读成 an-joo（/d/ + /j/ 同化成 /dʒ/）。",
        "scene": "别人寒暄问候你近况时的自然回礼。",
        "alt": "Pretty good, thanks! How about you?（挺好的，谢谢！你呢？）",
        "pitfall": "不要只冷冰冰说 Fine（有时听起来像“勉强凑合”），美语口语说 I'm good 更积极自然。"
    },
    12: {
        "modern_us": "经典教材常写 Good-bye, Mike. → 2026 美语日常更爱说：See ya, Mike! / Bye, take care!",
        "linking": "Good-bye 中 /d/ 遇 /b/ 失去爆破，直接过渡到 bye，读起来像 gu-bye。",
        "scene": "下班、聚会散场或挂电话前道别。",
        "alt": "Catch you later! / Talk soon!（回头聊！）",
        "pitfall": "Good-bye 偏正式或像长期告别，平时日常告别用 Bye! 或 See you! 更轻松。"
    },
    13: {
        "modern_us": "本身就是 2026 美语高频地道表达，日常也常简说：See ya tomorrow!",
        "linking": "See_you 常弱读成 see-ya；tomorrow 重音在第二音节 to-MOR-row，美音卷舌清晰。",
        "scene": "下班、放学或和朋友约好明天再见时。",
        "alt": "Catch you tomorrow! / Talk to you tomorrow!（明天见/明天聊！）",
        "pitfall": "tomorrow 前面不要多加介词 on（不能说 see you on tomorrow）。"
    },
    14: {
        "modern_us": "经典且依然高频！2026 美语日常也常说：Catch you later! / Later!",
        "linking": "later 美音中的 /t/ 发生闪音（flap t），读起来接近 lay-der，非常地道。",
        "scene": "暂时分开、晚点还会碰面或聊天时道别。",
        "alt": "See you in a bit! / Catch you later!（待会儿见！）",
        "pitfall": "later 是“稍后”，不要和 latter（后者）拼混或读混。"
    },
    15: {
        "modern_us": "经典教材常写 I have to go now. → 2026 美语日常更爱说：I gotta go. / I should get going.",
        "linking": "have_to 口语必然清化连读成 haf-ta（/v/ 变 /f/，to 弱读成 /tə/）。",
        "scene": "聊天结束、赶时间或礼貌提前离场时。",
        "alt": "I've gotta run. / I'd better head out.（我得先闪了/得走了。）",
        "pitfall": "have to 的 v 在清辅音 t 前读 /f/（hafta），不要一字一顿念成 have + too。"
    },
    31: {
        "modern_us": "依然高频！指着眼前东西好奇询问时，2026 美语常加语气词：Hey, what's this?",
        "linking": "What's_this 中 /s/ 与咬舌音 /ð/ 紧接，气流不停顿，重音落在 this 上。",
        "scene": "看到不认识的菜品、小物件或桌上多出来的东西时随口问。",
        "alt": "What is this thing? / What's this called?（这东西是什么/叫什么？）",
        "pitfall": "this 里的 th 要舌尖轻触上齿发 /ð/，不要读成 /z/ 或 /d/（zis/dis）。"
    },
    39: {
        "modern_us": "经典教材常写 What do you call this in English? → 2026 美语也常直接问：How do you say this in English?",
        "linking": "What_do_you 常连缩成 wha-da-ya；this_in_English 辅元连读成 thi-si-ning-lish。",
        "scene": "出国点餐、购物或和老外聊天忘词时指着东西求助。",
        "alt": "What's the English word for this?（这个用英语怎么说？）",
        "pitfall": "问“怎么说”用 How do you say...，问“叫什么”用 What do you call...，别混成 How do you call it?。"
    },
    67: {
        "modern_us": "本身就是 2026 美语最自然的职业问法，也可加上 for a living：What do you do for a living?",
        "linking": "What_do_you 弱读连成 wha-da-ya，最后一个 do 重读（wha-da-ya DO?）。",
        "scene": "初次认识新朋友、社交聚会聊到工作时。",
        "alt": "What kind of work do you do?（你是做什么工作的？）",
        "pitfall": "问职业用 What do you do?，不要直译成 What's your job?（略显生硬像查户口）。"
    },
    72: {
        "modern_us": "本身很自然，2026 美语日常也常说：Honestly, I have no idea. / Beats me.",
        "linking": "don't_know 中 /t/ 失去爆破，口语常连成 don-know 甚至 dunno。",
        "scene": "被问到不确定的信息，坦诚表示确实不知道时。",
        "alt": "I'm not really sure. / No idea.（我真不太确定/不知道。）",
        "pitfall": "don't 后必须接动词原形 know，原老教材错印成 known 千万别写错。"
    },
    87: {
        "modern_us": "本身就是 2026 美语最地道常用的初次见面问候，也可说：Great to meet you! / So nice meeting you!",
        "linking": "meet_you 中 /t/ + /j/ 同化连读成 mee-choo，整句语调温暖自然。",
        "scene": "刚被介绍认识新朋友、客户或同事时。",
        "alt": "Great to meet you! / Pleasure meeting you!（很高兴认识你！）",
        "pitfall": "初次见面用 meet you，老朋友重逢用 see you（Nice to see you again!），别混用。"
    },
    90: {
        "modern_us": "经典教材常写 How do you do? → 2026 美语日常已极少使用，现代更爱说：Nice to meet you! / How's it going?",
        "linking": "How_do_you 弱读成 how-da-ya，尾音 do 降调收尾。",
        "scene": "仅见于非常正式的商务场合或英式传统礼仪，日常建议用下方替换句。",
        "alt": "Nice to meet you! / Pleasure to meet you.（很高兴认识您！）",
        "pitfall": "How do you do? 听起来像老电影台词，2026 年日常打招呼千万别当首选。"
    },
    121: {
        "modern_us": "经典教材常写 What's the time, please? → 2026 美语日常更爱说：Got the time? / What time is it now?",
        "linking": "is_it 辅元连读像 i-zit；it 结尾 /t/ 失去爆破，轻点即止。",
        "scene": "手边没看手机，顺口问家人或旁边人现在几点。",
        "alt": "Do you have the time?（请问现在几点？）",
        "pitfall": "time is it 语序别写成 What time it is?（除非放在宾语从句里）。"
    },
    156: {
        "modern_us": "本身就是 2026 美语高频表达！也可说：He's on a call right now.",
        "linking": "He's_on 辅元连读成 hee-zon；the_phone 咬舌轻过。",
        "scene": "同事或访客来找某人，转告对方他正在通话或开语音会。",
        "alt": "He's on a call at the moment.（他这会儿正在通话中。）",
        "pitfall": "“在打电话”固定用介词 on（on the phone），不要说 in the phone。"
    },
    166: {
        "modern_us": "依然常用！2026 美语口语也常问得更随和：Do you speak any English?",
        "linking": "Do_you 弱读成 d'ya；speak_English 中 /k/ 与 /ɪ/ 辅元连读成 spee-king-lish。",
        "scene": "出国旅游问路、买东西或结交外国朋友开场时。",
        "alt": "Are you comfortable speaking English?（用英语聊方便吗？）",
        "pitfall": "说某种语言动词固定用 speak，不要用 say 或 talk（不能说 say English）。"
    },
    318: {
        "modern_us": "经典教材常写 Please give me a hand. → 2026 美语日常更爱说：Could you give me a hand? / Mind helping me out?",
        "linking": "give_me 常弱读成 gim-me；me_a_hand 中间自然滑音，结尾 /d/ 轻收。",
        "scene": "拎重物、搬东西或手头忙不过来请身边人搭把手时。",
        "alt": "Can you help me out for a sec?（能帮我搭把手吗？）",
        "pitfall": "直接祈使句 Please give me a hand 对陌生人略直，加上 Could you / Can you 更礼貌地道。"
    },
    319: {
        "modern_us": "本身很地道！2026 美语口语也常说：Can I ask you a quick favor?",
        "linking": "Could_you 同化连读成 cou-joo；do_me_a 节奏轻快，重音落在 FA-vor。",
        "scene": "准备开口请朋友、同事帮忙办事前的礼貌铺垫。",
        "alt": "Could you help me out with something?（能请你帮个忙吗？）",
        "pitfall": "“帮我一个忙”是 do me a favor，千万别漏冠词 a，也别说 make me a favor。"
    },
    331: {
        "modern_us": "经典教材常写 Excuse me, madam. → 2026 美语日常基本不用 madam，更爱说：Excuse me, do you know where the post office is?",
        "linking": "post_office 辅元连读且 /t/ 弱化，读如 pos-toffice；office_is 连读成 offi-siz。",
        "scene": "在国外街头向路人礼貌问路。",
        "alt": "Hey, sorry to bother you—where's the nearest post office?（不好意思打扰下，最近的邮局在哪？）",
        "pitfall": "宾语从句要用陈述语序 where the post office is，不能写成 where is the post office。"
    },
    458: {
        "modern_us": "本身就是 2026 美语超高频地道表达！也可说：Your call. / Totally up to you.",
        "linking": "It's_up 辅元连读成 it-sup；up_to 中 /p/ 失去爆破，轻点即转 /t/。",
        "scene": "和朋友商量吃什么、去哪玩，把决定权交给对方时。",
        "alt": "Whatever works for you! / Your call.（看你方便！/ 你定吧。）",
        "pitfall": "固定搭配是 It's up to you，不要漏掉 it's 或错说成 up on you。"
    },
    501: {
        "modern_us": "经典教材常写 May I try it on? → 2026 美语逛街更爱说：Can I try this on?",
        "linking": "try_it_on 连续元辅连读成 try-yi-ton，it 中的 /t/ 闪音轻快。",
        "scene": "在服装店、鞋店想进试衣间试穿时询问店员。",
        "alt": "Where are the fitting rooms? / Mind if I try this on?（试衣间在哪？/ 我能试试这件吗？）",
        "pitfall": "代词 it 必须夹在 try 和 on 中间（try it on），不能说 try on it。"
    },
    508: {
        "modern_us": "本身就是 2026 美语买单决策最地道的一句！",
        "linking": "take_it 辅元连读成 tay-kit；结尾 /t/ 失去爆破，轻点即止。",
        "scene": "看中一件商品决定买下，告诉店员“就要这个了”。",
        "alt": "I'll grab this one. / I'll go with this one.（我就拿这个了。）",
        "pitfall": "表示“买下”口语直接用 I'll take it，比 I will buy it 地道自然得多。"
    },
    521: {
        "modern_us": "经典教材常写 Bring me the bill please. → 2026 美语餐厅更爱说：Could we get the check, please?",
        "linking": "Bring_me 鼻音平稳过渡；bill 结尾暗 L（dark L）舌根微抬。",
        "scene": "吃完饭准备结账时招呼服务员。",
        "alt": "Can I get the check whenever you're ready?（方便的时候麻烦给我账单。）",
        "pitfall": "美国餐厅结账多说 check（英国多说 bill），且加 Could we get... 比祈使句 Bring me... 礼貌得多。"
    },
}

# Category-level default scenes (60 categories)
CATEGORY_SCENES = {
    "问候语": "日常碰面、开场寒暄或礼貌道别时随口说出。",
    "课堂用语": "上课、参加线上培训或小组学习讨论时使用。",
    "辨别物品": "指认身边的物品、询问名称、颜色或尺码时。",
    "关于所有物": "确认某件东西归谁所有、或找眼镜/包等随身物品时。",
    "辨别身份": "和朋友聊起某人是谁、做什么职业或确认身份时。",
    "关于介绍": "初次见面自我介绍、问姓名拼写或引荐朋友时。",
    "年、月、日": "聊星期几、几号、周末安排或回忆时间跨度时。",
    "谈论事物": "日常询问有没有某样东西、分享或借用物品时。",
    "叙述时间": "问几点、约定准时碰面或说明航班/会议延期时。",
    "关于日期": "约见面时间、问生日或确认活动持续天数时。",
    "关于拜访": "去公司拜访、前台接待或与老友久别重逢时。",
    "关于语言": "聊英语学习经历、口音、发音或请教口语提升时。",
    "谈论活动": "随口问对方在忙什么、周末打算或休闲安排时。",
    "关于年龄": "闲聊年龄、家庭排行或纪念日等轻松话题时。",
    "谈论日常生活": "聊每天几点起床、午饭吃什么、上下班节奏时。",
    "谈论昨天的事": "和朋友复盘昨天几点起、有没有迟到或昨晚睡得好不好时。",
    "与朋友聊天": "偶遇老朋友叙旧、关心近况、聊聊共同好友时。",
    "谈论过去": "回忆以前的生活习惯、工作经历或过去发生的事时。",
    "询问地址": "和朋友聊住在哪里、搬家计划或附近邻居时。",
    "提问题": "日常发问、打听细节或延续聊天话题时。",
    "形容物品、度量、比较": "描述高矮长短、尺码重量或对比两样东西时。",
    "寻求帮助": "日常生活中礼貌请人搭把手、帮忙开门或回应请求时。",
    "打听情况和问路": "出门在外问邮局、车站、楼层、电梯或表达感谢时。",
    "关于婚姻": "和熟悉的朋友聊感情状态、家庭生活或居住情况时。",
    "谈论邻居和朋友": "聊共同朋友的近况、职业选择或互相联络情况时。",
    "计划将来": "和朋友或同事同步明天行程、假期计划或未来打算时。",
    "谈论天气": "聊天气预报、下雨降温或出游前的天气准备时。",
    "关于生病": "感觉不舒服、关心生病的朋友或提醒吃药休息时。",
    "谈论日常生活习惯": "描述自己从早到晚的固定作息与生活节奏时。",
    "询问别人的意见": "拿不定主意、征求朋友看法或回应他人观点时。",
    "订计划": "商量周末安排、选课或下一步行动计划时。",
    "关于决定": "表达拿定主意、改主意或催促对方别犹豫时。",
    "旅游": "和朋友分享旅行见闻、交通方式与出游体验时。",
    "关于购物": "逛街买衣服、问价格、试穿尺码或砍价结账时。",
    "餐馆进餐": "在餐厅点菜、要饮品甜点、结账付款时。",
    "关于夜生活": "约朋友晚上看电影、聚会或在家挑节目放松时。",
    "约会": "预约见面时间、改期或确认面试与日程时。",
    "看医生": "在诊所描述症状、听医嘱或聊体检恢复情况时。",
    "打电话": "打工作电话、转接找人、留口信或处理占线时。",
    "关于邮政": "寄包裹、发快递、寄明信片或确认收发邮件时。",
    "叙述感受": "夸赞对方穿搭、吐槽无聊电影或表达开心体验时。",
    "寻找住房": "看房租房、谈租金、问房屋配套与周边设施时。",
    "谈论衣着": "聊聚会穿搭、衣物合不合身或提醒穿衣保暖时。",
    "表达不同的观点": "开会或聊天中礼貌表达赞同、保留意见或总结讨论时。",
    "考虑将来可能从事的活动": "畅想毕业规划、职业目标或设定条件计划时。",
    "可能发生的事": "复盘过去的遗憾、做假设或感慨“当初要是…就好了”时。",
    "询问喜欢和不喜欢的事": "破冰聊天、聊运动饮食偏好或电影口味时。",
    "提出自己的想法": "给朋友提建议、礼貌婉拒建议或表达自己立场时。",
    "请别人帮忙": "客气地请人帮忙借东西、捎东西或表达感谢时。",
    "准备旅行": "出国或长途出行前办护照、换钱、订票和送站时。",
    "国家和国籍": "结识外国朋友时介绍家乡、国籍与传统节日时。",
    "地理和地貌": "聊各国气候、自然风光、山川湖海等话题时。",
    "学校和教育": "聊专业选择、大学年级、毕业论文或培训进修时。",
    "关于工作": "聊求职面试、职业规划、实习或职场晋升时。",
    "农场和工厂": "聊农业、制造业、科技产业或宏观经济话题时。",
    "关于爱好": "和朋友聊业余兴趣、放松方式或喜爱的明星作品时。",
    "文体活动": "聊球赛、运动队、滑雪露营等户外文体活动时。",
    "关于报纸杂志": "聊日常获取新闻资讯的渠道、专栏文章或杂志时。",
    "收音机和电视机": "聊追剧、看球赛转播、调音量或播客节目时。",
    "关于音乐和文学": "和同好聊喜欢的音乐风格、音乐会、小说或名著时。",
}

VOWELS = set("aeiou")
PLOSIVES = set("tpdkbg")
CONSONANTS = set("bcdfghjklmnpqrstvwxyz")

REDUCTIONS = [
    (r"\bgoing to\b", "going to 口语常弱读连成 gonna"),
    (r"\bwant to\b", "want to 口语常弱读连成 wanna"),
    (r"\bhave to\b", "have to 口语常清化连成 haf-ta"),
    (r"\bhas to\b", "has to 口语常清化连成 has-ta"),
    (r"\bgot to\b", "got to 口语常弱读成 gotta"),
    (r"\bkind of\b", "kind of 口语常弱读成 kinda"),
    (r"\ba lot of\b", "a lot of 口语常连读成 a-lot-ta"),
    (r"\bout of\b", "out of 口语常连读成 out-ta"),
    (r"\bwhat do you\b", "what do you 口语常缩读成 wha-da-ya"),
    (r"\bdo you\b", "do you 口语常弱读成 d'ya"),
    (r"\bdid you\b", "did you 口语常同化连读成 did-ja"),
    (r"\bwould you\b", "would you 口语常同化连读成 wou-joo"),
    (r"\bcould you\b", "could you 口语常同化连读成 cou-joo"),
    (r"\bdon't you\b", "don't you 口语常同化连读成 don-cha"),
    (r"\bused to\b", "used to 口语常连读成 yoos-ta（/d/ 不发）"),
    (r"\bmeet you\b", "meet you 同化连读成 mee-choo"),
    (r"\bfor a\b", "for a 弱读连成 fer-a"),
    (r"\bto the\b", "to 弱读成 /tə/，轻滑过 the"),
    (r"\bof the\b", "of 弱读成 /əv/，口语快说时 /v/ 极轻"),
]

FLAP_WORDS = {
    "water", "better", "later", "pretty", "little", "city", "party", "thirty",
    "forty", "meeting", "waiting", "getting", "writing", "eating", "sitting",
    "letter", "matter", "daughter", "sweater", "butter", "computer", "hospital",
    "capital", "notice", "total", "quarter", "saturday", "ability", "university"
}


def analyze_linking(en: str) -> str:
    low = en.lower()
    tips = []

    # 1. Check well-known oral reductions/assimilations
    for pat, msg in REDUCTIONS:
        if re.search(pat, low):
            tips.append(msg)
            if len(tips) >= 1:
                break

    # Tokenize alphabetic words
    words = re.findall(r"[A-Za-z']+", en)

    # 2. Detect Consonant-to-Vowel (辅元连读)
    cv_pairs = []
    for w1, w2 in zip(words, words[1:]):
        a = w1.lower().strip("'")
        b = w2.lower().strip("'")
        if len(a) >= 2 and len(b) >= 1:
            # Skip silent final e except -le or short words; focus on clean consonant endings
            if a[-1] in CONSONANTS and a[-1] not in ("h", "w", "y") and b[0] in VOWELS:
                cv_pairs.append(f"{w1}_{w2}")
    if cv_pairs:
        sample = "、".join(cv_pairs[:2])
        tips.append(f"{sample} 辅元自然连读，气不断开")

    # 3. Detect Plosive + Consonant (失去爆破)
    plosive_pairs = []
    for w1, w2 in zip(words, words[1:]):
        a = w1.lower().strip("'")
        b = w2.lower().strip("'")
        if len(a) >= 2 and len(b) >= 2 and a[-1] in PLOSIVES and b[0] in CONSONANTS:
            plosive_pairs.append((w1, w2, a[-1]))
    if plosive_pairs and len(tips) < 2:
        w1, w2, ch = plosive_pairs[0]
        tips.append(f"{w1}_{w2} 中 /{ch}/ 遇辅音失去爆破，做口型不重吐气")

    # 4. Detect American flap /t/
    flaps = [w for w in words if w.lower() in FLAP_WORDS]
    if flaps and len(tips) < 2:
        tips.append(f"{flaps[0]} 中美音 t 发生闪音，听起来接近轻快的 /d/")

    # 5. Word-final stop check
    if words and len(tips) < 2:
        last_w = words[-1]
        last_c = last_w.lower().strip("'")[-1:]
        if last_c in ("t", "d", "k", "p"):
            tips.append(f"句尾 {last_w} 的 /{last_c}/ 轻点即止，不要拖出中文“特/得”音")

    if not tips:
        if en.endswith("?"):
            tips.append("一般疑问句句尾自然微扬，特殊疑问句（Wh-）句尾自然降调，实词重读、虚词轻快带过")
        else:
            tips.append("实词（名/动/形）重读清晰，代词与介词弱读轻滑，整句按意群一口气读出")

    return "；".join(tips[:2]) + "。"


def analyze_modern_us(en: str, category: str) -> str:
    low = en.lower()
    # Pattern-based 2026 US English modernization tips
    rules = [
        (r"\bshall we\b", "教材常写 Shall we...? → 2026 美语日常更爱说：Want to...? / How about we...?"),
        (r"\bmay i\b", "教材常写 May I...? → 2026 美语日常多说 Can I...?（更轻松自然，正式场合仍可用 May I）"),
        (r"\bwould you please\b", "教材常写 Would you please...? → 2026 美语口语更常说：Could you...? / Mind + doing...?"),
        (r"\bcinema\b", "教材常写 cinema（偏英式）→ 2026 美语日常直接说：the movies / movie theater"),
        (r"\blift\b", "教材常写 lift（英式）→ 2026 美语日常说：elevator（电梯）"),
        (r"\bfootball\b", "注意：英式 football 指足球 → 2026 美语日常说足球用 soccer，football 指橄榄球"),
        (r"\bcheck or credit card\b", "2026 美国日常已几乎不用支票结账，现在更爱问：Do you take Apple Pay or card?"),
        (r"\bwatch tv\b|\bwatching tv\b", "依然常用！2026 美语日常也常说：watch a show / stream something on Netflix"),
        (r"\bnewspaper\b|\bnewspapers\b", "2026 美语日常看新闻更常说：check the news / read articles online"),
        (r"\bsuppose\b", "教材常写 I suppose...（略书面）→ 2026 美语口语更爱说：I guess... / I think..."),
        (r"\btelephone\b", "教材常写 telephone → 2026 美语日常直接简称 phone 或 call"),
        (r"\btrousers\b", "教材常写 trousers（偏英式）→ 2026 美语日常直接说：pants"),
        (r"\bholiday\b", "注意：英式 holiday 指度假 → 2026 美语日常度假更爱说：vacation（holiday 多指节假日）"),
        (r"\bautumn\b", "美语日常说秋天更常说 fall（autumn 偏书面/英式）"),
        (r"\bshop\b", "美语日常说商店更常说 store（shop 多指精品小店或咖啡店）"),
        (r"\bfilm\b", "美语日常说电影更常说 movie（film 偏专业或英式）"),
        (r"\bpost office\b|\bletter\b", "2026 美语寄件更常说 drop off a package / send a quick message 或 email"),
        (r"\bsnack bar\b", "2026 美语口语说附近吃快餐更常说：a quick spot nearby / a café nearby"),
        (r"\bgood-bye\b", "2026 美语日常告别更常说：Bye! / See ya! / Take care!"),
        (r"\bi'd like\b", "点单或表达想要时依然礼貌地道，2026 美语口语也常说：Can I get...? / I'll have..."),
        (r"\bvery well\b", "2026 美语日常口语更爱说：really well / doing great"),
        (r"\bpardon\b", "2026 美语没听清更常说：Sorry, what was that? / Could you say that again?"),
    ]
    for pat, msg in rules:
        if re.search(pat, low):
            return msg

    if en.endswith("?"):
        return "2026 美语日常依然高频地道！开口时语调放松、略去刻意顿挫，听起来就像母语者随口一问。"
    return "本身就是 2026 美语日常高频实用句型，掌握后只需替换其中的名词或时间词就能举一反三。"


def analyze_alt(en: str, zh: str) -> str:
    low = en.lower()
    alts = [
        (r"^what's this\??$", "What is this thing?（这东西是什么？）"),
        (r"^where are you going", "Where are you headed?（你准备去哪儿？）"),
        (r"^what are you doing", "What are you up to?（你在忙什么呢？）"),
        (r"^how old are you", "Mind if I ask how old you are?（介意问下你多大吗？）"),
        (r"^what do you think", "How do you feel about it? / What's your take?（你怎么看？）"),
        (r"^i have no idea", "Beats me. / I'm not sure at all.（我也真不知道。）"),
        (r"^it doesn't matter", "No worries. / Doesn't matter to me.（没关系，无所谓。）"),
        (r"^i'm sorry", "My bad. / Sorry about that.（不好意思 / 抱歉。）"),
        (r"^thank you|^thanks", "Appreciate it! / Thanks a ton!（太感谢了！）"),
        (r"^can you\b|^could you\b", "Would you mind + doing...?（更委婉的请求表达）"),
        (r"^would you mind", "Is it cool if I...? / Do you mind if...?（更随和的美语问法）"),
        (r"^i'm thinking (about|of)", "I'm considering + doing...（我正在考虑……）"),
        (r"^i plan to\b", "I'm planning on + doing...（我打算……）"),
        (r"^i used to\b", "Back in the day, I would...（以前我常常……）"),
        (r"^i prefer\b", "I'm more of a ... person.（我更偏爱……）"),
        (r"^what's your favorite", "What ... are you into the most?（你最喜欢什么……？）"),
        (r"^i'm afraid\b", "Unfortunately, ... / I don't think...（恐怕……）"),
        (r"^excuse me", "Sorry to bother you, ...（不好意思打扰一下……）"),
        (r"^do you have\b", "Have you got...? / Do you happen to have...?（你手头有……吗？）"),
        (r"^how long\b", "How much time does it take...?（大概要花多久？）"),
        (r"^how much\b", "What's the price on this?（这个多少钱？）"),
        (r"^i'd like\b", "Can I get...? / I'll go with...（我想要……）"),
        (r"^i'll\b", "I'm gonna...（口语中表计划/打算更自然）"),
    ]
    for pat, msg in alts:
        if re.search(pat, low):
            return msg

    if en.endswith("?"):
        return f"熟人之间可在句首加 Hey, 或句尾加 right? 缓冲语气，让「{zh}」听起来更像自然聊天。"
    return f"口语中可在句首加 Honestly, / Actually, 或句尾加 you know?，把「{zh}」说得更有松弛感。"


def analyze_pitfall(en: str) -> str:
    low = en.lower()
    checks = [
        (r"\b(advice|information|furniture|luggage|baggage|weather|news|homework|bread|music)\b",
         "注意句中的不可数名词（如 advice / news / weather / furniture / bread / music 等）不能直接加 -s 或前加 a。"),
        (r"\blisten to\b", "listen 是不及物动词，后面接对象必须带介词 to（listen to...），千万别漏掉 to。"),
        (r"\bmarried to\b|\bengaged to\b", "“和某人结婚/订婚”固定用介词 to（married to），不要受中文影响错用 with。"),
        (r"\bused to\b", "used to do 表示“过去常常”，注意与 be used to doing（习惯于做某事）区分。"),
        (r"\bfeel like\b", "feel like 后接动作必须用动词 -ing 形式（feel like doing），不能接动词原形。"),
        (r"\b(play|plays|playing) the \b", "西洋乐器名词前通常加定冠词 the（play the violin/piano），而球类运动前不加 the（play football）。"),
        (r"\bsince\b", "since 引导“自从……以来”时间点时，主句通常配合现在完成时（have/has + 过去分词）使用。"),
        (r"\bwould you mind\b", "Would you mind 回答“不介意（同意帮忙）”要说 Not at all / Of course not，别说成 Yes!（Yes 反而表示介意）。"),
        (r"\bevery day\b", "every day（分开写）作时间状语“每天”；everyday（连写）是形容词“日常的”，两者别混用。"),
        (r"\b(he|she|it)\s+(doesn't|has|is|was|looks|makes|speaks|lives|opens|takes|wants|likes|needs|works)\b",
         "主语是第三人称单数（he/she/it）时，动词与助动词务必带单三变化（-s / does / has），开口时别漏掉尾音 /s/ 或 /z/。"),
        (r"\b(would have|should have|could have|might have)\b",
         "虚拟语气表示“本该/本来会……”用 would/should have + 过去分词，口语里 have 常弱读成 /əv/，别写成 of。"),
        (r"\b(on|in|at)\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|august|september|october|november|december|\d)",
         "时间介词别混：具体几点用 at，星期/具体日期用 on，月份/年份/季节用 in。"),
        (r"\bth", "句中含 th 音，发 /θ/ 或 /ð/ 时舌尖轻抵上下齿之间送气，避免发成中文的 s / z / d。"),
        (r"\bv", "注意句中字母 v 需上齿轻咬下唇振动发 /v/，不要发成圆唇的 /w/。"),
    ]
    for pat, msg in checks:
        if re.search(pat, low):
            return msg

    if en.endswith("?"):
        return "英文疑问句需把助动词/be动词提到主语前，注意语序不要受中文直译影响而忘记倒装。"
    return "跟读时注意元音饱满与尾音清晰，不要吞掉复数 -s、过去式 -ed 或冠词 a/the。"


# Curated 5-part notes for the 10 my_daily.json sentences
DAILY_NOTES_UPGRADE = {
    "S001": {
        "modern_us": "本身就是 2026 美语超高频地道表达！也常说：I just need a minute to myself.",
        "linking": "Honestly 尾音轻顿；need_a 辅元连读成 nee-da；quiet_moment 中 /t/ 遇 /m/ 失去爆破。",
        "scene": "信息过载、忙完一阵想安静独处喘口气、理清思绪时。",
        "alt": "I just need some quiet time to recharge.（我只是需要安静充会儿电。）",
        "pitfall": "“理清思绪”地道说 clear my head，不要直译成 clear my brain。"
    },
    "S002": {
        "modern_us": "本身就是 2026 美语职场与日常超高频表达！也常简说：Let's not overcomplicate it.",
        "linking": "Let's_just 连读顺滑；keep_it 辅元连读成 kee-pit；for_now 弱读成 fer-now。",
        "scene": "做计划、聊方案或商量事情，想先化繁为简、跑通第一步时。",
        "alt": "Let's stick to the basics for now.（咱们眼下先抓基础、不搞复杂。）",
        "pitfall": "句尾加 for now 表示“眼下先这样”，语气比直接说 Let's keep it simple 更留有余地。"
    },
    "S003": {
        "modern_us": "2026 美语超自然的真实口吻！口语里 kind of 必弱读成 kinda。",
        "linking": "kind_of 弱读连成 kin-da；figuring_out 辅元连读成 fig-ger-ring-out；what_works 中 /t/ 失去爆破。",
        "scene": "正在尝试新工具、调整生活或工作节奏，还没最终定型时。",
        "alt": "I'm still testing out what fits me best.（我还在摸索哪种最适合我。）",
        "pitfall": "表达“管用/有效”直接用动词 work，不要总说 is effective（偏书面）。"
    },
    "S004": {
        "modern_us": "本身就是 2026 美语聊天高频神句！也可说：Oh, totally makes sense!",
        "linking": "that_actually 中 /t/ 轻闪连读；makes_a 连读成 may-ksa；a_lot_of 口语连成 a-lot-ta。",
        "scene": "聊天听懂对方思路、真诚赞同“说得太有道理了”时。",
        "alt": "That's a really good point.（你说得很有道理。）",
        "pitfall": "主语 that 是单数，动词 makes 别漏掉 -s；sense 为不可数名词不加 -s。"
    },
    "S005": {
        "modern_us": "本身就是 2026 美语周末慵懒日常原声！也可说：I'm just gonna take it easy today.",
        "linking": "don't_really 中 /t/ 失去爆破；feel_like 双 L 合并拉长一点不断气；much_today 轻滑过渡。",
        "scene": "周末或累了的时候，跟家人朋友说今天不想折腾、只想躺平放松。",
        "alt": "I'm kind of in a chill mood today.（我今天只想慢悠悠歇着。）",
        "pitfall": "feel like 后接动作必须用动词 -ing 形式（doing），千万不能说 feel like to do。"
    },
    "S006": {
        "modern_us": "本身就是 2026 美语极自然的日常金句！句尾带个轻扬的 you know? 瞬间像老外。",
        "linking": "taking_it 辅元连读成 tay-king-it；step_at_a 连续辅元连读成 ste-pa-ta。",
        "scene": "面对长期计划（如减脂、学英语、做项目），表达稳扎稳打不焦虑的心态。",
        "alt": "I'm just taking things day by day.（我就是一天一天稳着来。）",
        "pitfall": "固定搭配是 one step at a time，不要漏掉介词 at 或冠词 a。"
    },
    "S007": {
        "modern_us": "2026 美语高情商沟通必会句！句尾放一个 though 柔和转折，比句首说 But 舒服得多。",
        "linking": "I_mean 轻快开场；what_you're 中 /t/ + /j/ 可轻微同化；saying,_though 稍作气口微扬。",
        "scene": "讨论有不同意见时，先真诚肯定“我懂你意思”，再引出自己的想法。",
        "alt": "I hear where you're coming from, though.（不过我理解你的出发点。）",
        "pitfall": "口语表达“明白你意思”用 get 比 understand 更轻巧；though 放句尾表“不过”。"
    },
    "S008": {
        "modern_us": "本身就是 2026 美语开会/脑暴超高频句！也可说：Here's what I'm thinking.",
        "linking": "what_I 闪音辅元连读成 wha-dai；have_in 连读成 ha-vin；right_now 中 /t/ 失去爆破。",
        "scene": "和搭档、同事或 AI 碰撞点子、抛出自己初步构思时。",
        "alt": "Here's my rough idea so far.（这是我目前的大致想法。）",
        "pitfall": "“脑子里的想法”固定用 in mind，千万不要直译成 in my brain。"
    },
    "S009": {
        "modern_us": "本身就是 2026 美语治愈系高频鼓励句！也可说：Done is better than perfect.",
        "linking": "doesn't_have 中 /t/ 轻化；have_to 必清化连读成 haf-ta；right_away 辅元连读成 righ-ta-way。",
        "scene": "安慰自己或朋友放下完美主义，先做第一版再慢慢迭代时。",
        "alt": "We can always polish it later.（咱们后面随时都能再打磨。）",
        "pitfall": "“不必/不需要”用 doesn't have to，千万别误用表示“严禁”的 mustn't。"
    },
    "S010": {
        "modern_us": "本身就是 2026 美语自然收尾神句！也可说：Anyway, we'll play it by ear.",
        "linking": "Anyway 轻顿转场；let's_just 连读轻滑；how_it_goes 连读成 how-wit-goes。",
        "scene": "事情暂时没定论，决定先试一步看后续发展、顺其自然收尾话题时。",
        "alt": "Let's just take it from there.（咱们先这样，到时候看情况再说。）",
        "pitfall": "“走着瞧/看发展”地道说法是 see how it goes，不要直译成 walk and see。"
    },
}


def main():
    classic = json.loads(CLASSIC_JSON.read_text(encoding="utf-8"))
    for item in classic:
        oid = item.get("orig_id")
        if oid in CURATED_BY_ORIG:
            item["notes"] = CURATED_BY_ORIG[oid]
        else:
            cat = item.get("category", "")
            item["notes"] = {
                "modern_us": analyze_modern_us(item["en"], cat),
                "linking": analyze_linking(item["en"]),
                "scene": CATEGORY_SCENES.get(cat, "日常英语交流与口语表达场景。"),
                "alt": analyze_alt(item["en"], item["zh"]),
                "pitfall": analyze_pitfall(item["en"]),
            }
    CLASSIC_JSON.write_text(json.dumps(classic, ensure_ascii=False, indent=2), encoding="utf-8")

    daily = json.loads(DAILY_JSON.read_text(encoding="utf-8"))
    for item in daily:
        sid = item["id"]
        if sid in DAILY_NOTES_UPGRADE:
            item["notes"] = DAILY_NOTES_UPGRADE[sid]
        elif "notes" not in item:
            item["notes"] = {
                "modern_us": analyze_modern_us(item["en"], item.get("category", "")),
                "linking": item.get("chunk") or analyze_linking(item["en"]),
                "scene": item.get("scene") or "日常口语高频表达场景。",
                "alt": analyze_alt(item["en"], item["zh"]),
                "pitfall": item.get("focus") or analyze_pitfall(item["en"]),
            }
    DAILY_JSON.write_text(json.dumps(daily, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Enriched classic_900.json ({len(classic)} items) and my_daily.json ({len(daily)} items).")
    # Print sample check for orig_id 121 (What time is it now?) and S001
    sample_121 = next((x for x in classic if x.get("orig_id") == 121), None)
    print("SAMPLE orig_id=121:", json.dumps(sample_121, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
