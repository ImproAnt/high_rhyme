#!/usr/bin/env python3
"""
Rhyme Dictionary Query Tool for Chinese Rap Lyrics
Supports querying by rhyme pattern, filtering by POS, and random pair selection.
"""

import json
import random
import argparse
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class WordEntry:
    """Represents a word entry from the dictionary."""
    word: str
    part_of_speech: str
    frequency_level: str


class RhymeDictionary:
    """Main class for querying the rhyme dictionary."""

    def __init__(self, dictionary_path: str = "rhyme_dictionary.json"):
        """Load the rhyme dictionary from JSON file."""
        with open(dictionary_path, 'r', encoding='utf-8') as f:
            self.data = json.load(f)

        self.metadata = self.data.get("metadata", {})
        self.categories = self.data.get("rhyme_categories", [])

        # Build index for faster lookups
        self._build_index()

    def _build_index(self):
        """Build indices for efficient querying."""
        # Index by vowel combination
        self.by_vowel = {}
        # Index by rhyme_id
        self.by_id = {}
        # All words index
        self.all_words = {}

        for category in self.categories:
            vowel = category["vowel_combination"]
            rhyme_id = category["rhyme_id"]

            self.by_vowel[vowel] = category
            self.by_id[rhyme_id] = category

            for word_data in category["word_list"]:
                word = word_data["word"]
                if word not in self.all_words:
                    self.all_words[word] = []
                self.all_words[word].append({
                    "category": vowel,
                    "rhyme_id": rhyme_id,
                    "pos": word_data["part_of_speech"],
                    "frequency": word_data["frequency_level"]
                })

    def get_statistics(self) -> Dict:
        """Get dictionary statistics."""
        return {
            "total_categories": self.metadata.get("total_categories", len(self.categories)),
            "total_words": self.metadata.get("total_words", sum(len(c["word_list"]) for c in self.categories)),
            "version": self.metadata.get("version", "unknown")
        }

    def query_by_rhyme(self, vowel_pattern: str,
                       pos_filter: Optional[str] = None,
                       frequency_filter: Optional[str] = None,
                       limit: Optional[int] = None) -> List[WordEntry]:
        """
        Query words by rhyme pattern (vowel combination).

        Args:
            vowel_pattern: The vowel combination to search for (e.g., "i", "an", "i+an")
            pos_filter: Optional filter by part of speech ("noun", "verb", "adjective", etc.)
            frequency_filter: Optional filter by frequency ("high", "medium", "low")
            limit: Optional limit on number of results

        Returns:
            List of WordEntry objects matching the criteria
        """
        if vowel_pattern not in self.by_vowel:
            # Try partial match
            matches = [v for v in self.by_vowel.keys() if vowel_pattern in v]
            if not matches:
                return []
            # Use first match
            vowel_pattern = matches[0]

        category = self.by_vowel[vowel_pattern]
        results = []

        for word_data in category["word_list"]:
            # Apply filters
            if pos_filter and word_data["part_of_speech"] != pos_filter:
                continue
            if frequency_filter and word_data["frequency_level"] != frequency_filter:
                continue

            results.append(WordEntry(
                word=word_data["word"],
                part_of_speech=word_data["part_of_speech"],
                frequency_level=word_data["frequency_level"]
            ))

        if limit:
            results = results[:limit]

        return results

    def query_by_id(self, rhyme_id: str) -> Optional[Dict]:
        """Query a category by its rhyme_id."""
        return self.by_id.get(rhyme_id)

    def find_rhymes_for_word(self, word: str) -> List[Dict]:
        """Find rhyme categories that contain a specific word."""
        return self.all_words.get(word, [])

    def get_random_pair(self, vowel_pattern: str,
                        pos_filter: Optional[str] = None,
                        frequency_filter: Optional[str] = None) -> Optional[Tuple[WordEntry, WordEntry]]:
        """
        Get a random pair of rhyming words.

        Args:
            vowel_pattern: The vowel combination for the rhyme
            pos_filter: Optional filter by part of speech
            frequency_filter: Optional filter by frequency

        Returns:
            Tuple of two WordEntry objects, or None if not enough words
        """
        words = self.query_by_rhyme(vowel_pattern, pos_filter, frequency_filter)

        if len(words) < 2:
            return None

        pair = random.sample(words, 2)
        return (pair[0], pair[1])

    def get_random_pairs(self, vowel_pattern: str,
                         count: int = 5,
                         pos_filter: Optional[str] = None,
                         frequency_filter: Optional[str] = None) -> List[Tuple[WordEntry, WordEntry]]:
        """
        Get multiple random pairs of rhyming words.

        Args:
            vowel_pattern: The vowel combination for the rhyme
            count: Number of pairs to generate
            pos_filter: Optional filter by part of speech
            frequency_filter: Optional filter by frequency

        Returns:
            List of tuples, each containing two WordEntry objects
        """
        pairs = []
        for _ in range(count):
            pair = self.get_random_pair(vowel_pattern, pos_filter, frequency_filter)
            if pair:
                pairs.append(pair)
        return pairs

    def list_all_patterns(self) -> List[str]:
        """List all available rhyme patterns."""
        return sorted(self.by_vowel.keys())

    def search_patterns(self, query: str) -> List[str]:
        """Search for patterns containing the query string."""
        return [p for p in self.by_vowel.keys() if query in p]

    def get_category_stats(self, vowel_pattern: str) -> Optional[Dict]:
        """Get statistics for a specific category."""
        if vowel_pattern not in self.by_vowel:
            return None

        category = self.by_vowel[vowel_pattern]
        words = category["word_list"]

        pos_counts = {}
        freq_counts = {}

        for w in words:
            pos = w["part_of_speech"]
            freq = w["frequency_level"]
            pos_counts[pos] = pos_counts.get(pos, 0) + 1
            freq_counts[freq] = freq_counts.get(freq, 0) + 1

        return {
            "vowel_combination": vowel_pattern,
            "total_words": len(words),
            "pos_distribution": pos_counts,
            "frequency_distribution": freq_counts
        }


def main():
    """Command-line interface for the rhyme dictionary."""
    parser = argparse.ArgumentParser(
        description="Chinese Rhyme Dictionary Query Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python rhyme_query.py --pattern i               # Query all words with 'i' rhyme
  python rhyme_query.py --pattern an --pos noun   # Query nouns with 'an' rhyme
  python rhyme_query.py --pattern ing --random 5  # Get 5 random pairs
  python rhyme_query.py --word 天                 # Find rhymes for '天'
  python rhyme_query.py --list                    # List all patterns
  python rhyme_query.py --stats                   # Show dictionary statistics
        """
    )

    parser.add_argument("--dict", "-d", default="rhyme_dictionary.json",
                        help="Path to rhyme dictionary JSON file")
    parser.add_argument("--pattern", "-p",
                        help="Rhyme pattern to query (vowel combination)")
    parser.add_argument("--pos",
                        choices=["noun", "verb", "adjective", "adverb", "other"],
                        help="Filter by part of speech")
    parser.add_argument("--frequency", "-f",
                        choices=["high", "medium", "low"],
                        help="Filter by frequency level")
    parser.add_argument("--limit", "-l", type=int,
                        help="Limit number of results")
    parser.add_argument("--random", "-r", type=int,
                        help="Get random rhyming pairs (specify count)")
    parser.add_argument("--word", "-w",
                        help="Find rhyme categories for a specific word")
    parser.add_argument("--list", action="store_true",
                        help="List all available rhyme patterns")
    parser.add_argument("--search", "-s",
                        help="Search for patterns containing the query")
    parser.add_argument("--stats", action="store_true",
                        help="Show dictionary statistics")
    parser.add_argument("--category-stats", "-c",
                        help="Show statistics for a specific category")
    parser.add_argument("--json", "-j", action="store_true",
                        help="Output results in JSON format")

    args = parser.parse_args()

    # Load dictionary
    try:
        rhyme_dict = RhymeDictionary(args.dict)
    except FileNotFoundError:
        print(f"Error: Dictionary file '{args.dict}' not found.")
        print("Run 'python rhyme_dictionary_builder.py' first to generate the dictionary.")
        return 1

    # Handle different query modes
    if args.stats:
        stats = rhyme_dict.get_statistics()
        if args.json:
            print(json.dumps(stats, ensure_ascii=False, indent=2))
        else:
            print("=== Rhyme Dictionary Statistics ===")
            print(f"Version: {stats['version']}")
            print(f"Total Categories: {stats['total_categories']}")
            print(f"Total Words: {stats['total_words']}")
        return 0

    if args.list:
        patterns = rhyme_dict.list_all_patterns()
        if args.json:
            print(json.dumps(patterns, ensure_ascii=False, indent=2))
        else:
            print(f"=== Available Rhyme Patterns ({len(patterns)} total) ===")
            # Display in columns
            for i in range(0, len(patterns), 6):
                row = patterns[i:i+6]
                print("  ".join(f"{p:12}" for p in row))
        return 0

    if args.search:
        patterns = rhyme_dict.search_patterns(args.search)
        if args.json:
            print(json.dumps(patterns, ensure_ascii=False, indent=2))
        else:
            print(f"=== Patterns containing '{args.search}' ({len(patterns)} found) ===")
            for p in patterns:
                print(f"  {p}")
        return 0

    if args.word:
        categories = rhyme_dict.find_rhymes_for_word(args.word)
        if args.json:
            print(json.dumps(categories, ensure_ascii=False, indent=2))
        else:
            if not categories:
                print(f"Word '{args.word}' not found in dictionary.")
            else:
                print(f"=== Rhyme categories for '{args.word}' ===")
                for cat in categories:
                    print(f"  Pattern: {cat['category']} (ID: {cat['rhyme_id']})")
                    print(f"    POS: {cat['pos']}, Frequency: {cat['frequency']}")
        return 0

    if args.category_stats:
        stats = rhyme_dict.get_category_stats(args.category_stats)
        if args.json:
            print(json.dumps(stats, ensure_ascii=False, indent=2))
        else:
            if not stats:
                print(f"Pattern '{args.category_stats}' not found.")
            else:
                print(f"=== Statistics for '{stats['vowel_combination']}' ===")
                print(f"Total Words: {stats['total_words']}")
                print("POS Distribution:")
                for pos, count in stats['pos_distribution'].items():
                    print(f"  {pos}: {count}")
                print("Frequency Distribution:")
                for freq, count in stats['frequency_distribution'].items():
                    print(f"  {freq}: {count}")
        return 0

    if args.pattern:
        if args.random:
            pairs = rhyme_dict.get_random_pairs(
                args.pattern,
                count=args.random,
                pos_filter=args.pos,
                frequency_filter=args.frequency
            )
            if args.json:
                output = [{"word1": p[0].word, "word2": p[1].word,
                          "pos1": p[0].part_of_speech, "pos2": p[1].part_of_speech}
                         for p in pairs]
                print(json.dumps(output, ensure_ascii=False, indent=2))
            else:
                print(f"=== Random Rhyming Pairs for '{args.pattern}' ===")
                if not pairs:
                    print("  Not enough words to form pairs.")
                for i, (w1, w2) in enumerate(pairs, 1):
                    print(f"  {i}. {w1.word} ({w1.part_of_speech}) <-> {w2.word} ({w2.part_of_speech})")
        else:
            words = rhyme_dict.query_by_rhyme(
                args.pattern,
                pos_filter=args.pos,
                frequency_filter=args.frequency,
                limit=args.limit
            )
            if args.json:
                output = [{"word": w.word, "pos": w.part_of_speech,
                          "frequency": w.frequency_level} for w in words]
                print(json.dumps(output, ensure_ascii=False, indent=2))
            else:
                print(f"=== Words with rhyme pattern '{args.pattern}' ({len(words)} results) ===")
                if not words:
                    print("  No matching words found.")
                for w in words:
                    freq_marker = {"high": "★★★", "medium": "★★", "low": "★"}.get(w.frequency_level, "")
                    print(f"  {w.word:10} [{w.part_of_speech:10}] {freq_marker}")
        return 0

    # If no specific action, show help
    parser.print_help()
    return 0


if __name__ == "__main__":
    exit(main())
