# video-clip-organizer

A small command-line tool that scans a folder of video files, prints a
report (name, extension, size in MB), and can rename the files into a clean
sequence: `clip_1.mp4`, `clip_2.mp4`, `clip_3.mp4`, ...

Renaming is **dry-run by default** — you see the plan first, and nothing on
disk changes until you explicitly add `--apply`. Existing files are never
overwritten; if a target name is already taken, that file is skipped and
reported.

## Features

- Recognises `.mp4`, `.mov`, `.mkv`, and `.webm` files (case-insensitive)
- Report sorted by file name, with per-file size and a total
- Sequential renaming in scan order, keeping each file's extension
- Dry-run rename plan before anything changes
- Never overwrites: conflicts are skipped and reported
- Files already named `clip_1`, `clip_2`, ... are left untouched
- Optional custom prefix, e.g. `--prefix scene` gives `scene_1.mp4`, ...

## Requirements

- Python 3.10 or newer
- No third-party packages — standard library only

## Usage

Report only (no renaming):

```bash
python3 clip_organizer.py /path/to/videos
```

Show the rename plan without changing anything (dry-run):

```bash
python3 clip_organizer.py /path/to/videos --rename
```

Actually rename:

```bash
python3 clip_organizer.py /path/to/videos --rename --apply
```

Use a different prefix:

```bash
python3 clip_organizer.py /path/to/videos --rename --apply --prefix scene
```

Example output:

```text
Name                                     Ext        Size (MB)
------------------------------------------------------------
IMG_2041.mp4                             .mp4            84.20
IMG_2042.mp4                             .mp4           120.55
final-cut.mov                            .mov           310.02
------------------------------------------------------------
3 video file(s), 514.77 MB total

Rename plan (dry-run, nothing changed). Add --apply to rename:
  IMG_2041.mp4 -> clip_1.mp4
  IMG_2042.mp4 -> clip_2.mp4
  final-cut.mov -> clip_3.mov
```

## Limitations

- Only the given folder is scanned; subfolders are not entered.
- Files are ordered by name, so the sequence follows alphabetical order,
  not recording time or file content.
- Renaming changes file names only; video content is never read or modified.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

Author: [Rajshaw91](https://github.com/Rajshaw91)
