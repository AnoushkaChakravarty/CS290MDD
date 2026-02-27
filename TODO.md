# BeatLang TODO

> AI: After completing each item, check it off (`- [x]`) before moving to the next.
> If the session resets, read SPEC.md and ARCHITECTURE.md first, then resume from the first unchecked item.

---

## Setup
- [x] Create virtual environment: `python3 -m venv vibe-290-mdd` (do NOT install into system Python)
- [x] Activate it: `source vibe-290-mdd/bin/activate`
- [x] Create `requirements.txt` with `midiutil>=1.2.1` and `pygame>=2.5.0`
- [x] Install dependencies: `pip install -r requirements.txt`
- [x] Create `run.py` entry point skeleton (reads file path from argv, calls pipeline stages)
- [x] Create `src/` and `examples/` directories

## Lexer (`src/lexer.py`)
- [x] Define `Token` dataclass with fields: `type`, `value`, `line`, `indent`
- [x] Define token type constants: `KEYWORD`, `PITCH`, `DURATION`, `NUMBER`, `TIME_SIG`, `STRING`, `COLON`, `NEWLINE`, `EOF`
- [x] Implement `Lexer` class with `tokenize(source: str) -> list[Token]`
- [x] Handle indentation (spaces recorded per-token as `indent` field)
- [x] Handle inline comments (`#` to end of line → skip)
- [x] Raise `ParseError` with line number for unrecognized characters

## Parser (`src/parser.py`)
- [x] Define AST node dataclasses: `Song`, `Track`, `Note`, `Rest`, `Repeat`
- [x] Implement `Parser` class with `parse(tokens: list[Token]) -> Song`
- [x] Parse `song "name":` header with `tempo` and `time` fields
- [x] Parse `track "name":` blocks
- [x] Parse note lines: `<pitch> <duration>`
- [x] Parse rest lines: `rest <duration>`
- [x] Parse `repeat N:` blocks (nested notes/rests)
- [x] Raise `ParseError` with line number on unexpected tokens or missing required fields

## Interpreter (`src/interpreter.py`)
- [x] Define `PITCH_TO_MIDI` constant dict mapping pitch strings → MIDI note numbers (C4 = 60)
- [x] Define `DURATION_TO_BEATS` constant dict mapping duration names → float beat values
- [x] Implement `Interpreter` class with `interpret(song: Song) -> str` (returns temp .mid path)
- [x] Walk `Song` AST and assign each `Track` to a MIDI channel
- [x] Write notes and rests to MIDI tracks using `midiutil.MIDIFile`
- [x] Unroll `Repeat` nodes (repeat the note list N times)
- [x] Write MIDI output to a temp file via `tempfile.mkstemp`

## Player (`src/player.py`)
- [x] Implement `play(midi_path: str) -> None`
- [x] Initialize `pygame.mixer` and load the `.mid` file
- [x] Block until playback is complete using a poll loop
- [x] Delete temp `.mid` file after playback finishes

## Wire up `run.py`
- [x] Read `.beat` file path from `sys.argv[1]`
- [x] Read file contents and pass to `Lexer`
- [x] Pass tokens to `Parser`
- [x] Pass AST to `Interpreter`, get MIDI path
- [x] Pass MIDI path to `Player`
- [x] Catch `ParseError` / `RuntimeError`, print to stderr, exit with code 1

## Examples
- [x] Write `examples/demo.beat` with melody, bass, and drums tracks
- [x] Manually run `python run.py examples/demo.beat` and verify audio plays
- [x] Test with a bad file (unknown pitch, zero tempo) and verify error message + line number
