#!/usr/bin/env python3
"""
Rhyme Dictionary Builder for Chinese Rap Lyrics
Parses rhyme_table.txt and creates an expanded, annotated rhyme dictionary.
"""

import json
import re
import random
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict


# Common Chinese words categorized by part of speech and frequency
# This serves as a reference database for annotation
POS_DATABASE = {
    # High frequency nouns
    "人": ("noun", "high"), "天": ("noun", "high"), "地": ("noun", "high"),
    "心": ("noun", "high"), "手": ("noun", "high"), "头": ("noun", "high"),
    "眼": ("noun", "high"), "路": ("noun", "high"), "钱": ("noun", "high"),
    "家": ("noun", "high"), "水": ("noun", "high"), "火": ("noun", "high"),
    "车": ("noun", "high"), "门": ("noun", "high"), "山": ("noun", "high"),
    "海": ("noun", "high"), "风": ("noun", "high"), "雨": ("noun", "high"),
    "夜": ("noun", "high"), "梦": ("noun", "high"), "爱": ("noun", "high"),
    "情": ("noun", "high"), "话": ("noun", "high"), "事": ("noun", "high"),
    "时": ("noun", "high"), "年": ("noun", "high"), "月": ("noun", "high"),
    "日": ("noun", "high"), "光": ("noun", "high"), "气": ("noun", "high"),

    # High frequency verbs
    "是": ("verb", "high"), "有": ("verb", "high"), "在": ("verb", "high"),
    "说": ("verb", "high"), "看": ("verb", "high"), "想": ("verb", "high"),
    "走": ("verb", "high"), "来": ("verb", "high"), "去": ("verb", "high"),
    "做": ("verb", "high"), "要": ("verb", "high"), "能": ("verb", "high"),
    "会": ("verb", "high"), "让": ("verb", "high"), "给": ("verb", "high"),
    "用": ("verb", "high"), "打": ("verb", "high"), "找": ("verb", "high"),
    "知": ("verb", "high"), "听": ("verb", "high"), "写": ("verb", "high"),
    "读": ("verb", "high"), "买": ("verb", "high"), "卖": ("verb", "high"),
    "飞": ("verb", "high"), "跑": ("verb", "high"), "吃": ("verb", "high"),
    "喝": ("verb", "high"), "唱": ("verb", "high"), "跳": ("verb", "high"),

    # High frequency adjectives
    "大": ("adjective", "high"), "小": ("adjective", "high"),
    "好": ("adjective", "high"), "坏": ("adjective", "high"),
    "多": ("adjective", "high"), "少": ("adjective", "high"),
    "高": ("adjective", "high"), "低": ("adjective", "high"),
    "快": ("adjective", "high"), "慢": ("adjective", "high"),
    "新": ("adjective", "high"), "旧": ("adjective", "high"),
    "长": ("adjective", "high"), "短": ("adjective", "high"),
    "真": ("adjective", "high"), "假": ("adjective", "high"),
    "冷": ("adjective", "high"), "热": ("adjective", "high"),
    "黑": ("adjective", "high"), "白": ("adjective", "high"),
    "红": ("adjective", "high"), "美": ("adjective", "high"),

    # Medium frequency nouns
    "街": ("noun", "medium"), "夜晚": ("noun", "medium"),
    "兄弟": ("noun", "medium"), "朋友": ("noun", "medium"),
    "音乐": ("noun", "medium"), "节奏": ("noun", "medium"),
    "舞台": ("noun", "medium"), "麦克风": ("noun", "medium"),
    "城市": ("noun", "medium"), "故事": ("noun", "medium"),
    "生活": ("noun", "medium"), "世界": ("noun", "medium"),
    "未来": ("noun", "medium"), "过去": ("noun", "medium"),
    "灵魂": ("noun", "medium"), "态度": ("noun", "medium"),

    # Medium frequency verbs
    "追": ("verb", "medium"), "跟": ("verb", "medium"),
    "闯": ("verb", "medium"), "拼": ("verb", "medium"),
    "撑": ("verb", "medium"), "顶": ("verb", "medium"),
    "冲": ("verb", "medium"), "杀": ("verb", "medium"),
    "燃": ("verb", "medium"), "烧": ("verb", "medium"),
    "碎": ("verb", "medium"), "破": ("verb", "medium"),

    # Rap-specific vocabulary
    "说唱": ("noun", "high"), "饶舌": ("noun", "medium"),
    "flow": ("noun", "high"), "节拍": ("noun", "medium"),
    "麦": ("noun", "high"), "词": ("noun", "high"),
    "韵": ("noun", "high"), "押韵": ("verb", "medium"),
    "real": ("adjective", "high"), "fake": ("adjective", "high"),
    "diss": ("verb", "medium"), "respect": ("noun", "medium"),
}

# Extended word lists for common rhyme patterns (for expansion)
EXPANSION_WORDS = {
    "i": ["你", "的", "地", "里", "气", "起", "意", "力", "西", "一", "七", "机", "击", "急", "集", "极", "级", "几", "即", "既", "计", "记", "技", "季", "寄", "继", "济", "激", "基", "积", "疾", "吉", "及", "籍", "迹", "际", "祭"],
    "u": ["不", "路", "图", "步", "住", "出", "处", "苦", "哭", "入", "物", "读", "度", "顾", "故", "库", "酷", "舞", "雾", "悟", "误", "速", "素", "诉", "族", "组", "祖", "足"],
    "an": ["看", "站", "战", "难", "南", "男", "然", "般", "盘", "判", "饭", "反", "犯", "烦", "凡", "范", "板", "办", "半", "伴", "拌", "绊"],
    "ian": ["天", "前", "年", "边", "见", "面", "点", "间", "线", "电", "钱", "变", "连", "片", "眼", "先", "店", "念", "箭", "剑", "建", "件", "健", "渐"],
    "ang": ["上", "长", "让", "想", "向", "放", "忘", "光", "帮", "唱", "场", "当", "方", "房", "刚", "港", "广", "况", "量", "亮"],
    "ing": ["听", "行", "名", "命", "明", "情", "请", "青", "清", "轻", "平", "评", "停", "定", "经", "京", "惊", "精", "景", "境", "静", "净", "竞"],
    "ong": ["中", "重", "种", "从", "红", "空", "同", "动", "痛", "通", "送", "风", "梦", "龙", "弄", "用", "容", "冲", "穷", "雄"],
    "ao": ["到", "道", "好", "要", "找", "跑", "早", "老", "高", "告", "号", "靠", "脑", "闹", "报", "暴", "超", "吵", "潮", "照"],
    "ou": ["走", "手", "头", "口", "后", "有", "又", "收", "受", "够", "沟", "钩", "侯", "候", "厚", "斗", "抖", "都", "豆"],
    "ai": ["来", "在", "开", "外", "太", "带", "代", "待", "爱", "还", "海", "害", "该", "改", "盖", "概", "踩", "菜", "猜", "才", "财", "材", "彩", "采"],
    "ei": ["给", "内", "泪", "累", "雷", "类", "肥", "飞", "非", "费", "废", "配", "背", "辈", "被", "北", "倍", "悲", "杯"],
    "e": ["的", "个", "得", "了", "这", "着", "么", "车", "热", "色", "合", "和", "河", "何", "核", "荷", "喝", "贺", "饿", "恶"],
    "eng": ["能", "等", "等", "风", "成", "城", "层", "曾", "灯", "登", "冷", "更", "梦", "朋", "碰", "胜", "声", "生", "升"],
    "en": ["人", "很", "本", "门", "们", "真", "深", "身", "神", "根", "跟", "分", "奔", "笨", "恨", "痕", "魂", "论"],
    "a": ["他", "她", "大", "下", "发", "打", "那", "拿", "怕", "爬", "马", "妈", "骂", "花", "华", "化", "画", "话", "挂", "瓜"],
    "shi": ["是", "时", "事", "十", "使", "市", "式", "视", "试", "室", "史", "世", "师", "示", "诗", "石", "实", "识", "失", "势"],
}

# Pinyin finals to detect rhyme patterns
PINYIN_FINALS = {
    "a", "o", "e", "i", "u", "v", "ai", "ei", "ao", "ou",
    "an", "en", "ang", "eng", "ong", "ia", "ie", "iao", "iou", "iu",
    "ian", "in", "iang", "ing", "iong", "ua", "uo", "uai", "uei", "ui",
    "uan", "un", "uang", "ueng", "van", "vn", "ve", "shi"
}


@dataclass
class Word:
    """Represents a word in the rhyme dictionary."""
    word: str
    part_of_speech: str
    frequency_level: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RhymeCategory:
    """Represents a rhyme category with its words."""
    rhyme_id: str
    vowel_combination: str
    word_list: List[Word]

    def to_dict(self) -> dict:
        return {
            "rhyme_id": self.rhyme_id,
            "vowel_combination": self.vowel_combination,
            "word_list": [w.to_dict() for w in self.word_list]
        }


def infer_pos(word: str) -> str:
    """Infer part of speech for a Chinese word."""
    # Check database first
    if word in POS_DATABASE:
        return POS_DATABASE[word][0]

    # Check single character
    for char in word:
        if char in POS_DATABASE:
            return POS_DATABASE[char][0]

    # Heuristic rules for Chinese
    # Words ending with certain suffixes
    if word.endswith(("子", "儿", "头", "家", "者", "师", "员", "机", "器", "物", "品", "处", "性", "度")):
        return "noun"
    if word.endswith(("化", "了", "着", "过")):
        return "verb"
    if word.endswith(("的", "然", "地")):
        return "adjective"
    if len(word) >= 2 and word[-1] in "词语话事情人":
        return "noun"

    # Default to noun for unknown words
    return "noun"


def infer_frequency(word: str) -> str:
    """Infer frequency level for a Chinese word."""
    # Check database first
    if word in POS_DATABASE:
        return POS_DATABASE[word][1]

    # Single characters are usually high frequency
    if len(word) == 1:
        return "high"

    # Two character words are usually medium frequency
    if len(word) == 2:
        # Check if both characters are common
        common_chars = set("的一是不了在人有我他这中大来上个国和地到说时要就出会可也你对生能而子那得于着下自之年过发后作里如果")
        if all(c in common_chars for c in word):
            return "high"
        return "medium"

    # Longer words/phrases are usually lower frequency
    if len(word) >= 4:
        return "low"

    return "medium"


def parse_rhyme_table(file_path: str) -> Dict[str, List[str]]:
    """Parse the original rhyme table file."""
    rhyme_dict = {}

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Split by rhyme sections
    pattern = r'押韵部分:\s*([^\n]+)\n词汇:\s*([^\n]+)'
    matches = re.findall(pattern, content)

    for vowel_combo, words_str in matches:
        vowel_combo = vowel_combo.strip()
        words = [w.strip() for w in words_str.split(',') if w.strip()]
        rhyme_dict[vowel_combo] = words

    return rhyme_dict


def expand_word_list(vowel_combo: str, existing_words: List[str], min_count: int = 10) -> List[str]:
    """Expand word list to ensure minimum count."""
    words = list(existing_words)

    # Get base rhyme pattern
    base_patterns = vowel_combo.split('+')

    # Add words from expansion database
    for pattern in base_patterns:
        if pattern in EXPANSION_WORDS:
            for word in EXPANSION_WORDS[pattern]:
                if word not in words:
                    words.append(word)

    return words


def create_annotated_word(word: str) -> Word:
    """Create an annotated Word object."""
    return Word(
        word=word,
        part_of_speech=infer_pos(word),
        frequency_level=infer_frequency(word)
    )


def build_rhyme_dictionary(input_file: str, output_file: str, min_words_per_category: int = 10):
    """Build the complete rhyme dictionary."""
    print(f"Parsing {input_file}...")
    raw_rhymes = parse_rhyme_table(input_file)
    print(f"Found {len(raw_rhymes)} rhyme categories")

    rhyme_categories = []

    for idx, (vowel_combo, words) in enumerate(raw_rhymes.items(), 1):
        # Expand word list if needed
        expanded_words = expand_word_list(vowel_combo, words, min_words_per_category)

        # Create annotated words
        annotated_words = [create_annotated_word(w) for w in expanded_words]

        # Create rhyme category
        rhyme_id = f"rhyme_{idx:04d}"
        category = RhymeCategory(
            rhyme_id=rhyme_id,
            vowel_combination=vowel_combo,
            word_list=annotated_words
        )
        rhyme_categories.append(category)

    # Build final dictionary
    dictionary = {
        "metadata": {
            "version": "1.0",
            "total_categories": len(rhyme_categories),
            "total_words": sum(len(cat.word_list) for cat in rhyme_categories),
            "description": "Chinese Rhyme Dictionary for Rap Lyrics"
        },
        "rhyme_categories": [cat.to_dict() for cat in rhyme_categories]
    }

    # Write to JSON
    print(f"Writing to {output_file}...")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(dictionary, f, ensure_ascii=False, indent=2)

    print(f"Done! Created dictionary with {dictionary['metadata']['total_categories']} categories and {dictionary['metadata']['total_words']} words")

    return dictionary


if __name__ == "__main__":
    import sys

    input_file = sys.argv[1] if len(sys.argv) > 1 else "rhyme_table.txt"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "rhyme_dictionary.json"

    build_rhyme_dictionary(input_file, output_file)
