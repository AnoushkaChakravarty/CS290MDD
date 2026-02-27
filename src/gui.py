import os
import time
from dataclasses import dataclass
from typing import Dict, List, Tuple

import pygame

from .interpreter import PITCH_TO_MIDI, DURATION_TO_BEATS
from .parser import Note, Rest, Repeat, Song

# ── Layout ────────────────────────────────────────────────────────────────────
HEAD_H   = 56       # header bar
ROLL_H   = 490      # falling-note area
PIANO_H  = 155      # keyboard at the bottom
LOOKAHEAD = 8.0     # beats visible in the roll above the piano line

# MIDI range rendered on screen (C2 = 36 … C6 = 84 inclusive)
MIDI_LO = 36        # C2
MIDI_HI = 85        # exclusive → keys 36..84

# ── Key geometry helpers ───────────────────────────────────────────────────────
# white-key semitone → index within an octave (C=0, D=1, E=2, F=3, G=4, A=5, B=6)
_WK_IDX: Dict[int, int] = {0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6}
# black-key semitone → fractional position between octave's white keys
_BK_FRAC: Dict[int, float] = {1: 0.5, 3: 1.5, 6: 3.5, 8: 4.5, 10: 5.5}
_BLACK_S = frozenset(_BK_FRAC)

# ── Colours ───────────────────────────────────────────────────────────────────
COL_WK      = (26,  26,  38)    # roll background – white-key column
COL_BK      = (17,  17,  27)    # roll background – black-key column
BAR_COL     = (58,  58,  82)    # bar-line colour
BEAT_COL    = (28,  28,  44)    # beat-line colour
HEADER_BG   = (10,  10,  18)
DIVIDER     = (55,  55,  88)

# (bright, dim) per track index – bright = active, dim = upcoming
_TRACK_COLS: List[Tuple[Tuple, Tuple]] = [
    ((78,  212, 232), (38,  108, 126)),   # 0  cyan   – melody
    ((172, 108, 255), (88,   54, 158)),   # 1  purple – bass
    ((90,  228, 112), (46,  128,  58)),   # 2  green
    ((255, 178,  60), (146,  94,  28)),   # 3  amber
]


# ── Internal data ─────────────────────────────────────────────────────────────
@dataclass
class _NE:
    """A single note event (flattened from the AST)."""
    start:     float   # beat at which the note begins
    dur:       float   # duration in beats
    midi:      int     # MIDI note number
    track_idx: int     # which track (0-based)


def _unroll(body: list) -> list:
    out = []
    for item in body:
        if isinstance(item, Repeat):
            for _ in range(item.count):
                out.extend(_unroll(item.body))
        else:
            out.append(item)
    return out


def _to_midi(pitch: str) -> int:
    """Convert a pitch string like 'C4' or 'D#3' to a MIDI note number."""
    name   = pitch[:-1] if len(pitch) == 3 else pitch[0]
    octave = int(pitch[-1])
    return 12 * (octave + 1) + PITCH_TO_MIDI[name]


def _collect(song: Song) -> List[_NE]:
    """Walk the AST and return a flat list of NoteEvents in beat-time.

    Tied notes are merged into a single event with the combined duration,
    mirroring exactly what the interpreter writes to MIDI.
    """
    evs: List[_NE] = []
    for ti, track in enumerate(song.tracks):
        beat  = 0.0
        items = _unroll(track.body)
        i = 0
        while i < len(items):
            item = items[i]
            if isinstance(item, Note):
                start     = beat
                pitch     = item.pitch          # pitch is fixed for the whole tie chain
                total_dur = DURATION_TO_BEATS[item.duration]
                beat     += total_dur
                # Consume subsequent tied notes and add their durations
                while item.tie and i + 1 < len(items) and isinstance(items[i + 1], Note):
                    i        += 1
                    item      = items[i]
                    added     = DURATION_TO_BEATS[item.duration]
                    total_dur += added
                    beat      += added
                midi_n = _to_midi(pitch)
                if MIDI_LO <= midi_n < MIDI_HI:
                    evs.append(_NE(start, total_dur, midi_n, ti))
            elif isinstance(item, Rest):
                beat += DURATION_TO_BEATS[item.duration]
            i += 1
    return evs


# ── Key geometry ──────────────────────────────────────────────────────────────
def _build_km(wkw: int, bkw: int) -> Dict[int, Tuple[int, int, bool]]:
    """Return {midi: (x_pixel, width_pixel, is_black)} for the visible range."""
    start_oct = MIDI_LO // 12 - 1          # octave number of the first visible key
    km: Dict[int, Tuple[int, int, bool]] = {}
    for midi in range(MIDI_LO, MIDI_HI):
        oct_n = midi // 12 - 1
        semi  = midi % 12
        ox    = (oct_n - start_oct) * 7 * wkw
        if semi in _WK_IDX:
            km[midi] = (ox + _WK_IDX[semi] * wkw, wkw, False)
        elif semi in _BK_FRAC:
            cx = ox + int(_BK_FRAC[semi] * wkw)
            km[midi] = (cx - bkw // 2, bkw, True)
    return km


# ── Public entry point ────────────────────────────────────────────────────────
def run_gui(song: Song, midi_path: str) -> None:
    """Open a Synthesia-style piano-roll window and play the song."""
    pygame.init()

    # -- Geometry --------------------------------------------------------------
    n_white = sum(1 for m in range(MIDI_LO, MIDI_HI) if m % 12 not in _BLACK_S)
    WKW  = max(18, 1100 // n_white)        # white-key width (pixels)
    BKW  = max(11, int(WKW * 0.58))        # black-key width
    W    = n_white * WKW
    H    = HEAD_H + ROLL_H + PIANO_H
    px_b = ROLL_H / LOOKAHEAD              # pixels per beat

    km  = _build_km(WKW, BKW)
    evs = _collect(song)
    bps = song.tempo / 60.0               # beats per second

    total_beats = max((e.start + e.dur for e in evs), default=4.0)

    # -- Pre-bake column background --------------------------------------------
    col_bg = pygame.Surface((W, ROLL_H))
    col_bg.fill(COL_BK)
    for midi, (x, w, is_b) in km.items():
        if not is_b:
            pygame.draw.rect(col_bg, COL_WK, (x, 0, w - 1, ROLL_H))

    # -- Window ----------------------------------------------------------------
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption(f"BeatLang  \u25b6  {song.name}")
    clock = pygame.time.Clock()

    try:
        font_s = pygame.font.SysFont("monospace", 13)
        font_b = pygame.font.SysFont("monospace", 17, bold=True)
        font_l = pygame.font.SysFont("monospace", 21, bold=True)
    except Exception:
        font_s = pygame.font.Font(None, 16)
        font_b = pygame.font.Font(None, 20)
        font_l = pygame.font.Font(None, 24)

    # -- Start MIDI playback ---------------------------------------------------
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(midi_path)
        pygame.mixer.music.play()
    except Exception:
        pass    # visuals still run even if MIDI fails

    # Parse time signature for bar-line spacing
    num, denom = map(int, song.time_sig.split('/'))
    beats_per_bar = num * (4.0 / denom)

    t0 = time.time()

    # ── Main loop ─────────────────────────────────────────────────────────────
    running = True
    while running:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False

        cb = (time.time() - t0) * bps      # current beat
        if cb > total_beats + 2.0:
            running = False

        # ── Header ────────────────────────────────────────────────────────────
        screen.fill(HEADER_BG)

        t_surf = font_l.render(f"\u266a  {song.name}", True, (220, 220, 240))
        screen.blit(t_surf, (12, 9))

        i_surf = font_s.render(
            f"{song.tempo} BPM  \u00b7  {song.time_sig}", True, (128, 128, 158)
        )
        screen.blit(i_surf, (14, 34))

        # Track legend chips (right side, first track rightmost)
        cx = W - 8
        for i in range(len(song.tracks) - 1, -1, -1):
            bright, _ = _TRACK_COLS[i % len(_TRACK_COLS)]
            lbl = font_s.render(song.tracks[i].name, True, bright)
            cx -= lbl.get_width() + 22
            screen.blit(lbl, (cx, 22))
            pygame.draw.rect(screen, bright, (cx - 14, 23, 10, 10), border_radius=2)

        # Purple progress bar at the bottom edge of the header
        prog = min(cb / max(total_beats, 0.001), 1.0)
        pygame.draw.rect(screen, (32, 22, 52), (0, HEAD_H - 5, W, 5))
        pygame.draw.rect(screen, (118, 70, 210), (0, HEAD_H - 5, int(W * prog), 5))

        # ── Roll background ───────────────────────────────────────────────────
        screen.blit(col_bg, (0, HEAD_H))

        # ── Beat / bar lines ──────────────────────────────────────────────────
        b = int(cb)
        while b <= cb + LOOKAHEAD + 1:
            y = HEAD_H + ROLL_H - int((b - cb) * px_b)
            if HEAD_H <= y <= HEAD_H + ROLL_H:
                is_bar = (beats_per_bar > 0) and (b % beats_per_bar < 0.01)
                pygame.draw.line(
                    screen,
                    BAR_COL if is_bar else BEAT_COL,
                    (0, y), (W, y),
                    2 if is_bar else 1,
                )
            b += 1

        # ── Note tiles ────────────────────────────────────────────────────────
        for ne in evs:
            if ne.midi not in km:
                continue
            kx, kw, _ = km[ne.midi]

            # y = 0 is the top of the roll (future); y = ROLL_H is "now"
            y_bot = HEAD_H + ROLL_H - int((ne.start - cb) * px_b)
            y_top = HEAD_H + ROLL_H - int((ne.start + ne.dur - cb) * px_b)

            y_bot = min(y_bot, HEAD_H + ROLL_H)
            y_top = max(y_top, HEAD_H)

            # Skip notes that are fully past or fully beyond the lookahead
            if y_top >= HEAD_H + ROLL_H or y_bot <= HEAD_H:
                continue

            h_px   = max(y_bot - y_top, 3)
            active = ne.start <= cb < ne.start + ne.dur
            bright, dim = _TRACK_COLS[ne.track_idx % len(_TRACK_COLS)]
            col = bright if active else dim

            pygame.draw.rect(screen, col, (kx + 1, y_top, kw - 2, h_px), border_radius=3)
            if active:
                # White highlight at the leading (top) edge of the tile
                pygame.draw.rect(
                    screen, (238, 246, 255), (kx + 1, y_top, kw - 2, 3)
                )

        # ── Divider ───────────────────────────────────────────────────────────
        pygame.draw.line(screen, DIVIDER, (0, HEAD_H + ROLL_H), (W, HEAD_H + ROLL_H), 2)

        # ── Piano keyboard ────────────────────────────────────────────────────
        now_active: Dict[int, int] = {
            ne.midi: ne.track_idx
            for ne in evs
            if ne.start <= cb < ne.start + ne.dur and ne.midi in km
        }

        py   = HEAD_H + ROLL_H      # top of the piano section
        WK_H = PIANO_H
        BK_H = int(PIANO_H * 0.60)

        # White keys first
        for midi in range(MIDI_LO, MIDI_HI):
            if midi % 12 in _BLACK_S:
                continue
            x, w, _ = km[midi]
            r = pygame.Rect(x, py, w - 1, WK_H)
            if midi in now_active:
                c, _ = _TRACK_COLS[now_active[midi] % len(_TRACK_COLS)]
                pygame.draw.rect(screen, c, r, border_radius=3)
            else:
                pygame.draw.rect(screen, (230, 228, 214), r, border_radius=3)
            pygame.draw.rect(screen, (44, 44, 64), r, 1, border_radius=3)

        # C-labels on inactive white C keys
        for midi in range(MIDI_LO, MIDI_HI, 12):
            if midi % 12 == 0 and midi not in now_active:
                x, _, _ = km[midi]
                oct_n = midi // 12 - 1
                lbl = font_s.render(f"C{oct_n}", True, (78, 78, 102))
                screen.blit(lbl, (x + 2, py + WK_H - 18))

        # Black keys on top
        for midi in range(MIDI_LO, MIDI_HI):
            if midi % 12 not in _BLACK_S:
                continue
            x, w, _ = km[midi]
            r = pygame.Rect(x, py, w, BK_H)
            if midi in now_active:
                c, _ = _TRACK_COLS[now_active[midi] % len(_TRACK_COLS)]
                pygame.draw.rect(screen, c, r, border_radius=2)
            else:
                pygame.draw.rect(screen, (20, 20, 27), r, border_radius=2)

        # ESC hint (bottom-right of the roll, just above the piano)
        hint = font_s.render("ESC  quit", True, (42, 42, 66))
        screen.blit(hint, (W - hint.get_width() - 8, HEAD_H + ROLL_H - 18))

        pygame.display.flip()
        clock.tick(60)

    # ── Teardown ──────────────────────────────────────────────────────────────
    try:
        pygame.mixer.music.stop()
        pygame.mixer.quit()
    except Exception:
        pass
    pygame.quit()
    if os.path.exists(midi_path):
        os.remove(midi_path)
