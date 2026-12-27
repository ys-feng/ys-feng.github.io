"""Refresh public ModelScope statistics before deploying GitHub Pages."""

import time
from datetime import datetime, timezone
from urllib.parse import urlencode

if __package__:
    from .stats import DATA, DATASET, request_json, write_stats
else:
    from stats import DATA, DATASET, request_json, write_stats

API_URL = "https://www.modelscope.cn/openapi/v1/datasets"
RANKING_URL = "https://www.modelscope.cn/datasets?page=1&sort=downloads"
PAGE_SIZE = 50
MAX_PAGES = 20
OUTPUT = DATA / "modelscope-openaoe.json"


def request_page(page_number):
    query = urlencode({
        "sort": "downloads", "page_size": PAGE_SIZE, "page_number": page_number,
    })
    return request_json(f"{API_URL}?{query}")[0]


def collect_stats(fetch_page=request_page):
    deadline = time.monotonic() + 180
    seen = set()
    previous_downloads = float("inf")
    for page_number in range(1, MAX_PAGES + 1):
        if time.monotonic() > deadline:
            raise TimeoutError("ModelScope ranking refresh exceeded three minutes")
        payload = fetch_page(page_number)
        if not isinstance(payload, dict) or payload.get("success") is not True:
            raise ValueError("ModelScope did not return a successful response")
        data = payload.get("data")
        if not isinstance(data, dict):
            raise ValueError("Missing ModelScope dataset list")
        rows = data.get("datasets")
        total = data.get("total_count")
        offset = (page_number - 1) * PAGE_SIZE
        if (type(total) is not int or total <= offset
                or data.get("page_number") != page_number
                or data.get("page_size") != PAGE_SIZE
                or not isinstance(rows, list)
                or len(rows) != min(PAGE_SIZE, total - offset)):
            raise ValueError("Unexpected ModelScope pagination")

        match = None
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                raise ValueError("Invalid dataset record")
            dataset_id = row.get("id")
            downloads = row.get("downloads")
            if (not isinstance(dataset_id, str) or "/" not in dataset_id
                    or dataset_id in seen
                    or type(downloads) is not int or downloads < 0
                    or downloads > previous_downloads):
                raise ValueError("Dataset list is invalid, duplicated, or not sorted by downloads")
            seen.add(dataset_id)
            previous_downloads = downloads
            if dataset_id == DATASET:
                match = {"downloads": downloads, "rank": offset + index + 1}

        if match is not None:
            return {
                "schemaVersion": 1,
                "dataset": DATASET,
                **match,
                "totalDatasets": total,
                "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "source": RANKING_URL,
            }
        if offset + len(rows) >= total:
            break
    raise ValueError(f"{DATASET} not found in the first {len(seen)} ranked datasets")


if __name__ == "__main__":
    stats = collect_stats()
    write_stats(stats, OUTPUT)
    print(f"{DATASET}: {stats['downloads']:,} downloads, rank #{stats['rank']}")
