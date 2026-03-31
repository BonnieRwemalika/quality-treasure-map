import json
import sqlite3
from pipeline.models import MetricRecord, EntityScore


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS metric_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            guideline_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            metric_value REAL NOT NULL,
            metric_unit TEXT NOT NULL,
            data_tier TEXT NOT NULL,
            data_source TEXT NOT NULL,
            reporting_period TEXT NOT NULL,
            benchmark_value REAL,
            benchmark_source TEXT,
            UNIQUE(entity_id, guideline_id)
        );
        CREATE TABLE IF NOT EXISTS entity_scores (
            entity_id TEXT PRIMARY KEY,
            entity_type TEXT NOT NULL,
            entity_name TEXT NOT NULL,
            composite_score REAL,
            domain_scores TEXT NOT NULL,
            coverage_pct REAL,
            score_basis TEXT NOT NULL,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS guideline_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            guideline_id TEXT NOT NULL,
            domain TEXT NOT NULL,
            raw_score REAL NOT NULL,
            adjusted_score REAL NOT NULL,
            data_tier TEXT NOT NULL,
            score_basis TEXT NOT NULL,
            metric_value REAL NOT NULL,
            benchmark_value REAL,
            UNIQUE(entity_id, guideline_id)
        );
        CREATE TABLE IF NOT EXISTS provider_affiliations (
            provider_npi TEXT NOT NULL,
            facility_ccn TEXT NOT NULL,
            affiliation_weight REAL DEFAULT 1.0,
            source TEXT NOT NULL,
            confidence REAL DEFAULT 0.5,
            PRIMARY KEY (provider_npi, facility_ccn)
        );
        CREATE TABLE IF NOT EXISTS state_adapters (
            state_code TEXT PRIMARY KEY,
            state_name TEXT NOT NULL,
            adapter_status TEXT NOT NULL DEFAULT 'planned',
            facility_count INTEGER DEFAULT 0,
            provider_count INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS utilization_scores (
            npi TEXT PRIMARY KEY,
            provider_name TEXT NOT NULL,
            taxonomy_code TEXT,
            is_subspecialist BOOLEAN DEFAULT 0,
            state TEXT NOT NULL,
            peer_comparison_score REAL,
            volume_adequacy_score REAL,
            payer_diversity_score REAL,
            billing_quality_score REAL,
            utilization_composite REAL,
            acog_composite REAL,
            overall_composite REAL,
            detail_json TEXT NOT NULL,
            scored_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    return conn


def insert_metric_records(conn, records):
    conn.executemany(
        """INSERT OR REPLACE INTO metric_records
           (entity_id, entity_type, entity_name, guideline_id, domain,
            metric_value, metric_unit, data_tier, data_source, reporting_period,
            benchmark_value, benchmark_source)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        [(r.entity_id, r.entity_type, r.entity_name, r.guideline_id, r.domain,
          r.metric_value, r.metric_unit, r.data_tier, r.data_source, r.reporting_period,
          r.benchmark_value, r.benchmark_source) for r in records])
    conn.commit()


def insert_entity_score(conn, entity):
    domain_json = json.dumps({d: ds.to_dict() for d, ds in entity.domain_scores.items()})
    conn.execute(
        """INSERT OR REPLACE INTO entity_scores
           (entity_id, entity_type, entity_name, composite_score, domain_scores,
            coverage_pct, score_basis) VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (entity.entity_id, entity.entity_type, entity.entity_name,
         entity.composite_score, domain_json, entity.coverage_pct, entity.score_basis))
    conn.commit()


def get_entity_score(conn, entity_id):
    cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_id = ?", (entity_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    result = dict(row)
    result["domain_scores"] = json.loads(result["domain_scores"])
    return result


def get_all_facilities(conn):
    cursor = conn.execute("SELECT * FROM entity_scores WHERE entity_type = 'facility' ORDER BY composite_score DESC")
    results = []
    for row in cursor.fetchall():
        r = dict(row)
        r["domain_scores"] = json.loads(r["domain_scores"])
        results.append(r)
    return results


def insert_affiliations(conn, affiliations: list[dict]) -> None:
    """Upsert a list of affiliation dicts to the provider_affiliations table."""
    conn.executemany(
        """INSERT OR REPLACE INTO provider_affiliations
           (provider_npi, facility_ccn, affiliation_weight, source, confidence)
           VALUES (:provider_npi, :facility_ccn, :affiliation_weight, :source, :confidence)""",
        [
            {
                "provider_npi": a["provider_npi"],
                "facility_ccn": a["facility_ccn"],
                "affiliation_weight": a.get("affiliation_weight", 1.0),
                "source": a.get("source", "unknown"),
                "confidence": a.get("confidence", 0.5),
            }
            for a in affiliations
        ],
    )
    conn.commit()


def get_affiliations(conn, provider_npi=None) -> list[dict]:
    """Query affiliations, optionally filtered by provider NPI."""
    if provider_npi is not None:
        cursor = conn.execute(
            "SELECT * FROM provider_affiliations WHERE provider_npi = ?",
            (provider_npi,),
        )
    else:
        cursor = conn.execute("SELECT * FROM provider_affiliations")
    return [dict(row) for row in cursor.fetchall()]


def insert_utilization_score(conn, row: dict) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO utilization_scores
           (npi, provider_name, taxonomy_code, is_subspecialist, state,
            peer_comparison_score, volume_adequacy_score, payer_diversity_score,
            billing_quality_score, utilization_composite, acog_composite,
            overall_composite, detail_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            row["npi"], row["provider_name"], row.get("taxonomy_code"),
            row.get("is_subspecialist", False), row["state"],
            row.get("peer_comparison_score"), row.get("volume_adequacy_score"),
            row.get("payer_diversity_score"), row.get("billing_quality_score"),
            row.get("utilization_composite"), row.get("acog_composite"),
            row.get("overall_composite"), row["detail_json"],
        ),
    )
    conn.commit()


def get_utilization_score(conn, npi: str) -> dict | None:
    cursor = conn.execute("SELECT * FROM utilization_scores WHERE npi = ?", (npi,))
    row = cursor.fetchone()
    return dict(row) if row else None


def upsert_state_status(
    conn,
    state_code: str,
    state_name: str,
    status: str,
    facility_count: int,
    provider_count: int,
) -> None:
    """Insert or replace a row in the state_adapters table."""
    conn.execute(
        """INSERT OR REPLACE INTO state_adapters
           (state_code, state_name, adapter_status, facility_count, provider_count)
           VALUES (?, ?, ?, ?, ?)""",
        (state_code.upper(), state_name, status, facility_count, provider_count),
    )
    conn.commit()
