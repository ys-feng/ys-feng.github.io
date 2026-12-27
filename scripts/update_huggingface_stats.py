"""Refresh Hugging Face's cumulative dataset download count for the badges."""

import re
from urllib.parse import urlencode

if __package__:
    from .stats import DATA, DATASET, FETCH_ERRORS, request_json, write_stats
else:
    from stats import DATA, DATASET, FETCH_ERRORS, request_json, write_stats

API_URL = f"https://huggingface.co/api/datasets/{DATASET}?expand=downloadsAllTime"
SHIELDS_URL = "https://img.shields.io/badge/dynamic/json.json?" + urlencode({
    "url": API_URL, "query": "$.downloadsAllTime", "label": "HF total", "cacheSeconds": 300,
})
OUTPUT = DATA / "huggingface-openaoe.json"


def collect_stats(fetch=request_json):
    via = "huggingface.co"
    try:
        payload, fetched_at = fetch(API_URL)
        if not isinstance(payload, dict) or payload.get("id") != DATASET:
            raise ValueError("Unexpected Hugging Face dataset")
        total = payload.get("downloadsAllTime")
        if type(total) is not int or total < 0:
            raise ValueError("Missing or invalid Hugging Face all-time download count")
    except FETCH_ERRORS:
        # Shields exposes the same public API field where direct HF access fails.
        payload, fetched_at = fetch(SHIELDS_URL)
        message = payload.get("message") if isinstance(payload, dict) else None
        if not isinstance(message, str) or not re.fullmatch(r"[0-9]+", message):
            raise ValueError("Hugging Face cumulative downloads are unavailable")
        total = int(message)
        via = "shields.io"

    return {
        "schemaVersion": 1,
        "dataset": DATASET,
        "downloadsAllTime": total,
        "updatedAt": fetched_at.isoformat(timespec="seconds"),
        "source": API_URL,
        "via": via,
    }


if __name__ == "__main__":
    stats = collect_stats()
    write_stats(stats, OUTPUT)
    print(f"{DATASET}: {stats['downloadsAllTime']:,} all-time Hugging Face downloads ({stats['via']})")
