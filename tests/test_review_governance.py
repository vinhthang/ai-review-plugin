import os
import pytest
from review.governance import _resolve_spec_status, archive_review_artifact, update_index_catalog
from spec_checker import parse_specs_index_text


def test_archive_review_artifact_increments_version(tmp_path):
    repo_root = str(tmp_path)
    p1 = archive_review_artifact(repo_root, "test-feature", "spec", {"issues": []})
    p2 = archive_review_artifact(repo_root, "test-feature", "spec", {"issues": [{"severity": "P0"}]})
    assert os.path.basename(p1) == "spec-v1.json" and os.path.exists(p1)
    assert os.path.basename(p2) == "spec-v2.json" and os.path.exists(p2)


@pytest.mark.parametrize(
    "feature_id,row_id,spec_status,req_status,expected_status,spec_link,review_links,expected_col6",
    [
        (
            "feature-alpha",
            "`feature-alpha`",
            None,
            "Approved",
            "Approved",
            "[`spec.md`](./feature-alpha/spec.md)",
            ["./feature-alpha/reviews/spec-v1.json"],
            "[`spec.md`](./feature-alpha/spec.md) ([review](./feature-alpha/reviews/spec-v1.json))",
        ),
        (
            "2026-11-18-feat",
            "2026-11-18-feat",
            "Planning",
            "Approved",
            "Planning",
            "[spec](./2026-11-18-feat/spec.md)",
            ["./2026-11-18-feat/reviews/spec-v1.json", "./2026-11-18-feat/reviews/design-v1.json"],
            "[spec](./2026-11-18-feat/spec.md) ([review](./2026-11-18-feat/reviews/design-v1.json))",
        ),
    ],
)
def test_update_index_catalog(
    tmp_path, feature_id, row_id, spec_status, req_status, expected_status, spec_link, review_links, expected_col6
):
    repo_root = str(tmp_path)
    if spec_status is not None:
        pkg_dir = tmp_path / "docs" / "specs" / feature_id
        pkg_dir.mkdir(parents=True)
        (pkg_dir / "spec.md").write_text(f"# Feat\n\n- Feature ID: {feature_id}\n- Status: {spec_status}\n", encoding="utf-8")

    index_file = tmp_path / "docs" / "specs" / "INDEX.md"
    index_file.parent.mkdir(parents=True, exist_ok=True)
    index_file.write_text(
        "# Index\n"
        "| Feature ID | Title | Status | REQ IDs | ADR IDs | Specification |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
        f"| {row_id} | Title | In Progress | `REQ-001` | None | {spec_link} |\n",
        encoding="utf-8",
    )

    for link in review_links:
        assert update_index_catalog(repo_root, feature_id, req_status, link) is True

    updated = index_file.read_text(encoding="utf-8")
    assert f"| {row_id} | Title | {expected_status} | `REQ-001` | None | {expected_col6} |" in updated
    if len(review_links) > 1:
        assert review_links[0] not in updated
    records = parse_specs_index_text(updated)
    assert records[0]["status"] == expected_status
    assert records[0]["spec_path"] == f"./{feature_id}/spec.md"


def test_resolve_spec_status_rejects_dot_feature_id(tmp_path):
    specs_dir = tmp_path / "docs" / "specs"
    specs_dir.mkdir(parents=True)
    (specs_dir / "spec.md").write_text("# Stray\n\n- Status: Planning\n", encoding="utf-8")
    assert _resolve_spec_status(str(tmp_path), ".") is None
    assert _resolve_spec_status(str(tmp_path), "..") is None
