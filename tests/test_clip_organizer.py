"""Tests for clip_organizer using dummy files in a temp folder."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from clip_organizer import apply_renames, main, plan_renames, scan_videos


class ClipOrganizerTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def make(self, name: str, content: bytes = b"x" * 1024) -> Path:
        path = self.folder / name
        path.write_bytes(content)
        return path

    def names(self) -> list[str]:
        return sorted(p.name for p in self.folder.iterdir())

    def test_scan_finds_only_videos_sorted(self):
        self.make("b_scene.MP4")
        self.make("a_intro.mov")
        self.make("notes.txt")
        self.make("cover.jpg")
        videos = scan_videos(self.folder)
        self.assertEqual([v.name for v in videos], ["a_intro.mov", "b_scene.MP4"])
        self.assertEqual(videos[1].extension, ".mp4")
        self.assertAlmostEqual(videos[0].size_mb, 1024 / (1024 * 1024))

    def test_dry_run_changes_nothing(self):
        self.make("z_last.mkv")
        self.make("a_first.mp4")
        out = io.StringIO()
        with redirect_stdout(out):
            code = main([str(self.folder), "--rename"])
        self.assertEqual(code, 0)
        self.assertIn("dry-run", out.getvalue())
        self.assertIn("a_first.mp4 -> clip_1.mp4", out.getvalue())
        self.assertEqual(self.names(), ["a_first.mp4", "z_last.mkv"])

    def test_apply_renames_in_sequence(self):
        self.make("z_last.mkv", b"z")
        self.make("a_first.mp4", b"a")
        self.make("m_mid.webm", b"m")
        with redirect_stdout(io.StringIO()):
            code = main([str(self.folder), "--rename", "--apply"])
        self.assertEqual(code, 0)
        self.assertEqual(self.names(), ["clip_1.mp4", "clip_2.webm", "clip_3.mkv"])
        self.assertEqual((self.folder / "clip_1.mp4").read_bytes(), b"a")
        self.assertEqual((self.folder / "clip_3.mkv").read_bytes(), b"z")

    def test_conflict_is_skipped_never_overwritten(self):
        # clip_1.mp4 already exists but is not part of the rename plan
        # because it already has its sequence name... make a real conflict:
        # a.mp4 wants clip_1.mp4, but clip_1.mp4 sorts first and keeps its
        # name, so b.mp4 wants clip_2.mp4 which is free. Instead force a
        # conflict through apply_renames directly.
        self.make("keep.mp4", b"original")
        source = self.make("move.mp4", b"new")
        renamed, skipped = apply_renames([(source, self.folder / "keep.mp4")])
        self.assertEqual(renamed, [])
        self.assertEqual(len(skipped), 1)
        self.assertEqual((self.folder / "keep.mp4").read_bytes(), b"original")
        self.assertTrue(source.exists())

    def test_swap_names_do_not_clash(self):
        self.make("clip_1.mp4", b"one")
        self.make("clip_2.mp4", b"two")
        # Reverse plan: clip_1 -> clip_2 and clip_2 -> clip_1.
        plan = [
            (self.folder / "clip_1.mp4", self.folder / "clip_2.mp4"),
            (self.folder / "clip_2.mp4", self.folder / "clip_1.mp4"),
        ]
        renamed, skipped = apply_renames(plan)
        self.assertEqual(len(renamed), 2)
        self.assertEqual(skipped, [])
        self.assertEqual((self.folder / "clip_1.mp4").read_bytes(), b"two")
        self.assertEqual((self.folder / "clip_2.mp4").read_bytes(), b"one")

    def test_already_sequenced_files_untouched(self):
        self.make("clip_1.mp4")
        self.make("clip_2.mp4")
        plan = plan_renames(scan_videos(self.folder))
        self.assertEqual(plan, [])

    def test_missing_folder_returns_error(self):
        code = main([str(self.folder / "does-not-exist")])
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
