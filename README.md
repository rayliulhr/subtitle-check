# Subtitle Check

A translated caption can read perfectly and still appear a quarter of a second late. This offline Python tool compares every cue ID, start time and end time against the original SRT file. It also offers an optional cleanup pass for short captions in seven languages.

This is a public adaptation of a podcast subtitling workflow. The examples use invented dialogue. The implementation and tests were developed with AI assistance.

## Try a timing check

Use Python 3.9 or newer. The tool runs with the standard library and keeps both files on your computer.

```sh
python3 subtitle_check.py check examples/source.en.srt examples/translation.zh.srt
python3 subtitle_check.py check examples/source.en.srt examples/drift.zh.srt
```

The first pair matches. In the second pair the end of cue 2 moved by 250 milliseconds. The command prints the difference without printing the dialogue.

```text
cue 2: start +0 ms, end +250 ms
```

A match returns exit code 0. Differences return 1. Invalid files and usage errors return 2. The check compares cues in file order. If a translation intentionally merges or splits cues, review the differences manually. Matching times say nothing about translation quality.

## Tidy caption endings

```sh
python3 subtitle_check.py clean examples/translation.zh.srt edited.srt --lang zh
python3 subtitle_check.py check examples/source.en.srt edited.srt
python3 -m unittest -v
```

The first caption changes from “屋里安静了下来。” to “屋里安静了下来”. The question mark in cue 2 and the ellipsis in cue 3 remain. The command requires a fresh output filename.

Choose Chinese (zh), Japanese (ja), Korean (ko), Arabic (ar), Hindi (hi), Indonesian (id) or English (en). The setting selects a small set of final full stops. The tool only examines the last line of each cue. It preserves timestamps, line endings and a UTF-8 byte order mark if present. The default limit is 44 Unicode code points after trimming spaces and simple italic, bold and underline tags. Change it with `--max-chars`.

Review the edited copy before release. A period can belong to an abbreviation or a name. The cleaner handles common dotted initials but cannot recognize every exception.

## Input conventions

Use UTF-8 SRT files with increasing numeric IDs, comma-separated milliseconds, blank lines between cues and nondecreasing start times. Overlapping captions are allowed. A literal timing arrow in dialogue is rejected because it may indicate a missing separator.
