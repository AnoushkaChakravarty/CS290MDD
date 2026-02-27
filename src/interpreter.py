import os
import tempfile

from midiutil import MIDIFile

from .parser import Note, Rest, Repeat, Song

PITCH_TO_MIDI = {
    'C': 0, 'C#': 1, 'Db': 1,
    'D': 2, 'D#': 3, 'Eb': 3,
    'E': 4,
    'F': 5, 'F#': 6, 'Gb': 6,
    'G': 7, 'G#': 8, 'Ab': 8,
    'A': 9, 'A#': 10, 'Bb': 10,
    'B': 11,
}

DURATION_TO_BEATS = {
    'whole':      4.0,
    'half':       2.0,
    'quarter':    1.0,
    'eighth':     0.5,
    'sixteenth':  0.25,
}


class Interpreter:
    def interpret(self, song: Song) -> str:
        num_tracks = len(song.tracks)
        midi = MIDIFile(num_tracks)

        for track_idx, track in enumerate(song.tracks):
            midi.addTempo(track_idx, 0, song.tempo)
            time    = 0.0
            channel = track_idx  # channels 0–3

            items = self._unroll(track.body)
            i = 0
            while i < len(items):
                item = items[i]

                if isinstance(item, Note):
                    start_time  = time
                    total_beats = DURATION_TO_BEATS[item.duration]
                    pitch       = item.pitch
                    start_line  = item.line
                    time += total_beats

                    # Consume subsequent tied notes and merge their durations
                    while item.tie:
                        if i + 1 >= len(items) or not isinstance(items[i + 1], Note):
                            raise RuntimeError(
                                f"RuntimeError on line {start_line}: "
                                f"'tie' must be followed by another note."
                            )
                        nxt = items[i + 1]
                        if nxt.pitch != pitch:
                            raise RuntimeError(
                                f"RuntimeError on line {start_line}: "
                                f"'tie' must connect the same pitch. "
                                f"Got '{pitch}' tied to '{nxt.pitch}'."
                            )
                        i += 1
                        item = nxt
                        added = DURATION_TO_BEATS[item.duration]
                        total_beats += added
                        time += added

                    midi_note = self._pitch_to_midi(pitch, start_line)
                    midi.addNote(track_idx, channel, midi_note, start_time, total_beats, 100)

                elif isinstance(item, Rest):
                    time += DURATION_TO_BEATS[item.duration]

                i += 1

        fd, path = tempfile.mkstemp(suffix='.mid')
        with os.fdopen(fd, 'wb') as f:
            midi.writeFile(f)
        return path

    def _unroll(self, body: list) -> list:
        result = []
        for item in body:
            if isinstance(item, Repeat):
                for _ in range(item.count):
                    result.extend(self._unroll(item.body))
            else:
                result.append(item)
        return result

    def _pitch_to_midi(self, pitch: str, line: int) -> int:
        if len(pitch) == 2:
            name, octave_str = pitch[0], pitch[1]
        elif len(pitch) == 3:
            name, octave_str = pitch[0:2], pitch[2]
        else:
            raise RuntimeError(f"RuntimeError on line {line}: Malformed pitch '{pitch}'.")

        if name not in PITCH_TO_MIDI:
            valid = ', '.join(sorted(PITCH_TO_MIDI.keys()))
            raise RuntimeError(
                f"RuntimeError on line {line}: Unknown pitch '{name}' in '{pitch}'. "
                f"Valid names: {valid}."
            )

        try:
            octave = int(octave_str)
        except ValueError:
            raise RuntimeError(f"RuntimeError on line {line}: Invalid octave in pitch '{pitch}'.")

        return 12 * (octave + 1) + PITCH_TO_MIDI[name]
