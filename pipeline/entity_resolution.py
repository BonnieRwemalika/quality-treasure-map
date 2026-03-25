"""
Entity Resolution Module

Links individual OB/GYN providers (NPIs) to one or more delivery facilities
(CCNs) using three cascading matching strategies:

  1. org_npi   — exact match on NPPES organization NPI  (confidence 0.9)
  2. address   — prefix match on practice street + city  (confidence 0.7)
  3. zip       — 5-digit ZIP fallback                    (confidence 0.3)

The main entry point is :func:`resolve_affiliations`.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _zip5(zip_code: str) -> str:
    """Return the first 5 characters of a ZIP string, stripped."""
    return str(zip_code).strip()[:5] if zip_code else ""


def _address_prefix(street: str, city: str) -> str:
    """Return first-10-chars of street + city as a match key (lowercased)."""
    street_prefix = str(street).strip()[:10].lower() if street else ""
    city_key = str(city).strip().lower() if city else ""
    return f"{street_prefix}|{city_key}"


# ---------------------------------------------------------------------------
# normalize_weights
# ---------------------------------------------------------------------------


def normalize_weights(affiliations: list[dict]) -> list[dict]:
    """
    Normalise the ``raw_weight`` on each affiliation dict so that the
    ``affiliation_weight`` values sum to 1.0 for the group.

    Modifies dicts in-place **and** returns the list.
    """
    total = sum(a["raw_weight"] for a in affiliations)
    for a in affiliations:
        a["affiliation_weight"] = (a["raw_weight"] / total) if total > 0 else 0.0
    return affiliations


# ---------------------------------------------------------------------------
# match_by_org_npi
# ---------------------------------------------------------------------------


def match_by_org_npi(provider: dict, facilities: list[dict]) -> list[dict]:
    """
    Match provider's ``organization_npi`` to a facility's ``npi`` field.

    Returns a list of affiliation dicts (0 or 1 element) with
    ``source='org_npi'`` and ``confidence=0.9``.
    """
    org_npi = provider.get("organization_npi", "")
    if not org_npi:
        return []

    matches = []
    for facility in facilities:
        if str(facility.get("npi", "")).strip() == str(org_npi).strip():
            matches.append(
                {
                    "provider_npi": provider["npi"],
                    "facility_ccn": facility["ccn"],
                    "affiliation_weight": 1.0,
                    "raw_weight": 1.0,
                    "source": "org_npi",
                    "confidence": 0.9,
                }
            )
    return matches


# ---------------------------------------------------------------------------
# match_by_address
# ---------------------------------------------------------------------------


def match_by_address(provider: dict, facilities: list[dict]) -> list[dict]:
    """
    Match provider practice address to facility address using a simple
    prefix match: first 10 chars of street + city (case-insensitive).

    Returns a list of affiliation dicts with ``source='address_match'``
    and ``confidence=0.7``.
    """
    street = provider.get("practice_street", "")
    city = provider.get("practice_city", "")
    if not street and not city:
        return []

    provider_key = _address_prefix(street, city)
    if not provider_key.strip("|"):
        return []

    matches = []
    for facility in facilities:
        fac_key = _address_prefix(
            facility.get("street", ""), facility.get("city", "")
        )
        if provider_key == fac_key:
            matches.append(
                {
                    "provider_npi": provider["npi"],
                    "facility_ccn": facility["ccn"],
                    "affiliation_weight": 1.0,
                    "raw_weight": 1.0,
                    "source": "address_match",
                    "confidence": 0.7,
                }
            )
    return matches


# ---------------------------------------------------------------------------
# match_by_zip
# ---------------------------------------------------------------------------


def match_by_zip(provider: dict, facilities: list[dict]) -> list[dict]:
    """
    Match provider ZIP code to facility ZIP code (5-digit comparison).

    Returns affiliation dicts with ``source='zip_fallback'`` and
    ``confidence=0.3``.
    """
    provider_zip = _zip5(provider.get("practice_zip", ""))
    if not provider_zip:
        return []

    matches = []
    for facility in facilities:
        fac_zip = _zip5(facility.get("zip", ""))
        if provider_zip == fac_zip:
            matches.append(
                {
                    "provider_npi": provider["npi"],
                    "facility_ccn": facility["ccn"],
                    "affiliation_weight": 1.0,
                    "raw_weight": 1.0,
                    "source": "zip_fallback",
                    "confidence": 0.3,
                }
            )
    return matches


# ---------------------------------------------------------------------------
# resolve_affiliations  (main entry point)
# ---------------------------------------------------------------------------


def resolve_affiliations(
    providers: list[dict], facilities: list[dict]
) -> list[dict]:
    """
    Resolve provider→facility affiliations for a list of providers.

    Strategy (per provider):
      1. Try ``match_by_org_npi`` (highest confidence).
      2. Try ``match_by_address`` on the primary practice address.
      3. Try ``match_by_address`` on each entry in ``secondary_addresses``
         (list of dicts with ``practice_street`` / ``practice_city`` keys).
      4. If no matches found so far, fall back to ``match_by_zip``.
      5. Deduplicate by facility CCN (keep first occurrence per CCN).
      6. Normalise weights so they sum to 1.0 for the provider.

    Parameters
    ----------
    providers:
        List of provider dicts.  Expected keys: ``npi``, optionally
        ``organization_npi``, ``practice_street``, ``practice_city``,
        ``practice_zip``, ``secondary_addresses``.
    facilities:
        List of facility dicts.  Expected keys: ``ccn``, optionally
        ``npi``, ``street``, ``city``, ``zip``.

    Returns
    -------
    list[dict]
        All affiliation dicts across all providers (weights normalised per
        provider).
    """
    if not providers or not facilities:
        return []

    all_affiliations: list[dict] = []

    for provider in providers:
        candidates: list[dict] = []

        # --- 1. org_npi match ---
        org_matches = match_by_org_npi(provider, facilities)
        candidates.extend(org_matches)

        # --- 2 & 3. address match (primary + secondary) ---
        addr_matches = match_by_address(provider, facilities)
        candidates.extend(addr_matches)

        secondary = provider.get("secondary_addresses", [])
        for sec_addr in secondary:
            # Build a temporary provider-like dict for match_by_address
            sec_provider = dict(provider)
            sec_provider["practice_street"] = sec_addr.get("practice_street", "")
            sec_provider["practice_city"] = sec_addr.get("practice_city", "")
            sec_matches = match_by_address(sec_provider, facilities)
            candidates.extend(sec_matches)

        # --- 4. ZIP fallback ---
        if not candidates:
            zip_matches = match_by_zip(provider, facilities)
            candidates.extend(zip_matches)

        if not candidates:
            continue

        # --- 5. Deduplicate by facility CCN (keep first / highest-confidence) ---
        seen_ccn: set[str] = set()
        deduped: list[dict] = []
        for aff in candidates:
            ccn = aff["facility_ccn"]
            if ccn not in seen_ccn:
                seen_ccn.add(ccn)
                deduped.append(aff)

        # --- 6. Normalise weights ---
        normalize_weights(deduped)
        all_affiliations.extend(deduped)

    return all_affiliations
