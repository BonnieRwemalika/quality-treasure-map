import json
import sqlite3
import pytest
from pipeline.db import init_db, insert_utilization_score, get_utilization_score


@pytest.fixture
def conn():
    c = init_db(":memory:")
    yield c
    c.close()


def test_utilization_scores_table_exists(conn):
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='utilization_scores'"
    ).fetchall()
    assert len(tables) == 1


def test_insert_and_query_utilization_score(conn):
    detail = {
        "peer_comparison": {"score": 85.0, "code_coverage": 73.3},
        "volume_adequacy": {"score": 71.0, "detected_count": 7},
        "payer_diversity": {"score": 50.0, "is_single_payer": True},
        "billing_quality": {"score": 87.0, "charge_score": 100},
    }
    insert_utilization_score(conn, {
        "npi": "1234567890",
        "provider_name": "Test Provider",
        "taxonomy_code": "207V00000X",
        "is_subspecialist": False,
        "state": "MA",
        "peer_comparison_score": 85.0,
        "volume_adequacy_score": 71.0,
        "payer_diversity_score": 50.0,
        "billing_quality_score": 87.0,
        "utilization_composite": 73.2,
        "acog_composite": 68.0,
        "overall_composite": 70.1,
        "detail_json": json.dumps(detail),
    })
    result = get_utilization_score(conn, "1234567890")
    assert result is not None
    assert result["npi"] == "1234567890"
    assert result["peer_comparison_score"] == 85.0
    assert result["overall_composite"] == 70.1
    parsed = json.loads(result["detail_json"])
    assert parsed["peer_comparison"]["score"] == 85.0


from pipeline.utilization_common import (
    build_peer_cohort,
    get_provider_total_services,
    classify_hcpcs,
    detect_subspecialist,
    compute_percentile,
)


def test_get_provider_total_services():
    rows = [
        {"Tot_Srvcs": "100", "HCPCS_Cd": "99213"},
        {"Tot_Srvcs": "50", "HCPCS_Cd": "99214"},
    ]
    assert get_provider_total_services(rows) == 150


def test_classify_hcpcs_office_visit():
    assert classify_hcpcs("99213") == "Office Visits"
    assert classify_hcpcs("99204") == "Office Visits"


def test_classify_hcpcs_obstetric():
    assert classify_hcpcs("59400") == "Obstetric Care"
    assert classify_hcpcs("59510") == "Obstetric Care"


def test_classify_hcpcs_ultrasound():
    assert classify_hcpcs("76830") == "Ultrasound"
    assert classify_hcpcs("76805") == "Ultrasound"


def test_classify_hcpcs_gyn_procedures():
    assert classify_hcpcs("58558") == "GYN Procedures"
    assert classify_hcpcs("57452") == "GYN Procedures"


def test_classify_hcpcs_screening():
    assert classify_hcpcs("G0101") == "Screening & POC"
    assert classify_hcpcs("Q0091") == "Screening & POC"


def test_classify_hcpcs_antepartum():
    assert classify_hcpcs("59025") == "Antepartum Surveillance"


def test_classify_hcpcs_unknown():
    assert classify_hcpcs("00000") == "Other"


def test_build_peer_cohort_filters_by_min_services():
    data = [
        {"Rndrng_NPI": "111", "Tot_Srvcs": "80", "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "111", "Tot_Srvcs": "30", "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "222", "Tot_Srvcs": "40", "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cohort = build_peer_cohort(data, min_services=100)
    assert "111" in cohort
    assert "222" not in cohort


def test_build_peer_cohort_excludes_organizations():
    data = [
        {"Rndrng_NPI": "111", "Tot_Srvcs": "200", "Rndrng_Prvdr_Ent_Cd": "O"},
    ]
    cohort = build_peer_cohort(data, min_services=100)
    assert "111" not in cohort


def test_detect_subspecialist():
    nppes = [
        {"npi": "111", "taxonomy_code": "207V00000X"},
        {"npi": "222", "taxonomy_code": "207VM0101X"},
    ]
    assert detect_subspecialist("111", nppes) == (False, "")
    assert detect_subspecialist("222", nppes) == (True, "Maternal-Fetal Medicine")
    assert detect_subspecialist("999", nppes) == (False, "")


def test_compute_percentile():
    dist = [10, 20, 30, 40, 50]
    assert compute_percentile(10, dist) == pytest.approx(0.0, abs=0.15)
    assert compute_percentile(50, dist) == pytest.approx(1.0, abs=0.15)
    assert compute_percentile(30, dist) == pytest.approx(0.5, abs=0.15)


from pipeline.adapters.cms_physician import CMSPhysicianAdapter


def test_cms_adapter_get_provider_billing():
    adapter = CMSPhysicianAdapter()
    data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "100"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99214", "Tot_Srvcs": "50"},
        {"Rndrng_NPI": "222", "HCPCS_Cd": "99213", "Tot_Srvcs": "80"},
    ]
    grouped = adapter.get_provider_billing(data)
    assert len(grouped) == 2
    assert len(grouped["111"]) == 2
    assert len(grouped["222"]) == 1


def test_cms_adapter_get_peer_cohort():
    adapter = CMSPhysicianAdapter()
    data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "80",
         "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99214", "Tot_Srvcs": "30",
         "Rndrng_Prvdr_Ent_Cd": "I"},
        {"Rndrng_NPI": "222", "HCPCS_Cd": "99213", "Tot_Srvcs": "40",
         "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cohort = adapter.get_peer_cohort(data, min_services=100)
    assert "111" in cohort
    assert "222" not in cohort


def test_cms_adapter_fetch_from_cache(tmp_path):
    import json as _json
    cache_file = tmp_path / "test_cache.json"
    test_data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "100",
         "Rndrng_Prvdr_Ent_Cd": "I"},
    ]
    cache_file.write_text(_json.dumps(test_data))
    adapter = CMSPhysicianAdapter(cache_path=str(cache_file))
    result = adapter.fetch(force_refresh=False)
    assert len(result) == 1
    assert result[0]["Rndrng_NPI"] == "111"


def _make_billing(npi, codes_with_services):
    return [
        {"Rndrng_NPI": npi, "HCPCS_Cd": code, "Tot_Srvcs": str(svc),
         "Tot_Benes": str(svc), "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "100", "Avg_Mdcr_Alowd_Amt": "50",
         "Avg_Mdcr_Pymt_Amt": "40"}
        for code, svc in codes_with_services
    ]


from pipeline.peer_comparison import score_peer_comparison, build_reference_set


def test_build_reference_set():
    cohort = {
        "A": _make_billing("A", [("99213", 100), ("99214", 50), ("G0101", 30)]),
        "B": _make_billing("B", [("99213", 80), ("G0101", 20)]),
        "C": _make_billing("C", [("99213", 60), ("99214", 40), ("76830", 10)]),
    }
    ref = build_reference_set(cohort, min_prevalence=0.5)
    assert "99213" in ref
    assert "G0101" in ref
    assert "99214" in ref
    assert "76830" not in ref


def test_score_peer_comparison_full_scope():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("Q0091", 20),
            ("76830", 15), ("58558", 10),
        ]),
        "B": _make_billing("B", [
            ("99213", 80), ("99214", 40), ("G0101", 25), ("Q0091", 15),
            ("76830", 12), ("58558", 8),
        ]),
    }
    results = score_peer_comparison(cohort)
    assert "A" in results
    assert 0 <= results["A"]["score"] <= 100
    assert "code_coverage" in results["A"]
    assert "category_coverage" in results["A"]
    assert "volume_concordance" in results["A"]


def test_score_peer_comparison_narrow_provider():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("Q0091", 20),
            ("76830", 15), ("58558", 10),
        ]),
        "B": _make_billing("B", [("99213", 80)]),
    }
    results = score_peer_comparison(cohort)
    assert results["B"]["score"] < results["A"]["score"]


from pipeline.volume_adequacy import score_volume_adequacy, VOLUME_CATEGORIES


def test_volume_categories_defined():
    assert len(VOLUME_CATEGORIES) == 10
    assert "Colposcopy" in VOLUME_CATEGORIES
    assert "Obstetric Deliveries" in VOLUME_CATEGORIES


def test_volume_adequacy_all_ok():
    cohort = {
        "A": _make_billing("A", [("G0101", 100), ("57452", 30), ("58558", 20)]),
        "B": _make_billing("B", [("G0101", 80), ("57452", 25), ("58558", 15)]),
    }
    results = score_volume_adequacy(cohort)
    assert results["A"]["score"] == 100.0
    assert results["A"]["ok_count"] == results["A"]["detected_count"]


def test_volume_adequacy_trace_billing():
    cohort = {
        "A": _make_billing("A", [("G0101", 100), ("57452", 30)]),
        "B": _make_billing("B", [("G0101", 80), ("57452", 30)]),
        "C": _make_billing("C", [("G0101", 90), ("57452", 2)]),
    }
    results = score_volume_adequacy(cohort)
    assert results["C"]["score"] < 100.0
    assert results["C"]["flag_count"] >= 1


def test_volume_adequacy_no_detected():
    cohort = {
        "A": _make_billing("A", [("99999", 100)]),
    }
    results = score_volume_adequacy(cohort)
    assert results["A"]["score"] == 50.0


from pipeline.payer_diversity import score_payer_diversity


def test_payer_diversity_dual_payer():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("99214", 50), ("G0101", 30), ("76830", 15),
            ("58558", 10), ("59400", 5),
        ]),
    }
    nppes_npis = {"A", "B", "C"}
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["A"]["score"] > 50.0
    assert results["A"]["is_single_payer"] is False


def test_payer_diversity_single_payer_medicare():
    cohort = {
        "X": _make_billing("X", [("99213", 100)]),
    }
    nppes_npis = {"Y", "Z"}
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["X"]["score"] == 50.0
    assert results["X"]["is_single_payer"] is True


def test_payer_diversity_p90_cap():
    cohort = {
        "A": _make_billing("A", [
            ("99213", 100), ("59400", 10), ("59025", 5),
            ("76830", 15), ("58558", 10), ("G0101", 30),
        ]),
        "B": _make_billing("B", [("99213", 80), ("G0101", 20)]),
    }
    nppes_npis = {"A", "B"}
    results = score_payer_diversity(cohort, nppes_npis)
    assert results["A"]["score"] >= results["B"]["score"]


from pipeline.billing_quality import score_billing_quality


def test_billing_quality_normal_provider():
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
             "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99214", "Tot_Srvcs": "100",
             "Tot_Benes": "90", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "200", "Avg_Mdcr_Alowd_Amt": "110",
             "Avg_Mdcr_Pymt_Amt": "90"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "G0101", "Tot_Srvcs": "50",
             "Tot_Benes": "50", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
             "Avg_Mdcr_Pymt_Amt": "35"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "Q0091", "Tot_Srvcs": "45",
             "Tot_Benes": "45", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "50", "Avg_Mdcr_Alowd_Amt": "28",
             "Avg_Mdcr_Pymt_Amt": "22"},
        ],
        "B": [
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99213", "Tot_Srvcs": "180",
             "Tot_Benes": "160", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "145", "Avg_Mdcr_Alowd_Amt": "78",
             "Avg_Mdcr_Pymt_Amt": "63"},
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99214", "Tot_Srvcs": "120",
             "Tot_Benes": "100", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "195", "Avg_Mdcr_Alowd_Amt": "108",
             "Avg_Mdcr_Pymt_Amt": "88"},
            {"Rndrng_NPI": "B", "HCPCS_Cd": "G0101", "Tot_Srvcs": "40",
             "Tot_Benes": "40", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "78", "Avg_Mdcr_Alowd_Amt": "44",
             "Avg_Mdcr_Pymt_Amt": "34"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "A" in results
    assert 0 <= results["A"]["score"] <= 100
    assert "charge_score" in results["A"]
    assert "ratio_score" in results["A"]
    assert "charge_ratio" in results["A"]
    assert "triggered_red_flags" in results["A"]


def test_billing_quality_upcoding_detected():
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99215", "Tot_Srvcs": "300",
             "Tot_Benes": "250", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "300", "Avg_Mdcr_Alowd_Amt": "160",
             "Avg_Mdcr_Pymt_Amt": "130"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "50",
             "Tot_Benes": "45", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
        ],
        "B": [
            {"Rndrng_NPI": "B", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
             "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "R1" in results["A"]["triggered_red_flags"]


def test_billing_quality_single_code_dominance():
    cohort = {
        "A": [
            {"Rndrng_NPI": "A", "HCPCS_Cd": "99213", "Tot_Srvcs": "500",
             "Tot_Benes": "400", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
             "Avg_Mdcr_Pymt_Amt": "65"},
            {"Rndrng_NPI": "A", "HCPCS_Cd": "G0101", "Tot_Srvcs": "20",
             "Tot_Benes": "20", "Rndrng_Prvdr_Ent_Cd": "I",
             "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
             "Avg_Mdcr_Pymt_Amt": "35"},
        ],
    }
    results = score_billing_quality(cohort)
    assert "R3" in results["A"]["triggered_red_flags"]


from pipeline.utilization_scoring import score_all_utilization


def test_score_all_utilization(conn):
    billing_data = [
        {"Rndrng_NPI": "111", "HCPCS_Cd": "99213", "Tot_Srvcs": "200",
         "Tot_Benes": "180", "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "150", "Avg_Mdcr_Alowd_Amt": "80",
         "Avg_Mdcr_Pymt_Amt": "65",
         "Rndrng_Prvdr_Last_Org_Name": "Smith",
         "Rndrng_Prvdr_First_Name": "Jane"},
        {"Rndrng_NPI": "111", "HCPCS_Cd": "G0101", "Tot_Srvcs": "50",
         "Tot_Benes": "50", "Rndrng_Prvdr_Ent_Cd": "I",
         "Avg_Sbmtd_Chrg": "80", "Avg_Mdcr_Alowd_Amt": "45",
         "Avg_Mdcr_Pymt_Amt": "35",
         "Rndrng_Prvdr_Last_Org_Name": "Smith",
         "Rndrng_Prvdr_First_Name": "Jane"},
    ]
    nppes_data = [{"npi": "111", "taxonomy_code": "207V00000X"}]
    count = score_all_utilization(conn, billing_data, nppes_data, state="MA")
    assert count == 1
    result = get_utilization_score(conn, "111")
    assert result is not None
    assert result["peer_comparison_score"] is not None
    assert result["volume_adequacy_score"] is not None
    assert result["billing_quality_score"] is not None
