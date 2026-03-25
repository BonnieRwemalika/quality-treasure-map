"""
Provider Scoring Module

Derives individual provider scores from the scores of their affiliated
facilities, using affiliation weights produced by the entity resolution
module.

Domain-level weighted average formula (per provider p, per domain d):

    provider_domain_score[d] =
        sum(facility_domain_score[d] * affiliation_weight[f])
        / sum(affiliation_weight[f]  for facilities that have domain d)

A composite score is then computed via :func:`pipeline.scoring.compute_composite_score`
using the standard :data:`pipeline.scoring.DOMAIN_WEIGHTS`.

Main entry point: :func:`compute_provider_scores`.
"""

from __future__ import annotations

from pipeline.models import DomainScore, EntityScore
from pipeline.scoring import DOMAIN_WEIGHTS, compute_composite_score


def compute_provider_scores(
    affiliations: list[dict],
    facility_scores: dict[str, EntityScore],
    provider_info: dict[str, dict],
) -> dict[str, EntityScore]:
    """
    Compute :class:`~pipeline.models.EntityScore` for each provider by
    aggregating the scores of all facilities the provider is affiliated with.

    Parameters
    ----------
    affiliations:
        List of affiliation dicts produced by
        :func:`pipeline.entity_resolution.resolve_affiliations`.
        Each dict must have keys ``provider_npi``, ``facility_ccn``, and
        ``affiliation_weight``.
    facility_scores:
        Mapping of facility CCN → :class:`~pipeline.models.EntityScore`.
        Only facilities present here contribute to provider scores.
    provider_info:
        Mapping of provider NPI → ``{"name": str, "state": str}``.
        Used to populate ``entity_name`` on the returned EntityScore.
        If a provider NPI is absent the NPI itself is used as the name.

    Returns
    -------
    dict[str, EntityScore]
        Mapping of provider NPI → EntityScore.  Providers with no matched
        facility scores are excluded.
    """
    # --- Group affiliations by provider_npi ---
    by_provider: dict[str, list[dict]] = {}
    for aff in affiliations:
        npi = aff["provider_npi"]
        by_provider.setdefault(npi, []).append(aff)

    results: dict[str, EntityScore] = {}

    for provider_npi, prov_affs in by_provider.items():
        # Collect (facility EntityScore, weight) pairs where facility is known
        scored_affs: list[tuple[EntityScore, float]] = []
        for aff in prov_affs:
            ccn = aff["facility_ccn"]
            fac_score = facility_scores.get(ccn)
            if fac_score is not None:
                scored_affs.append((fac_score, aff["affiliation_weight"]))

        if not scored_affs:
            continue  # No matched facility scores — exclude this provider

        # --- Domain-level weighted average ---
        # Accumulate weighted sum and weight sum per domain
        domain_weighted_sum: dict[str, float] = {}
        domain_weight_sum: dict[str, float] = {}

        for fac_score, weight in scored_affs:
            for domain, ds in fac_score.domain_scores.items():
                domain_weighted_sum[domain] = (
                    domain_weighted_sum.get(domain, 0.0) + ds.score * weight
                )
                domain_weight_sum[domain] = (
                    domain_weight_sum.get(domain, 0.0) + weight
                )

        # Build DomainScore objects for the provider
        provider_domain_scores: dict[str, DomainScore] = {}
        for domain, weighted_sum in domain_weighted_sum.items():
            w_sum = domain_weight_sum[domain]
            avg_score = weighted_sum / w_sum if w_sum > 0 else 0.0

            # Aggregate coverage / guideline counts (weighted average for pct;
            # sum for counts — use representative values from affiliations)
            cov_weighted_sum = 0.0
            cov_weight_sum = 0.0
            g_count = t1 = t2 = t3 = 0
            for fac_score, weight in scored_affs:
                ds = fac_score.domain_scores.get(domain)
                if ds is None:
                    continue
                cov_weighted_sum += ds.coverage_pct * weight
                cov_weight_sum += weight
                g_count += ds.guideline_count
                t1 += ds.t1_count
                t2 += ds.t2_count
                t3 += ds.t3_count

            avg_coverage = (
                cov_weighted_sum / cov_weight_sum if cov_weight_sum > 0 else 0.0
            )

            provider_domain_scores[domain] = DomainScore(
                domain=domain,
                score=round(avg_score, 1),
                coverage_pct=round(avg_coverage, 1),
                guideline_count=g_count,
                t1_count=t1,
                t2_count=t2,
                t3_count=t3,
            )

        # --- Composite score ---
        composite, coverage = compute_composite_score(
            provider_domain_scores, DOMAIN_WEIGHTS
        )

        # Provider identity
        info = provider_info.get(provider_npi, {})
        entity_name = info.get("name", provider_npi)

        results[provider_npi] = EntityScore(
            entity_id=provider_npi,
            entity_type="provider",
            entity_name=entity_name,
            composite_score=composite,
            domain_scores=provider_domain_scores,
            coverage_pct=coverage if coverage is not None else 0.0,
            score_basis="facility-derived",
        )

    return results
