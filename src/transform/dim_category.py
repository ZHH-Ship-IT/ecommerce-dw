import logging
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def transform_categories(raw_categories: list[dict]) -> list[dict]:
    """Assign surrogate keys, map parent FKs, and build materialized path."""
    if not raw_categories:
        return []

    # Assign sequential surrogate keys
    sk_map: dict[int, int] = {}
    rows = []
    for i, cat in enumerate(raw_categories, start=1):
        sk_map[cat["category_bk"]] = i

    for cat in raw_categories:
        parent_sk = sk_map.get(cat["parent_category_bk"]) if cat["parent_category_bk"] else None

        # Build materialized path by walking up the parent chain
        path_parts = [cat["category_name"]]
        parent_bk = cat["parent_category_bk"]
        while parent_bk:
            found = next((c for c in raw_categories if c["category_bk"] == parent_bk), None)
            if not found:
                break
            path_parts.insert(0, found["category_name"])
            parent_bk = found["parent_category_bk"]

        rows.append({
            "category_sk": sk_map[cat["category_bk"]],
            "category_bk": cat["category_bk"],
            "category_name": cat["category_name"],
            "parent_category_sk": parent_sk,
            "level": cat["level"],
            "path": " / ".join(path_parts),
            "created_at": datetime.now(UTC),
            "updated_at": datetime.now(UTC),
        })

    logger.info("Transformed %d categories", len(rows))
    return rows
