"""Dimension 5: Billing Quality Score.

Evaluates charge-to-allowed ratios, E/M code distribution, green/red flag
ratios, and billing consistency checks. Composite = charge_score * 0.35 +
ratio_score * 0.65.
"""

from pipeline.utilization_common import (
    classify_hcpcs,
    compute_percentile,
    get_provider_total_services,
)


def _get_code_services(rows, code):
    return sum(int(float(r["Tot_Srvcs"])) for r in rows if r["HCPCS_Cd"] == code)


def _get_codes_services(rows, codes):
    return sum(int(float(r["Tot_Srvcs"])) for r in rows if r["HCPCS_Cd"] in codes)


def _compute_charge_ratio(rows):
    total_charges = 0.0
    total_allowed = 0.0
    for r in rows:
        srvcs = int(float(r["Tot_Srvcs"]))
        charge = float(r.get("Avg_Sbmtd_Chrg", 0))
        allowed = float(r.get("Avg_Mdcr_Alowd_Amt", 0))
        total_charges += charge * srvcs
        total_allowed += allowed * srvcs
    if total_allowed == 0:
        return None
    return total_charges / total_allowed


def _score_charge(ratio, all_ratios):
    if ratio is None or not all_ratios:
        return 50, "unknown"
    sorted_r = sorted(all_ratios)
    n = len(sorted_r)
    p10 = sorted_r[int(n * 0.10)] if n > 10 else sorted_r[0]
    p25 = sorted_r[int(n * 0.25)] if n > 4 else sorted_r[0]
    p75 = sorted_r[int(n * 0.75)] if n > 4 else sorted_r[-1]
    p90 = sorted_r[int(n * 0.90)] if n > 10 else sorted_r[-1]
    if p25 <= ratio <= p75:
        return 100, "normal"
    elif p10 <= ratio <= p90:
        return 70, "elevated"
    else:
        return 40, "outlier"


def _evaluate_checks(rows, total_services, all_charge_p95):
    green = 0
    red = 0
    neutral = 0
    triggered_flags = []

    em_established = ["99213", "99214", "99215"]
    em_new = ["99203", "99204", "99205"]

    svc_99213 = _get_code_services(rows, "99213")
    svc_99214 = _get_code_services(rows, "99214")
    svc_99215 = _get_code_services(rows, "99215")
    svc_99203 = _get_code_services(rows, "99203")
    svc_99204 = _get_code_services(rows, "99204")
    svc_99205 = _get_code_services(rows, "99205")
    svc_g0101 = _get_code_services(rows, "G0101")
    svc_q0091 = _get_code_services(rows, "Q0091")
    svc_us = _get_codes_services(rows, ["76830", "76856", "76857"])
    total_em = _get_codes_services(rows, em_established + em_new)

    # G1: Screening-to-visit (0.08-0.50)
    screening = svc_g0101 + svc_q0091
    em_est_total = svc_99213 + svc_99214 + svc_99215
    if em_est_total >= 5 and screening > 0:
        ratio = screening / em_est_total
        if 0.08 <= ratio <= 0.50:
            green += 1
        else:
            red += 1
    else:
        neutral += 1

    # G2: E/M complexity balance (0.30-0.70)
    denom_g2 = svc_99213 + svc_99214
    if denom_g2 >= 5:
        ratio = svc_99214 / denom_g2
        if 0.30 <= ratio <= 0.70:
            green += 1
        else:
            red += 1
    else:
        neutral += 1

    # G3: New patient breadth (>=2 distinct new E/M codes)
    new_codes = sum(1 for c in em_new if _get_code_services(rows, c) > 0)
    if new_codes >= 2:
        green += 1
    elif new_codes == 0:
        neutral += 1
    else:
        red += 1

    # G4: Ultrasound-to-visit (0.02-0.30)
    if total_em >= 5 and svc_us > 0:
        ratio = svc_us / total_em
        if 0.02 <= ratio <= 0.30:
            green += 1
        else:
            red += 1
    else:
        neutral += 1

    # G5: Procedure diversity (0.15-0.60)
    all_codes = set(r["HCPCS_Cd"] for r in rows)
    proc_codes = {c for c in all_codes if classify_hcpcs(c) in ("GYN Procedures", "Ultrasound")}
    if len(all_codes) >= 3:
        ratio = len(proc_codes) / len(all_codes)
        if 0.15 <= ratio <= 0.60:
            green += 1
        else:
            neutral += 1
    else:
        neutral += 1

    # R1: E/M upcoding (99215 > 40%)
    denom_r1 = svc_99213 + svc_99214 + svc_99215
    if denom_r1 >= 5:
        ratio = svc_99215 / denom_r1
        if ratio > 0.40:
            red += 1
            triggered_flags.append("R1")
        else:
            green += 1
    else:
        neutral += 1

    # R2: New patient upcoding (99205 > 50%)
    denom_r2 = svc_99203 + svc_99204 + svc_99205
    if denom_r2 >= 5:
        ratio = svc_99205 / denom_r2
        if ratio > 0.50:
            red += 1
            triggered_flags.append("R2")
        else:
            green += 1
    else:
        neutral += 1

    # R3: Single-code dominance (> 60%)
    if total_services > 0:
        max_code_svc = max(int(float(r["Tot_Srvcs"])) for r in rows)
        if max_code_svc / total_services > 0.60:
            red += 1
            triggered_flags.append("R3")
        else:
            green += 1
    else:
        neutral += 1

    # R4: Charge outlier concentration (> 30% codes above p95)
    if all_charge_p95 is not None and len(all_codes) >= 3:
        outlier_count = sum(
            1 for r in rows if float(r.get("Avg_Sbmtd_Chrg", 0)) > all_charge_p95
        )
        if outlier_count / len(all_codes) > 0.30:
            red += 1
            triggered_flags.append("R4")
        else:
            green += 1
    else:
        neutral += 1

    # R5: Ultrasound overuse (> 40%)
    if total_services > 0 and svc_us > 0:
        if svc_us / total_services > 0.40:
            red += 1
            triggered_flags.append("R5")
        else:
            green += 1
    else:
        neutral += 1

    # C1: G0101 → Q0091
    if svc_g0101 > 0:
        if svc_q0091 > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C1")
    else:
        neutral += 1

    # C2: 99215 → 99213
    if svc_99215 > 0:
        if svc_99213 > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C2")
    else:
        neutral += 1

    # C3: procedures → E/M
    if proc_codes:
        if total_em > 0:
            green += 1
        else:
            red += 1
            triggered_flags.append("C3")
    else:
        neutral += 1

    return green, red, neutral, triggered_flags


def _compute_em_distribution(rows):
    em_codes = ["99212", "99213", "99214", "99215", "99203", "99204", "99205"]
    total = _get_codes_services(rows, em_codes)
    if total == 0:
        return {}
    return {
        code: round(_get_code_services(rows, code) / total, 3)
        for code in em_codes
        if _get_code_services(rows, code) > 0
    }


def score_billing_quality(cohort):
    all_charge_ratios = []
    all_charges = []
    for npi, rows in cohort.items():
        cr = _compute_charge_ratio(rows)
        if cr is not None:
            all_charge_ratios.append(cr)
        for r in rows:
            all_charges.append(float(r.get("Avg_Sbmtd_Chrg", 0)))

    sorted_charges = sorted(all_charges)
    charge_p95 = sorted_charges[int(len(sorted_charges) * 0.95)] if sorted_charges else None

    results = {}
    for npi, rows in cohort.items():
        total_services = get_provider_total_services(rows)
        charge_ratio = _compute_charge_ratio(rows)
        charge_score, charge_band = _score_charge(charge_ratio, all_charge_ratios)

        green, red, neutral, triggered_flags = _evaluate_checks(
            rows, total_services, charge_p95
        )
        total_checks = green + red + neutral
        if total_checks > 0:
            ratio_score = (green * 1.0 + neutral * 0.5 + red * 0.0) / total_checks * 100
        else:
            ratio_score = 50.0

        score = charge_score * 0.35 + ratio_score * 0.65

        results[npi] = {
            "score": round(score, 1),
            "charge_score": charge_score,
            "ratio_score": round(ratio_score, 1),
            "charge_ratio": round(charge_ratio, 2) if charge_ratio else None,
            "charge_band": charge_band,
            "green_count": green,
            "red_count": red,
            "neutral_count": neutral,
            "total_checks": total_checks,
            "triggered_red_flags": triggered_flags,
            "em_distribution": _compute_em_distribution(rows),
        }
    return results
