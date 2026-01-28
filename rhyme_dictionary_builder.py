#!/usr/bin/env python3
"""
Professional Chinese Rhyme Dictionary Builder
Parses rhyme_table.txt and creates an annotated JSON rhyme dictionary.
"""

import json
import re
import random
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict

# Part of Speech definitions
POS_TAGS = {
    'n': '名词',      # Noun
    'v': '动词',      # Verb
    'adj': '形容词',  # Adjective
    'adv': '副词',    # Adverb
    'num': '数词',    # Numeral
    'mw': '量词',     # Measure word
    'pron': '代词',   # Pronoun
    'prep': '介词',   # Preposition
    'conj': '连词',   # Conjunction
    'aux': '助词',    # Auxiliary
    'interj': '叹词', # Interjection
    'phrase': '短语', # Phrase/Idiom
    'ono': '拟声词',  # Onomatopoeia
}

# Frequency levels
FREQ_LEVELS = ['high', 'medium', 'low']

# Common word patterns for POS inference
# These patterns help identify word types based on common Chinese word structures
VERB_SUFFIXES = ['化', '掉', '住', '完', '好', '到', '过', '着', '了']
NOUN_SUFFIXES = ['子', '儿', '头', '性', '者', '员', '家', '师', '机', '器', '物', '品', '度', '力', '法', '式', '学', '论', '主义']
ADJ_SUFFIXES = ['的', '然']
ADV_PATTERNS = ['地', '很', '非常', '十分', '极', '最']

# High frequency common Chinese words (sample set for annotation)
HIGH_FREQ_WORDS = {
    # Common nouns
    '人', '事', '时', '地', '日', '月', '年', '天', '水', '火', '山', '风', '雨', '雪',
    '路', '门', '心', '手', '头', '眼', '脸', '身', '家', '国', '世', '界', '生', '死',
    '爱', '恨', '梦', '钱', '情', '命', '话', '歌', '声', '光', '夜', '云', '星', '城',
    # Common verbs
    '是', '有', '在', '来', '去', '说', '做', '看', '想', '知', '要', '能', '会', '给',
    '走', '跑', '飞', '听', '写', '读', '吃', '喝', '睡', '醒', '笑', '哭', '爱', '恨',
    # Common adjectives
    '大', '小', '多', '少', '好', '坏', '新', '旧', '高', '低', '长', '短', '快', '慢',
    '真', '假', '美', '丑', '强', '弱', '冷', '热', '黑', '白', '红', '绿', '蓝',
}

MEDIUM_FREQ_WORDS = {
    # Slightly less common but still frequently used
    '世界', '生活', '时间', '问题', '工作', '社会', '发展', '经济', '文化', '历史',
    '音乐', '艺术', '自由', '幸福', '希望', '未来', '过去', '现在', '永远', '瞬间',
    '青春', '岁月', '回忆', '记忆', '感觉', '思想', '精神', '灵魂', '身体', '力量',
}

# Common words to add to rhyme categories (organized by final vowel sound)
EXPANSION_WORDS = {
    # Words ending in 'i' sound
    'i': [
        ('你', 'pron', 'high'), ('地', 'n', 'high'), ('里', 'n', 'high'),
        ('起', 'v', 'high'), ('去', 'v', 'high'), ('气', 'n', 'high'),
        ('意', 'n', 'high'), ('力', 'n', 'high'), ('理', 'n', 'high'),
        ('迷', 'v', 'medium'), ('戏', 'n', 'medium'), ('底', 'n', 'medium'),
    ],
    # Words ending in 'u' sound
    'u': [
        ('不', 'adv', 'high'), ('路', 'n', 'high'), ('住', 'v', 'high'),
        ('出', 'v', 'high'), ('入', 'v', 'high'), ('书', 'n', 'high'),
        ('树', 'n', 'high'), ('苦', 'adj', 'high'), ('舞', 'n', 'medium'),
        ('雾', 'n', 'medium'), ('墓', 'n', 'medium'), ('度', 'n', 'medium'),
    ],
    # Words ending in 'an' sound
    'an': [
        ('山', 'n', 'high'), ('天', 'n', 'high'), ('年', 'n', 'high'),
        ('前', 'n', 'high'), ('间', 'n', 'high'), ('难', 'adj', 'high'),
        ('边', 'n', 'high'), ('看', 'v', 'high'), ('烟', 'n', 'medium'),
        ('甜', 'adj', 'medium'), ('眠', 'v', 'medium'), ('帆', 'n', 'medium'),
    ],
    # Words ending in 'ang' sound
    'ang': [
        ('上', 'n', 'high'), ('想', 'v', 'high'), ('光', 'n', 'high'),
        ('方', 'n', 'high'), ('狂', 'adj', 'medium'), ('芒', 'n', 'medium'),
        ('慌', 'adj', 'medium'), ('荒', 'adj', 'medium'), ('霜', 'n', 'medium'),
        ('墙', 'n', 'medium'), ('装', 'v', 'medium'), ('创', 'v', 'medium'),
    ],
    # Words ending in 'ing' sound
    'ing': [
        ('行', 'v', 'high'), ('听', 'v', 'high'), ('名', 'n', 'high'),
        ('情', 'n', 'high'), ('声', 'n', 'high'), ('影', 'n', 'high'),
        ('命', 'n', 'high'), ('静', 'adj', 'high'), ('星', 'n', 'high'),
        ('醒', 'v', 'medium'), ('冰', 'n', 'medium'), ('晴', 'adj', 'medium'),
    ],
    # Words ending in 'ong' sound
    'ong': [
        ('中', 'n', 'high'), ('同', 'adj', 'high'), ('空', 'n', 'high'),
        ('风', 'n', 'high'), ('梦', 'n', 'high'), ('红', 'adj', 'high'),
        ('龙', 'n', 'high'), ('冬', 'n', 'medium'), ('痛', 'adj', 'medium'),
        ('从', 'prep', 'high'), ('通', 'v', 'medium'), ('穷', 'adj', 'medium'),
    ],
    # Words ending in 'ao' sound
    'ao': [
        ('道', 'n', 'high'), ('到', 'v', 'high'), ('好', 'adj', 'high'),
        ('老', 'adj', 'high'), ('少', 'adj', 'high'), ('高', 'adj', 'high'),
        ('早', 'adj', 'high'), ('找', 'v', 'high'), ('跑', 'v', 'high'),
        ('草', 'n', 'medium'), ('吵', 'v', 'medium'), ('炒', 'v', 'medium'),
    ],
    # Words ending in 'ou' sound
    'ou': [
        ('走', 'v', 'high'), ('头', 'n', 'high'), ('后', 'n', 'high'),
        ('口', 'n', 'high'), ('手', 'n', 'high'), ('够', 'v', 'high'),
        ('有', 'v', 'high'), ('流', 'v', 'high'), ('留', 'v', 'medium'),
        ('愁', 'n', 'medium'), ('丢', 'v', 'medium'), ('收', 'v', 'high'),
    ],
    # Words ending in 'ai' sound
    'ai': [
        ('爱', 'v', 'high'), ('来', 'v', 'high'), ('在', 'v', 'high'),
        ('开', 'v', 'high'), ('外', 'n', 'high'), ('海', 'n', 'high'),
        ('太', 'adv', 'high'), ('带', 'v', 'high'), ('坏', 'adj', 'high'),
        ('拜', 'v', 'medium'), ('彩', 'n', 'medium'), ('猜', 'v', 'medium'),
    ],
    # Words ending in 'ei' sound
    'ei': [
        ('谁', 'pron', 'high'), ('回', 'v', 'high'), ('对', 'adj', 'high'),
        ('美', 'adj', 'high'), ('飞', 'v', 'high'), ('泪', 'n', 'high'),
        ('醉', 'adj', 'medium'), ('累', 'adj', 'medium'), ('悔', 'v', 'medium'),
        ('追', 'v', 'high'), ('鬼', 'n', 'medium'), ('碎', 'adj', 'medium'),
    ],
    # Words ending in 'en' sound
    'en': [
        ('人', 'n', 'high'), ('们', 'aux', 'high'), ('身', 'n', 'high'),
        ('真', 'adj', 'high'), ('深', 'adj', 'high'), ('神', 'n', 'high'),
        ('很', 'adv', 'high'), ('根', 'n', 'medium'), ('痕', 'n', 'medium'),
        ('门', 'n', 'high'), ('本', 'n', 'high'), ('恨', 'v', 'high'),
    ],
    # Words ending in 'eng' sound
    'eng': [
        ('等', 'v', 'high'), ('风', 'n', 'high'), ('能', 'v', 'high'),
        ('生', 'v', 'high'), ('成', 'v', 'high'), ('城', 'n', 'high'),
        ('灯', 'n', 'medium'), ('疼', 'v', 'medium'), ('冷', 'adj', 'high'),
        ('梦', 'n', 'high'), ('胜', 'v', 'medium'), ('剩', 'v', 'medium'),
    ],
    # Words ending in 'e' sound
    'e': [
        ('个', 'mw', 'high'), ('了', 'aux', 'high'), ('的', 'aux', 'high'),
        ('得', 'aux', 'high'), ('和', 'conj', 'high'), ('着', 'aux', 'high'),
        ('可', 'aux', 'high'), ('这', 'pron', 'high'), ('那', 'pron', 'high'),
        ('么', 'aux', 'high'), ('什', 'pron', 'high'), ('则', 'conj', 'medium'),
    ],
    # Words ending in 'a' sound
    'a': [
        ('他', 'pron', 'high'), ('她', 'pron', 'high'), ('吗', 'aux', 'high'),
        ('啊', 'interj', 'high'), ('大', 'adj', 'high'), ('下', 'n', 'high'),
        ('家', 'n', 'high'), ('发', 'v', 'high'), ('花', 'n', 'high'),
        ('话', 'n', 'high'), ('打', 'v', 'high'), ('怕', 'v', 'high'),
    ],
    # Words with 'v/ü' sound
    'v': [
        ('去', 'v', 'high'), ('女', 'n', 'high'), ('雨', 'n', 'high'),
        ('语', 'n', 'high'), ('绿', 'adj', 'high'), ('律', 'n', 'medium'),
        ('旅', 'n', 'medium'), ('虑', 'v', 'medium'), ('续', 'v', 'medium'),
        ('欲', 'v', 'medium'), ('育', 'v', 'medium'), ('遇', 'v', 'medium'),
    ],
}


@dataclass
class WordEntry:
    """Represents a single word entry in the rhyme dictionary."""
    word: str
    part_of_speech: str
    pos_chinese: str
    frequency_level: str

    def to_dict(self) -> dict:
        return {
            'word': self.word,
            'part_of_speech': self.part_of_speech,
            'pos_chinese': self.pos_chinese,
            'frequency_level': self.frequency_level
        }


@dataclass
class RhymeCategory:
    """Represents a rhyme category with its words."""
    rhyme_id: str
    vowel_combination: str
    word_list: List[WordEntry]

    def to_dict(self) -> dict:
        return {
            'rhyme_id': self.rhyme_id,
            'vowel_combination': self.vowel_combination,
            'word_count': len(self.word_list),
            'word_list': [w.to_dict() for w in self.word_list]
        }


class RhymeDictionaryBuilder:
    """Builds a professional rhyme dictionary from the rhyme table."""

    def __init__(self, input_file: str):
        self.input_file = input_file
        self.categories: Dict[str, RhymeCategory] = {}
        self.word_cache: Dict[str, Tuple[str, str]] = {}  # word -> (pos, freq)

    def infer_pos(self, word: str) -> str:
        """Infer the part of speech for a Chinese word."""
        # Check for phrase/idiom (4+ characters often indicate idioms)
        if len(word) >= 4:
            return 'phrase'

        # Check suffixes for nouns
        for suffix in NOUN_SUFFIXES:
            if word.endswith(suffix) and len(word) > len(suffix):
                return 'n'

        # Check suffixes for verbs
        for suffix in VERB_SUFFIXES:
            if word.endswith(suffix) and len(word) > len(suffix):
                return 'v'

        # Check for adjective patterns
        if word.endswith('的') or word.endswith('然'):
            return 'adj'

        # Default based on character count
        if len(word) == 1:
            # Single characters are often verbs or nouns
            return 'n'
        elif len(word) == 2:
            return 'n'  # Two-character words are commonly nouns
        else:
            return 'n'

    def infer_frequency(self, word: str) -> str:
        """Infer the frequency level for a Chinese word."""
        # High frequency - very common words
        if word in HIGH_FREQ_WORDS or len(word) == 1:
            return 'high'

        # Medium frequency
        if word in MEDIUM_FREQ_WORDS or len(word) == 2:
            return 'medium'

        # Longer phrases/idioms are typically lower frequency
        if len(word) >= 4:
            return 'low'

        return 'medium'

    def parse_rhyme_table(self) -> None:
        """Parse the rhyme table file and extract categories."""
        print(f"Parsing rhyme table from: {self.input_file}")

        current_vowel = None
        rhyme_count = 0

        with open(self.input_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()

                # Match rhyme pattern line
                if line.startswith('押韵部分:'):
                    current_vowel = line.replace('押韵部分:', '').strip()
                    rhyme_count += 1

                # Match vocabulary line
                elif line.startswith('词汇:') and current_vowel:
                    words_str = line.replace('词汇:', '').strip()
                    words = [w.strip() for w in words_str.split(',') if w.strip()]

                    # Create word entries with annotations
                    word_entries = []
                    for word in words:
                        pos = self.infer_pos(word)
                        freq = self.infer_frequency(word)
                        entry = WordEntry(
                            word=word,
                            part_of_speech=pos,
                            pos_chinese=POS_TAGS.get(pos, '未知'),
                            frequency_level=freq
                        )
                        word_entries.append(entry)

                    # Create rhyme category
                    rhyme_id = f"rhyme_{rhyme_count:04d}"
                    category = RhymeCategory(
                        rhyme_id=rhyme_id,
                        vowel_combination=current_vowel,
                        word_list=word_entries
                    )
                    self.categories[current_vowel] = category

        print(f"Parsed {len(self.categories)} rhyme categories")

    def expand_categories(self, min_words: int = 10) -> None:
        """Expand categories to have at least min_words entries."""
        print(f"Expanding categories to have at least {min_words} words each...")

        for vowel, category in self.categories.items():
            existing_words = {entry.word for entry in category.word_list}

            # Find matching expansion words based on vowel pattern
            matching_key = None
            for key in EXPANSION_WORDS:
                if key in vowel or vowel.endswith(key):
                    matching_key = key
                    break

            if matching_key and len(category.word_list) < min_words:
                for word, pos, freq in EXPANSION_WORDS[matching_key]:
                    if word not in existing_words:
                        entry = WordEntry(
                            word=word,
                            part_of_speech=pos,
                            pos_chinese=POS_TAGS.get(pos, '未知'),
                            frequency_level=freq
                        )
                        category.word_list.append(entry)
                        existing_words.add(word)

                        if len(category.word_list) >= min_words:
                            break

        print("Category expansion complete")

    def generate_json(self, output_file: str) -> None:
        """Generate the JSON rhyme dictionary."""
        print(f"Generating JSON dictionary: {output_file}")

        # Build output structure
        output = {
            'metadata': {
                'version': '1.0',
                'total_categories': len(self.categories),
                'total_words': sum(len(c.word_list) for c in self.categories.values()),
                'pos_tags': POS_TAGS,
                'frequency_levels': FREQ_LEVELS,
            },
            'categories': [cat.to_dict() for cat in self.categories.values()]
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print(f"Generated dictionary with {output['metadata']['total_categories']} categories "
              f"and {output['metadata']['total_words']} words")

    def generate_statistics(self) -> dict:
        """Generate statistics about the dictionary."""
        stats = {
            'total_categories': len(self.categories),
            'total_words': 0,
            'pos_distribution': defaultdict(int),
            'freq_distribution': defaultdict(int),
            'category_sizes': {},
        }

        for vowel, category in self.categories.items():
            stats['total_words'] += len(category.word_list)
            stats['category_sizes'][vowel] = len(category.word_list)

            for entry in category.word_list:
                stats['pos_distribution'][entry.part_of_speech] += 1
                stats['freq_distribution'][entry.frequency_level] += 1

        return stats


def main():
    """Main entry point for building the rhyme dictionary."""
    import argparse

    parser = argparse.ArgumentParser(description='Build Chinese Rhyme Dictionary')
    parser.add_argument('--input', '-i', default='rhyme_table.txt',
                        help='Input rhyme table file')
    parser.add_argument('--output', '-o', default='rhyme_dictionary.json',
                        help='Output JSON dictionary file')
    parser.add_argument('--min-words', '-m', type=int, default=10,
                        help='Minimum words per category')
    parser.add_argument('--stats', '-s', action='store_true',
                        help='Print statistics')

    args = parser.parse_args()

    # Build dictionary
    builder = RhymeDictionaryBuilder(args.input)
    builder.parse_rhyme_table()
    builder.expand_categories(min_words=args.min_words)
    builder.generate_json(args.output)

    # Print statistics if requested
    if args.stats:
        stats = builder.generate_statistics()
        print("\n=== Dictionary Statistics ===")
        print(f"Total categories: {stats['total_categories']}")
        print(f"Total words: {stats['total_words']}")
        print("\nPart of Speech Distribution:")
        for pos, count in sorted(stats['pos_distribution'].items(), key=lambda x: -x[1]):
            print(f"  {pos} ({POS_TAGS.get(pos, 'unknown')}): {count}")
        print("\nFrequency Distribution:")
        for freq, count in sorted(stats['freq_distribution'].items()):
            print(f"  {freq}: {count}")
        print("\nTop 10 Largest Categories:")
        sorted_cats = sorted(stats['category_sizes'].items(), key=lambda x: -x[1])[:10]
        for vowel, count in sorted_cats:
            print(f"  {vowel}: {count} words")


if __name__ == '__main__':
    main()
