<div align="center">
  <img src="assets/aria-logo.webp" alt="ARIA on Demand" width="440">
</div>

# ARIA on Demand

A community-maintained video-on-demand playlist collection for movies and television series. Inspired by the playlist-first contribution model of [ARIA](https://github.com/aria-tv/aria).

This repository is **not a website**. Its JSON catalog and M3U files are the service's outputs. Every contributor edits one movie or series file; automation assembles the public playlist.

Only submit material that ARIA has permission to redistribute: original productions, explicitly licensed videos, or verified public-domain/open-license works. Public visibility of a video is not itself permission to redistribute it. The maintainers review authorization before merging.

## Playlists

| Playlist | Description |
| --- | --- |
| [ARIA on Demand](aria-on-demand.m3u) | All movies and television episodes |
| [Movies](playlists/movies.m3u) | Movies, grouped by their first genre |
| [TV Shows](playlists/tv-shows.m3u) | Episodes grouped by series; season and episode numbers in titles |
| [JSON catalog](catalog.json) | Metadata, artwork, movies, series, seasons, and episodes |

For a compatible media player, use the **Raw** link for the desired M3U file, not the GitHub HTML page. Direct MP4 and HLS (.m3u8) support depends on the player. The initial playlists are intentionally empty until approved entries are added.

## Adding a movie (no coding experience required)

1. Open [templates/movie.json](templates/movie.json) on GitHub and copy its contents.
2. Go into `content/movies/`. Choose **Add file → Create new file**.
3. Name the file after its lowercase ID, e.g. `your-movie-title.json`.
4. Paste the copied JSON and replace all template values. Set the correct release year, date, genres, duration, source URL, and distribution rights.
5. Choose **Commit changes**. For collaborative review, create a branch and open a pull request to `main`.
6. The GitHub Actions validation check runs. Once the changes are approved and merged, the playlist builder updates the JSON catalog and the three playlists.

To add a TV series, use [templates/series.json](templates/series.json) and place it in `content/series/`. Each season contains an `episodes` array. To add an episode, edit the series' existing JSON file instead of creating a second file with the same series ID.

**Keep JSON valid:** double quotes around text, commas between entries, no trailing commas, no comments. The filename must equal the ID plus `.json`. Do not change an existing ID unless you intend to create a different title identity.

## Required information

| Field | Meaning |
| --- | --- |
| `id` | Unique lowercase slug with hyphens, matching filename |
| `title`, `year` | Movie/series name and release year |
| `genres` | One or more genre strings |
| `added` | Date added, in YYYY-MM-DD format |
| `rights.basis` | `owned`, `licensed`, `public-domain`, or `open-license` |
| `rights.source` | Explanation/reference for distribution permission; public information only |
| `video.url` | Public, direct HTTPS media URL (required for movie or each episode) |
| `video.format` | `mp4` or `hls` |
| `durationMinutes` | Positive whole-number duration in minutes (movie/episode) |
| `seasons` | For a series, one or more seasons, each containing numbered episodes |
| `rating`, `description`, `poster`, `banner` | Optional metadata; blank strings are allowed |
| `featured` | Optional true/false flag for future compatible clients |
| `thumbnail` | Optional episode artwork HTTPS URL |

Use media and images from a host that permits redistribution and direct playback. Do not submit account-only streams, private URLs, passwords, access tokens, DRM workarounds, or content you are not authorized to share.

## Editing and removing entries

- Edit the matching JSON file to correct metadata, replace an authorized link, or add episodes.
- Delete an entry's JSON file to remove it from the generated catalog.
- Never edit the generated M3U files or `catalog.json` manually. They are overwritten by the build process.

## How friends contribute

- Repository owner: open **Settings → Collaborators** (or **Manage access**) and invite each trusted contributor's GitHub username. They can accept and create branches/pull requests.
- Without write access: contributors can fork the repository and submit pull requests, or open an **Issue** for a movie, series or broken link.
- Keep one title per JSON file to reduce merge conflicts.
- Review every contribution, especially distribution rights and public links, before merging. A successful build validates the file structure, not legal authorization or whether the media host actually plays.
- Don't share credentials, private storage links or tokens in commits, Issues or pull requests.

## Initial setup (repository owner)

1. Extract the starter ZIP on your computer. Its visible and hidden files belong at the **root** of the repository; don't upload the ZIP itself or put all files under an extra folder.
2. Open your local clone of [Yourhaze89/Aria-On-Demand](https://github.com/Yourhaze89/Aria-On-Demand). Copy the starter files into it, including the `.github` directory. Review any existing files before replacing them.
3. Commit, then push to the `main` branch. GitHub Desktop works, or use these commands from the local clone:

   ```sh
   git add .
   git commit -m "Set up ARIA on Demand playlist catalog"
   git push origin main
   ```

4. Open the repository's **Actions** tab and enable workflows if GitHub requests it. In **Settings → Actions → General**, permit the workflow to write contents if restricted by repository/organization settings. The workflow requests write permission only for the post-merge playlist publication job.
5. Check the first workflow run: **Validate and build VOD playlists**. The job validates JSON on pull requests and regenerates exports after changes land on main.
6. Share the Raw URLs for the M3U outputs from the repository. GitHub Pages is not needed.

If a branch protection rule or organization policy disallows a bot commit to main, leave protection enabled. Build the generated files locally using the command below and submit them in a reviewed PR instead; adjust the publish job to your approved review/deployment process. The normal workflow is intended for repositories that permit the bot's narrowly scoped output commit.

### Local build and validation

Requires Python 3.10+; no third-party packages or network requests.

```sh
python tools/build.py --check
python -m unittest discover -s tests -v
python tools/build.py
python tools/build.py --verify-generated
```

The builder rejects missing required fields, placeholder media URLs, invalid dates, duplicate IDs, seasons and episode numbers, malformed JSON, and non-HTTPS URLs. It never downloads or checks streams. Review actual playback separately with the authorized media host.

## Repository layout

```text
.github/                     Contribution issue forms, PR template, build workflow
assets/aria-logo.webp         Supplied ARIA on Demand brand artwork
content/movies/              One JSON file for each movie
content/series/              One JSON file for each TV series
templates/                   Copy-ready movie and series JSON templates
tools/build.py               Validates and generates outputs
tests/                       Builder tests
playlists/movies.m3u          Generated movie playlist
playlists/tv-shows.m3u        Generated series playlist
aria-on-demand.m3u           Generated combined playlist
catalog.json                 Generated full JSON catalog
README.md                    Setup & contributor guide
```

No backend, hosting plan, API keys, or website files are needed for this repository template.
