import math
import string
import sys
import unittest
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

from keymat_app import core
from keymat_app.core import PassphraseOptions, PasswordOptions


class PasswordTests(unittest.TestCase):
    def test_defaults(self):
        for _ in range(500):
            password = core.generate_password()
            self.assertEqual(len(password), 14)
            for group in (string.ascii_lowercase, string.ascii_uppercase,
                          string.digits, string.punctuation):
                self.assertTrue(set(password) & set(group))

    def test_every_combination_of_types(self):
        names = ("lowercase", "uppercase", "digits", "symbols")
        sets = (string.ascii_lowercase, string.ascii_uppercase, string.digits, string.punctuation)
        for flags in product((True, False), repeat=4):
            options = PasswordOptions(length=4, **dict(zip(names, flags)))
            if not any(flags):
                with self.assertRaises(ValueError):
                    core.generate_password(options)
                continue
            password = core.generate_password(options)
            for on, chars in zip(flags, sets):
                self.assertEqual(bool(set(password) & set(chars)), on)

    def test_custom_symbols(self):
        options = PasswordOptions(symbol_set="!!#")
        for _ in range(200):
            used = set(core.generate_password(options)) & set(string.punctuation)
            self.assertTrue(used and used <= {"!", "#"})

    def test_avoid_ambiguous(self):
        options = PasswordOptions(length=128, avoid_ambiguous=True)
        for _ in range(100):
            self.assertFalse(set(core.generate_password(options)) & core.AMBIGUOUS)

    def test_invalid_options(self):
        for bad in (dict(length=3), dict(length=129), dict(symbol_set=""),
                    dict(symbol_set="a!"), dict(symbol_set="é"), dict(symbol_set=" "),
                    dict(symbol_set="|", avoid_ambiguous=True)):
            with self.subTest(bad), self.assertRaises(ValueError):
                core.generate_password(PasswordOptions(**bad))

    def test_characters_are_evenly_distributed(self):
        options = PasswordOptions(length=100, uppercase=False, digits=False, symbols=False)
        text = "".join(core.generate_password(options) for _ in range(1000))
        expected = len(text) / 26
        chi_squared = sum((text.count(c) - expected) ** 2 / expected
                          for c in string.ascii_lowercase)
        # 25 degrees of freedom: fair output exceeds 75 less than once in a million runs.
        self.assertLess(chi_squared, 75)

    def test_entropy_matches_brute_force_count(self):
        options = PasswordOptions(length=4, lowercase=False, uppercase=False, symbol_set="!#")
        count = sum(any(c in string.digits for c in p) and any(c in "!#" for c in p)
                    for p in product(string.digits + "!#", repeat=4))
        self.assertAlmostEqual(core.password_entropy(options), math.log2(count))


class PassphraseTests(unittest.TestCase):
    def test_word_list(self):
        words = core.load_words()
        self.assertEqual(len(words), 7772)
        self.assertEqual(len(set(words)), len(words))
        self.assertTrue(all(w.isascii() and w.isalpha() and w.islower() for w in words))
        # No word starts another, so phrases stay unambiguous with no separator.
        ordered = sorted(words)
        self.assertFalse(any(b.startswith(a) for a, b in zip(ordered, ordered[1:])))

    def test_defaults(self):
        words = core.generate_passphrase().split("-")
        self.assertEqual(len(words), 5)
        self.assertTrue(set(words) <= set(core.load_words()))

    def test_options(self):
        options = PassphraseOptions(words=7, separator=" ", capitalise=True, add_digit=True)
        for _ in range(200):
            phrase = core.generate_passphrase(options)
            self.assertEqual(len(phrase.split(" ")), 7)
            self.assertTrue(all(w[0].isupper() for w in phrase.split(" ")))
            self.assertEqual(sum(c.isdigit() for c in phrase), 1)

    def test_invalid_word_count(self):
        for words in (2, 13):
            with self.assertRaises(ValueError):
                core.generate_passphrase(PassphraseOptions(words=words))

    def test_entropy(self):
        self.assertAlmostEqual(core.passphrase_entropy(), 5 * math.log2(7772))


if __name__ == "__main__":
    unittest.main()
