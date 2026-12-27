"""Shared transport and validation for the two Open-AoE data sources."""

import json
import os
import time
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DATASET = "inclusionAI/OpenAoE-2000h"
DATA = Path(__file__).resolve().parents[1] / "data"
FETCH_ERRORS = (OSError, HTTPException, ValueError, OverflowError)


def request_json(url, *, attempts=3, timeout=10):
    request = Request(url, headers={
        "Accept": "application/json", "User-Agent": "ys-feng.github.io dataset statistics",
    })
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=timeout) as response:
                # A cached response must not reset the age of the statistics.
                age = max(0, int(response.headers.get("Age", "0")))
                fetched_at = datetime.now(timezone.utc) - timedelta(seconds=age)
                return json.load(response), fetched_at
        except FETCH_ERRORS as exc:
            if isinstance(exc, HTTPError) and exc.code < 500 and exc.code not in (408, 429):
                raise
            if attempt + 1 == attempts:
                raise
            time.sleep(2 ** attempt)


def verified_at(stats, platform):
    """Reject malformed snapshots before comparing their original timestamps."""
    fields = {"schemaVersion", "dataset", "updatedAt", "source"}
    if platform == "modelscope":
        numbers = {"downloads": 0, "rank": 1, "totalDatasets": 1}
    elif platform == "huggingface":
        fields.add("via")
        numbers = {"downloadsAllTime": 0}
    else:
        raise ValueError("Unknown statistics source")
    if (not isinstance(stats, dict) or set(stats) != fields | numbers.keys()
            or type(stats["schemaVersion"]) is not int or stats["schemaVersion"] != 1
            or stats["dataset"] != DATASET or not isinstance(stats["updatedAt"], str)
            or not isinstance(stats["source"], str)):
        raise ValueError("Unexpected dataset or schema")
    for name, minimum in numbers.items():
        if type(stats[name]) is not int or not minimum <= stats[name] <= 2**53 - 1:
            raise ValueError(f"Invalid {name}")
    if platform == "modelscope" and stats["rank"] > stats["totalDatasets"]:
        raise ValueError("Invalid dataset rank")
    if platform == "huggingface" and stats["via"] not in ("huggingface.co", "shields.io"):
        raise ValueError("Invalid download source")
    stamp = datetime.fromisoformat(stats["updatedAt"].replace("Z", "+00:00"))
    if stamp.tzinfo is None or stamp > datetime.now(timezone.utc) + timedelta(minutes=5):
        raise ValueError("Invalid verification time")
    return stamp


def write_stats(stats, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8")
    try:
        with temporary:
            json.dump(stats, temporary, indent=2)
            temporary.write("\n")
        os.chmod(temporary.name, 0o644)
        os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)
