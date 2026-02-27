import re
from dataclasses import dataclass

from .errors import ParseError

KEYWORDS  = {'song', 'track', 'repeat', 'rest', 'tempo', 'time', 'tie'}
DURATIONS = {'whole', 'half', 'quarter', 'eighth', 'sixteenth'}

PITCH_RE    = re.compile(r'^[A-G][#b]?[0-8]$')
TIME_SIG_RE = re.compile(r'^\d+/\d+$')
WORD_RE     = re.compile(r'[A-Za-z][A-Za-z0-9#b/]*|\d+(?:/\d+)?')
# Matches a comment-starting '#' that is NOT a sharp in a pitch name.
# A sharp '#' is always immediately preceded by a pitch letter (A–G).
_COMMENT_RE = re.compile(r'(?<![A-G])#')

KEYWORD  = 'KEYWORD'
DURATION = 'DURATION'
PITCH    = 'PITCH'
NUMBER   = 'NUMBER'
TIME_SIG = 'TIME_SIG'
STRING   = 'STRING'
COLON    = 'COLON'
NEWLINE  = 'NEWLINE'
EOF      = 'EOF'


@dataclass
class Token:
    type:   str
    value:  str
    line:   int
    indent: int = 0


class Lexer:
    def tokenize(self, source: str) -> list:
        tokens = []
        raw_lines = source.splitlines()

        for line_num, raw_line in enumerate(raw_lines, start=1):
            # Strip inline comments — but don't strip '#' that is part of a
            # sharp pitch (e.g. F#4).  A comment '#' is never directly preceded
            # by a pitch letter (A–G), so the negative lookbehind is safe.
            m = _COMMENT_RE.search(raw_line)
            if m:
                raw_line = raw_line[:m.start()]

            if not raw_line.strip():
                continue

            indent  = len(raw_line) - len(raw_line.lstrip(' '))
            content = raw_line.strip()

            tokens.extend(self._tokenize_line(content, line_num, indent))
            tokens.append(Token(NEWLINE, '\n', line_num, indent))

        tokens.append(Token(EOF, '', len(raw_lines) + 1, 0))
        return tokens

    def _tokenize_line(self, content: str, line_num: int, indent: int) -> list:
        tokens = []
        i = 0
        while i < len(content):
            if content[i] == ' ':
                i += 1
                continue

            if content[i] == '"':
                end = content.find('"', i + 1)
                if end == -1:
                    raise ParseError(
                        f"ParseError on line {line_num}: Unterminated string literal."
                    )
                tokens.append(Token(STRING, content[i + 1:end], line_num, indent))
                i = end + 1
                continue

            if content[i] == ':':
                tokens.append(Token(COLON, ':', line_num, indent))
                i += 1
                continue

            m = WORD_RE.match(content, i)
            if m:
                word = m.group(0)
                if TIME_SIG_RE.match(word):
                    tok_type = TIME_SIG
                elif word in KEYWORDS:
                    tok_type = KEYWORD
                elif word in DURATIONS:
                    tok_type = DURATION
                elif PITCH_RE.match(word):
                    tok_type = PITCH
                elif word.isdigit():
                    tok_type = NUMBER
                else:
                    raise ParseError(
                        f"ParseError on line {line_num}: Unknown token '{word}'. "
                        f"Pitches look like C4, D#3, Bb5. "
                        f"Durations are: whole, half, quarter, eighth, sixteenth."
                    )
                tokens.append(Token(tok_type, word, line_num, indent))
                i = m.end()
                continue

            raise ParseError(
                f"ParseError on line {line_num}: Unexpected character '{content[i]}'."
            )

        return tokens
