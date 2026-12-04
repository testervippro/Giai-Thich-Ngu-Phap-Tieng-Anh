#!/usr/bin/env python3
"""Bảng pinyin đầy đủ: 23 thanh mẫu, 39 vận mẫu, thanh điệu, quy tắc viết và đủ 410 âm tiết
(+ các âm đặc biệt/thán từ), mỗi thanh có 1 chữ Hán ví dụ và nút 🔊.

Chữ ví dụ: ưu tiên chữ thông dụng (thứ tự thẻ trong docs/hanzi-viewer/hanzi-cards.js, rồi chữ trong
các trang HSK), và chỉ lấy chữ mà cách đọc MẶC ĐỊNH (pypinyin) đúng âm + thanh đó, để giọng máy
đọc chữ một mình cũng ra đúng âm. Thanh nào không có chữ thông dụng thì để "—".
Danh sách 410 âm tiết được đối chiếu với toàn bộ âm trong từ điển pypinyin (chạy sẽ báo nếu lệch).

    .venv/bin/python tools/zh_pinyin_table.py      # -> docs/tieng-trung-bang-pinyin.md
"""
import json
import re
from pathlib import Path

from pypinyin import Style, pinyin
from pypinyin.contrib.tone_convert import to_normal, to_tone
from pypinyin.pinyin_dict import pinyin_dict

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/tieng-trung-bang-pinyin.md"

INITIALS = [  # (thanh mẫu, tên gọi, chữ đọc tên, nhóm, cách đọc gần giống tiếng Việt)
    ("b", "bō", "玻", "Âm môi", "như **p** tiếng Việt, không bật hơi"),
    ("p", "pō", "坡", "Âm môi", "như **p** nhưng **bật hơi** mạnh"),
    ("m", "mō", "摸", "Âm môi", "như **m**"),
    ("f", "fó", "佛", "Âm môi răng", "như **ph**"),
    ("d", "dé", "得", "Âm đầu lưỡi giữa", "như **t**, không bật hơi"),
    ("t", "tè", "特", "Âm đầu lưỡi giữa", "như **th**, bật hơi"),
    ("n", "nè", "讷", "Âm đầu lưỡi giữa", "như **n**"),
    ("l", "lè", "勒", "Âm đầu lưỡi giữa", "như **l**"),
    ("g", "gē", "哥", "Âm cuống lưỡi", "như **c / k**, không bật hơi"),
    ("k", "kē", "科", "Âm cuống lưỡi", "như **kh** nhưng bật hơi"),
    ("h", "hē", "喝", "Âm cuống lưỡi", "giữa **h** và **kh**"),
    ("j", "jī", "基", "Âm mặt lưỡi", "như **ch**, không bật hơi"),
    ("q", "qī", "欺", "Âm mặt lưỡi", "như **ch** nhưng bật hơi"),
    ("x", "xī", "希", "Âm mặt lưỡi", "như **x**, mặt lưỡi sát vòm"),
    ("zh", "zhī", "知", "Âm uốn lưỡi", "như **tr**, uốn lưỡi, không bật hơi"),
    ("ch", "chī", "吃", "Âm uốn lưỡi", "như **tr**, uốn lưỡi, bật hơi"),
    ("sh", "shī", "诗", "Âm uốn lưỡi", "như **s** uốn lưỡi"),
    ("r", "rì", "日", "Âm uốn lưỡi", "như **r** nhẹ, uốn lưỡi, không rung"),
    ("z", "zī", "资", "Âm đầu lưỡi trước", "giữa **ch** và **d**, không bật hơi"),
    ("c", "cī", "雌", "Âm đầu lưỡi trước", "như **x** + bật hơi (ts‘)"),
    ("s", "sī", "思", "Âm đầu lưỡi trước", "như **x**"),
    ("y", "yī", "衣", "Bán nguyên âm", "viết thay **i / ü** khi đứng đầu âm tiết"),
    ("w", "wū", "乌", "Bán nguyên âm", "viết thay **u** khi đứng đầu âm tiết"),
]

FINALS = [  # (nhóm, vận mẫu, cách viết khi đứng một mình, chữ ví dụ, đọc gần giống)
    ("Vận mẫu đơn", "a", "a", "啊", "**a**"),
    ("Vận mẫu đơn", "o", "o", "喔", "**ô** (hơi ngả **ua**)"),
    ("Vận mẫu đơn", "e", "e", "鹅", "**ơ** kéo sang **ưa**"),
    ("Vận mẫu đơn", "i", "yi", "衣", "**i**"),
    ("Vận mẫu đơn", "u", "wu", "乌", "**u**"),
    ("Vận mẫu đơn", "ü", "yu", "鱼", "**uy** tròn môi (môi giữ nguyên)"),
    ("Vận mẫu đơn", "ê", "ê", "欸", "**ê** (chỉ gặp ở thán từ)"),
    ("Vận mẫu đơn", "-i (sau z c s)", "zi ci si", "四", "**ư** (đầu lưỡi trước)"),
    ("Vận mẫu đơn", "-i (sau zh ch sh r)", "zhi chi shi ri", "十", "**ư** uốn lưỡi"),
    ("Vận mẫu đơn", "er", "er", "二", "**ơ** + cong lưỡi (như “ơr”)"),
    ("Vận mẫu kép", "ai", "ai", "爱", "**ai**"),
    ("Vận mẫu kép", "ei", "ei", "黑", "**ây**"),
    ("Vận mẫu kép", "ao", "ao", "奥", "**ao**"),
    ("Vận mẫu kép", "ou", "ou", "欧", "**âu**"),
    ("Vận mẫu kép", "ia", "ya", "鸭", "**i-a** (đọc liền)"),
    ("Vận mẫu kép", "ie", "ye", "叶", "**iê**"),
    ("Vận mẫu kép", "ua", "wa", "蛙", "**oa**"),
    ("Vận mẫu kép", "uo", "wo", "我", "**ua / uô**"),
    ("Vận mẫu kép", "üe", "yue", "月", "**uê** tròn môi"),
    ("Vận mẫu kép", "iao", "yao", "要", "**i-ao** (gần **eo**)"),
    ("Vận mẫu kép", "iou", "you · -iu", "有", "**iêu** (viết **iu** khi có thanh mẫu)"),
    ("Vận mẫu kép", "uai", "wai", "外", "**oai**"),
    ("Vận mẫu kép", "uei", "wei · -ui", "为", "**uây** (viết **ui** khi có thanh mẫu)"),
    ("Vận mẫu mũi", "an", "an", "安", "**an**"),
    ("Vận mẫu mũi", "ian", "yan", "烟", "**iên**"),
    ("Vận mẫu mũi", "uan", "wan", "万", "**oan**"),
    ("Vận mẫu mũi", "üan", "yuan", "元", "**uyên** tròn môi"),
    ("Vận mẫu mũi", "en", "en", "恩", "**ân**"),
    ("Vận mẫu mũi", "in", "yin", "因", "**in**"),
    ("Vận mẫu mũi", "uen", "wen · -un", "问", "**uân** (viết **un** khi có thanh mẫu)"),
    ("Vận mẫu mũi", "ün", "yun", "云", "**uyn** tròn môi"),
    ("Vận mẫu mũi", "ang", "ang", "昂", "**ang**"),
    ("Vận mẫu mũi", "iang", "yang", "羊", "**i-ang**"),
    ("Vận mẫu mũi", "uang", "wang", "王", "**oang**"),
    ("Vận mẫu mũi", "eng", "eng", "风", "**âng** (ví dụ fēng)"),
    ("Vận mẫu mũi", "ing", "ying", "英", "**inh**"),
    ("Vận mẫu mũi", "ueng", "weng", "翁", "**uâng** (chỉ có weng)"),
    ("Vận mẫu mũi", "ong", "-ong", "东", "**ung** (ví dụ dōng)"),
    ("Vận mẫu mũi", "iong", "yong", "用", "**i-ung**"),
]

SYL = {  # 410 âm tiết chuẩn, theo thanh mẫu ("" = không có thanh mẫu)
    "": "a o e ai ei ao ou an en ang eng er yi ya yo ye yao you yan yin yang ying yong "
        "wu wa wo wai wei wan wen wang weng yu yue yuan yun",
    "b": "ba bo bai bei bao ban ben bang beng bi bie biao bian bin bing bu",
    "p": "pa po pai pei pao pou pan pen pang peng pi pie piao pian pin ping pu",
    "m": "ma mo me mai mei mao mou man men mang meng mi mie miao miu mian min ming mu",
    "f": "fa fo fei fou fan fen fang feng fu",
    "d": "da de dai dei dao dou dan den dang deng dong di dia die diao diu dian ding du duo dui duan dun",
    "t": "ta te tai tao tou tan tang teng tong ti tie tiao tian ting tu tuo tui tuan tun",
    "n": "na ne nai nei nao nou nan nen nang neng nong ni nie niao niu nian nin niang ning nu nuo nuan nü nüe",
    "l": "la lo le lai lei lao lou lan lang leng long li lia lie liao liu lian lin liang ling lu luo luan lun lü lüe",
    "g": "ga ge gai gei gao gou gan gen gang geng gong gu gua guo guai gui guan gun guang",
    "k": "ka ke kai kei kao kou kan ken kang keng kong ku kua kuo kuai kui kuan kun kuang",
    "h": "ha he hai hei hao hou han hen hang heng hong hu hua huo huai hui huan hun huang",
    "j": "ji jia jie jiao jiu jian jin jiang jing jiong ju jue juan jun",
    "q": "qi qia qie qiao qiu qian qin qiang qing qiong qu que quan qun",
    "x": "xi xia xie xiao xiu xian xin xiang xing xiong xu xue xuan xun",
    "zh": "zhi zha zhe zhai zhei zhao zhou zhan zhen zhang zheng zhong zhu zhua zhuo zhuai zhui zhuan zhun zhuang",
    "ch": "chi cha che chai chao chou chan chen chang cheng chong chu chua chuo chuai chui chuan chun chuang",
    "sh": "shi sha she shai shei shao shou shan shen shang sheng shu shua shuo shuai shui shuan shun shuang",
    "r": "ri re rao rou ran ren rang reng rong ru rua ruo rui ruan run",
    "z": "zi za ze zai zei zao zou zan zen zang zeng zong zu zuo zui zuan zun",
    "c": "ci ca ce cai cao cou can cen cang ceng cong cu cuo cui cuan cun",
    "s": "si sa se sai sao sou san sen sang seng song su suo sui suan sun",
}

SPECIAL = [  # âm đặc biệt (thán từ), ngoài 410 âm tiết chuẩn
    ("ê", "欸", "ê / é / ě / è", "“này, ơ, hả” — gọi, ngạc nhiên, đồng ý"),
    ("m", "呣", "m̄ / ḿ / m̀", "“ừm, hả” — ngậm môi"),
    ("n", "嗯", "ń / ň / ǹ", "“ừ, hả, hử” — ngậm âm mũi"),
    ("ng", "嗯", "ńg / ňg / ǹg", "cách viết khác của n (嗯)"),
    ("hm", "噷", "hm", "“hừm” — bực bội, không vừa lòng"),
    ("hng", "哼", "hng", "“hừ” — khinh, không phục"),
]
RARE = [  # có trong từ điển nhưng gần như không dùng: phương ngữ, chữ hiếm
    ("biang", "𰻝", "biáng — tên một loại mì ở Thiểm Tây"),
    ("fiao", "覅", "fiào — tiếng Ngô (Thượng Hải): “đừng”"),
    ("tei", "忒", "tēi — khẩu ngữ phương Bắc, “quá”"),
    ("nun", "黁", "nún — chữ hiếm"),
    ("din", "𨈖", "chữ hiếm"),
    ("len", "啉", "chữ hiếm (thường đọc lín)"),
    ("nia", "㖸", "chữ hiếm"),
    ("bong", "𱁬", "chữ hiếm"),
    ("cei", "𤭢", "chữ hiếm"),
    ("wong", "𥥈", "chữ hiếm"),
]

OVERRIDE = {  # âm tiết chỉ có ở cách đọc phụ của chữ: (thanh, chữ, câu cho nút 🔊)
    "dei": (3, "得", "我得走了"),   # wǒ děi zǒu le — tôi phải đi rồi
    "dia": (3, "嗲", "嗲"),         # diǎ — nũng nịu
    "kei": (1, "剋", "剋"),         # kēi — (khẩu ngữ) mắng, đánh
    "zhei": (4, "这", "这个"),      # zhèi(ge) — cái này (khẩu ngữ)
    "shei": (2, "谁", "谁"),        # shéi — ai
    "fo": (2, "佛", "佛教"),        # fó — Phật (một mình 佛 hay bị đọc fú)
    "ei": (2, "诶", "诶"),          # éi — ơ, ê (thán từ)
    "lo": (5, "咯", "就是咯"),      # lo — trợ từ cuối câu
    "nou": (4, "耨⁺", "耨"),        # nòu — cái cuốc (chữ hiếm)
    "den": (4, "扽⁺", "扽"),        # dèn — giật mạnh (chữ hiếm)
}

TONES = ["Thanh 1 ¯", "Thanh 2 ˊ", "Thanh 3 ˇ", "Thanh 4 ˋ", "Thanh nhẹ"]


def js_value(path: Path, name: str):
    s = path.read_text(encoding="utf-8")
    i = s.index(f"window.{name}") + len(f"window.{name}")
    i = s.index("=", i) + 1
    return json.JSONDecoder().raw_decode(s, i if s[i] != " " else i + 1)[0]


def common_chars():
    order = []
    for row in js_value(ROOT / "docs/hanzi-viewer/hanzi-cards.js", "HANZI"):
        order.append(row[2])
    for p in sorted((ROOT / "docs").glob("hsk*-tu-vung.md")):
        order += re.findall(r"[一-鿿]", p.read_text(encoding="utf-8"))
    seen, out = set(), []
    for c in order:
        if len(c) == 1 and c not in seen:
            seen.add(c)
            out.append(c)
    return out


def tone3(c: str) -> str:
    return pinyin(c, style=Style.TONE3, neutral_tone_with_five=True, v_to_u=True)[0][0]


def say(t: str) -> str:
    return f'<button class="say-btn" data-lang="zh-CN" data-t="{t}">🔊</button>'


def mark(syl: str, tone: int) -> str:
    return syl if tone == 5 else to_tone(f"{syl}{tone}".replace("ü", "v"))


def main() -> None:
    syllables = [s for v in SYL.values() for s in v.split()]
    assert len(syllables) == len(set(syllables)) == 410, len(syllables)
    dict_syl = {to_normal(r).replace("v", "ü") for v in pinyin_dict.values() for r in v.split(",")}
    extra = dict_syl - set(syllables) - {s for s, *_ in SPECIAL} - {s for s, *_ in RARE}
    assert not extra and not set(syllables) - dict_syl, (extra, set(syllables) - dict_syl)

    best = {}  # "ma1" -> chữ
    for c in common_chars():
        best.setdefault(tone3(c), c)
    # âm tiết không có chữ thông dụng nào: lấy 1 chữ có cách đọc mặc định đúng âm đó
    fallback = {}
    for cp in sorted(pinyin_dict):
        if 0x4E00 <= cp <= 0x9FFF:
            t = tone3(chr(cp))
            fallback.setdefault(re.sub(r"\d$", "", t), (t, chr(cp)))

    L = []
    L.append("# 🔤 Bảng pinyin đầy đủ — 23 thanh mẫu · 39 vận mẫu · 410 âm tiết")
    L.append("")
    L.append("> Toàn bộ hệ thống phát âm tiếng Trung phổ thông (pinyin). Mỗi âm có 1 chữ Hán ví dụ, bấm 🔊 để nghe "
             "(giọng tiếng Trung có sẵn của trình duyệt; máy tính hoặc điện thoại chưa có giọng tiếng Trung thì sẽ không đọc).")
    L.append("> Học cách đặt lưỡi, bật hơi: [🗣️ Phát âm (pinyin) — có audio](tieng-trung-phat-am.md) · "
             "Xem video: [🎬 Phát âm qua video — 12 bài](tieng-trung-phat-am-video.md).")
    L.append("")
    L.append("Một âm tiết = **thanh mẫu** (phụ âm đầu) + **vận mẫu** (vần) + **thanh điệu** (dấu). "
             "Ví dụ 妈 **mā** = m + a + thanh 1.")
    L.append("")
    L.append("## 1. Thanh mẫu (phụ âm đầu) — 23 âm")
    L.append("")
    L.append("21 thanh mẫu + **y, w** (chỉ dùng để viết). Khi đọc tên bảng chữ cái, mỗi thanh mẫu kèm một nguyên âm: "
             "**bō pō mō fó, dé tè nè lè, gē kē hē, jī qī xī, zhī chī shī rì, zī cī sī**.")
    L.append("")
    L.append("| # | Thanh mẫu | Tên đọc | Nghe | Nhóm | Đọc gần giống tiếng Việt |")
    L.append("|---|---|---|---|---|---|")
    for i, (ini, name, ch, grp, hint) in enumerate(INITIALS, 1):
        L.append(f"| {i} | **{ini}** | {ch} {name} | {say(ch)} | {grp} | {hint} |")
    L.append("")
    L.append("**Cặp không bật hơi / bật hơi** (người Việt hay nhầm nhất): b–p · d–t · g–k · j–q · zh–ch · z–c. "
             "Âm bật hơi đọc phải thấy luồng hơi mạnh ra khỏi miệng.")
    L.append("")
    L.append("## 2. Vận mẫu (vần) — 39 vần")
    L.append("")
    L.append("Cột **“Viết khi đứng đầu”** là cách viết khi vần không có thanh mẫu đi trước (thêm y, w).")
    L.append("")
    grp_prev = None
    n = 0
    for grp, fin, alone, ch, hint in FINALS:
        if grp != grp_prev:
            cnt = sum(1 for g, *_ in FINALS if g == grp)
            L.append(f"### {grp} — {cnt} vần")
            L.append("")
            L.append("| # | Vận mẫu | Viết khi đứng đầu | Ví dụ | Nghe | Đọc gần giống tiếng Việt |")
            L.append("|---|---|---|---|---|---|")
            grp_prev = grp
        n += 1
        py = "ê" if fin == "ê" else pinyin(ch, style=Style.TONE)[0][0]
        L.append(f"| {n} | **{fin}** | {alone} | {ch} {py} | {say(ch)} | {hint} |")
        if n in (10, 23):
            L.append("")
    L.append("")
    L.append("## 3. Thanh điệu — 4 thanh + thanh nhẹ")
    L.append("")
    L.append("| Thanh | Dấu | Cao độ | Gần giống tiếng Việt | Ví dụ | Nghe |")
    L.append("|---|---|---|---|---|---|")
    for t, d, h, v, ex in [
        ("Thanh 1", "ā ¯", "cao, ngang (55)", "thanh ngang nhưng cao hơn", "妈 mā — mẹ"),
        ("Thanh 2", "á ˊ", "từ giữa lên cao (35)", "dấu sắc", "麻 má — tê, gai"),
        ("Thanh 3", "ǎ ˇ", "xuống thấp rồi lên (214)", "dấu hỏi (đọc trầm)", "马 mǎ — ngựa"),
        ("Thanh 4", "à ˋ", "từ cao xuống thấp (51)", "giữa dấu huyền và nặng, dứt khoát", "骂 mà — mắng"),
        ("Thanh nhẹ", "a (không dấu)", "ngắn, nhẹ", "đọc lướt, không nhấn", "吗 ma — (từ hỏi)"),
    ]:
        L.append(f"| {t} | {d} | {h} | {v} | {ex} | {say(ex[0])} |")
    L.append("")
    L.append("Nghe cả 4 thanh liền nhau: 妈麻马骂 mā má mǎ mà " + say("妈，麻，马，骂"))
    L.append("")
    L.append("**Biến điệu:** hai thanh 3 đi liền thì thanh 3 đầu đọc thành thanh 2 (你好 nǐ hǎo → ní hǎo) · "
             "不 bù đứng trước thanh 4 đọc thành bú (不是 bú shì) · 一 yī trước thanh 4 đọc yí (一个 yí ge), "
             "trước thanh 1, 2, 3 đọc yì (一天 yì tiān).")
    L.append("")
    L.append("## 4. Quy tắc viết pinyin")
    L.append("")
    L.append("| Quy tắc | Ví dụ |")
    L.append("|---|---|")
    for r, e in [
        ("Vần bắt đầu bằng **i** mà không có thanh mẫu: i → **y** (vần chỉ có i, in, ing thì thêm y)",
         "ia → ya · ie → ye · i → yi · in → yin · ing → ying"),
        ("Vần bắt đầu bằng **u** mà không có thanh mẫu: u → **w** (vần chỉ có u thì thêm w)",
         "ua → wa · uo → wo · u → wu"),
        ("Vần bắt đầu bằng **ü** mà không có thanh mẫu: thêm **y**, bỏ hai chấm", "ü → yu · üe → yue · üan → yuan · ün → yun"),
        ("Sau **j, q, x** thì ü bỏ hai chấm (vì j q x không bao giờ đi với u)", "jü → ju · qüe → que · xüan → xuan"),
        ("Sau **n, l** vẫn giữ hai chấm để phân biệt với u", "nǚ (女, nữ) ≠ nǔ (努) · lǜ (绿, xanh lá) ≠ lù (路)"),
        ("**iou, uei, uen** có thanh mẫu thì viết gọn", "niou → niu · guei → gui · luen → lun"),
        ("Đặt dấu: ưu tiên **a > o, e** > i, u, ü; **iu** và **ui** thì đặt ở chữ sau", "hǎo · duō · xiě · liù · guì"),
        ("Âm tiết sau bắt đầu bằng a, o, e thì dùng dấu cách âm **’**", "Xī’ān (西安) ≠ xiān (先)"),
        ("**-i** sau z c s zh ch sh r không đọc là “i” mà là “ư”", "zì (字) · sì (四) · shí (十) · rì (日)"),
    ]:
        L.append(f"| {r} | {e} |")
    L.append("")
    L.append("**16 âm tiết nhận diện nguyên khối** (整体认读音节 — đọc luôn cả khối, không ghép vần): "
             "zhi chi shi ri zi ci si yi wu yu ye yue yuan yin yun ying.")
    L.append("")
    L.append("## 5. Bảng đủ 410 âm tiết")
    L.append("")
    L.append("Mỗi thanh có 1 chữ thông dụng đọc đúng âm đó. **—** là thanh đó không có chữ thông dụng "
             "(có thể có chữ hiếm). Chữ có dấu ⁺ là chữ ít dùng, chỉ để minh hoạ âm tiết hiếm.")
    L.append("")
    total = 0
    for ini, v in SYL.items():
        items = v.split()
        total += len(items)
        title = f"Thanh mẫu **{ini}**" if ini else "Không có thanh mẫu (a, o, e, y, w…)"
        L.append(f"### {title} — {len(items)} âm tiết")
        L.append("")
        L.append("| Âm tiết | " + " | ".join(TONES) + " |")
        L.append("|---" * (len(TONES) + 1) + "|")
        for s in items:
            cells, found = [], False
            for t in range(1, 6):
                c = best.get(f"{s}{t}")
                if c:
                    found = True
                    cells.append(f"{c} {mark(s, t)} {say(c)}")
                else:
                    cells.append("—")
            if s in OVERRIDE:
                t, c, txt = OVERRIDE[s]
                cells[t - 1] = f"{c} {mark(s, t)} {say(txt)}" + (f" ({txt})" if txt != c.rstrip("⁺") else "")
            elif not found:
                t3, c = fallback[s]
                t = int(t3[-1])
                cells[t - 1] = f"{c}⁺ {mark(s, t)} {say(c)}"
            L.append(f"| **{s}** | " + " | ".join(cells) + " |")
        L.append("")
    assert total == 410
    L.append("## 6. Âm đặc biệt (thán từ) — ngoài 410 âm tiết")
    L.append("")
    L.append("| Âm | Chữ | Cách viết có dấu | Nghĩa / dùng khi | Nghe |")
    L.append("|---|---|---|---|---|")
    for s, c, py, m in SPECIAL:
        L.append(f"| **{s}** | {c} | {py} | {m} | {say(c)} |")
    L.append("")
    L.append("Một số âm chỉ có trong phương ngữ hoặc chữ rất hiếm, ghi lại cho đủ, **không cần học**: " +
             " · ".join(f"**{s}** {c} ({m})" for s, c, m in RARE) + ".")
    L.append("")
    L.append(f"**Tổng cộng:** 23 thanh mẫu · 39 vận mẫu · 4 thanh + thanh nhẹ · 410 âm tiết chuẩn · "
             f"{len(SPECIAL)} âm thán từ · {len(RARE)} âm phương ngữ/chữ hiếm.")
    L.append("")
    L.append("<sub>Sinh tự động bởi tools/zh_pinyin_table.py (đối chiếu từ điển pypinyin). Chữ ví dụ lấy theo cách đọc "
             "mặc định của chữ, ưu tiên chữ trong bộ thẻ chữ Hán và HSK.</sub>")
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    filled = sum(1 for s in syllables for t in range(1, 5) if f"{s}{t}" in best)
    rare = sum(1 for s in syllables if s not in OVERRIDE and not any(f"{s}{t}" in best for t in range(1, 6)))
    print(f"-> {OUT.relative_to(ROOT)} · {total} âm tiết · {filled} ô thanh có chữ thông dụng · {rare} âm tiết dùng chữ hiếm")


if __name__ == "__main__":
    main()
