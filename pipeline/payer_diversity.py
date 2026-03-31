"""Dimension 4: Payer Diversity Score.

Measures Medicare/Medicaid cross-payer presence using NPPES registry
as a proxy for Medicaid participation.
"""

from pipeline.utilization_common import classify_hcpcs, HCPCS_CATEGORIES


def _count_medicare_categories(rows):
    cats = set()
    for r in rows:
        cat = classify_hcpcs(r["HCPCS_Cd"])
        if cat != "Other":
            cats.add(cat)
    return len(cats)


def score_payer_diversity(
    cohort: dict[str, list[dict]],
    nppes_npis: set[str],
) -> dict[str, dict]:
    n_categories = len(HCPCS_CATEGORIES)

    overlaps = []
    for npi, rows in cohort.items():
        if npi in nppes_npis:
            cat_count = _count_medicare_categories(rows)
            overlaps.append(cat_count / n_categories)

    if overlaps:
        sorted_overlaps = sorted(overlaps)
        p90_idx = min(int(len(sorted_overlaps) * 0.90), len(sorted_overlaps) - 1)
        peer_p90 = sorted_overlaps[p90_idx]
    else:
        peer_p90 = 0.70

    if peer_p90 < 0.10:
        peer_p90 = 0.10

    results = {}
    for npi, rows in cohort.items():
        if npi in nppes_npis:
            cat_count = _count_medicare_categories(rows)
            category_overlap = cat_count / n_categories
            score = min(category_overlap / peer_p90, 1.0) * 100.0
            results[npi] = {
                "score": round(score, 1),
                "is_single_payer": False,
                "single_payer_type": None,
                "category_overlap": round(category_overlap, 3),
                "categories_count": cat_count,
                "peer_p90": round(peer_p90, 3),
            }
        else:
            results[npi] = {
                "score": 50.0,
                "is_single_payer": True,
                "single_payer_type": "medicare",
                "category_overlap": 0.0,
                "categories_count": 0,
                "peer_p90": round(peer_p90, 3),
            }
    return results
