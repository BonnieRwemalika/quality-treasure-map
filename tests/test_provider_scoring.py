# tests/test_provider_scoring.py
"""
Tests for pipeline.provider_scoring.compute_provider_scores.
"""

import pytest

from pipeline.models import DomainScore, EntityScore
from pipeline.provider_scoring import compute_provider_scores
from pipeline.scoring import DOMAIN_WEIGHTS


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# All six domains are required for a composite score (>= 3 domains needed by
# compute_composite_score, but we use the full set so the composite is valid).
ALL_DOMAINS = list(DOMAIN_WEIGHTS.keys())


def _domain_score(domain: str, score: float) -> DomainScore:
    return DomainScore(
        domain=domain,
        score=score,
        coverage_pct=80.0,
        guideline_count=6,
        t1_count=3,
        t2_count=2,
        t3_count=1,
    )


def _entity_score(ccn: str, scores_by_domain: dict[str, float]) -> EntityScore:
    domain_scores = {d: _domain_score(d, s) for d, s in scores_by_domain.items()}
    # composite / coverage are not used directly in provider scoring
    return EntityScore(
        entity_id=ccn,
        entity_type="facility",
        entity_name=f"Facility {ccn}",
        composite_score=None,
        domain_scores=domain_scores,
        coverage_pct=80.0,
        score_basis="direct",
    )


def _affiliation(provider_npi: str, facility_ccn: str, weight: float) -> dict:
    return {
        "provider_npi": provider_npi,
        "facility_ccn": facility_ccn,
        "affiliation_weight": weight,
        "raw_weight": weight,
        "source": "address_match",
        "confidence": 0.7,
    }


def _full_domain_scores(score: float) -> dict[str, float]:
    """Return a dict with all six domains set to *score*."""
    return {d: score for d in ALL_DOMAINS}


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestComputeProviderScores:
    def test_single_facility_inherits_exact_scores(self):
        """A provider affiliated with one facility should inherit its scores exactly."""
        fac_scores = _full_domain_scores(75.0)
        facility_scores = {"220110": _entity_score("220110", fac_scores)}
        affiliations = [_affiliation("111", "220110", 1.0)]
        provider_info = {"111": {"name": "Jane Smith, MD", "state": "MA"}}

        results = compute_provider_scores(affiliations, facility_scores, provider_info)

        assert "111" in results
        ps = results["111"]
        assert ps.entity_id == "111"
        assert ps.entity_type == "provider"
        assert ps.entity_name == "Jane Smith, MD"
        assert ps.score_basis == "facility-derived"

        for domain in ALL_DOMAINS:
            assert domain in ps.domain_scores
            assert abs(ps.domain_scores[domain].score - 75.0) < 1e-6

    def test_single_facility_composite_score(self):
        """Composite should be computed via standard domain weights."""
        fac_scores = _full_domain_scores(80.0)
        facility_scores = {"220110": _entity_score("220110", fac_scores)}
        affiliations = [_affiliation("111", "220110", 1.0)]

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "111" in results
        # With all domains at 80.0 and weights summing to 1.0, composite = 80.0
        assert results["111"].composite_score is not None
        assert abs(results["111"].composite_score - 80.0) < 0.15

    def test_multi_facility_weighted_average(self):
        """
        Provider splits between two facilities with weights 0.7 and 0.3.
        Expected domain score: 80*0.7 + 100*0.3 = 86.0
        """
        facility_scores = {
            "220110": _entity_score("220110", _full_domain_scores(80.0)),
            "220071": _entity_score("220071", _full_domain_scores(100.0)),
        }
        affiliations = [
            _affiliation("111", "220110", 0.7),
            _affiliation("111", "220071", 0.3),
        ]

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "111" in results
        ps = results["111"]
        for domain in ALL_DOMAINS:
            assert domain in ps.domain_scores
            assert abs(ps.domain_scores[domain].score - 86.0) < 0.05, (
                f"Expected 86.0 for domain {domain}, "
                f"got {ps.domain_scores[domain].score}"
            )

    def test_multi_facility_weighted_average_explicit_math(self):
        """Verify the exact arithmetic: 80*0.7 + 100*0.3 = 86.0."""
        expected = 80.0 * 0.7 + 100.0 * 0.3
        assert abs(expected - 86.0) < 1e-9

        facility_scores = {
            "A": _entity_score("A", _full_domain_scores(80.0)),
            "B": _entity_score("B", _full_domain_scores(100.0)),
        }
        affiliations = [
            _affiliation("P1", "A", 0.7),
            _affiliation("P1", "B", 0.3),
        ]
        results = compute_provider_scores(affiliations, facility_scores, {})
        ds = results["P1"].domain_scores[ALL_DOMAINS[0]]
        assert abs(ds.score - 86.0) < 0.05

    def test_provider_with_no_matched_facility_excluded(self):
        """Provider whose CCN is not in facility_scores should be excluded."""
        facility_scores = {}  # empty — no facility data
        affiliations = [_affiliation("111", "220110", 1.0)]

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "111" not in results

    def test_provider_with_unknown_ccn_excluded(self):
        """Provider affiliated with a CCN that has no score is excluded."""
        facility_scores = {"220110": _entity_score("220110", _full_domain_scores(80.0))}
        affiliations = [_affiliation("111", "999999", 1.0)]  # CCN not in facility_scores

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "111" not in results

    def test_one_facility_missing_domain(self):
        """
        Provider affiliated with two facilities; only one has a given domain.
        The provider should still get a score for that domain using only the
        available data.
        """
        # Facility A has all domains; Facility B is missing 'postpartum'
        fac_a_domains = _full_domain_scores(60.0)
        fac_b_domains = {d: 80.0 for d in ALL_DOMAINS if d != "postpartum"}

        facility_scores = {
            "A": _entity_score("A", fac_a_domains),
            "B": _entity_score("B", fac_b_domains),
        }
        affiliations = [
            _affiliation("P1", "A", 0.5),
            _affiliation("P1", "B", 0.5),
        ]
        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "P1" in results
        ps = results["P1"]

        # postpartum: only facility A has it (weight 0.5 / 0.5 = 1.0 share)
        assert "postpartum" in ps.domain_scores
        assert abs(ps.domain_scores["postpartum"].score - 60.0) < 0.1

        # Other domains: average of 60 and 80 with equal weights → 70
        for domain in ALL_DOMAINS:
            if domain == "postpartum":
                continue
            assert domain in ps.domain_scores
            assert abs(ps.domain_scores[domain].score - 70.0) < 0.1

    def test_provider_name_from_provider_info(self):
        """entity_name is populated from provider_info."""
        facility_scores = {"220110": _entity_score("220110", _full_domain_scores(70.0))}
        affiliations = [_affiliation("999", "220110", 1.0)]
        provider_info = {"999": {"name": "Dr. Test Provider", "state": "TX"}}

        results = compute_provider_scores(affiliations, facility_scores, provider_info)

        assert results["999"].entity_name == "Dr. Test Provider"

    def test_provider_name_falls_back_to_npi(self):
        """If provider_info doesn't have the NPI, entity_name == NPI."""
        facility_scores = {"220110": _entity_score("220110", _full_domain_scores(70.0))}
        affiliations = [_affiliation("888", "220110", 1.0)]

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert results["888"].entity_name == "888"

    def test_empty_affiliations(self):
        """Empty affiliations list returns empty results."""
        facility_scores = {"220110": _entity_score("220110", _full_domain_scores(80.0))}
        results = compute_provider_scores([], facility_scores, {})
        assert results == {}

    def test_multiple_providers_independent(self):
        """Two providers each affiliated with one facility get independent scores."""
        facility_scores = {
            "220110": _entity_score("220110", _full_domain_scores(70.0)),
            "220071": _entity_score("220071", _full_domain_scores(90.0)),
        }
        affiliations = [
            _affiliation("P1", "220110", 1.0),
            _affiliation("P2", "220071", 1.0),
        ]
        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "P1" in results
        assert "P2" in results
        for domain in ALL_DOMAINS:
            assert abs(results["P1"].domain_scores[domain].score - 70.0) < 0.1
            assert abs(results["P2"].domain_scores[domain].score - 90.0) < 0.1

    def test_composite_none_with_fewer_than_three_domains(self):
        """Providers with fewer than 3 domains should get composite=None."""
        # Only two domains
        two_domain_fac = {
            "labor_delivery": 80.0,
            "prenatal": 70.0,
        }
        facility_scores = {"220110": _entity_score("220110", two_domain_fac)}
        affiliations = [_affiliation("111", "220110", 1.0)]

        results = compute_provider_scores(affiliations, facility_scores, {})

        assert "111" in results
        assert results["111"].composite_score is None
