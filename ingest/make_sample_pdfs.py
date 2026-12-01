from pathlib import Path
import pymupdf

out_dir = Path("data/pdfs")
out_dir.mkdir(parents=True, exist_ok=True)


def make_pdf(filename: str, title: str, sections: list[tuple[str, str, list[list[str]] | None]]) -> None:
    doc = pymupdf.open()
    for sec_title, body, table_rows in sections:
        page = doc.new_page()
        y = 50
        page.insert_text((50, y), title, fontsize=15)
        y += 28
        page.insert_text((50, y), sec_title, fontsize=12)
        y += 22
        for line in body.splitlines():
            page.insert_text((50, y), line, fontsize=10.5)
            y += 16
        if table_rows:
            y += 10
            rect = pymupdf.Rect(50, y, 540, min(y + 28 * (len(table_rows) + 1), 740))
            page.draw_rect(rect)
            row_h = rect.height / len(table_rows)
            col_w = rect.width / len(table_rows[0])
            for r_idx, row in enumerate(table_rows):
                ry = rect.y0 + r_idx * row_h
                if r_idx > 0:
                    page.draw_line((rect.x0, ry), (rect.x1, ry))
                for c_idx, cell in enumerate(row):
                    cx = rect.x0 + c_idx * col_w
                    if c_idx > 0:
                        page.draw_line((cx, rect.y0), (cx, rect.y1))
                    page.insert_text((cx + 6, ry + 16), cell, fontsize=9.5)
    doc.save(out_dir / filename)
    doc.close()


make_pdf(
    "carevoice_outpatient_manual.pdf",
    "CAREVOICE OUTPATIENT OPERATIONS MANUAL",
    [
        (
            "1. APPOINTMENT SCHEDULING AND CANCELLATION POLICY",
            "Outpatient consultations can be booked via the CareVoice app or reception desk.\n"
            "Patients may reschedule or cancel free of charge up to 4 hours before the slot.\n"
            "Late cancellations within 4 hours may incur a scheduling fee for specialist slots.",
            [
                ["Department", "OPD Days", "Timing"],
                ["General Medicine", "Mon - Sat", "8:00 AM - 8:00 PM"],
                ["Cardiology", "Mon - Sat", "9:00 AM - 5:00 PM"],
                ["Dermatology", "Tue, Thu, Sat", "10:00 AM - 4:00 PM"],
            ],
        ),
        (
            "2. DIAGNOSTIC LAB AND FASTING GUIDELINES",
            "Routine blood tests such as CBC are typically ready within 4 hours.\n"
            "Fasting blood glucose and lipid profile require 10 to 12 hours of fasting with water only.\n"
            "Home sample collection is available between 6:30 AM and 11:00 AM for a Rs 100 fee.",
            [
                ["Test Panel", "Fasting Required", "Turnaround Time"],
                ["CBC", "No", "4 hours"],
                ["Fasting Glucose & Lipid", "10-12 hours", "6 hours"],
                ["HbA1c", "No", "8 hours"],
            ],
        ),
    ],
)

make_pdf(
    "carevoice_billing_insurance_policy.pdf",
    "CAREVOICE BILLING AND INSURANCE POLICY",
    [
        (
            "3. CONSULTATION FEES AND PAYMENT MODES",
            "Standard general physician consultation fee is Rs 500 including one follow-up in 5 days.\n"
            "Accepted payment modes include UPI, credit/debit cards, net banking, and cash.\n"
            "Itemized invoices are sent automatically and accessible in Billing History.",
            [
                ["Service", "Standard Fee", "Follow-Up Window"],
                ["General Physician", "Rs 500", "5 days (1 free)"],
                ["Specialist OPD", "Rs 800", "7 days (1 free)"],
                ["Home Phlebotomy", "Rs 100", "N/A"],
            ],
        ),
        (
            "4. CASHLESS INSURANCE AND PRE-AUTHORIZATION",
            "Cashless hospitalization is supported with empanelled TPA and insurer partners.\n"
            "Pre-authorization approval generally takes 2 to 4 hours after document submission.\n"
            "Discharge billing takes up to 2 hours for self-pay and 4 hours for insurance cases.",
            [
                ["Case Type", "Approval / Settlement Window", "Required Docs"],
                ["Pre-Authorization", "2-4 hours", "Policy ID + Govt ID"],
                ["Self-Pay Discharge", "Up to 2 hours", "Discharge Summary"],
                ["Insurance Discharge", "Up to 4 hours", "Final Insurer Approval"],
            ],
        ),
    ],
)

make_pdf(
    "opspilot_emergency_triage_sop.pdf",
    "OPSPILOT EMERGENCY AND TRIAGE SOP",
    [
        (
            "5. EMERGENCY TRIAGE AND AMBULANCE DISPATCH",
            "Emergency and trauma services operate 24/7 at Gate 1 ground floor.\n"
            "Call 108 or the direct cardiac ambulance line 0824-2201999 for urgent dispatch.\n"
            "Critical lab or vitals alerts trigger immediate escalation to the triage lead.",
            [
                ["Triage Level", "Target Assessment", "Clinical Scope"],
                ["Level 1 - Resuscitation", "Immediate (0 min)", "Cardiac arrest, severe trauma"],
                ["Level 2 - Emergent", "Under 10 minutes", "Chest pain, stroke signs"],
                ["Level 3 - Urgent", "Under 30 minutes", "High fever, fractures"],
            ],
        ),
        (
            "6. INPATIENT VISITING AND DISCHARGE PROTOCOL",
            "General ward visiting hours run daily from 4:00 PM to 7:00 PM.\n"
            "ICU visits are limited to 15 minutes at 11:00 AM and 5:00 PM with one attendant pass.\n"
            "On-site 24/7 blood bank and pediatric ER coverage remain active overnight.",
            [
                ["Unit", "Visiting Window", "Attendant Limit"],
                ["General Ward", "4:00 PM - 7:00 PM", "1 visitor at bedside"],
                ["ICU", "11:00 AM & 5:00 PM (15m)", "1 room pass"],
                ["Emergency Wing", "24/7", "1 family attendant"],
            ],
        ),
    ],
)

print("Generated 3 PDFs in data/pdfs/")