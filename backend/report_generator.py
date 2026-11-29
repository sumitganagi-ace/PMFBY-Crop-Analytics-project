
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image
)

from pathlib import Path
from datetime import datetime


def generate_crop_report(report_data, output_path):

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#176B45"),
        fontSize=19,
        spaceAfter=10
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        textColor=colors.HexColor("#176B45"),
        spaceBefore=12,
        spaceAfter=7
    )

    normal_style = styles["BodyText"]

    story = []

    # Report title
    story.append(
        Paragraph(
            "PMFBY - AI CROP INSPECTION REPORT",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Preliminary AI-assisted crop analysis",
            ParagraphStyle(
                "Subtitle",
                parent=normal_style,
                alignment=TA_CENTER
            )
        )
    )

    story.append(Spacer(1, 15))

    # Report information
    story.append(
        Paragraph("Report Information", heading_style)
    )

    story.append(
        Paragraph(
            "Generated on: " + datetime.now().strftime(
                "%d-%m-%Y %I:%M %p"
            ),
            normal_style
        )
    )

    # Farmer details
    story.append(
        Paragraph("Farmer Details", heading_style)
    )

    farmer = report_data.get("farmer", {})

    farmer_data = [
        ["Field", "Information"],
        ["Farmer Name", str(farmer.get("name", "N/A"))],
        ["Mobile Number", str(farmer.get("mobile", "N/A"))],
        ["State", str(farmer.get("state", "N/A"))],
        ["District", str(farmer.get("district", "N/A"))],
        ["Village", str(farmer.get("village", "N/A"))]
    ]

    farmer_table = Table(
        farmer_data,
        colWidths=[5 * cm, 11 * cm]
    )

    farmer_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176B45")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
    ]))

    story.append(farmer_table)

    # Farm details
    story.append(
        Paragraph("Farm Details", heading_style)
    )

    farm = report_data.get("farm", {})

    farm_data = [
        ["Field", "Information"],
        ["Farm Name", str(farm.get("farm_name", "N/A"))],
        ["Crop", str(farm.get("crop", "N/A"))],
        ["Land Area (acres)", str(farm.get("area", "N/A"))],
        ["Village", str(farm.get("village", "N/A"))],
        ["Latitude", str(farm.get("latitude", "N/A"))],
        ["Longitude", str(farm.get("longitude", "N/A"))]
    ]

    farm_table = Table(
        farm_data,
        colWidths=[5 * cm, 11 * cm]
    )

    farm_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176B45")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    story.append(farm_table)

    # Weather details
    weather = report_data.get("weather", {})

    story.append(
        Paragraph("Farm Weather Information", heading_style)
    )

    weather_data = [
        ["Parameter", "Value"],
        ["Temperature", str(weather.get("temperature", "N/A")) + " °C"],
        ["Humidity", str(weather.get("humidity", "N/A")) + " %"],
        ["Rainfall", str(weather.get("rainfall", "N/A")) + " mm"],
        ["Wind Speed", str(weather.get("wind_speed", "N/A")) + " km/h"],
        ["Observation Time", str(weather.get("time", "N/A"))]
    ]

    weather_table = Table(
        weather_data,
        colWidths=[5 * cm, 11 * cm]
    )

    weather_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176B45")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    story.append(weather_table)

    # Image analysis
    analyses = report_data.get("analyses", [])

    story.append(
        Paragraph("AI Crop Image Analysis", heading_style)
    )

    for index, analysis in enumerate(analyses, start=1):

        story.append(
            Paragraph(
                f"Image {index}: {analysis.get('filename', 'N/A')}",
                styles["Heading3"]
            )
        )

        ai = analysis.get("ai_analysis", {})
        damage = analysis.get("damage_analysis", {})
        quality = analysis.get("image_quality", {})

        analysis_data = [
            ["Parameter", "Result"],
            ["AI Prediction", str(ai.get("prediction", "N/A"))],
            ["Model Confidence", str(ai.get("confidence", "N/A")) + "%"],
            [
                "Experimental Visible Discoloration",
                str(damage.get("damage_percentage", "N/A")) + "%"
            ],
            ["Detected Leaf Pixels", str(
                damage.get("detected_leaf_pixels", "N/A")
            )],
            ["Potential Damaged Pixels", str(
                damage.get("detected_damaged_pixels", "N/A")
            )],
            ["Image Quality", str(quality.get("message", "N/A"))],
            ["Resolution", (
                str(quality.get("width", "N/A")) + " x " +
                str(quality.get("height", "N/A"))
            )],
            ["Brightness", str(quality.get("brightness", "N/A"))],
            ["Sharpness", str(quality.get("sharpness", "N/A"))]
        ]

        analysis_table = Table(
            analysis_data,
            colWidths=[7 * cm, 9 * cm]
        )

        analysis_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#176B45")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ]))

        story.append(analysis_table)

        if damage.get("note"):
            story.append(Spacer(1, 4))
            story.append(
                Paragraph(
                    "Note: " + str(damage["note"]),
                    normal_style
                )
            )

        story.append(Spacer(1, 10))

    # Important disclaimer
    story.append(
        Paragraph("Important Disclaimer", heading_style)
    )

    story.append(
        Paragraph(
            "This document contains preliminary AI-assisted crop image "
            "analysis and weather information. Visible discoloration "
            "estimates are experimental and do not represent verified "
            "field damage, crop loss, compensation, or insurance eligibility. "
            "All results require appropriate human verification. "
            "This report is not an official PMFBY claim approval.",
            normal_style
        )
    )

    document.build(story)

    return str(output_path)
