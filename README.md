# BeatLang

A domain-specific language (DSL) for composing and playing music. Write songs as plain-text `.beat` files — BeatLang parses them, generates MIDI, and plays them back with an optional Synthesia-style falling-note piano roll.

## Features

- Human-readable `.beat` syntax for defining tracks, notes, rests, and repeats
- MIDI generation via `midiutil`
- Audio playback via `pygame`
- Optional GUI: a falling-note piano roll synchronized to playback

## Prerequisites

- **Python 3.9+**
- **VS Code** (recommended editor)

---

## Getting Started in VS Code

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd CS290MDD
```

### 2. Open in VS Code

```bash
code .
```

Or open VS Code, go to **File → Open Folder**, and select the project folder.

### 3. Install the Python extension

In VS Code, open the Extensions panel (`Cmd+Shift+X` on Mac / `Ctrl+Shift+X` on Windows/Linux) and install **Python** by Microsoft.

---

## Setting Up a Virtual Environment

### Option A — Using VS Code's built-in terminal

Open the integrated terminal in VS Code (`Ctrl+`` ` or **Terminal → New Terminal**), then run:

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### Option B — Select the interpreter in VS Code

1. Press `Cmd+Shift+P` (Mac) / `Ctrl+Shift+P` (Windows/Linux) to open the Command Palette.
2. Type **Python: Create Environment** and select it.
3. Choose **Venv**, then select your Python interpreter.
4. VS Code will create the venv and automatically install `requirements.txt`.

---

## Running the Program

Make sure your virtual environment is activated, then:

```bash
# With the piano-roll GUI (default)
python run.py examples/demo.beat

# Audio only, no GUI
python run.py examples/demo.beat --no-gui

# Try the other example
python run.py examples/cant_help_falling.beat
```

---

## Writing Your Own `.beat` File

```
song "My Song"
tempo 120
time 4/4

track "Melody"
  C4 quarter
  D4 quarter
  E4 half
end
```

See [SPEC.md](SPEC.md) for the full language reference, including note syntax, durations, rests, repeats, and ties.

---

## Project Structure

```
CS290MDD/
├── run.py              # Entry point
├── requirements.txt    # Dependencies
├── src/
│   ├── lexer.py        # Tokenizer
│   ├── parser.py       # AST builder
│   ├── interpreter.py  # MIDI generator
│   ├── player.py       # Audio playback
│   └── gui.py          # Piano-roll GUI
├── examples/
│   ├── demo.beat
│   └── cant_help_falling.beat
├── SPEC.md             # Language specification
└── ARCHITECTURE.md     # Design documentation
```
