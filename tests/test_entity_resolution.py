# tests/test_entity_resolution.py
"""
Comprehensive tests for pipeline.entity_resolution.
"""

import pytest

from pipeline.entity_resolution import (
    match_by_address,
    match_by_org_npi,
    match_by_zip,
    normalize_weights,
    resolve_affiliations,
)


# ---------------------------------------------------------------------------
# Fixtures / helpers
# ---------------------------------------------------------------------------


def _facility(ccn, npi=None, street="", city="", zip_code=""):
    return {"ccn": ccn, "npi": npi or "", "street": street, "city": city, "zip": zip_code}


def _provider(npi, org_npi=None, street="", city="", zip_code="", secondary=None):
    p = {
        "npi": npi,
        "practice_street": street,
        "practice_city": city,
        "practice_zip": zip_code,
    }
    if org_npi is not None:
        p["organization_npi"] = org_npi
    if secondary is not None:
        p["secondary_addresses"] = secondary
    return p


# ---------------------------------------------------------------------------
# normalize_weights
# ---------------------------------------------------------------------------


class TestNormalizeWeights:
    def test_two_facilities_equal_raw(self):
        affs = [
            {"raw_weight": 1.0, "facility_ccn": "A"},
            {"raw_weight": 1.0, "facility_ccn": "B"},
        ]
        normalize_weights(affs)
        assert abs(affs[0]["affiliation_weight"] - 0.5) < 1e-9
        assert abs(affs[1]["affiliation_weight"] - 0.5) < 1e-9

    def test_two_facilities_unequal_raw(self):
        affs = [
            {"raw_weight": 3.0, "facility_ccn": "A"},
            {"raw_weight": 1.0, "facility_ccn": "B"},
        ]
        normalize_weights(affs)
        assert abs(affs[0]["affiliation_weight"] - 0.75) < 1e-9
        assert abs(affs[1]["affiliation_weight"] - 0.25) < 1e-9

    def test_single_facility(self):
        affs = [{"raw_weight": 5.0, "facility_ccn": "X"}]
        normalize_weights(affs)
        assert abs(affs[0]["affiliation_weight"] - 1.0) < 1e-9

    def test_weights_sum_to_one(self):
        affs = [{"raw_weight": float(i)} for i in range(1, 6)]
        normalize_weights(affs)
        total = sum(a["affiliation_weight"] for a in affs)
        assert abs(total - 1.0) < 1e-9

    def test_returns_list(self):
        affs = [{"raw_weight": 1.0}]
        result = normalize_weights(affs)
        assert result is affs


# ---------------------------------------------------------------------------
# match_by_org_npi
# ---------------------------------------------------------------------------


class TestMatchByOrgNpi:
    def test_match_found(self):
        provider = _provider("111", org_npi="9999999999")
        facilities = [
            _facility("220110", npi="9999999999"),
            _facility("220111", npi="8888888888"),
        ]
        matches = match_by_org_npi(provider, facilities)
        assert len(matches) == 1
        m = matches[0]
        assert m["provider_npi"] == "111"
        assert m["facility_ccn"] == "220110"
        assert m["source"] == "org_npi"
        assert m["confidence"] == 0.9
        assert m["raw_weight"] == 1.0

    def test_no_match(self):
        provider = _provider("111", org_npi="0000000000")
        facilities = [_facility("220110", npi="9999999999")]
        matches = match_by_org_npi(provider, facilities)
        assert matches == []

    def test_no_organization_npi_field(self):
        provider = _provider("111")  # no org_npi key
        facilities = [_facility("220110", npi="9999999999")]
        matches = match_by_org_npi(provider, facilities)
        assert matches == []

    def test_empty_organization_npi(self):
        provider = _provider("111", org_npi="")
        facilities = [_facility("220110", npi="")]
        # empty string should NOT match
        matches = match_by_org_npi(provider, facilities)
        assert matches == []

    def test_match_multiple_facilities_same_npi(self):
        provider = _provider("111", org_npi="9999999999")
        facilities = [
            _facility("220110", npi="9999999999"),
            _facility("220112", npi="9999999999"),
        ]
        matches = match_by_org_npi(provider, facilities)
        assert len(matches) == 2


# ---------------------------------------------------------------------------
# match_by_address
# ---------------------------------------------------------------------------


class TestMatchByAddress:
    def test_match_found(self):
        provider = _provider("111", street="75 Francis St", city="Boston")
        facilities = [
            _facility("220110", street="75 Francis St, Suite 1", city="Boston"),
        ]
        matches = match_by_address(provider, facilities)
        assert len(matches) == 1
        m = matches[0]
        assert m["provider_npi"] == "111"
        assert m["facility_ccn"] == "220110"
        assert m["source"] == "address_match"
        assert m["confidence"] == 0.7

    def test_no_match_different_street(self):
        provider = _provider("111", street="100 Main St", city="Boston")
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        matches = match_by_address(provider, facilities)
        assert matches == []

    def test_no_match_different_city(self):
        provider = _provider("111", street="75 Francis St", city="Cambridge")
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        matches = match_by_address(provider, facilities)
        assert matches == []

    def test_case_insensitive(self):
        provider = _provider("111", street="75 FRANCIS ST", city="BOSTON")
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        matches = match_by_address(provider, facilities)
        assert len(matches) == 1

    def test_empty_address_returns_no_match(self):
        provider = _provider("111")  # no street or city
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        matches = match_by_address(provider, facilities)
        assert matches == []

    def test_prefix_ten_chars_used(self):
        # Both start with same 10 chars; should match
        provider = _provider("111", street="1234567890 Long Street Name", city="Boston")
        facilities = [_facility("220110", street="1234567890 Different", city="Boston")]
        matches = match_by_address(provider, facilities)
        assert len(matches) == 1


# ---------------------------------------------------------------------------
# match_by_zip
# ---------------------------------------------------------------------------


class TestMatchByZip:
    def test_match_found(self):
        provider = _provider("111", zip_code="02115")
        facilities = [
            _facility("220110", zip_code="02115"),
            _facility("220111", zip_code="02138"),
        ]
        matches = match_by_zip(provider, facilities)
        assert len(matches) == 1
        m = matches[0]
        assert m["facility_ccn"] == "220110"
        assert m["source"] == "zip_fallback"
        assert m["confidence"] == 0.3

    def test_no_match(self):
        provider = _provider("111", zip_code="99999")
        facilities = [_facility("220110", zip_code="02115")]
        matches = match_by_zip(provider, facilities)
        assert matches == []

    def test_empty_zip_returns_no_match(self):
        provider = _provider("111")  # no practice_zip
        facilities = [_facility("220110", zip_code="02115")]
        matches = match_by_zip(provider, facilities)
        assert matches == []

    def test_zip_plus4_truncated_to_5(self):
        provider = _provider("111", zip_code="02115-1234")
        facilities = [_facility("220110", zip_code="02115")]
        matches = match_by_zip(provider, facilities)
        assert len(matches) == 1

    def test_multiple_facilities_same_zip(self):
        provider = _provider("111", zip_code="02115")
        facilities = [
            _facility("220110", zip_code="02115"),
            _facility("220112", zip_code="02115"),
        ]
        matches = match_by_zip(provider, facilities)
        assert len(matches) == 2


# ---------------------------------------------------------------------------
# resolve_affiliations
# ---------------------------------------------------------------------------


class TestResolveAffiliations:
    def test_basic_single_match_via_address(self):
        providers = [_provider("111", street="75 Francis St", city="Boston")]
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        affs = resolve_affiliations(providers, facilities)
        assert len(affs) == 1
        assert affs[0]["provider_npi"] == "111"
        assert affs[0]["facility_ccn"] == "220110"
        assert abs(affs[0]["affiliation_weight"] - 1.0) < 1e-9

    def test_multi_facility_from_secondary_addresses(self):
        providers = [
            _provider(
                "111",
                street="75 Francis St",
                city="Boston",
                secondary=[
                    {"practice_street": "55 Fruit St", "practice_city": "Boston"},
                ],
            )
        ]
        facilities = [
            _facility("220110", street="75 Francis St", city="Boston"),
            _facility("220071", street="55 Fruit St", city="Boston"),
        ]
        affs = resolve_affiliations(providers, facilities)
        assert len(affs) == 2
        ccns = {a["facility_ccn"] for a in affs}
        assert "220110" in ccns
        assert "220071" in ccns
        total_weight = sum(a["affiliation_weight"] for a in affs)
        assert abs(total_weight - 1.0) < 1e-9

    def test_no_address_falls_back_to_zip(self):
        providers = [_provider("111", zip_code="02115")]
        facilities = [_facility("220110", zip_code="02115")]
        affs = resolve_affiliations(providers, facilities)
        assert len(affs) == 1
        assert affs[0]["source"] == "zip_fallback"

    def test_empty_provider_list(self):
        facilities = [_facility("220110")]
        affs = resolve_affiliations([], facilities)
        assert affs == []

    def test_empty_facility_list(self):
        providers = [_provider("111", street="75 Francis St", city="Boston")]
        affs = resolve_affiliations(providers, [])
        assert affs == []

    def test_org_npi_takes_priority_over_address(self):
        """
        Provider has both org_npi (pointing to fac A) and an address
        matching fac B.  org_npi match is added first; the address match
        is also added (different facility).  Both should appear; neither
        should be dropped — but they get normalised weights.
        """
        providers = [
            _provider(
                "111",
                org_npi="9999999999",
                street="55 Fruit St",
                city="Boston",
            )
        ]
        facilities = [
            _facility("220110", npi="9999999999", street="75 Francis St", city="Springfield"),
            _facility("220071", street="55 Fruit St", city="Boston"),
        ]
        affs = resolve_affiliations(providers, facilities)
        ccns = {a["facility_ccn"] for a in affs}
        assert "220110" in ccns  # org_npi match
        assert "220071" in ccns  # address match

    def test_org_npi_and_address_same_facility_deduplicated(self):
        """If org_npi and address both point to the same facility, deduplicate."""
        providers = [
            _provider(
                "111",
                org_npi="9999999999",
                street="75 Francis St",
                city="Boston",
            )
        ]
        facilities = [
            _facility("220110", npi="9999999999", street="75 Francis St", city="Boston"),
        ]
        affs = resolve_affiliations(providers, facilities)
        assert len(affs) == 1
        assert affs[0]["facility_ccn"] == "220110"

    def test_provider_with_no_match_excluded(self):
        providers = [
            _provider("111", street="75 Francis St", city="Boston"),
            _provider("222", street="999 Nowhere Ln", city="Nowhere"),
        ]
        facilities = [_facility("220110", street="75 Francis St", city="Boston")]
        affs = resolve_affiliations(providers, facilities)
        npis = {a["provider_npi"] for a in affs}
        assert "111" in npis
        assert "222" not in npis

    def test_weights_sum_to_one_per_provider(self):
        providers = [
            _provider(
                "111",
                street="75 Francis St",
                city="Boston",
                secondary=[
                    {"practice_street": "55 Fruit St", "practice_city": "Boston"},
                    {"practice_street": "330 Brooklin", "practice_city": "Boston"},
                ],
            ),
            _provider("222", street="55 Fruit St", city="Boston"),
        ]
        facilities = [
            _facility("220110", street="75 Francis St", city="Boston"),
            _facility("220071", street="55 Fruit St", city="Boston"),
            _facility("220086", street="330 Brooklin", city="Boston"),
        ]
        affs = resolve_affiliations(providers, facilities)
        for npi in ("111", "222"):
            prov_affs = [a for a in affs if a["provider_npi"] == npi]
            if prov_affs:
                total = sum(a["affiliation_weight"] for a in prov_affs)
                assert abs(total - 1.0) < 1e-9, f"weights don't sum to 1 for provider {npi}"

    def test_zip_not_used_when_address_matches(self):
        """If an address match is found, zip fallback should NOT be used."""
        providers = [
            _provider("111", street="75 Francis St", city="Boston", zip_code="99999")
        ]
        facilities = [
            _facility("220110", street="75 Francis St", city="Boston", zip_code="02115"),
            _facility("220200", zip_code="99999"),  # zip-only facility
        ]
        affs = resolve_affiliations(providers, facilities)
        sources = {a["source"] for a in affs}
        assert "zip_fallback" not in sources
        ccns = {a["facility_ccn"] for a in affs}
        assert "220200" not in ccns
