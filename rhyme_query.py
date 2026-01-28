#!/usr/bin/env python3
"""
Chinese Rhyme Dictionary Query Tool
Supports querying by rhyme pattern, filtering by POS, and random word pair selection.
"""

import json
import random
import argparse
from typing import List, Dict, Tuple, Optional, Set
from dataclasses import dataclass


@dataclass
class WordInfo:
    """Information about a word in the rhyme dictionary."""
    word: str
    part_of_speech: str
    pos_chinese: str
    frequency_level: str
    rhyme_pattern: str


class RhymeDictionary:
    """Query interface for the Chinese rhyme dictionary."""

    def __init__(self, dictionary_file: str = 'rhyme_dictionary.json'):
        """Load the rhyme dictionary from JSON file."""
        self.dictionary_file = dictionary_file
        self.data = None
        self.categories: Dict[str, List[WordInfo]] = {}
        self.all_words: Dict[str, WordInfo] = {}
        self.pos_index: Dict[str, List[WordInfo]] = {}
        self.freq_index: Dict[str, List[WordInfo]] = {}

        self._load_dictionary()
        self._build_indices()

    def _load_dictionary(self) -> None:
        """Load dictionary from JSON file."""
        with open(self.dictionary_file, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

        print(f"Loaded dictionary: {self.data['metadata']['total_categories']} categories, "
              f"{self.data['metadata']['total_words']} words")

    def _build_indices(self) -> None:
        """Build search indices for efficient querying."""
        for category in self.data['categories']:
            rhyme_pattern = category['vowel_combination']
            word_list = []

            for word_data in category['word_list']:
                word_info = WordInfo(
                    word=word_data['word'],
                    part_of_speech=word_data['part_of_speech'],
                    pos_chinese=word_data['pos_chinese'],
                    frequency_level=word_data['frequency_level'],
                    rhyme_pattern=rhyme_pattern
                )
                word_list.append(word_info)
                self.all_words[word_data['word']] = word_info

                # Build POS index
                pos = word_data['part_of_speech']
                if pos not in self.pos_index:
                    self.pos_index[pos] = []
                self.pos_index[pos].append(word_info)

                # Build frequency index
                freq = word_data['frequency_level']
                if freq not in self.freq_index:
                    self.freq_index[freq] = []
                self.freq_index[freq].append(word_info)

            self.categories[rhyme_pattern] = word_list

    def get_rhyme_patterns(self) -> List[str]:
        """Get all available rhyme patterns."""
        return list(self.categories.keys())

    def get_pos_tags(self) -> Dict[str, str]:
        """Get all available POS tags with their Chinese descriptions."""
        return self.data['metadata']['pos_tags']

    def query_by_rhyme(self, pattern: str,
                       pos_filter: Optional[str] = None,
                       freq_filter: Optional[str] = None,
                       limit: int = 0) -> List[WordInfo]:
        """
        Query words by rhyme pattern.

        Args:
            pattern: The vowel combination pattern (e.g., 'i+i', 'an+i')
            pos_filter: Optional POS tag to filter by (e.g., 'n', 'v', 'adj')
            freq_filter: Optional frequency level to filter by ('high', 'medium', 'low')
            limit: Maximum number of results (0 = no limit)

        Returns:
            List of matching WordInfo objects
        """
        if pattern not in self.categories:
            # Try fuzzy matching
            matching = [p for p in self.categories if pattern in p or p in pattern]
            if not matching:
                return []
            pattern = matching[0]

        results = self.categories[pattern]

        if pos_filter:
            results = [w for w in results if w.part_of_speech == pos_filter]

        if freq_filter:
            results = [w for w in results if w.frequency_level == freq_filter]

        if limit > 0:
            results = results[:limit]

        return results

    def query_by_pos(self, pos: str,
                     freq_filter: Optional[str] = None,
                     limit: int = 0) -> List[WordInfo]:
        """
        Query words by part of speech.

        Args:
            pos: Part of speech tag (e.g., 'n', 'v', 'adj')
            freq_filter: Optional frequency level filter
            limit: Maximum number of results

        Returns:
            List of matching WordInfo objects
        """
        if pos not in self.pos_index:
            return []

        results = self.pos_index[pos]

        if freq_filter:
            results = [w for w in results if w.frequency_level == freq_filter]

        if limit > 0:
            results = results[:limit]

        return results

    def search_word(self, word: str) -> Optional[WordInfo]:
        """
        Search for a specific word and return its information.

        Args:
            word: The word to search for

        Returns:
            WordInfo if found, None otherwise
        """
        return self.all_words.get(word)

    def find_rhymes_for_word(self, word: str,
                             pos_filter: Optional[str] = None,
                             limit: int = 20) -> List[WordInfo]:
        """
        Find words that rhyme with the given word.

        Args:
            word: The word to find rhymes for
            pos_filter: Optional POS filter
            limit: Maximum results

        Returns:
            List of rhyming words
        """
        word_info = self.search_word(word)
        if not word_info:
            return []

        rhymes = self.query_by_rhyme(word_info.rhyme_pattern, pos_filter=pos_filter)
        # Exclude the original word
        rhymes = [w for w in rhymes if w.word != word]

        if limit > 0:
            rhymes = rhymes[:limit]

        return rhymes

    def get_random_rhyme_pair(self,
                              pattern: Optional[str] = None,
                              pos_filter: Optional[str] = None,
                              freq_filter: Optional[str] = None,
                              same_pos: bool = False) -> Optional[Tuple[WordInfo, WordInfo]]:
        """
        Get a random pair of rhyming words.

        Args:
            pattern: Optional rhyme pattern (random if not specified)
            pos_filter: Optional POS filter for both words
            freq_filter: Optional frequency filter
            same_pos: If True, both words must have the same POS

        Returns:
            Tuple of two WordInfo objects, or None if not enough words
        """
        # Select pattern
        if pattern:
            if pattern not in self.categories:
                return None
            candidates = self.categories[pattern]
        else:
            # Random pattern
            pattern = random.choice(list(self.categories.keys()))
            candidates = self.categories[pattern]

        # Apply filters
        if pos_filter:
            candidates = [w for w in candidates if w.part_of_speech == pos_filter]
        if freq_filter:
            candidates = [w for w in candidates if w.frequency_level == freq_filter]

        if len(candidates) < 2:
            return None

        if same_pos:
            # Group by POS
            pos_groups = {}
            for w in candidates:
                if w.part_of_speech not in pos_groups:
                    pos_groups[w.part_of_speech] = []
                pos_groups[w.part_of_speech].append(w)

            # Find groups with at least 2 words
            valid_groups = [g for g in pos_groups.values() if len(g) >= 2]
            if not valid_groups:
                return None

            candidates = random.choice(valid_groups)

        # Select two random words
        word1, word2 = random.sample(candidates, 2)
        return (word1, word2)

    def get_random_rhyme_pairs(self, count: int = 5,
                               pattern: Optional[str] = None,
                               pos_filter: Optional[str] = None,
                               freq_filter: Optional[str] = None) -> List[Tuple[WordInfo, WordInfo]]:
        """
        Get multiple random rhyming word pairs.

        Args:
            count: Number of pairs to generate
            pattern: Optional rhyme pattern
            pos_filter: Optional POS filter
            freq_filter: Optional frequency filter

        Returns:
            List of word pair tuples
        """
        pairs = []
        attempts = 0
        max_attempts = count * 10

        while len(pairs) < count and attempts < max_attempts:
            pair = self.get_random_rhyme_pair(
                pattern=pattern,
                pos_filter=pos_filter,
                freq_filter=freq_filter
            )
            if pair:
                pairs.append(pair)
            attempts += 1

        return pairs

    def suggest_rhyme_scheme(self, scheme: str = 'AABB',
                             line_count: int = 4,
                             pos_sequence: Optional[List[str]] = None) -> List[Tuple[str, WordInfo]]:
        """
        Suggest words for a rhyme scheme.

        Args:
            scheme: Rhyme scheme pattern (e.g., 'AABB', 'ABAB', 'ABBA')
            line_count: Number of lines
            pos_sequence: Optional POS for each line

        Returns:
            List of (line_label, suggested_word) tuples
        """
        if len(scheme) < line_count:
            scheme = scheme * ((line_count // len(scheme)) + 1)
        scheme = scheme[:line_count]

        # Group lines by rhyme
        rhyme_groups: Dict[str, List[int]] = {}
        for i, char in enumerate(scheme):
            if char not in rhyme_groups:
                rhyme_groups[char] = []
            rhyme_groups[char].append(i)

        result = [None] * line_count

        for rhyme_label, line_indices in rhyme_groups.items():
            # Select a random rhyme pattern
            pattern = random.choice(list(self.categories.keys()))
            candidates = self.categories[pattern]

            if len(candidates) >= len(line_indices):
                selected = random.sample(candidates, len(line_indices))
                for idx, line_idx in enumerate(line_indices):
                    pos = pos_sequence[line_idx] if pos_sequence and line_idx < len(pos_sequence) else None
                    word = selected[idx]
                    if pos and word.part_of_speech != pos:
                        # Try to find a word with matching POS
                        pos_matches = [w for w in candidates if w.part_of_speech == pos]
                        if pos_matches:
                            word = random.choice(pos_matches)
                    result[line_idx] = (rhyme_label, word)

        return [(r[0], r[1]) for r in result if r is not None]


def format_word_info(word: WordInfo) -> str:
    """Format a WordInfo object for display."""
    return f"{word.word} [{word.pos_chinese}] ({word.frequency_level}) - 韵母: {word.rhyme_pattern}"


def interactive_mode(dictionary: RhymeDictionary):
    """Run interactive query mode."""
    print("\n=== 中文押韵词典查询系统 ===")
    print("Chinese Rhyme Dictionary Query System\n")
    print("Commands:")
    print("  rhyme <pattern> [pos] [freq]  - Query by rhyme pattern")
    print("  word <word>                   - Search for a specific word")
    print("  find <word> [pos]             - Find rhymes for a word")
    print("  pair [pattern] [pos] [freq]   - Get random rhyming pair")
    print("  pairs <count> [pattern]       - Get multiple random pairs")
    print("  scheme <AABB/ABAB/ABBA>       - Suggest words for rhyme scheme")
    print("  patterns                      - List all rhyme patterns")
    print("  pos                           - List all POS tags")
    print("  help                          - Show this help")
    print("  quit                          - Exit\n")

    while True:
        try:
            cmd = input(">>> ").strip()
            if not cmd:
                continue

            parts = cmd.split()
            command = parts[0].lower()

            if command == 'quit' or command == 'exit' or command == 'q':
                print("Goodbye!")
                break

            elif command == 'help':
                print("\nCommands:")
                print("  rhyme <pattern> [pos] [freq]  - Query by rhyme pattern")
                print("  word <word>                   - Search for a specific word")
                print("  find <word> [pos]             - Find rhymes for a word")
                print("  pair [pattern] [pos] [freq]   - Get random rhyming pair")
                print("  pairs <count> [pattern]       - Get multiple random pairs")
                print("  scheme <AABB/ABAB/ABBA>       - Suggest words for rhyme scheme")
                print("  patterns                      - List all rhyme patterns")
                print("  pos                           - List all POS tags")
                print()

            elif command == 'patterns':
                patterns = dictionary.get_rhyme_patterns()
                print(f"\nAvailable patterns ({len(patterns)} total):")
                # Show first 50
                for i, p in enumerate(patterns[:50]):
                    print(f"  {p}", end='')
                    if (i + 1) % 10 == 0:
                        print()
                if len(patterns) > 50:
                    print(f"\n  ... and {len(patterns) - 50} more")
                print()

            elif command == 'pos':
                pos_tags = dictionary.get_pos_tags()
                print("\nPart of Speech Tags:")
                for tag, chinese in pos_tags.items():
                    print(f"  {tag}: {chinese}")
                print()

            elif command == 'rhyme':
                if len(parts) < 2:
                    print("Usage: rhyme <pattern> [pos] [freq]")
                    continue
                pattern = parts[1]
                pos = parts[2] if len(parts) > 2 else None
                freq = parts[3] if len(parts) > 3 else None

                results = dictionary.query_by_rhyme(pattern, pos_filter=pos, freq_filter=freq, limit=30)
                if results:
                    print(f"\nResults for '{pattern}':")
                    for w in results:
                        print(f"  {format_word_info(w)}")
                else:
                    print(f"No results found for pattern '{pattern}'")
                print()

            elif command == 'word':
                if len(parts) < 2:
                    print("Usage: word <word>")
                    continue
                word = parts[1]
                result = dictionary.search_word(word)
                if result:
                    print(f"\n{format_word_info(result)}")
                else:
                    print(f"Word '{word}' not found in dictionary")
                print()

            elif command == 'find':
                if len(parts) < 2:
                    print("Usage: find <word> [pos]")
                    continue
                word = parts[1]
                pos = parts[2] if len(parts) > 2 else None

                results = dictionary.find_rhymes_for_word(word, pos_filter=pos)
                if results:
                    print(f"\nRhymes for '{word}':")
                    for w in results:
                        print(f"  {format_word_info(w)}")
                else:
                    print(f"No rhymes found for '{word}'")
                print()

            elif command == 'pair':
                pattern = parts[1] if len(parts) > 1 else None
                pos = parts[2] if len(parts) > 2 else None
                freq = parts[3] if len(parts) > 3 else None

                pair = dictionary.get_random_rhyme_pair(pattern=pattern, pos_filter=pos, freq_filter=freq)
                if pair:
                    print(f"\nRhyming pair ({pair[0].rhyme_pattern}):")
                    print(f"  {format_word_info(pair[0])}")
                    print(f"  {format_word_info(pair[1])}")
                else:
                    print("Could not generate rhyming pair")
                print()

            elif command == 'pairs':
                count = int(parts[1]) if len(parts) > 1 else 5
                pattern = parts[2] if len(parts) > 2 else None

                pairs = dictionary.get_random_rhyme_pairs(count=count, pattern=pattern)
                if pairs:
                    print(f"\n{len(pairs)} Rhyming pairs:")
                    for i, pair in enumerate(pairs, 1):
                        print(f"  {i}. [{pair[0].rhyme_pattern}]")
                        print(f"     {pair[0].word} <-> {pair[1].word}")
                else:
                    print("Could not generate rhyming pairs")
                print()

            elif command == 'scheme':
                scheme = parts[1].upper() if len(parts) > 1 else 'AABB'
                suggestions = dictionary.suggest_rhyme_scheme(scheme=scheme)
                if suggestions:
                    print(f"\nSuggested words for scheme '{scheme}':")
                    for label, word in suggestions:
                        print(f"  Line {label}: {word.word} ({word.rhyme_pattern})")
                else:
                    print("Could not generate suggestions")
                print()

            else:
                print(f"Unknown command: {command}. Type 'help' for available commands.")

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(description='Chinese Rhyme Dictionary Query Tool')
    parser.add_argument('--dict', '-d', default='rhyme_dictionary.json',
                        help='Path to rhyme dictionary JSON file')
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='Run in interactive mode')
    parser.add_argument('--rhyme', '-r', type=str,
                        help='Query by rhyme pattern')
    parser.add_argument('--word', '-w', type=str,
                        help='Search for a specific word')
    parser.add_argument('--find', '-f', type=str,
                        help='Find rhymes for a word')
    parser.add_argument('--pair', '-p', action='store_true',
                        help='Get a random rhyming pair')
    parser.add_argument('--pairs', type=int, default=0,
                        help='Get multiple random pairs')
    parser.add_argument('--pos', type=str,
                        help='Filter by part of speech (n, v, adj, etc.)')
    parser.add_argument('--freq', type=str, choices=['high', 'medium', 'low'],
                        help='Filter by frequency level')
    parser.add_argument('--limit', '-l', type=int, default=20,
                        help='Limit number of results')
    parser.add_argument('--scheme', '-s', type=str,
                        help='Generate words for rhyme scheme (e.g., AABB)')

    args = parser.parse_args()

    # Load dictionary
    try:
        dictionary = RhymeDictionary(args.dict)
    except FileNotFoundError:
        print(f"Dictionary file not found: {args.dict}")
        print("Please run rhyme_dictionary_builder.py first to generate the dictionary.")
        return

    # Handle different query modes
    if args.interactive:
        interactive_mode(dictionary)
    elif args.rhyme:
        results = dictionary.query_by_rhyme(args.rhyme, pos_filter=args.pos,
                                            freq_filter=args.freq, limit=args.limit)
        print(f"\nResults for rhyme pattern '{args.rhyme}':")
        for w in results:
            print(f"  {format_word_info(w)}")
    elif args.word:
        result = dictionary.search_word(args.word)
        if result:
            print(f"\n{format_word_info(result)}")
        else:
            print(f"Word '{args.word}' not found")
    elif args.find:
        results = dictionary.find_rhymes_for_word(args.find, pos_filter=args.pos)
        print(f"\nRhymes for '{args.find}':")
        for w in results[:args.limit]:
            print(f"  {format_word_info(w)}")
    elif args.pair:
        pair = dictionary.get_random_rhyme_pair(pos_filter=args.pos, freq_filter=args.freq)
        if pair:
            print(f"\nRhyming pair ({pair[0].rhyme_pattern}):")
            print(f"  {pair[0].word} <-> {pair[1].word}")
    elif args.pairs > 0:
        pairs = dictionary.get_random_rhyme_pairs(count=args.pairs, pos_filter=args.pos)
        print(f"\n{len(pairs)} Rhyming pairs:")
        for i, pair in enumerate(pairs, 1):
            print(f"  {i}. {pair[0].word} <-> {pair[1].word} [{pair[0].rhyme_pattern}]")
    elif args.scheme:
        suggestions = dictionary.suggest_rhyme_scheme(scheme=args.scheme.upper())
        print(f"\nWords for scheme '{args.scheme}':")
        for label, word in suggestions:
            print(f"  Line {label}: {word.word} ({word.rhyme_pattern})")
    else:
        # Default: interactive mode
        interactive_mode(dictionary)


if __name__ == '__main__':
    main()
