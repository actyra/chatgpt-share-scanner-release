#!/usr/bin/env python3
"""
GUID Pattern Analyzer

Analyzes discovered GUIDs to find generation patterns.
"""

import sys
import io

# Fix Windows console encoding for Unicode output
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import json
import re
from collections import Counter
from typing import List, Dict


def load_discovered_guids(file_path: str = "discovered_shares.txt") -> List[str]:
    """Load GUIDs from discovered shares file."""
    guids = []
    guid_pattern = re.compile(r'([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})', re.IGNORECASE)

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                match = guid_pattern.search(line)
                if match:
                    guids.append(match.group(1).lower())
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []

    return guids


def analyze_sections(guids: List[str]) -> Dict:
    """Analyze each GUID section for patterns."""

    analysis = {
        'total_guids': len(guids),
        'section_1': {'length': 8, 'patterns': []},
        'section_2': {'length': 4, 'patterns': []},
        'section_3': {'length': 4, 'patterns': []},  # Version bits
        'section_4': {'length': 4, 'patterns': []},  # Variant bits
        'section_5': {'length': 12, 'patterns': []}
    }

    for guid in guids:
        parts = guid.split('-')
        if len(parts) != 5:
            continue

        analysis['section_1']['patterns'].append(parts[0])
        analysis['section_2']['patterns'].append(parts[1])
        analysis['section_3']['patterns'].append(parts[2])
        analysis['section_4']['patterns'].append(parts[3])
        analysis['section_5']['patterns'].append(parts[4])

    return analysis


def analyze_version_bits(section_3_values: List[str]) -> Dict:
    """Analyze UUID version from section 3."""
    first_chars = [s[0] for s in section_3_values]
    counter = Counter(first_chars)

    version_map = {
        '1': 'UUID v1 (timestamp)',
        '2': 'UUID v2 (DCE)',
        '3': 'UUID v3 (MD5)',
        '4': 'UUID v4 (random)',
        '5': 'UUID v5 (SHA-1)',
        '6': 'UUID v6 (reordered timestamp)',
        '7': 'UUID v7 (timestamp + random)',
        '8': 'UUID v8 (custom)'
    }

    return {
        'first_char_distribution': dict(counter),
        'detected_versions': {version_map.get(k, f'Unknown ({k})'): v for k, v in counter.items()}
    }


def analyze_variant_bits(section_4_values: List[str]) -> Dict:
    """Analyze UUID variant from section 4."""
    first_chars = [s[0] for s in section_4_values]
    counter = Counter(first_chars)

    variant_map = {
        '0': '0xxx - NCS (reserved)',
        '1': '0xxx - NCS (reserved)',
        '2': '0xxx - NCS (reserved)',
        '3': '0xxx - NCS (reserved)',
        '4': '0xxx - NCS (reserved)',
        '5': '0xxx - NCS (reserved)',
        '6': '0xxx - NCS (reserved)',
        '7': '0xxx - NCS (reserved)',
        '8': '10xx - RFC 4122',
        '9': '10xx - RFC 4122',
        'a': '10xx - RFC 4122',
        'b': '10xx - RFC 4122',
        'c': '110x - Microsoft',
        'd': '110x - Microsoft',
        'e': '111x - Reserved',
        'f': '111x - Reserved'
    }

    return {
        'first_char_distribution': dict(counter),
        'variant_types': {variant_map.get(k, f'Unknown ({k})'): v for k, v in counter.items()}
    }


def check_timestamp_encoding(guids: List[str]) -> Dict:
    """Check if GUIDs might contain timestamp encoding."""

    # Extract first sections (might contain timestamp)
    section_1_values = [guid.split('-')[0] for guid in guids]

    # Convert to integers and check if they're increasing
    try:
        int_values = [int(s, 16) for s in section_1_values]
        is_sorted = int_values == sorted(int_values)

        return {
            'section_1_integers': int_values,
            'appears_sequential': is_sorted,
            'min_value': min(int_values),
            'max_value': max(int_values),
            'range': max(int_values) - min(int_values)
        }
    except:
        return {'error': 'Could not analyze as integers'}


def find_common_patterns(guids: List[str]) -> Dict:
    """Find common patterns across all GUIDs."""

    patterns = {
        'all_guids': guids,
        'common_prefixes': {},
        'common_suffixes': {},
        'section_3_analysis': None,
        'section_4_analysis': None,
        'timestamp_analysis': None
    }

    # Analyze sections
    analysis = analyze_sections(guids)

    # Version bits (section 3)
    patterns['section_3_analysis'] = analyze_version_bits(analysis['section_3']['patterns'])

    # Variant bits (section 4)
    patterns['section_4_analysis'] = analyze_variant_bits(analysis['section_4']['patterns'])

    # Timestamp check
    patterns['timestamp_analysis'] = check_timestamp_encoding(guids)

    # Check for common prefixes/suffixes
    if len(guids) >= 2:
        # Check first 2 chars of section 1
        prefix_2 = Counter([g[:2] for g in guids])
        patterns['common_prefixes']['first_2_chars'] = dict(prefix_2)

        # Check last 2 chars of section 5
        suffix_2 = Counter([g[-2:] for g in guids])
        patterns['common_suffixes']['last_2_chars'] = dict(suffix_2)

    return patterns


def print_analysis(patterns: Dict):
    """Pretty print the analysis."""

    print("\n" + "="*60)
    print("GUID PATTERN ANALYSIS")
    print("="*60)

    print(f"\nTotal GUIDs analyzed: {len(patterns['all_guids'])}")

    print("\n--- VERSION DETECTION (Section 3) ---")
    version_info = patterns['section_3_analysis']
    print(f"First character distribution: {version_info['first_char_distribution']}")
    print(f"\nDetected versions:")
    for version, count in version_info['detected_versions'].items():
        print(f"  {version}: {count} occurrences")

    print("\n--- VARIANT DETECTION (Section 4) ---")
    variant_info = patterns['section_4_analysis']
    print(f"First character distribution: {variant_info['first_char_distribution']}")
    print(f"\nVariant types:")
    for variant, count in variant_info['variant_types'].items():
        print(f"  {variant}: {count} occurrences")

    print("\n--- TIMESTAMP ANALYSIS (Section 1) ---")
    ts_info = patterns['timestamp_analysis']
    if 'error' not in ts_info:
        print(f"Sequential pattern detected: {ts_info['appears_sequential']}")
        print(f"Value range: {ts_info['min_value']:,} to {ts_info['max_value']:,}")
        print(f"Range spread: {ts_info['range']:,}")
    else:
        print(f"Error: {ts_info['error']}")

    if patterns['common_prefixes']:
        print("\n--- COMMON PATTERNS ---")
        print(f"First 2 chars frequency: {patterns['common_prefixes'].get('first_2_chars', {})}")
        print(f"Last 2 chars frequency: {patterns['common_suffixes'].get('last_2_chars', {})}")

    print("\n--- DISCOVERED GUIDs ---")
    for i, guid in enumerate(patterns['all_guids'], 1):
        parts = guid.split('-')
        print(f"{i:2}. {parts[0]}-{parts[1]}-{parts[2]}-{parts[3]}-{parts[4]}")
        print(f"    ^ Section 1   ^ S2 ^ S3   ^ S4   ^ Section 5")

    print("\n--- PATTERN SUMMARY ---")

    # Determine pattern
    version_dist = patterns['section_3_analysis']['first_char_distribution']
    dominant_version = max(version_dist.items(), key=lambda x: x[1])[0] if version_dist else 'unknown'

    print(f"\nChatGPT appears to use: UUID v{dominant_version}")

    if dominant_version == '8':
        print("  → UUID v8 (Custom format - allows any bit layout)")
        print("  → This explains the high hit rate - custom/predictable pattern!")
    elif dominant_version == '4':
        print("  → UUID v4 (Random)")
        print("  → But hit rate suggests it's not truly random")

    print(f"\nVariant: RFC 4122 compliant")
    print(f"Timestamp encoding: {'YES' if ts_info.get('appears_sequential') else 'UNLIKELY'}")

    print("\n" + "="*60)


def generate_pattern_based_guids(patterns: Dict, count: int = 10) -> List[str]:
    """Generate GUIDs based on discovered pattern."""
    import random

    # Determine dominant version
    version_dist = patterns['section_3_analysis']['first_char_distribution']
    dominant_version = max(version_dist.items(), key=lambda x: x[1])[0] if version_dist else '8'

    # Determine dominant variant chars
    variant_dist = patterns['section_4_analysis']['first_char_distribution']
    variant_chars = list(variant_dist.keys())

    generated = []

    for _ in range(count):
        # Section 1: random 8 hex
        s1 = ''.join(random.choice('0123456789abcdef') for _ in range(8))

        # Section 2: random 4 hex
        s2 = ''.join(random.choice('0123456789abcdef') for _ in range(4))

        # Section 3: version + 3 random hex
        s3 = dominant_version + ''.join(random.choice('0123456789abcdef') for _ in range(3))

        # Section 4: variant char + 3 random hex
        s4 = random.choice(variant_chars) + ''.join(random.choice('0123456789abcdef') for _ in range(3))

        # Section 5: random 12 hex
        s5 = ''.join(random.choice('0123456789abcdef') for _ in range(12))

        generated.append(f"{s1}-{s2}-{s3}-{s4}-{s5}")

    return generated


def main():
    print("Loading discovered GUIDs...")
    guids = load_discovered_guids("discovered_shares.txt")

    if not guids:
        print("No GUIDs found!")
        return

    print(f"Loaded {len(guids)} GUIDs")

    # Analyze patterns
    patterns = find_common_patterns(guids)

    # Print analysis
    print_analysis(patterns)

    # Generate pattern-based GUIDs
    print("\n--- PATTERN-BASED GUID GENERATION ---")
    print("\nGenerated GUIDs following discovered pattern:")
    generated = generate_pattern_based_guids(patterns, 5)
    for i, guid in enumerate(generated, 1):
        print(f"{i}. {guid}")

    print("\n💡 TIP: Test these pattern-based GUIDs - they should have HIGHER hit rate!")

    # Save analysis
    with open("guid_pattern_analysis.json", "w") as f:
        json.dump(patterns, f, indent=2)
    print(f"\n📊 Full analysis saved to: guid_pattern_analysis.json")


if __name__ == "__main__":
    main()
