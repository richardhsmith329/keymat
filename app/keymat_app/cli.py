# SPDX-FileCopyrightText: 2026 richardhsmith329
# SPDX-License-Identifier: GPL-3.0-or-later

"""Command line entry point. With no arguments it opens the window."""

import argparse

from . import core


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="keymat",
        description="Generate secure passwords and passphrases. Run without arguments to open the window.",
    )
    commands = parser.add_subparsers(dest="command")

    pw = commands.add_parser("password", help="print a random password")
    pw.add_argument("-l", "--length", type=int, default=14)
    pw.add_argument("--no-lowercase", action="store_true")
    pw.add_argument("--no-uppercase", action="store_true")
    pw.add_argument("--no-numbers", action="store_true")
    pw.add_argument("--no-symbols", action="store_true")
    pw.add_argument("--symbols", default=core.DEFAULT_SYMBOLS, metavar="CHARS",
                    help="which special characters to use, e.g. --symbols='!@#'")
    pw.add_argument("--avoid-ambiguous", action="store_true",
                    help="leave out look-alikes such as 0/O and 1/l/I")

    ph = commands.add_parser("passphrase", help="print a random passphrase")
    ph.add_argument("-w", "--words", type=int, default=5)
    ph.add_argument("-s", "--separator", default="-", help="use --separator=... for a leading dash")
    ph.add_argument("--capitalise", action="store_true")
    ph.add_argument("--add-number", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        try:
            from .gui import run
        except ImportError as error:
            parser.error(f"the window needs PyQt6 ({error}). On Ubuntu: sudo apt install python3-pyqt6")
        return run()

    try:
        if args.command == "password":
            print(core.generate_password(core.PasswordOptions(
                length=args.length,
                lowercase=not args.no_lowercase,
                uppercase=not args.no_uppercase,
                digits=not args.no_numbers,
                symbols=not args.no_symbols,
                symbol_set=args.symbols,
                avoid_ambiguous=args.avoid_ambiguous,
            )))
        else:
            print(core.generate_passphrase(core.PassphraseOptions(
                words=args.words,
                separator=args.separator,
                capitalise=args.capitalise,
                add_digit=args.add_number,
            )))
    except ValueError as error:
        parser.error(str(error))
    return 0
