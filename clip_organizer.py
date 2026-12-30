#!/usr/bin/env python3
"""Scan a folder of video files and optionally rename them in sequence.

Default behaviour is a report plus a dry-run rename plan: nothing on disk
changes until you pass both --rename and --apply. Existing files are never
overwritten; a target name that is already taken is skipped and reported.
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm"}


@dataclass
class VideoFile:
    path: Path
    size_bytes: int

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def extension(self) -> str:
        return self.path.suffix.lower()

    @property
    def size_mb(self) -> float:
        return self.size_bytes / (1024 * 1024)


def scan_videos(folder: Path) -> list[VideoFile]:
    """Return video files directly inside *folder*, sorted by name."""
    videos = []
    for entry in sorted(folder.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_file() and entry.suffix.lower() in VIDEO_EXTENSIONS:
            videos.append(VideoFile(path=entry, size_bytes=entry.stat().st_size))
    return videos


def print_report(videos: list[VideoFile]) -> None:
    if not videos:
        print("No video files found.")
        return
    print(f"{'Name':<40} {'Ext':<8} {'Size (MB)':>10}")
    print("-" * 60)
    for video in videos:
        print(f"{video.name:<40} {video.extension:<8} {video.size_mb:>10.2f}")
    total_mb = sum(v.size_mb for v in videos)
    print("-" * 60)
    print(f"{len(videos)} video file(s), {total_mb:.2f} MB total")


def plan_renames(videos: list[VideoFile], prefix: str = "clip") -> list[tuple[Path, Path]]:
    """Build (source, target) pairs: clip_1.ext, clip_2.ext, ... in scan order.

    Files already carrying their target name are left out of the plan.
    """
    plan = []
    for index, video in enumerate(videos, start=1):
        target = video.path.with_name(f"{prefix}_{index}{video.extension}")
        if target != video.path:
            plan.append((video.path, target))
    return plan


def apply_renames(plan: list[tuple[Path, Path]]) -> tuple[list[tuple[Path, Path]], list[tuple[Path, Path]]]:
    """Rename files, never overwriting. Returns (renamed, skipped).

    Two-phase rename via temporary names so that swaps such as
    clip_2 -> clip_1 while clip_1 -> clip_3 do not clash. A target that
    exists and is not itself being renamed away is a conflict: that file
    is skipped and reported.
    """
    sources = {source for source, _ in plan}
    renamed: list[tuple[Path, Path]] = []
    skipped: list[tuple[Path, Path]] = []

    ready = []
    for source, target in plan:
        if target.exists() and target not in sources:
            skipped.append((source, target))
        else:
            ready.append((source, target))

    # Phase 1: move every ready file to a unique temporary name.
    temp_pairs = []
    for i, (source, target) in enumerate(ready):
        temp = source.with_name(f".clip_organizer_tmp_{i}{source.suffix}")
        while temp.exists():
            temp = temp.with_name(temp.name + "_")
        source.rename(temp)
        temp_pairs.append((temp, source, target))

    # Phase 2: move temporaries to their final names.
    for temp, source, target in temp_pairs:
        if target.exists():
            # Should not happen after phase 1, but never overwrite.
            temp.rename(source)
            skipped.append((source, target))
        else:
            temp.rename(target)
            renamed.append((source, target))

    return renamed, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Report video files in a folder and optionally rename "
        "them to clip_1, clip_2, ... in sequence."
    )
    parser.add_argument("folder", help="Folder containing the video files")
    parser.add_argument(
        "--rename",
        action="store_true",
        help="Show a rename plan (clip_1, clip_2, ...). Dry-run unless --apply is also given.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually perform the renames (only meaningful with --rename).",
    )
    parser.add_argument(
        "--prefix",
        default="clip",
        help="Name prefix for renamed files (default: clip)",
    )
    args = parser.parse_args(argv)

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"Error: '{folder}' is not a folder.", file=sys.stderr)
        return 1

    videos = scan_videos(folder)
    print_report(videos)

    if args.apply and not args.rename:
        print("\nNote: --apply without --rename does nothing; no files changed.")
        return 0

    if not args.rename:
        return 0

    plan = plan_renames(videos, prefix=args.prefix)
    if not plan:
        print("\nNothing to rename: files already follow the sequence.")
        return 0

    if not args.apply:
        print("\nRename plan (dry-run, nothing changed). Add --apply to rename:")
        for source, target in plan:
            note = ""
            if target.exists() and target not in {s for s, _ in plan}:
                note = "  [conflict: target exists, will be skipped]"
            print(f"  {source.name} -> {target.name}{note}")
        return 0

    renamed, skipped = apply_renames(plan)
    print(f"\nRenamed {len(renamed)} file(s):")
    for source, target in renamed:
        print(f"  {source.name} -> {target.name}")
    if skipped:
        print(f"Skipped {len(skipped)} file(s) (target already exists, not overwritten):")
        for source, target in skipped:
            print(f"  {source.name} -> {target.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
