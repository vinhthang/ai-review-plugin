"""Governance Stage: Semantic review archival and central cataloging."""
import os
import json
import re
from typing import Any

def archive_review_artifact(repo_root: str, feature_id: str, mode: str, review_data: dict[str, Any]) -> str:
    """Archive review artifact to docs/specs/<feature-id>/reviews/<mode>-v<N>.json."""
    pkg_reviews_dir = os.path.join(repo_root, "docs", "specs", feature_id, "reviews")
    os.makedirs(pkg_reviews_dir, exist_ok=True)

    # Calculate next version
    existing = os.listdir(pkg_reviews_dir)
    pattern = re.compile(rf"^{re.escape(mode)}-v(\d+)\.json$")
    versions = [int(m.group(1)) for f in existing if (m := pattern.match(f))]
    next_ver = max(versions, default=0) + 1

    dest_filename = f"{mode}-v{next_ver}.json"
    dest_path = os.path.join(pkg_reviews_dir, dest_filename)
    with open(dest_path, "w", encoding="utf-8") as f:
        json.dump(review_data, f, indent=2)

    return dest_path

_VALID_SPEC_STATUSES = {"Planning", "In-Progress", "In-Testing", "Verified", "Superseded", "Abandoned"}
_SPEC_STATUS_RE = re.compile(r"^[-*]\s+Status:\s*(.+)$", re.MULTILINE)
_REVIEW_SUFFIX_RE = re.compile(r"\s*\(\[review\]\([^)]*\)\)\s*$")


def _resolve_spec_status(repo_root: str, feature_id: str) -> str | None:
    if not feature_id or feature_id in {".", ".."} or ".." in feature_id or "/" in feature_id or "\\" in feature_id:
        return None
    spec_path = os.path.join(repo_root, "docs", "specs", feature_id, "spec.md")
    if not os.path.isfile(spec_path):
        return None
    with open(spec_path, "r", encoding="utf-8") as f:
        match = _SPEC_STATUS_RE.search(f.read())
    if not match:
        return None
    candidate = match.group(1).strip("` ").strip()
    return candidate if candidate in _VALID_SPEC_STATUSES else None


def update_index_catalog(repo_root: str, feature_id: str, status: str, review_link: str) -> bool:
    """Update docs/specs/INDEX.md with synchronized status and idempotent review link."""
    index_path = os.path.join(repo_root, "docs", "specs", "INDEX.md")
    if not os.path.isfile(index_path):
        return False

    with open(index_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Match row starting with bare or backticked feature_id
    pattern = re.compile(rf"^\|\s*`?{re.escape(feature_id)}`?\s*\|.*$", re.MULTILINE)
    match = pattern.search(content)
    if not match:
        return False

    row = match.group(0)
    trimmed = row.strip()
    raw_cols = re.split(r"(?<!\\)\|", trimmed[1:-1])
    cols = [col.strip() for col in raw_cols]
    if len(cols) >= 6:
        spec_status = _resolve_spec_status(repo_root, feature_id)
        cols[2] = spec_status if spec_status is not None else (status or cols[2])
        base_spec_cell = _REVIEW_SUFFIX_RE.sub("", cols[5]).strip()
        cols[5] = f"{base_spec_cell} ([review]({review_link}))" if review_link else base_spec_cell
        new_row = "| " + " | ".join(cols) + " |"
        content = content[:match.start()] + new_row + content[match.end():]
        with open(index_path, "w", encoding="utf-8") as f:
            f.write(content)
        return True

    return False
