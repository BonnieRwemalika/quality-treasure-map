"""Dimension 2: Peer Comparison Score.

Compares each provider's HCPCS billing against a reference code set
built from the peer cohort. Three metrics: code coverage (40%),
category coverage (30%), volume concordance (30%).
"""

from collections import Counter
from pipeline.utilization_common import (
    classify_hcpcs,
    get_provider_total_services,
    HCPCS_CATEGORIES,
)


def build_reference_set(
    cohort: dict[str, list[dict]], min_prevalence: float = 0.05
) -> set[str]:
    code_provider_counts: Counter = Counter()
    for npi, rows in cohort.items():
        codes = set(r["HCPCS_Cd"] for r in rows)
        for code in codes:
            code_provider_counts[code] += 1
    n_providers = len(cohort)
    return {
        code for code, count in code_provider_counts.items()
        if count / n_providers >= min_prevalence
    }


def _get_provider_codes(rows):
    return set(r["HCPCS_Cd"] for r in rows)


def _get_provider_categories(rows):
    return set(classify_hcpcs(r["HCPCS_Cd"]) for r in rows) - {"Other"}


def _compute_volume_rates(rows):
    total = get_provider_total_services(rows)
    if total == 0:
        return {}
    return {r["HCPCS_Cd"]: int(float(r["Tot_Srvcs"])) / total for r in rows}


def score_peer_comparison(cohort: dict[str, list[dict]]) -> dict[str, dict]:
    reference_set = build_reference_set(cohort, min_prevalence=0.05)
    if not reference_set:
        return {npi: _empty_result() for npi in cohort}

    n_categories = len(HCPCS_CATEGORIES)

    # Peer median rates for volume concordance
    all_rates: dict[str, list[float]] = {}
    for npi, rows in cohort.items():
        rates = _compute_volume_rates(rows)
        for code in reference_set:
            all_rates.setdefault(code, []).append(rates.get(code, 0.0))

    peer_medians: dict[str, float] = {}
    for code, rate_list in all_rates.items():
        s = sorted(rate_list)
        mid = len(s) // 2
        peer_medians[code] = s[mid] if len(s) % 2 == 1 else (s[mid-1] + s[mid]) / 2

    results = {}
    for npi, rows in cohort.items():
        provider_codes = _get_provider_codes(rows)
        provider_categories = _get_provider_categories(rows)
        provider_rates = _compute_volume_rates(rows)

        matched = provider_codes & reference_set
        code_coverage = len(matched) / len(reference_set) * 100

        category_coverage = len(provider_categories) / n_categories * 100

        deviations = []
        for code in matched:
            if code in peer_medians and peer_medians[code] > 0:
                dev = abs(provider_rates.get(code, 0.0) - peer_medians[code])
                deviations.append(dev)
        mean_dev = sum(deviations) / len(deviations) if deviations else 0.0
        volume_concordance = max(0.0, 100.0 - mean_dev * 100.0)

        score = code_coverage * 0.40 + category_coverage * 0.30 + volume_concordance * 0.30

        results[npi] = {
            "score": round(score, 1),
            "code_coverage": round(code_coverage, 1),
            "category_coverage": round(category_coverage, 1),
            "volume_concordance": round(volume_concordance, 1),
            "codes_matched": len(matched),
            "reference_set_size": len(reference_set),
            "categories_covered": len(provider_categories),
            "peer_cohort_size": len(cohort),
        }
    return results


def _empty_result():
    return {
        "score": 50.0, "code_coverage": 0.0, "category_coverage": 0.0,
        "volume_concordance": 50.0, "codes_matched": 0, "reference_set_size": 0,
        "categories_covered": 0, "peer_cohort_size": 0,
    }
