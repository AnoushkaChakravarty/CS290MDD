# BeatLang — Architecture

## Directory Structure

```
CS290MDD/
├── SPEC.md                 # North Star: language definition, syntax, constraints
├── ARCHITECTURE.md         # This file: folder layout, conventions, data flow
├── TODO.md                 # Progress tracker: ordered implementation checklist
│
├── run.py                  # Entry point — python run.py <file.beat> [--no-gui]
├── requirements.txt        # Dependencies: midiutil, pygame
│
├── src/
│   ├── lexer.py            # Stage 1: tokenize raw .beat text into a token stream
│   ├── parser.py           # Stage 2: build an AST from the token stream
│   ├── interpreter.py      # Stage 3: walk the AST and generate a MIDI file
│   ├── player.py           # Stage 4: play the generated MIDI file via pygame
│   └── gui.py              # Stage 4 (alt): Synthesia-style piano-roll window
│
└── examples/
    ├── demo.beat           # A working example song
    └── cant_help_falling.beat  # 45-second piano arrangement
```

---

## Data Flow

```
.beat file (text)
      │
      ▼
  [ Lexer ]          src/lexer.py
  tokenizes text → list of Token objects
      │
      ▼
  [ Parser ]         src/parser.py
  builds AST  → Song node (contains Track nodes → Note/Rest/Repeat nodes)
      │
      ▼
  [ Interpreter ]    src/interpreter.py
  walks AST   → writes a MidiFile using midiutil → saves temp .mid file
      │
      ▼
  [ Player ]  OR  [ GUI ]          src/player.py  |  src/gui.py
  --no-gui: play audio only        default: Synthesia-style piano-roll window
  pygame.mixer → audio → cleanup   pygame window + audio + cleanup
```

Each stage is independent and communicates only through its return value. No global state.

---

## Module Responsibilities

### `run.py`
- Parse command-line arguments using `argparse`: positional `file` + optional `--no-gui` flag
- Call Lexer → Parser → Interpreter in sequence
- By default, call `gui.run_gui(song, midi_path)` (piano-roll window + audio)
- With `--no-gui`, call `player.play(midi_path)` (audio only)
- Print any `ParseError` or `RuntimeError` to stderr and exit with code 1

### `src/lexer.py`
- Class: `Lexer`
- Input: raw string (contents of `.beat` file)
- Output: `list[Token]`
- Defines `Token` dataclass with fields: `type`, `value`, `line`
- Token types: `KEYWORD`, `PITCH`, `DURATION`, `NUMBER`, `STRING`, `COLON`, `NEWLINE`, `INDENT`, `COMMENT`
- Raises `ParseError` with line number on unrecognized characters

### `src/parser.py`
- Class: `Parser`
- Input: `list[Token]`
- Output: `Song` AST node
- AST node classes: `Song`, `Track`, `Note`, `Rest`, `Repeat`
- Uses recursive descent parsing
- Raises `ParseError` with line number on unexpected tokens or missing fields

### `src/interpreter.py`
- Class: `Interpreter`
- Input: `Song` AST node
- Output: path to a generated `.mid` temp file
- Uses `midiutil.MidiFile` to build MIDI data
- Maps pitch names → MIDI note numbers (e.g., `C4` → 60)
- Maps duration names → beat fractions (e.g., `quarter` → 1.0)
- Unrolls `Repeat` nodes inline before writing
- Raises `RuntimeError` on invalid MIDI state

### `src/player.py`
- Function: `play(midi_path: str) -> None`
- Uses `pygame.mixer` to load and play the `.mid` file
- Blocks until playback is complete
- Deletes the temp `.mid` file after playback

### `src/gui.py`
- Function: `run_gui(song: Song, midi_path: str) -> None`
- Opens a `pygame` window showing a Synthesia-style falling piano roll
- Piano keyboard rendered at the bottom of the window (C2–C6, white/black keys)
- Notes rendered as falling colored tiles; bright = playing now, dim = upcoming
- Each track has its own colour (cyan, purple, green, amber)
- Bar and beat lines scroll in sync with playback
- Progress bar at the bottom of the header
- Press `ESC` or `Q` to quit; window auto-closes when the song ends
- Starts MIDI playback via `pygame.mixer`; cleans up the temp `.mid` on exit

---

## Naming Conventions

- **Files:** `snake_case.py`
- **Classes:** `PascalCase` (e.g., `Lexer`, `Parser`, `Song`, `Note`)
- **Functions/variables:** `snake_case`
- **Constants:** `UPPER_SNAKE_CASE` (e.g., `PITCH_TO_MIDI`, `DURATION_TO_BEATS`)
- **Token types:** string constants in `UPPER_SNAKE_CASE`

---

## Style Rules

- No global mutable state — all data passes through function return values
- Each module imports only what it needs; no circular imports
- `run.py` is the only file that interacts with `sys.argv` and `sys.exit`
- All `ParseError` messages must include a line number
- Use type hints on all function signatures

---

## Dependencies

```
midiutil>=1.2.1    # Build MIDI files from Python
pygame>=2.5.0      # Play MIDI audio
```

Install with:
```bash
# Create a virtual environment inside the project folder first
python3 -m venv vibe-290-mdd
source vibe-290-mdd/bin/activate    # On Windows: vibe-290-mdd\Scripts\activate

pip install -r requirements.txt
```

> All dependencies must be installed inside `.venv` — never into the system Python.
> The `vibe-290-mdd/` folder should be excluded from version control (add to `.gitignore`).
