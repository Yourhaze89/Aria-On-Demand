import copy
import json
import tempfile
import unittest
from pathlib import Path
from tools.build import load_entries, m3u, outputs, validate_entry

# Test-only URLs; no network requests are made or playback attempted.
MOVIE = {
    "id": "test-movie", "title": "Test Movie", "year": 2026, "genres": ["Drama"],
    "added": "2026-12-30", "rights": {"basis": "owned", "source": "Test fixture only."},
    "durationMinutes": 90, "video": {"url": "https://test-media.aria-fixture.dev/movie.mp4", "format": "mp4"}
}
SERIES = {
    "id": "test-series", "title": "Test Series", "year": 2026, "genres": ["Family"],
    "added": "2026-12-30", "rights": {"basis": "owned", "source": "Test fixture only."},
    "seasons": [{"season": 2, "episodes": [
        {"episode": 2, "title": "Second", "durationMinutes": 20, "video": {"url": "https://test-media.aria-fixture.dev/second.mp4", "format": "mp4"}},
        {"episode": 1, "title": "First", "durationMinutes": 22, "video": {"url": "https://test-media.aria-fixture.dev/first.m3u8", "format": "hls"}}
    ]}]
}


class TestBuilder(unittest.TestCase):
    def test_movie_and_series_outputs(self):
        movie = validate_entry(MOVIE, "movie", "test-movie.json")
        series = validate_entry(SERIES, "series", "test-series.json")
        result = outputs([movie, series])
        self.assertIn('#EXTINF:5400', result["aria-on-demand.m3u"])
        self.assertIn('S02E01 - First', result["playlists/tv-shows.m3u"])
        self.assertLess(result["playlists/tv-shows.m3u"].index("S02E01"), result["playlists/tv-shows.m3u"].index("S02E02"))
        self.assertNotIn("Test Movie", result["playlists/tv-shows.m3u"])
        self.assertNotIn("Test Series", result["playlists/movies.m3u"])
        self.assertEqual(len(json.loads(result["catalog.json"])["items"]), 2)

    def test_empty_catalog(self):
        self.assertEqual(m3u([]), "#EXTM3U\n")

    def test_invalid_entry(self):
        cases = [
            ("year", "2026"),
            ("id", "Wrong_ID"),
            ("added", "2026-02-30"),
            ("genres", []),
            ("durationMinutes", 0),
            ("video", {"url": "https://YOUR-VIDEO-HOST/movie.mp4", "format": "mp4"}),
            ("video", {"url": "http://media.fixture.dev/movie.mp4", "format": "mp4"}),
            ("video", {"url": "https://user:pass@media.fixture.dev/movie.mp4", "format": "mp4"}),
            ("video", {"url": "https://media.fixture.dev/movie.m3u8", "format": "other"}),
            ("rights", {"basis": "owned", "source": "Describe why ARIA can use this."}),
        ]
        for key, value in cases:
            with self.subTest(field=key):
                entry = copy.deepcopy(MOVIE)
                entry[key] = value
                with self.assertRaises(ValueError):
                    validate_entry(entry, "movie", "test-movie.json")

    def test_duplicate_episode(self):
        entry = copy.deepcopy(SERIES)
        entry["seasons"][0]["episodes"].append(entry["seasons"][0]["episodes"][0])
        with self.assertRaisesRegex(ValueError, "duplicate episode"):
            validate_entry(entry, "series", "test-series.json")

    def test_duplicate_id_across_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "content/movies").mkdir(parents=True)
            (path / "content/series").mkdir(parents=True)
            second = copy.deepcopy(SERIES)
            second["id"] = MOVIE["id"]
            (path / "content/movies/test-movie.json").write_text(json.dumps(MOVIE))
            (path / "content/series/test-movie.json").write_text(json.dumps(second))
            with self.assertRaisesRegex(ValueError, "duplicate id"):
                load_entries(path)

    def test_json_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "content/movies").mkdir(parents=True)
            (path / "content/movies/bad.json").write_text('{"id":"bad","id":"duplicate"}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
                load_entries(path)


if __name__ == "__main__":
    unittest.main()
