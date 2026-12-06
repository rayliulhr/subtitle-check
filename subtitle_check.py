"""Compare SRT cue timing and optionally tidy short caption endings offline."""

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

STOPS = {"zh": "。．.", "ja": "。．.", "ko": "。．.", "ar": ".",
         "hi": "।.", "id": ".", "en": "."}
STAMP = r"([0-9]{2,}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
TIMING = re.compile(STAMP + r"[ \t]+-->[ \t]+" + STAMP + r"(?:[ \t]+.*)?")
END = re.compile(r"([。．.।])((?:</(?:i|b|u)>)*[ \t]*)$", re.IGNORECASE)
BOM = "\ufeff"


@dataclass(frozen=True)
class Cue:
    number: int
    start: int
    end: int
    first_line: int
    after_line: int


def millis(fields):
    h, m, s, ms = map(int, fields)
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def parse(text):
    """Return indices into the original lines so output preserves the file layout."""
    if "\x00" in text:
        raise ValueError("unexpected NUL byte, use UTF-8 input")
    lines = text.removeprefix(BOM).splitlines()
    cues = []
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        if not re.fullmatch(r"[0-9]+", lines[i].strip()):
            raise ValueError(f"line {i+1}: expected a numeric cue ID")
        number = int(lines[i])
        if cues and number <= cues[-1].number:
            raise ValueError(f"line {i+1}: cue IDs must increase")
        timing = TIMING.fullmatch(lines[i+1].strip()) if i+1 < len(lines) else None
        if not timing:
            raise ValueError(f"cue {number}: expected HH:MM:SS,mmm --> HH:MM:SS,mmm")
        start, end = millis(timing.groups()[:4]), millis(timing.groups()[4:])
        if start >= end:
            raise ValueError(f"cue {number}: end must follow start")
        if cues and start < cues[-1].start:
            raise ValueError(f"cue {number}: start times must be in order")
        i += 2
        first = i
        while i < len(lines) and lines[i].strip():
            if "-->" in lines[i]:
                raise ValueError(f"line {i+1}: unexpected arrow, check for a missing blank line")
            i += 1
        if first == i:
            raise ValueError(f"cue {number}: missing caption text")
        cues.append(Cue(number, start, end, first, i))
    if not cues:
        raise ValueError("no cues found")
    return cues


def compare(source, translation):
    """Report timing and ID mismatches in file order without exposing caption text."""
    left, right = parse(source), parse(translation)
    issues = []
    if len(left) != len(right):
        issues.append(f"cue count differs ({len(left)} vs {len(right)})")
    for a, b in zip(left, right):
        if a.number != b.number:
            issues.append(f"expected cue {a.number}, found {b.number}")
        elif (a.start, a.end) != (b.start, b.end):
            issues.append(f"cue {a.number}: start {b.start-a.start:+d} ms, end {b.end-a.end:+d} ms")
    return issues


def trim_stop(line, lang, max_chars):
    """Keep expressive endings, very short punctuation-only cues and long lines."""
    body = line.rstrip("\r\n")
    visible = re.sub(r"</?(?:i|b|u)>", "", body, flags=re.IGNORECASE).strip()
    if len(visible) > max_chars or len(visible) < 2:
        return line
    match = END.search(body)
    if not match or match[1] not in STOPS[lang]:
        return line
    if visible[-2] in ".．。…।!?！？؟" or (match[1] == "." and re.search(r"\b(?:[A-Za-z]\.){2,}$", visible)):
        return line
    return line[:match.start()] + line[match.start()+1:]


def clean(text, lang, max_chars=44):
    if lang not in STOPS or max_chars <= 0:
        raise ValueError("choose a supported language and a positive character limit")
    lines = text.splitlines(keepends=True)
    for cue in parse(text):
        # Only touch the last line of a cue. A line break may split a sentence.
        last = cue.after_line - 1
        lines[last] = trim_stop(lines[last], lang, max_chars)
    result = "".join(lines)
    if compare(text, result):
        raise ValueError("cue structure changed during cleanup")
    return result


def read(path):
    return path.read_bytes().decode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    check = commands.add_parser("check", help="compare cue IDs and exact start and end times")
    check.add_argument("source", type=Path)
    check.add_argument("translation", type=Path)
    tidy = commands.add_parser("clean", help="remove selected final stops from short captions")
    tidy.add_argument("source", type=Path)
    tidy.add_argument("output", type=Path, help="new SRT file")
    tidy.add_argument("--lang", choices=sorted(STOPS), required=True)
    tidy.add_argument("--max-chars", type=int, default=44)
    args = parser.parse_args()
    try:
        source = read(args.source)
        if args.action == "check":
            issues = compare(source, read(args.translation))
            if issues:
                print("\n".join(issues))
                return 1
            print(f"All {len(parse(source))} cue IDs and time spans match.")
        else:
            result = clean(source, args.lang, args.max_chars)
            with args.output.open("xb") as output:
                output.write(result.encode("utf-8"))
            print(f"Wrote {len(parse(result))} cues. Removed {len(source)-len(result)} final stops.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
