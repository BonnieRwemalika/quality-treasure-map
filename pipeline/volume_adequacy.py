"""Dimension 3: Volume Adequacy Score.

Detects trace billing — providers who bill 1-2 claims in a clinical category.
"""

from pipeline.utilization_common import get_provider_total_services

VOLUME_CATEGORIES = {
    "Obstetric Deliveries": ["59400", "59410", "59510", "59610"],
    "Antepartum Surveillance": ["59025", "76818", "59426"],
    "OB Ultrasound": ["76801", "76805", "76811", "76815", "76816"],
    "Transvaginal Ultrasound": ["76817", "76830"],
    "Colposcopy": ["57452", "57454", "57455", "57460"],
    "Endometrial Biopsy": ["58100"],
    "Hysteroscopy": ["58558", "58559", "58560", "58563"],
    "Laparoscopic GYN Surgery": ["58661", "58662", "58670", "58671"],
    "Contraceptive Procedures": ["58300", "58301", "11982", "11983"],
    "Cervical/Vaginal Screening": ["G0101", "Q0091", "88175"],
}


def _get_category_services(rows, codes):
    return sum(int(float(r["Tot_Srvcs"])) for r in rows if r["HCPCS_Cd"] in codes)


def _compute_peer_medians(cohort):
    category_volumes = {cat: [] for cat in VOLUME_CATEGORIES}
    for npi, rows in cohort.items():
        for cat, codes in VOLUME_CATEGORIES.items():
            vol = _get_category_services(rows, codes)
            if vol > 0:
                category_volumes[cat].append(vol)
    medians = {}
    for cat, volumes in category_volumes.items():
        if volumes:
            s = sorted(volumes)
            mid = len(s) // 2
            medians[cat] = s[mid] if len(s) % 2 == 1 else (s[mid-1] + s[mid]) / 2
        else:
            medians[cat] = 0.0
    return medians


def score_volume_adequacy(cohort: dict[str, list[dict]]) -> dict[str, dict]:
    peer_medians = _compute_peer_medians(cohort)
    results = {}
    for npi, rows in cohort.items():
        categories = []
        detected_count = 0
        ok_count = 0
        flag_count = 0
        for cat, codes in VOLUME_CATEGORIES.items():
            vol = _get_category_services(rows, codes)
            median = peer_medians.get(cat, 0.0)
            floor = median / 3.0 if median > 0 else 0.0
            if vol == 0:
                state = "not_detected"
            elif floor == 0 or vol >= floor:
                state = "ok"
                detected_count += 1
                ok_count += 1
            else:
                state = "flag"
                detected_count += 1
                flag_count += 1
            categories.append({"name": cat, "state": state, "volume": vol, "floor": round(floor, 1)})
        if detected_count == 0:
            score = 50.0
        else:
            score = ok_count / detected_count * 100.0
        results[npi] = {
            "score": round(score, 1),
            "detected_count": detected_count,
            "ok_count": ok_count,
            "flag_count": flag_count,
            "not_detected_count": len(VOLUME_CATEGORIES) - detected_count,
            "categories": categories,
        }
    return results
