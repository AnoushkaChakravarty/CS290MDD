# BeatLang — Specification

## Project Overview

**BeatLang** is a domain-specific language (DSL) for composing music via plain text `.beat` files.
Users describe songs in a human-readable format — specifying tempo, tracks, notes, and rhythms — and
the interpreter plays the result as audio through the system's speakers.

**Entry points:**
- `python run.py song.beat` — opens a Synthesia-style piano-roll window while playing audio
- `python run.py song.beat --no-gui` — plays audio only (headless mode)

**Pipeline:** `.beat` file → Lexer → Parser → Interpreter → MIDI → Audio + Visual piano roll

---

## User Stories

- A user can define a song with a name, tempo (BPM), and time signature.
- A user can create one or more named tracks within a song (e.g., "melody", "drums").
- A user can write notes using standard pitch notation: letter name + optional sharp (`#`) + octave number (e.g., `C4`, `D#3`, `Bb2`).
- A user can specify note duration using plain English words: `whole`, `half`, `quarter`, `eighth`, `sixteenth`.
- A user can add silence with a `rest` followed by a duration.
- A user can repeat a block of notes using `repeat N:` where `N` is a positive integer.
- A user can tie a note to the next same-pitch note using the `tie` keyword, merging them into one sustained sound (used to express dotted rhythms and held notes across beats).
- A user can run a `.beat` file and hear the song play within 2 seconds.
- A user can watch a Synthesia-style piano roll showing notes as falling colored tiles with a piano keyboard at the bottom, synchronized to audio playback.
- A user can skip the visual window by passing `--no-gui` to play audio only.
- A user receives a clear error message (with line number) if their file contains invalid syntax.

---

## Language Syntax

### Song Header

Every `.beat` file begins with a `song` declaration:

```
song "Song Name":
  tempo: 120
  time: 4/4
```

- `tempo` is an integer beats per minute (BPM). Must be > 0.
- `time` is a time signature in the form `beats/division` (e.g., `4/4`, `3/4`, `6/8`).

### Tracks

Tracks are defined inside a `song` block using the `track` keyword:

```
  track "melody":
    C4 quarter
    E4 quarter
    G4 half
```

- Track names are quoted strings.
- Each line inside a track is either a **note**, a **rest**, or a **repeat block**.
- Indentation uses 2 or 4 spaces (consistent within a file).

### Notes

```
<pitch> <duration>
```

**Pitch format:** `[A-G][#|b]?[0-9]`

| Example | Meaning |
|---------|---------|
| `C4` | Middle C |
| `D#3` | D sharp, octave 3 |
| `Bb5` | B flat, octave 5 |

**Supported durations:**

| Keyword | Beat value |
|---------|-----------|
| `whole` | 4 beats |
| `half` | 2 beats |
| `quarter` | 1 beat |
| `eighth` | 0.5 beats |
| `sixteenth` | 0.25 beats |

### Ties

Append `tie` after a note's duration to hold it into the next note of the same pitch. The two notes are merged into one sustained sound — no re-attack:

```
E4 quarter tie
E4 eighth
```

This plays E4 for 1.5 beats (a dotted quarter). Ties can chain across as many notes as needed. The pitches must match.

### Rests

```
rest <duration>
```

Example:
```
rest quarter
rest eighth
```

### Repeat Blocks

```
repeat <N>:
  <note or rest>
  <note or rest>
  ...
```

- `N` must be a positive integer.
- The indented block is repeated `N` times when played.

---

## Full Example

```
song "Happy Demo":
  tempo: 120
  time: 4/4

  track "melody":
    C4 quarter
    D4 quarter
    E4 quarter
    F4 quarter
    G4 half
    rest half
    repeat 2:
      A4 eighth
      G4 eighth

  track "bass":
    C3 whole
    F3 whole
    G3 whole
    C3 whole

  track "drums":
    C2 quarter   # kick
    rest quarter
    D2 quarter   # snare
    rest quarter
```

---

## Constraints

- **Pitches:** Only standard Western 12-tone pitches are supported: `C, C#, Db, D, D#, Eb, E, F, F#, Gb, G, G#, Ab, A, A#, Bb, B` plus an octave digit (0–8).
- **Durations:** Only `whole`, `half`, `quarter`, `eighth`, `sixteenth`.
- **Tracks:** Maximum 4 simultaneous tracks per song.
- **Tempo:** Must be a positive integer (> 0). Zero or negative tempo raises a `ParseError`.
- **Repeat count:** Must be a positive integer (≥ 1).
- **Unknown pitches** (e.g., `H4`, `X2`) raise a `ParseError` with the offending line number.
- **Comments:** Lines (or inline text) beginning with `#` are ignored.

---

## Error Handling

All errors must include:
- A human-readable message describing the problem
- The line number in the `.beat` file where the error occurred

Example error output:
```
ParseError on line 7: Unknown pitch 'H4'. Valid pitches are C, C#, D, D#, E, F, F#, G, G#, A, A#, B.
ParseError on line 3: Tempo must be a positive integer. Got: -10
ParseError on line 12: Unknown duration 'thirtysecond'. Valid durations: whole, half, quarter, eighth, sixteenth.
```

---

## Definition of Done

- [x] Valid `.beat` files parse and play without errors.
- [x] Invalid syntax produces a readable error with the correct line number.
- [x] Audio plays within 2 seconds of running `python run.py <file.beat>`.
- [x] A Synthesia-style piano-roll window opens by default, synchronized to audio.
- [x] `--no-gui` flag plays audio without opening a window.
- [x] At least one example `.beat` file is included in `examples/`.
- [x] `pip install -r requirements.txt` installs all dependencies on a fresh environment.
