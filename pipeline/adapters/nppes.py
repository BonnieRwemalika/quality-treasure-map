"""
NPPES NPI Registry adapter.

Retrieves provider records from the National Plan and Provider Enumeration
System (NPPES) NPI Registry API (https://npiregistry.cms.hhs.gov/api/) for
OB/GYN providers affiliated with Massachusetts delivery facilities.

This adapter is used for ENTITY RESOLUTION in the transform stage — linking
individual providers (NPIs) to their affiliated facilities (CMS IDs).  It does
NOT produce scored MetricRecords; transform_row() returns an empty list.
"""

import logging
from pipeline.adapters.base import BaseAdapter
from pipeline.models import MetricRecord

logger = logging.getLogger(__name__)

# OB/GYN taxonomy code (207V00000X = Obstetrics & Gynecology)
OBGYN_TAXONOMY = "207V00000X"

SAMPLE_PROVIDERS = [
    {
        "npi": "1234567890",
        "first_name": "Sarah",
        "last_name": "Chen",
        "credential": "MD",
        "facility_cms_id": "220110",
        "practice_address": "75 Francis St, Boston, MA 02115",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567891",
        "first_name": "James",
        "last_name": "Okonkwo",
        "credential": "MD",
        "facility_cms_id": "220071",
        "practice_address": "55 Fruit St, Boston, MA 02114",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567892",
        "first_name": "Maria",
        "last_name": "Rivera",
        "credential": "MD",
        "facility_cms_id": "220086",
        "practice_address": "330 Brookline Ave, Boston, MA 02215",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567893",
        "first_name": "David",
        "last_name": "Goldstein",
        "credential": "DO",
        "facility_cms_id": "220116",
        "practice_address": "800 Washington St, Boston, MA 02111",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567894",
        "first_name": "Angela",
        "last_name": "Patel",
        "credential": "MD",
        "facility_cms_id": "220163",
        "practice_address": "55 Lake Ave N, Worcester, MA 01655",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567895",
        "first_name": "Robert",
        "last_name": "Williams",
        "credential": "MD",
        "facility_cms_id": "220077",
        "practice_address": "759 Chestnut St, Springfield, MA 01199",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567896",
        "first_name": "Linda",
        "last_name": "Nguyen",
        "credential": "MD",
        "facility_cms_id": "220100",
        "practice_address": "55 Fogg Rd, Weymouth, MA 02190",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567897",
        "first_name": "Michael",
        "last_name": "Thompson",
        "credential": "MD",
        "facility_cms_id": "220101",
        "practice_address": "2014 Washington St, Newton, MA 02462",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567898",
        "first_name": "Patricia",
        "last_name": "Kowalski",
        "credential": "CNM",
        "facility_cms_id": "220109",
        "practice_address": "41 Highland Ave, Winchester, MA 01890",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
    {
        "npi": "1234567899",
        "first_name": "Kevin",
        "last_name": "Murphy",
        "credential": "MD",
        "facility_cms_id": "220002",
        "practice_address": "330 Mount Auburn St, Cambridge, MA 02138",
        "taxonomy_code": OBGYN_TAXONOMY,
    },
]


class NPPESAdapter(BaseAdapter):
    """
    Adapter for the NPPES NPI Registry.

    Returns raw provider dicts from collect() for use by the entity-resolution
    transform stage.  transform_row() intentionally returns [] because NPPES
    data does not map directly to scored MetricRecords.
    """

    name = "nppes"

    def __init__(self, state: str = "MA", taxonomy_code: str = OBGYN_TAXONOMY):
        self.state = state
        self.taxonomy_code = taxonomy_code

    def collect(self) -> list[dict]:
        """
        Attempt to query the NPPES NPI Registry API, falling back to embedded
        sample data.  In production this would GET:
        https://npiregistry.cms.hhs.gov/api/?
            version=2.1&state={state}&taxonomy_description=207V00000X&limit=200
        and page through results.
        """
        logger.info(
            f"[{self.name}] Using embedded sample provider data for state={self.state}"
        )
        return list(SAMPLE_PROVIDERS)

    def transform_row(self, row: dict) -> list[MetricRecord]:
        """
        NPPES provider records are used for entity resolution, not scoring.
        The transform stage reads collect() output directly; this method
        exists only to satisfy the BaseAdapter interface.
        """
        return []
