"""Create Excel file documenting all 45 ACOG guidelines with data source availability."""
import json
import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

CATALOG_PATH = os.path.join(os.path.dirname(__file__), "config", "guidelines_catalog.json")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sources", "ACOG_45_Guidelines_Data_Sources.xlsx")

# Data availability mapping: guideline_id -> {status, source_name, source_url, level, notes}
DATA_AVAILABILITY = {
    # ===== ACTIVE NOW (9) — we have data today =====
    "ACOG-OCC-1": {"status": "ACTIVE NOW", "source_name": "MA DPH Birth Report + Leapfrog", "source_url": "https://www.mass.gov/doc/2022-birth-report/download", "level": "Facility", "notes": "Table 20 in birth report: primary cesarean rate by hospital. Leapfrog has NTSV rate (sample data)."},
    "ACOG-PB-205": {"status": "ACTIVE NOW", "source_name": "MA DPH Birth Report", "source_url": "https://www.mass.gov/doc/2022-birth-report/download", "level": "Facility", "notes": "Table 20: VBAC rate by hospital"},
    "ACOG-PB-198-EPIS": {"status": "ACTIVE NOW", "source_name": "Leapfrog Group", "source_url": "https://www.leapfroggroup.org/compare-hospitals", "level": "Facility", "notes": "Episiotomy rate. Currently sample data — real data requires manual lookup per hospital or paid license."},
    "CMS-PC-07": {"status": "ACTIVE NOW", "source_name": "CMS Care Compare API", "source_url": "https://data.cms.gov/provider-data/api/1/datastore/query/ynj2-r877/0", "level": "Facility", "notes": "Patient Safety Indicator composite used as severe morbidity proxy. API filtered to state=MA."},
    "TJC-PC-06": {"status": "ACTIVE NOW", "source_name": "Leapfrog Group", "source_url": "https://www.leapfroggroup.org/compare-hospitals", "level": "Facility", "notes": "Unexpected newborn complications. Currently sample data."},
    "TJC-PC-05": {"status": "ACTIVE NOW", "source_name": "Leapfrog Group", "source_url": "https://www.leapfroggroup.org/compare-hospitals", "level": "Facility", "notes": "Exclusive breast milk feeding rate. Currently sample data."},
    "ACOG-PRENATAL-TIMING": {"status": "ACTIVE NOW", "source_name": "CDC WONDER Natality", "source_url": "https://wonder.cdc.gov/natality.html", "level": "State (T2 proxy)", "notes": "% receiving prenatal care in first trimester. State-level data distributed to all MA facilities as T2 proxy."},
    "ACOG-PB-171-PROXY": {"status": "ACTIVE NOW", "source_name": "CDC WONDER Natality", "source_url": "https://wonder.cdc.gov/natality.html", "level": "State (T2 proxy)", "notes": "Preterm birth rate per 100 live births. State-level T2 proxy."},
    "ACOG-OUTCOME-LBW": {"status": "ACTIVE NOW", "source_name": "CDC WONDER Natality", "source_url": "https://wonder.cdc.gov/natality.html", "level": "State (T2 proxy)", "notes": "Low birthweight rate per 100 live births. State-level T2 proxy."},

    # ===== GET WITH CHIA (+11) =====
    "ACOG-PB-205-SUCCESS": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "VBAC success rate. ICD-10 procedure codes for TOLAC/VBAC per attending physician NPI."},
    "ACOG-PB-198": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "3rd/4th degree laceration rate. ICD-10 codes O70.2 (third degree) and O70.3 (fourth degree)."},
    "ACOG-CO-766": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Elective induction before 39 weeks. Cross-reference induction procedure codes with gestational age from DRG."},
    "ACOG-PB-190": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "GDM screening rate. Glucose tolerance test procedure codes (CPT 82947, 82950, 82951)."},
    "ACOG-PB-222": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Preeclampsia aspirin prophylaxis. Proxy via O14.x diagnosis codes + aspirin prescription codes."},
    "ACOG-PB-171": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Antenatal corticosteroid administration. Betamethasone/dexamethasone procedure or Rx codes."},
    "ACOG-PB-188": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "GBS prophylaxis rate. Antibiotic administration codes + GBS diagnosis B95.1 or O36.0."},
    "ACOG-CO-701": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Minimally invasive hysterectomy rate. Compare laparoscopic (0UTC0ZZ) vs open (0UT90ZZ) hysterectomy procedure codes."},
    "ACOG-PB-195": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Surgical antibiotic prophylaxis. Antibiotic admin code timed within 1 hour of surgical incision."},
    "ACOG-PB-196": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "VTE risk assessment. VTE prophylaxis procedure codes (heparin, compression devices)."},
    "ACOG-CO-766-AUGMENT": {"status": "GET WITH CHIA", "source_name": "CHIA Case Mix Database", "source_url": "https://www.chiamass.gov/case-mix-application-documents/", "level": "Provider", "notes": "Labor augmentation rate. Oxytocin administration procedure codes."},

    # ===== GET WITH HEDIS (+7) =====
    "ACOG-CO-736": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — PPC measure", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Postpartum visit within 7-84 days. HEDIS PPC (Postpartum Care) measure. Email quality@masshealth.gov for raw rate tables."},
    "ACOG-CO-757": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — PRS-E measure", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Perinatal depression screening rate. HEDIS PRS-E measure. Email quality@masshealth.gov for raw rate tables."},
    "ACOG-CO-670": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — CCP measure", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Postpartum contraceptive care within 3/60 days. HEDIS CCP measure."},
    "ACOG-PB-168": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — CCS measure", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Cervical cancer screening rate (Pap/HPV). HEDIS CCS measure."},
    "ACOG-LARC": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — CCW measure", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "LARC contraceptive counseling rate. HEDIS CCW (Contraceptive Care — All Women) measure."},
    "ACOG-CO-711": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — SUD screening", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Opioid/substance use screening (SBIRT). Email quality@masshealth.gov for raw rate tables."},
    "ACOG-CO-736-TIMING": {"status": "GET WITH HEDIS", "source_name": "MassHealth HEDIS — PPC timeliness", "source_url": "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources", "level": "MCO plan (T2 proxy)", "notes": "Early postpartum visit within 3 weeks. HEDIS PPC timeliness component."},
}

DOMAIN_LABELS = {
    "labor_delivery": "Labor & Delivery",
    "prenatal": "Prenatal Care",
    "maternal_safety": "Maternal Safety",
    "postpartum": "Postpartum Care",
    "gynecologic": "Gynecologic Care",
    "equity_mental_health": "Equity & Mental Health",
}

STATUS_ORDER = {"ACTIVE NOW": 0, "GET WITH CHIA": 1, "GET WITH HEDIS": 2, "SELF-ATTESTATION ONLY": 3}
DOMAIN_ORDER = {"labor_delivery": 0, "prenatal": 1, "maternal_safety": 2, "postpartum": 3, "gynecologic": 4, "equity_mental_health": 5}


def main():
    with open(CATALOG_PATH) as f:
        guidelines = json.load(f)

    # Fill in self-attestation for anything not mapped
    for g in guidelines:
        if g["guideline_id"] not in DATA_AVAILABILITY:
            DATA_AVAILABILITY[g["guideline_id"]] = {
                "status": "SELF-ATTESTATION ONLY",
                "source_name": "Provider/facility self-report",
                "source_url": "N/A",
                "level": "Provider (unverified)",
                "notes": "No external data source — requires provider to attest compliance",
            }

    # Sort
    sorted_guidelines = sorted(guidelines, key=lambda g: (
        STATUS_ORDER.get(DATA_AVAILABILITY[g["guideline_id"]]["status"], 99),
        DOMAIN_ORDER.get(g["domain"], 99),
        g["guideline_id"],
    ))

    # Styles
    GREEN = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")
    BLUE = PatternFill(start_color="E3F2FD", end_color="E3F2FD", fill_type="solid")
    YELLOW = PatternFill(start_color="FFF8E1", end_color="FFF8E1", fill_type="solid")
    GRAY = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
    HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
    BOLD = Font(bold=True, size=10)
    NORMAL = Font(size=10)
    LINK_FONT = Font(color="0563C1", underline="single", size=10)
    WRAP = Alignment(wrap_text=True, vertical="top")
    THIN = Border(
        left=Side(style="thin", color="D0D0D0"), right=Side(style="thin", color="D0D0D0"),
        top=Side(style="thin", color="D0D0D0"), bottom=Side(style="thin", color="D0D0D0"),
    )
    STATUS_FILLS = {"ACTIVE NOW": GREEN, "GET WITH CHIA": BLUE, "GET WITH HEDIS": YELLOW, "SELF-ATTESTATION ONLY": GRAY}

    wb = openpyxl.Workbook()

    # ===== Sheet 1: All 45 Guidelines =====
    ws = wb.active
    ws.title = "All 45 Guidelines"

    headers = ["#", "Guideline ID", "ACOG Document", "Domain", "Metric Name",
               "Status", "Data Source", "Data Source URL", "Data Level",
               "Tier", "Scoring Method", "Target", "Worst", "Direction", "Notes"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = WRAP
        cell.border = THIN

    for i, g in enumerate(sorted_guidelines, 1):
        row = i + 1
        avail = DATA_AVAILABILITY[g["guideline_id"]]
        fill = STATUS_FILLS.get(avail["status"], GRAY)

        values = [
            i, g["guideline_id"], g["acog_document"],
            DOMAIN_LABELS.get(g["domain"], g["domain"]),
            g["metric_name"], avail["status"], avail["source_name"],
            avail["source_url"], avail["level"], g["data_tier"],
            g["scoring_method"], g["target"], g["worst"],
            g["direction"].replace("_", " "), avail["notes"],
        ]
        for col, val in enumerate(values, 1):
            cell = ws.cell(row=row, column=col, value=val)
            cell.fill = fill
            cell.font = NORMAL
            cell.alignment = WRAP
            cell.border = THIN
            if col == 8 and val and str(val).startswith("http"):
                cell.font = LINK_FONT
                cell.hyperlink = str(val)

    widths = [4, 22, 28, 20, 35, 22, 32, 55, 18, 6, 12, 8, 8, 16, 65]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    # ===== Sheet 2: Summary =====
    ws2 = wb.create_sheet("Summary")
    ws2.cell(row=1, column=1, value="Status").font = BOLD
    ws2.cell(row=1, column=2, value="Count").font = BOLD
    ws2.cell(row=1, column=3, value="What It Means").font = BOLD
    ws2.cell(row=1, column=4, value="Cost").font = BOLD
    ws2.cell(row=1, column=5, value="Timeline").font = BOLD

    summary = [
        ("ACTIVE NOW", 9, "We have this data today and are scoring on it", "Free", "Already done"),
        ("GET WITH CHIA", 11, "Available from CHIA Case Mix Database", "$0-5K (fee waiver possible)", "2-4 weeks"),
        ("GET WITH HEDIS", 7, "Available from MassHealth quality reports", "Free", "1-2 weeks"),
        ("SELF-ATTESTATION ONLY", 18, "No external source — provider must self-report", "Free", "Requires provider portal"),
    ]
    for i, (status, count, meaning, cost, timeline) in enumerate(summary, 2):
        ws2.cell(row=i, column=1, value=status).fill = STATUS_FILLS[status]
        ws2.cell(row=i, column=2, value=count)
        ws2.cell(row=i, column=3, value=meaning)
        ws2.cell(row=i, column=4, value=cost)
        ws2.cell(row=i, column=5, value=timeline)

    ws2.cell(row=7, column=1, value="TOTAL OBTAINABLE").font = BOLD
    ws2.cell(row=7, column=2, value=27).font = BOLD
    ws2.cell(row=7, column=3, value="60% of all 45 guidelines — covers all 6 ACOG domains").font = BOLD

    ws2.cell(row=9, column=1, value="CHIA Application:").font = BOLD
    ws2.cell(row=9, column=2, value="casemix.data@chiamass.gov")
    cell = ws2.cell(row=9, column=3, value="https://www.chiamass.gov/case-mix-application-documents/")
    cell.font = LINK_FONT
    cell.hyperlink = "https://www.chiamass.gov/case-mix-application-documents/"

    ws2.cell(row=10, column=1, value="HEDIS Request:").font = BOLD
    ws2.cell(row=10, column=2, value="quality@masshealth.gov")
    cell = ws2.cell(row=10, column=3, value="https://www.mass.gov/info-details/masshealth-quality-reports-and-resources")
    cell.font = LINK_FONT
    cell.hyperlink = "https://www.mass.gov/info-details/masshealth-quality-reports-and-resources"

    ws2.column_dimensions['A'].width = 28
    ws2.column_dimensions['B'].width = 12
    ws2.column_dimensions['C'].width = 60
    ws2.column_dimensions['D'].width = 28
    ws2.column_dimensions['E'].width = 20

    wb.save(OUTPUT_PATH)
    print(f"Saved to {OUTPUT_PATH}")

    for status, count, meaning, cost, timeline in summary:
        print(f"  {status:25s} {count:3d}  {meaning}")
    print(f"  {'TOTAL':25s} {45:3d}")
    print(f"  {'OBTAINABLE':25s} {27:3d}  (60%)")


if __name__ == "__main__":
    main()
