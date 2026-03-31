"""CMS Medicare Physician & Other Practitioners adapter.

Fetches per-NPI, per-HCPCS billing data from the CMS data.cms.gov API.
Caches results to avoid re-fetching on every pipeline run.
"""

import json
import logging
import os
from urllib.parse import quote

import requests

from pipeline.utilization_common import build_peer_cohort

logger = logging.getLogger(__name__)

DEFAULT_CACHE_PATH = "data/sources/cms_ma_obgyn_billing.json"


class CMSPhysicianAdapter:
    name = "cms_physician"
    DATASET_UUID = "92396110-2aed-4d63-a6a2-5d6207d46a29"
    API_BASE = "https://data.cms.gov/data-api/v1/dataset"

    def __init__(self, cache_path: str = DEFAULT_CACHE_PATH):
        self.cache_path = cache_path

    def fetch(
        self,
        state: str = "MA",
        specialty: str = "Obstetrics & Gynecology",
        force_refresh: bool = False,
    ) -> list[dict]:
        if not force_refresh and os.path.exists(self.cache_path):
            logger.info("Loading CMS billing data from cache: %s", self.cache_path)
            with open(self.cache_path, "r", encoding="utf-8") as f:
                return json.load(f)

        logger.info("Fetching CMS billing data from API for %s %s...", state, specialty)
        url = (
            f"{self.API_BASE}/{self.DATASET_UUID}/data"
            f"?size=5000&offset=0"
            f"&filter%5BRndrng_Prvdr_State_Abrvtn%5D={quote(state)}"
            f"&filter%5BRndrng_Prvdr_Type%5D={quote(specialty)}"
        )
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        os.makedirs(os.path.dirname(self.cache_path) or ".", exist_ok=True)
        with open(self.cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        logger.info("Cached %d records to %s", len(data), self.cache_path)

        return data

    def get_provider_billing(self, data: list[dict]) -> dict[str, list[dict]]:
        by_npi: dict[str, list[dict]] = {}
        for row in data:
            by_npi.setdefault(row["Rndrng_NPI"], []).append(row)
        return by_npi

    def get_peer_cohort(
        self, data: list[dict], min_services: int = 100
    ) -> dict[str, list[dict]]:
        return build_peer_cohort(data, min_services)
