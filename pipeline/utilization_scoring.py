"""Orchestrator: runs all 4 utilization scorers and computes composites."""

import json
import logging

from pipeline.utilization_common import build_peer_cohort, detect_subspecialist
from pipeline.peer_comparison import score_peer_comparison
from pipeline.volume_adequacy import score_volume_adequacy
from pipeline.payer_diversity import score_payer_diversity
from pipeline.billing_quality import score_billing_quality
from pipeline.db import insert_utilization_score, get_entity_score

logger = logging.getLogger(__name__)

OVERALL_WEIGHTS = {
    "acog": 0.30,
    "peer_comparison": 0.20,
    "billing_quality": 0.20,
    "volume_adequacy": 0.15,
    "payer_diversity": 0.15,
}

UTIL_WEIGHTS = {
    "peer_comparison": 0.20,
    "billing_quality": 0.20,
    "volume_adequacy": 0.15,
    "payer_diversity": 0.15,
}


def _compute_utilization_composite(scores):
    active = {k: v for k, v in scores.items() if v is not None}
    if not active:
        return None
    weight_sum = sum(UTIL_WEIGHTS[k] for k in active)
    return round(sum(v * UTIL_WEIGHTS[k] / weight_sum for k, v in active.items()), 1)


def _compute_overall_composite(acog_score, util_scores):
    parts = {"acog": acog_score}
    parts.update(util_scores)
    active = {k: v for k, v in parts.items() if v is not None}
    if not active:
        return None
    weight_sum = sum(OVERALL_WEIGHTS[k] for k in active)
    return round(sum(v * OVERALL_WEIGHTS[k] / weight_sum for k, v in active.items()), 1)


def score_all_utilization(conn, billing_data, nppes_data, state="MA"):
    cohort = build_peer_cohort(billing_data, min_services=100)
    if not cohort:
        logger.warning("No providers met minimum volume threshold.")
        return 0

    nppes_npis = {p["npi"] for p in nppes_data}

    peer_results = score_peer_comparison(cohort)
    volume_results = score_volume_adequacy(cohort)
    payer_results = score_payer_diversity(cohort, nppes_npis)
    billing_results = score_billing_quality(cohort)

    names = {}
    for row in billing_data:
        npi = row["Rndrng_NPI"]
        if npi not in names:
            last = row.get("Rndrng_Prvdr_Last_Org_Name", "")
            first = row.get("Rndrng_Prvdr_First_Name", "")
            names[npi] = f"{first} {last}".strip() or npi

    count = 0
    for npi in cohort:
        is_sub, sub_name = detect_subspecialist(npi, nppes_data)
        taxonomy = next(
            (p.get("taxonomy_code", "") for p in nppes_data if p["npi"] == npi), ""
        )

        peer = peer_results.get(npi, {})
        volume = volume_results.get(npi, {})
        payer = payer_results.get(npi, {})
        billing = billing_results.get(npi, {})

        util_scores = {
            "peer_comparison": peer.get("score"),
            "volume_adequacy": volume.get("score"),
            "payer_diversity": payer.get("score"),
            "billing_quality": billing.get("score"),
        }

        util_composite = _compute_utilization_composite(util_scores)

        acog_entity = get_entity_score(conn, npi)
        acog_composite = (
            acog_entity["composite_score"]
            if acog_entity and acog_entity.get("composite_score") is not None
            else None
        )

        overall = _compute_overall_composite(acog_composite, util_scores)

        detail = {
            "peer_comparison": peer,
            "volume_adequacy": volume,
            "payer_diversity": payer,
            "billing_quality": billing,
        }

        insert_utilization_score(conn, {
            "npi": npi,
            "provider_name": names.get(npi, npi),
            "taxonomy_code": taxonomy,
            "is_subspecialist": is_sub,
            "state": state,
            "peer_comparison_score": util_scores["peer_comparison"],
            "volume_adequacy_score": util_scores["volume_adequacy"],
            "payer_diversity_score": util_scores["payer_diversity"],
            "billing_quality_score": util_scores["billing_quality"],
            "utilization_composite": util_composite,
            "acog_composite": acog_composite,
            "overall_composite": overall,
            "detail_json": json.dumps(detail),
        })
        count += 1

    return count
