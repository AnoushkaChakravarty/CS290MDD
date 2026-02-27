#!/usr/bin/env python3
import argparse
import sys

from src.errors import ParseError
from src.lexer import Lexer
from src.parser import Parser
from src.interpreter import Interpreter
from src.player import play


def main() -> None:
    ap = argparse.ArgumentParser(
        description="BeatLang — parse and play a .beat file"
    )
    ap.add_argument("file", help="Path to the .beat file to play")
    ap.add_argument(
        "--no-gui",
        action="store_true",
        help="Play audio only, without the Synthesia-style piano-roll window",
    )
    args = ap.parse_args()

    try:
        with open(args.file, 'r') as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Error: File '{args.file}' not found.", file=sys.stderr)
        sys.exit(1)

    try:
        tokens    = Lexer().tokenize(source)
        song      = Parser().parse(tokens)
        midi_path = Interpreter().interpret(song)

        if args.no_gui:
            play(midi_path)
        else:
            from src.gui import run_gui
            run_gui(song, midi_path)

    except (ParseError, RuntimeError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
