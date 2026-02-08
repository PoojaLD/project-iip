from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime
import os

def generate_inspection_pdf(data, score, risk, inspector_name):
    os.makedirs("generated_reports", exist_ok=True)

    filename = f"generated_reports/inspection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4

    # HEADER
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, height - 50, "Government of Karnataka")

    c.setFont("Helvetica", 12)
    c.drawCentredString(
        width / 2, height - 80,
        "Department of Health & Family Welfare – Inspection Report"
    )

    # LINE
    c.line(50, height - 100, width - 50, height - 100)

    y = height - 140
    c.setFont("Helvetica", 11)

    def draw(label, value):
        nonlocal y
        c.drawString(60, y, f"{label}: {value}")
        y -= 20

    # FACILITY DETAILS
    draw("Facility Name", data.get("facility_name"))
    draw("Facility Type", data.get("facility_type"))
    draw("District", data.get("district"))
    draw("Inspection Date", data.get("inspection_date", "N/A"))

    y -= 10
    draw("Inspector", inspector_name)
    draw("Risk Score", score)
    draw("Risk Category", risk)

    y -= 30
    c.setFont("Helvetica-Bold", 12)
    c.drawString(60, y, "Official Remarks:")
    y -= 20

    c.setFont("Helvetica", 11)
    remarks = data.get("remarks", "No remarks provided.")
    c.drawString(60, y, remarks)

    y -= 60
    c.drawString(60, y, "Authorized Signatory:")
    c.drawString(width - 200, y, "_____________________")

    c.save()
    return filename
