# SPDX-FileCopyrightText: 2026 richardhsmith329
# SPDX-License-Identifier: GPL-3.0-or-later

"""Password and passphrase generation. No GUI code lives here.

All randomness comes from `secrets`, which uses the operating system's
cryptographically secure source.
"""

import math
import secrets
import string
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from pathlib import Path

WORDLIST_PATH = Path(__file__).parent / "data" / "eff_large.wordlist"

DEFAULT_SYMBOLS = string.punctuation
AMBIGUOUS = frozenset("0Oo1Il|")

MIN_LENGTH, MAX_LENGTH = 4, 128
MIN_WORDS, MAX_WORDS = 3, 12


@dataclass(frozen=True)
class PasswordOptions:
    length: int = 14
    lowercase: bool = True
    uppercase: bool = True
    digits: bool = True
    symbols: bool = True
    symbol_set: str = DEFAULT_SYMBOLS
    avoid_ambiguous: bool = False


@dataclass(frozen=True)
class PassphraseOptions:
    words: int = 5
    separator: str = "-"
    capitalise: bool = False
    add_digit: bool = False


def _character_groups(options: PasswordOptions) -> list[str]:
    if not MIN_LENGTH <= options.length <= MAX_LENGTH:
        raise ValueError(f"Length must be between {MIN_LENGTH} and {MAX_LENGTH}.")

    groups = []
    if options.lowercase:
        groups.append(string.ascii_lowercase)
    if options.uppercase:
        groups.append(string.ascii_uppercase)
    if options.digits:
        groups.append(string.digits)
    if options.symbols:
        invalid = [c for c in options.symbol_set if c not in string.punctuation]
        if invalid:
            raise ValueError("Special characters can only be keyboard symbols such as !@#$%.")
        # dict.fromkeys drops repeats, which would otherwise skew the odds.
        groups.append("".join(dict.fromkeys(options.symbol_set)))

    if not groups:
        raise ValueError("Choose at least one type of character.")
    if options.avoid_ambiguous:
        groups = ["".join(c for c in g if c not in AMBIGUOUS) for g in groups]
    if not all(groups):
        raise ValueError("Enter at least one special character to use.")
    return groups


def generate_password(options: PasswordOptions = PasswordOptions()) -> str:
    """Return a password containing at least one character of each chosen type.

    Whole candidates are drawn and rejected until one qualifies, so every valid
    password is equally likely. Forcing characters into place would bias it.
    """
    groups = _character_groups(options)
    alphabet = "".join(groups)
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(options.length))
        if all(any(c in group for c in password) for group in groups):
            return password


def password_entropy(options: PasswordOptions = PasswordOptions()) -> float:
    """Exact bits of entropy: log2 of the number of possible passwords."""
    sizes = [len(g) for g in _character_groups(options)]
    # Inclusion-exclusion removes candidates that miss one or more types.
    possible = sum(
        (-1) ** count * (sum(sizes) - sum(missing)) ** options.length
        for count in range(len(sizes) + 1)
        for missing in combinations(sizes, count)
    )
    return math.log2(possible)


@lru_cache(maxsize=1)
def load_words() -> tuple[str, ...]:
    return tuple(WORDLIST_PATH.read_text(encoding="utf-8").split())


def _check_passphrase(options: PassphraseOptions) -> None:
    if not MIN_WORDS <= options.words <= MAX_WORDS:
        raise ValueError(f"Number of words must be between {MIN_WORDS} and {MAX_WORDS}.")


def generate_passphrase(options: PassphraseOptions = PassphraseOptions()) -> str:
    _check_passphrase(options)
    words = [secrets.choice(load_words()) for _ in range(options.words)]
    if options.capitalise:
        words = [word.capitalize() for word in words]
    if options.add_digit:
        words[secrets.randbelow(len(words))] += str(secrets.randbelow(10))
    return options.separator.join(words)


def passphrase_entropy(options: PassphraseOptions = PassphraseOptions()) -> float:
    _check_passphrase(options)
    bits = options.words * math.log2(len(load_words()))
    if options.add_digit:
        bits += math.log2(10 * options.words)
    return bits


def strength_label(bits: float) -> str:
    if bits < 45:
        return "Weak"
    if bits < 60:
        return "Fair"
    if bits < 80:
        return "Strong"
    return "Very strong"
