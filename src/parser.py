from dataclasses import dataclass, field
from typing import List, Union

from .errors import ParseError
from .lexer import Token, KEYWORD, DURATION, PITCH, NUMBER, TIME_SIG, STRING, COLON, NEWLINE, EOF


@dataclass
class Note:
    pitch:    str
    duration: str
    line:     int
    tie:      bool = False


@dataclass
class Rest:
    duration: str
    line:     int


@dataclass
class Repeat:
    count: int
    body:  List[Union['Note', 'Rest']]
    line:  int


@dataclass
class Track:
    name: str
    body: List[Union[Note, Rest, Repeat]]
    line: int


@dataclass
class Song:
    name:     str
    tempo:    int
    time_sig: str
    tracks:   List[Track]
    line:     int


class Parser:
    def __init__(self):
        self._lines: list = []
        self._pos:   int  = 0

    def parse(self, tokens: List[Token]) -> Song:
        self._lines = self._group_lines(tokens)
        self._pos   = 0
        return self._parse_song()

    # ------------------------------------------------------------------ helpers

    def _group_lines(self, tokens: List[Token]) -> list:
        lines   = []
        current = []
        current_indent = 0
        for tok in tokens:
            if tok.type == NEWLINE:
                if current:
                    lines.append((current_indent, current, current[0].line))
                current = []
            elif tok.type == EOF:
                if current:
                    lines.append((current_indent, current, current[0].line))
                break
            else:
                if not current:
                    current_indent = tok.indent
                current.append(tok)
        return lines

    def _peek(self):
        if self._pos < len(self._lines):
            return self._lines[self._pos]
        return None

    def _consume(self):
        line = self._lines[self._pos]
        self._pos += 1
        return line

    # ------------------------------------------------------------------ grammar

    def _parse_song(self) -> Song:
        line = self._peek()
        if line is None:
            raise ParseError("ParseError: File is empty.")

        indent, tokens, line_num = line
        if tokens[0].type != KEYWORD or tokens[0].value != 'song':
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'song \"Name\":' at the top of the file."
            )
        if len(tokens) < 3 or tokens[1].type != STRING or tokens[2].type != COLON:
            raise ParseError(
                f"ParseError on line {line_num}: Malformed song declaration. "
                f"Expected: song \"Name\":"
            )

        name        = tokens[1].value
        song_indent = indent
        self._consume()

        tempo    = None
        time_sig = None
        tracks   = []

        while self._peek():
            cur_indent, cur_tokens, cur_line_num = self._peek()
            if cur_indent <= song_indent:
                break
            kw = cur_tokens[0]
            if kw.type == KEYWORD and kw.value == 'tempo':
                tempo = self._parse_tempo()
            elif kw.type == KEYWORD and kw.value == 'time':
                time_sig = self._parse_time()
            elif kw.type == KEYWORD and kw.value == 'track':
                tracks.append(self._parse_track())
            else:
                raise ParseError(
                    f"ParseError on line {cur_line_num}: Unexpected '{kw.value}' in song body. "
                    f"Expected 'tempo:', 'time:', or 'track'."
                )

        if tempo is None:
            raise ParseError(f"ParseError: Song '{name}' is missing a 'tempo:' declaration.")
        if time_sig is None:
            raise ParseError(f"ParseError: Song '{name}' is missing a 'time:' declaration.")
        if not tracks:
            raise ParseError(f"ParseError: Song '{name}' has no tracks defined.")
        if len(tracks) > 4:
            raise ParseError(
                f"ParseError: Song '{name}' has {len(tracks)} tracks. Maximum allowed is 4."
            )

        return Song(name=name, tempo=tempo, time_sig=time_sig, tracks=tracks, line=line_num)

    def _parse_tempo(self) -> int:
        indent, tokens, line_num = self._consume()
        if len(tokens) < 3 or tokens[1].type != COLON or tokens[2].type != NUMBER:
            raw = ' '.join(t.value for t in tokens)
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'tempo: <number>'. Got: '{raw}'"
            )
        tempo = int(tokens[2].value)
        if tempo <= 0:
            raise ParseError(
                f"ParseError on line {line_num}: Tempo must be a positive integer. Got: {tempo}"
            )
        return tempo

    def _parse_time(self) -> str:
        indent, tokens, line_num = self._consume()
        if len(tokens) < 3 or tokens[1].type != COLON or tokens[2].type != TIME_SIG:
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'time: <beats>/<division>' (e.g., 4/4, 3/4)."
            )
        return tokens[2].value

    def _parse_track(self) -> Track:
        indent, tokens, line_num = self._consume()
        if len(tokens) < 3 or tokens[1].type != STRING or tokens[2].type != COLON:
            raw = ' '.join(t.value for t in tokens)
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'track \"name\":'. Got: '{raw}'"
            )
        name         = tokens[1].value
        track_indent = indent
        body         = []

        while self._peek():
            cur_indent, cur_tokens, cur_line_num = self._peek()
            if cur_indent <= track_indent:
                break
            body.append(self._parse_body_item())

        return Track(name=name, body=body, line=line_num)

    def _parse_body_item(self):
        indent, tokens, line_num = self._peek()
        first = tokens[0]
        if first.type == PITCH:
            return self._parse_note()
        elif first.type == KEYWORD and first.value == 'rest':
            return self._parse_rest()
        elif first.type == KEYWORD and first.value == 'repeat':
            return self._parse_repeat()
        else:
            raise ParseError(
                f"ParseError on line {line_num}: Expected a note (e.g., C4 quarter), "
                f"'rest <duration>', or 'repeat <N>:'. Got: '{first.value}'."
            )

    def _parse_note(self) -> Note:
        indent, tokens, line_num = self._consume()
        if len(tokens) < 2 or tokens[1].type != DURATION:
            raw = ' '.join(t.value for t in tokens)
            raise ParseError(
                f"ParseError on line {line_num}: Expected '<pitch> <duration>' "
                f"(e.g., C4 quarter). Got: '{raw}'."
            )

        tie = False
        if len(tokens) > 2:
            if len(tokens) == 3 and tokens[2].type == KEYWORD and tokens[2].value == 'tie':
                tie = True
            else:
                raw = ' '.join(t.value for t in tokens)
                raise ParseError(
                    f"ParseError on line {line_num}: Unexpected extra tokens in note. Got: '{raw}'. "
                    f"Only optional extra token allowed is 'tie'."
                )

        return Note(pitch=tokens[0].value, duration=tokens[1].value, line=line_num, tie=tie)

    def _parse_rest(self) -> Rest:
        indent, tokens, line_num = self._consume()
        if len(tokens) < 2 or tokens[1].type != DURATION:
            raw = ' '.join(t.value for t in tokens)
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'rest <duration>'. Got: '{raw}'."
            )
        return Rest(duration=tokens[1].value, line=line_num)

    def _parse_repeat(self) -> Repeat:
        indent, tokens, line_num = self._peek()
        if len(tokens) < 3 or tokens[1].type != NUMBER or tokens[2].type != COLON:
            raw = ' '.join(t.value for t in tokens)
            raise ParseError(
                f"ParseError on line {line_num}: Expected 'repeat <N>:' where N ≥ 1. Got: '{raw}'."
            )
        count         = int(tokens[1].value)
        repeat_indent = indent
        self._consume()

        if count < 1:
            raise ParseError(
                f"ParseError on line {line_num}: Repeat count must be at least 1. Got: {count}"
            )

        body = []
        while self._peek():
            cur_indent, cur_tokens, cur_line_num = self._peek()
            if cur_indent <= repeat_indent:
                break
            body.append(self._parse_body_item())

        if not body:
            raise ParseError(f"ParseError on line {line_num}: Repeat block is empty.")

        return Repeat(count=count, body=body, line=line_num)
