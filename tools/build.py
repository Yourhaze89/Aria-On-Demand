#!/usr/bin/env python3
"""Validate contributor JSON and create a catalog plus VOD playlists. No network calls."""
from __future__ import annotations
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def field_text(obj, name, *, optional=False):
    value = obj.get(name, "" if optional else None)
    require(isinstance(value, str), f"{name} must be text")
    require(optional or bool(value.strip()), f"{name} must not be empty")
    require(not any(ord(c) < 32 for c in value), f"{name} must be on one line")
    return value.strip()


def positive(obj, name, *, maximum=None):
    value = obj.get(name)
    require(type(value) is int and value >= 1, f"{name} must be a positive integer")
    require(maximum is None or value <= maximum, f"{name} must be at most {maximum}")
    return value


def https_url(value, name, *, optional=False):
    if optional and value == "":
        return value
    require(isinstance(value, str) and bool(value), f"{name}: HTTPS URL required")
    require(not any(c.isspace() or ord(c) < 32 for c in value), f"{name}: no whitespace in URL")
    try:
        parts = urlsplit(value)
        host = parts.hostname or ""
        require(parts.scheme == "https" and "." in host and not parts.username and not parts.password,
                f"{name}: use a direct public HTTPS URL, without embedded credentials")
        require(not (host == "example.com" or host.endswith((".example.com", ".example", ".invalid", ".test"))
                     or host == "example.org" or host == "example.net" or "your-video-host" in host.lower()),
                f"{name}: replace the template / placeholder URL")
        require(not parts.fragment, f"{name}: remove the URL fragment")
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from None
    return value


def video(obj):
    value = obj.get("video")
    require(isinstance(value, dict), "video must have url and format")
    url = https_url(value.get("url"), "video.url")
    fmt = value.get("format")
    require(fmt in ("mp4", "hls"), "video.format must be mp4 or hls")
    return {"url": url, "format": fmt}


def validate_entry(obj, kind, filename):
    require(isinstance(obj, dict), "entry must be a JSON object")
    ident = field_text(obj, "id")
    require(SLUG.fullmatch(ident) is not None, "id must be a lowercase hyphenated slug")
    require(filename == f"{ident}.json", "filename must match id followed by .json")
    title = field_text(obj, "title")
    year = positive(obj, "year", maximum=9999)
    require(year >= 1888, "year must be 1888 or later")
    genres = obj.get("genres")
    require(isinstance(genres, list) and bool(genres) and all(isinstance(g, str) and g.strip() and not any(ord(c) < 32 for c in g) for g in genres), "genres must be a non-empty list of text")
    require(len({g.strip().casefold() for g in genres}) == len(genres), "genres must not be duplicated")
    added = field_text(obj, "added")
    try:
        require(dt.date.fromisoformat(added).isoformat() == added, "added must be YYYY-MM-DD")
    except ValueError:
        raise ValueError("added must be a real date in YYYY-MM-DD format") from None
    featured = obj.get("featured", False)
    require(type(featured) is bool, "featured must be true or false")
    rights = obj.get("rights")
    require(isinstance(rights, dict), "rights must be provided")
    require(rights.get("basis") in ("owned", "licensed", "public-domain", "open-license"), "rights.basis must be owned, licensed, public-domain, or open-license")
    source = field_text(rights, "source")
    require(not source.lower().startswith("describe why"), "replace the rights.source template with authorization details")
    out = {
        "id": ident, "type": kind, "title": title, "year": year,
        "genres": [g.strip() for g in genres], "rating": field_text(obj, "rating", optional=True),
        "description": field_text(obj, "description", optional=True),
        "poster": https_url(field_text(obj, "poster", optional=True), "poster", optional=True),
        "banner": https_url(field_text(obj, "banner", optional=True), "banner", optional=True),
        "added": added, "featured": featured, "rights": {"basis": rights["basis"], "source": source}
    }
    if kind == "movie":
        out.update(durationMinutes=positive(obj, "durationMinutes"), video=video(obj))
    else:
        seasons = obj.get("seasons")
        require(isinstance(seasons, list) and len(seasons) > 0, "series must have at least one season")
        out["seasons"] = []
        seen = set()
        for season in seasons:
            require(isinstance(season, dict), "season must be an object")
            n = positive(season, "season")
            require(n not in seen, f"duplicate season {n}")
            seen.add(n)
            episodes = season.get("episodes")
            require(isinstance(episodes, list) and len(episodes) > 0, f"season {n} must have episodes")
            ep_seen = set()
            ep_out = []
            for ep in episodes:
                require(isinstance(ep, dict), "episode must be an object")
                num = positive(ep, "episode")
                require(num not in ep_seen, f"duplicate episode S{n}E{num}")
                ep_seen.add(num)
                ep_out.append({"episode": num, "title": field_text(ep, "title"),
                               "durationMinutes": positive(ep, "durationMinutes"),
                               "description": field_text(ep, "description", optional=True),
                               "thumbnail": https_url(field_text(ep, "thumbnail", optional=True), "thumbnail", optional=True),
                               "video": video(ep)})
            out["seasons"].append({"season": n, "episodes": sorted(ep_out, key=lambda e: e["episode"])})
        out["seasons"].sort(key=lambda s: s["season"])
    return out


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_entries(root):
    entries, errors, ids = [], [], set()
    for kind, folder in (("movie", "movies"), ("series", "series")):
        for path in sorted((root / "content" / folder).glob("*.json")):
            try:
                entry = validate_entry(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates), kind, path.name)
                require(entry["id"] not in ids, f"duplicate id across catalog: {entry['id']}")
                ids.add(entry["id"])
                entries.append(entry)
            except (ValueError, OSError) as error:
                errors.append(f"{path.relative_to(root)}: {error}")
    if errors:
        raise ValueError("\n".join(errors))
    return sorted(entries, key=lambda x: (x["title"].casefold(), x["id"]))


def attr(text):
    # Prevent malformed M3U attribute fields and line injection.
    return str(text).replace('"', "'").replace("\r", " ").replace("\n", " ")


def label(text):
    return str(text).replace("\r", " ").replace("\n", " ")


def m3u(entries):
    lines = ["#EXTM3U"]
    for item in entries:
        if item["type"] == "movie":
            records = [(item["id"], item["title"], item["durationMinutes"], item["poster"], "Movies | " + item["genres"][0], item["video"]["url"])]
        else:
            records = [
                (f"{item['id']}-s{s['season']:02d}e{ep['episode']:02d}",
                 f"{item['title']} • S{s['season']:02d}E{ep['episode']:02d} - {ep['title']}",
                 ep["durationMinutes"], ep["thumbnail"] or item["poster"], "TV Shows | " + item["title"], ep["video"]["url"])
                for s in item["seasons"] for ep in s["episodes"]
            ]
        for ident, title, minutes, poster, group, url in records:
            lines += [f'#EXTINF:{minutes * 60} tvg-id="{attr(ident)}" tvg-name="{attr(title)}" tvg-logo="{attr(poster)}" group-title="{attr(group)}",{label(title)}', url]
    return "\n".join(lines) + "\n"


def outputs(entries):
    movies = [x for x in entries if x["type"] == "movie"]
    series = [x for x in entries if x["type"] == "series"]
    return {
        "catalog.json": json.dumps({"schemaVersion": 1, "items": entries}, indent=2, ensure_ascii=False) + "\n",
        "aria-on-demand.m3u": m3u(entries),
        "playlists/movies.m3u": m3u(movies),
        "playlists/tv-shows.m3u": m3u(series),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="validate contributor files without writing outputs")
    parser.add_argument("--verify-generated", action="store_true", help="validate and verify all generated outputs are current")
    args = parser.parse_args()
    try:
        entries = load_entries(ROOT)
        result = outputs(entries)
        if args.verify_generated:
            stale = [name for name, content in result.items() if not (ROOT / name).exists() or (ROOT / name).read_text(encoding="utf-8") != content]
            require(not stale, "Generated files need rebuilding: " + ", ".join(stale))
        elif not args.check:
            for name, content in result.items():
                target = ROOT / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8", newline="\n")
        print(f"OK: {len(entries)} title(s); " + ("checked" if args.check or args.verify_generated else "playlists and catalog generated"))
        return 0
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
