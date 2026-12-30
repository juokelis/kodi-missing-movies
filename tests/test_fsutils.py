import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


def load_fsutils():
    xbmc = MagicMock()
    xbmc.Monitor.return_value.abortRequested.return_value = False

    xbmcvfs = MagicMock()

    def listdir(path):
        dirs, files = [], []
        for name in os.listdir(path):
            if os.path.isdir(os.path.join(path, name)):
                dirs.append(name)
            else:
                files.append(name)
        return dirs, files

    xbmcvfs.listdir.side_effect = listdir

    source = (
        Path(__file__).resolve().parents[1]
        / "resources/lib/fsutils.py"
    )

    spec = importlib.util.spec_from_file_location("fsutils", source)
    module = importlib.util.module_from_spec(spec)

    with patch.dict(sys.modules, {
        "xbmc": xbmc,
        "xbmcvfs": xbmcvfs,
    }):
        spec.loader.exec_module(module)

    return module


fsutils = load_fsutils()


class TestFsutils(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)

        self.root = Path(self.tempdir.name)
        (self.root / "movie.mp4").touch()
        (self.root / "series").mkdir()
        (self.root / "series" / "episode.mkv").touch()

    def test_join_empty_base(self):
        self.assertEqual(
            fsutils.join("", "movie.mp4"),
            "movie.mp4",
        )

    def test_join_absolute_path(self):
        self.assertEqual(
            fsutils.join("/media/movies", "movie.mp4"),
            "/media/movies/movie.mp4",
        )

    def test_join_vfs_url(self):
        self.assertEqual(
            fsutils.join("smb://server/share", "movie.mp4"),
            "smb://server/share/movie.mp4",
        )

    def test_listdir_accepts_python3_string(self):
        entries = set(fsutils.listdir(str(self.root)))

        self.assertEqual(entries, {
            fsutils.DirEntry("movie.mp4", False),
            fsutils.DirEntry("series", True),
        })

    def test_recursive_walk(self):
        entries = set(fsutils.walk(str(self.root)))

        self.assertEqual(entries, {
            fsutils.DirEntry("movie.mp4", False),
            fsutils.DirEntry("series", True),
            fsutils.DirEntry("series/episode.mkv", False),
        })

    def test_walk_respects_nomedia(self):
        (self.root / "series" / ".nomedia").touch()

        files = {
            entry.name
            for entry in fsutils.walk(str(self.root))
            if not entry.is_dir
        }

        self.assertEqual(files, {"movie.mp4"})


if __name__ == "__main__":
    unittest.main()
