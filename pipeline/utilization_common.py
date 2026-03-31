"""Shared utilities for utilization scoring (Dimensions 2-5)."""

HCPCS_CATEGORIES = {
    "Office Visits": [
        "99202", "99203", "99204", "99205",
        "99211", "99212", "99213", "99214", "99215",
    ],
    "Obstetric Care": [
        "59400", "59410", "59425", "59426", "59430", "59510", "59610",
    ],
    "Antepartum Surveillance": ["59025", "76818"],
    "Ultrasound": [
        "76801", "76805", "76811", "76815", "76816", "76817",
        "76830", "76856", "76857",
    ],
    "GYN Procedures": [
        "57288", "57452", "57454", "57455", "57460",
        "58100", "58300", "58301", "58558", "58559", "58560", "58563",
        "58661", "58662", "58670", "58671",
        "11982", "11983",
    ],
    "Screening & POC": [
        "G0101", "Q0091", "88175", "88142",
        "81002", "81003", "81025", "36415",
    ],
}

_CODE_TO_CATEGORY = {}
for _cat, _codes in HCPCS_CATEGORIES.items():
    for _code in _codes:
        _CODE_TO_CATEGORY[_code] = _cat

SUBSPECIALTY_CODES = {
    "207VM0101X": "Maternal-Fetal Medicine",
    "207VG0400X": "Gynecologic Oncology",
    "207VE0102X": "Reproductive Endocrinology",
    "207VF0040X": "Female Pelvic Medicine",
    "207VB0002X": "Bariatric Medicine",
    "207VC0200X": "Critical Care",
    "207VH0002X": "Hospice/Palliative",
}


def get_provider_total_services(rows: list[dict]) -> int:
    return sum(int(float(r["Tot_Srvcs"])) for r in rows)


def classify_hcpcs(code: str) -> str:
    return _CODE_TO_CATEGORY.get(code, "Other")


def build_peer_cohort(
    billing_data: list[dict], min_services: int = 100
) -> dict[str, list[dict]]:
    by_npi: dict[str, list[dict]] = {}
    for row in billing_data:
        if row.get("Rndrng_Prvdr_Ent_Cd", "I") != "I":
            continue
        by_npi.setdefault(row["Rndrng_NPI"], []).append(row)
    return {
        npi: rows
        for npi, rows in by_npi.items()
        if get_provider_total_services(rows) >= min_services
    }


def detect_subspecialist(
    npi: str, nppes_data: list[dict]
) -> tuple[bool, str]:
    for p in nppes_data:
        if p["npi"] == npi:
            tax = p.get("taxonomy_code", "")
            if tax in SUBSPECIALTY_CODES:
                return True, SUBSPECIALTY_CODES[tax]
            return False, ""
    return False, ""


def compute_percentile(value: float, distribution: list[float]) -> float:
    if not distribution:
        return 0.5
    sorted_dist = sorted(distribution)
    count_below = sum(1 for v in sorted_dist if v < value)
    count_equal = sum(1 for v in sorted_dist if v == value)
    return (count_below + count_equal * 0.5) / len(sorted_dist)
