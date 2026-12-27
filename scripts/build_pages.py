"""Build a fresh Pages directory and refresh each dataset independently."""

import json
import os
import shutil
from pathlib import Path

from . import update_huggingface_stats as huggingface
from . import update_modelscope_stats as modelscope
from .stats import FETCH_ERRORS, request_json, verified_at, write_stats

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://ys-feng.github.io"
STATIC = (
    "index.html", "styles.css", "main.js", "dataset-badges.js", "robots.txt",
    "photo.jpg", "favicon.png", "assets/modelscope.ico",
    "HKU_logo.jpg",  # Preserve the existing direct image URL.
)
PLATFORMS = {"modelscope": modelscope, "huggingface": huggingface}


def choose_snapshot(platform, provider, cache, *, refresh=True):
    """Compare verification times, never download counts or file timestamps."""
    candidates = []
    source = provider.RANKING_URL if platform == "modelscope" else provider.API_URL

    def consider(label, fetch):
        try:
            stats = fetch()
            stamp = verified_at(stats, platform)
            if stats["source"] != source:
                raise ValueError("Unexpected source URL")
            candidates.append((stamp, label, stats))
        except FETCH_ERRORS as exc:
            print(f"::warning::{platform} {label} unavailable ({type(exc).__name__})")

    consider("repository", lambda: json.loads(provider.OUTPUT.read_text(encoding="utf-8")))
    if refresh:
        if cache.is_file():
            consider("cache", lambda: json.loads(cache.read_text(encoding="utf-8")))
        consider("API", provider.collect_stats)
        # On an outage or cache miss the live snapshot may be newer.
        if not {"cache", "API"}.issubset(label for _, label, _ in candidates):
            url = f"{SITE}/data/{provider.OUTPUT.name}"
            consider("Pages", lambda: request_json(url, attempts=2)[0])
    if not candidates:
        raise ValueError(f"No verified {platform} statistics available")
    _, label, stats = max(candidates, key=lambda item: item[0])
    if refresh and label != "API":
        print(f"::warning::{platform} using {label} snapshot from {stats['updatedAt']}")
    return label, stats


def build(output, *, refresh=False):
    # Refuse to upload files left behind by another build.
    output.mkdir()
    for name in STATIC:
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)

    for platform, provider in PLATFORMS.items():
        cache = output.parent / "_verified" / provider.OUTPUT.name
        label, stats = choose_snapshot(platform, provider, cache, refresh=refresh)
        write_stats(stats, output / "data" / provider.OUTPUT.name)
        if refresh:
            write_stats(stats, cache)
        line = f"- {platform} — {label}, verified {stats['updatedAt']}"
        print(line)
        if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(summary, "a", encoding="utf-8") as report:
                print(line, file=report)


if __name__ == "__main__":
    build(ROOT / "_site", refresh=True)
